//! Upload a bounded number of rows between campaign draws. Incomplete
//! predictions are private. If a live request needs the same pixels now,
//! fill a fresh texture in the current draw using the prepared chain.
use super::{Job, Map, Ready, Source, Texture};
use crate::surfaces::{anisotropy, apply_mask, material_image, panel_image};
use bevy::{
    prelude::*,
    render::{
        ExtractSchedule, MainWorld, Render, RenderApp, RenderSystems,
        render_asset::{RenderAssets, prepare_assets},
        render_resource::{Extent3d, TexelCopyBufferLayout, TextureDimension},
        renderer::{RenderDevice, RenderQueue},
        texture::GpuImage,
    },
};
use std::{
    collections::{BTreeMap, VecDeque},
    sync::{atomic::Ordering, mpsc},
};

const MAX_STAGED: usize = 128 * 1024 * 1024;
const PER_FRAME: usize = 512 * 1024;

#[derive(Default)]
pub(super) struct Stream {
    order: VecDeque<(usize, Source)>,
    writing: Option<(Handle<Image>, Rows)>,
    complete: BTreeMap<usize, Handle<Image>>,
    // The full RGBA image including all lower levels is charged before
    // requesting a texture. Keep the charge until claimed or abandoned.
    reserved: usize,
    // Present only when the render app can finish a live request
    // after Bevy creates its texture, before that frame is drawn.
    requests: Option<Vec<Request>>,
}

// Keep the charge for a live material's filtered chain until its last
// row has been copied to the queue or the window has closed.
struct Request {
    image: Handle<Image>,
    source: Source,
    tail: Vec<u8>,
    packed: bool,
    release: mpsc::SyncSender<usize>,
}

impl Drop for Request {
    fn drop(&mut self) {
        let bytes = self.tail.len();
        drop(std::mem::take(&mut self.tail));
        let _ = self.release.try_send(bytes);
    }
}

#[derive(Resource, Default)]
struct Transfers {
    requests: Vec<Request>,
    // Extraction and rendering share one row buffer.
    scratch: Vec<u8>,
}

impl Transfers {
    fn submit<T>(
        &mut self,
        lookup: impl Fn(&Handle<Image>) -> Option<T>,
        mut write: impl FnMut(&T, u32, u32, Extent3d, &[u8]),
    ) {
        self.requests.retain(|request| {
            let Some(image) = lookup(&request.image) else {
                return true;
            };
            let mut rows = Rows::default();
            // The ordinary Bevy path writes a contiguous base in one
            // call. Keep doing that when it needs no masking.
            if request.source.mask.is_none() {
                write(
                    &image,
                    0,
                    0,
                    request.source.size(),
                    &request.source.pixels.0,
                );
                rows.level = 1;
            }
            while !rows.send(
                &request.source,
                &request.tail,
                request.packed,
                &mut self.scratch,
                |level, y, size, data| write(&image, level, y, size, data),
            ) {}
            false
        });
    }
}

impl Stream {
    fn reset_device(&mut self) {
        // Device recovery invalidates both partial and completed transfers.
        // Keep the worker's results for any job still in progress.
        self.writing = None;
        self.complete.clear();
        self.reserved = 0;
    }
}

pub(crate) fn install(app: &mut App) {
    let Some(mut ready) = app.world_mut().get_resource_mut::<Ready>() else {
        return;
    };
    ready.schedule();
    ready.stream.requests = Some(Vec::new());
    app.sub_app_mut(RenderApp)
        .init_resource::<Transfers>()
        .add_systems(ExtractSchedule, advance)
        .add_systems(
            Render,
            submit
                .in_set(RenderSystems::PrepareAssets)
                .after(prepare_assets::<GpuImage>),
        );
}

impl Source {
    fn blank(&self, world: &World) -> Image {
        let size = self.size();
        if self.panel {
            return panel_image(size, None);
        }
        let mut image = material_image(self.kind, size, None, anisotropy(world));
        image.texture_descriptor.mip_level_count = size.max_mips(TextureDimension::D2);
        image
    }

    fn upload_size(&self) -> usize {
        self.pixels.0.len() + self.bytes(false)
    }
}

impl Ready {
    fn schedule(&mut self) {
        let mut order = Vec::new();
        for (source, indices) in &self.places {
            order.extend(indices.iter().map(|&i| (i, source.clone())));
        }
        order.sort_unstable_by_key(|(i, _)| *i);
        self.stream.order = order.into();
    }

    pub(in crate::surfaces) fn request(
        &mut self,
        world: &World,
        pending: &mut crate::surfaces::mipmap::Pending,
        kind: Map,
        map: &Texture,
        mask: Option<&Texture>,
    ) -> Option<Handle<Image>> {
        if let Some(image) = self.uploaded(kind, map, mask) {
            return Some(image);
        }
        self.stream.requests.as_ref()?;
        if map.base_level_only
            || map.width as usize > PER_FRAME / 4
            || !self.opening.load(Ordering::Acquire)
        {
            return None;
        }
        let source = Source::new(kind, map, mask);
        let (tail, packed) = self.take(&source, true)?;
        // Reserve in the ordinary material order. No full-size copy of
        // the base or expanded chain is needed for this upload.
        let image = pending.reserve(world.resource::<Assets<Image>>(), kind, source.blank(world));
        self.stream.requests.as_mut().unwrap().push(Request {
            image: image.clone(),
            source,
            tail,
            packed,
            release: self.release.clone(),
        });
        Some(image)
    }

    fn uploaded(
        &mut self,
        kind: Map,
        map: &Texture,
        mask: Option<&Texture>,
    ) -> Option<Handle<Image>> {
        if self.stream.complete.is_empty()
            || map.base_level_only
            || !self.opening.load(Ordering::Acquire)
        {
            return None;
        }
        self.claim(&Source::new(kind, map, mask))
    }

    pub(crate) fn panel(&mut self, map: &Texture) -> Option<Handle<Image>> {
        if !self.opening.load(Ordering::Acquire) {
            return None;
        }
        let source = Source::panel(map);
        let image = self.claim(&source);
        if image.is_none() {
            // A visible panel cannot wait. Retire a partial prediction and
            // let the normal foreground upload supply the complete sheet.
            let _ = self.take(&source, false);
        }
        image
    }

    fn claim(&mut self, source: &Source) -> Option<Handle<Image>> {
        let indices = self.places.get_mut(source)?;
        let image = self.stream.complete.remove(&indices[0])?;
        self.stream.reserved -= source.upload_size();
        indices.pop_front();
        if indices.is_empty() {
            self.places.remove(source);
        }
        Some(image)
    }

    fn step<T>(
        &mut self,
        world: &mut World,
        scratch: &mut Vec<u8>,
        lookup: impl Fn(&Handle<Image>) -> Option<T>,
        mut write: impl FnMut(&T, u32, u32, Extent3d, &[u8]),
    ) {
        if !self.opening.load(Ordering::Acquire) {
            return;
        }
        let stream = &mut self.stream;
        while let Some(&(index, ref source)) = stream.order.front() {
            let Ok(mut state) = self.slots[index].try_lock() else {
                return;
            };
            let Job::Ready { tail, packed } = &*state else {
                if matches!(*state, Job::Waiting) {
                    return;
                }
                // A direct upload beat us to this map. Release any
                // incomplete image without ever returning its handle.
                if stream.writing.take().is_some() {
                    stream.reserved -= source.upload_size();
                }
                stream.order.pop_front();
                continue;
            };
            let Some((handle, rows)) = &mut stream.writing else {
                let bytes = source.upload_size();
                if bytes > MAX_STAGED - stream.reserved {
                    return;
                }
                let image = source.blank(world);
                stream.reserved += bytes;
                let handle = world.resource_mut::<Assets<Image>>().add(image);
                stream.writing = Some((handle, Rows::default()));
                return;
            };
            let Some(image) = lookup(handle) else {
                return;
            };
            let finished = rows.send(source, tail, *packed, scratch, |level, y, size, data| {
                write(&image, level, y, size, data)
            });
            if finished {
                // Bevy submits the writes before the next game callback
                // can claim the image. No draw waits for a transfer.
                let bytes = tail.len();
                stream
                    .complete
                    .insert(index, stream.writing.take().unwrap().0);
                stream.order.pop_front();
                *state = Job::Taken;
                let _ = self.release.try_send(bytes);
            }
            return;
        }
    }
}

fn advance(
    mut main: ResMut<MainWorld>,
    gpu: Res<RenderAssets<GpuImage>>,
    queue: Res<RenderQueue>,
    device: Res<RenderDevice>,
    mut transfers: ResMut<Transfers>,
) {
    if device.is_changed()
        && let Some(mut ready) = main.get_resource_mut::<Ready>()
    {
        ready.stream.reset_device();
    }
    if main.get_resource::<Ready>().is_none_or(|ready| {
        ready.stream.order.is_empty() && ready.stream.requests.as_ref().is_none_or(Vec::is_empty)
    }) {
        return;
    }
    main.resource_scope(|world: &mut World, mut ready: Mut<Ready>| {
        if let Some(requests) = &mut ready.stream.requests {
            transfers.requests.append(requests);
        }
        ready.step(
            world,
            &mut transfers.scratch,
            |handle| gpu.get(handle),
            |image, level, y, size, data| write(&queue, image, level, y, size, data),
        );
    });
}

fn submit(
    mut transfers: ResMut<Transfers>,
    gpu: Res<RenderAssets<GpuImage>>,
    queue: Res<RenderQueue>,
) {
    transfers.submit(
        |handle| gpu.get(handle),
        |image, level, y, size, data| write(&queue, image, level, y, size, data),
    );
}

fn write(queue: &RenderQueue, image: &GpuImage, level: u32, y: u32, size: Extent3d, data: &[u8]) {
    let mut dst = image.texture.as_image_copy();
    dst.mip_level = level;
    dst.origin.y = y;
    queue.write_texture(
        dst,
        data,
        TexelCopyBufferLayout {
            offset: 0,
            bytes_per_row: Some(size.width * 4),
            rows_per_image: None,
        },
        size,
    );
}

#[derive(Default)]
struct Rows {
    level: u32,
    row: u32,
    offset: usize,
}

impl Rows {
    fn send(
        &mut self,
        source: &Source,
        tail: &[u8],
        packed: bool,
        scratch: &mut Vec<u8>,
        mut write: impl FnMut(u32, u32, Extent3d, &[u8]),
    ) -> bool {
        let size = source.size();
        let levels = if source.panel {
            1
        } else {
            size.max_mips(TextureDimension::D2)
        };
        let mut left = PER_FRAME;
        while self.level < levels {
            let dim = size.mip_level_size(self.level, TextureDimension::D2);
            let stride = dim.width as usize * 4;
            let rows = (left / stride).min((dim.height - self.row) as usize);
            if rows == 0 {
                return false;
            }
            let bytes = rows * stride;
            scratch.clear();
            let data = if self.level == 0 {
                let start = self.row as usize * stride;
                let base = &source.pixels.0[start..start + bytes];
                if let Some(mask) = &source.mask {
                    scratch.reserve_exact(PER_FRAME);
                    scratch.extend_from_slice(base);
                    apply_mask(scratch, mask.0.get(start..).unwrap_or_default());
                    scratch.as_slice()
                } else {
                    base
                }
            } else if packed {
                let end = self.offset + bytes / 4 * 3;
                scratch.reserve_exact(PER_FRAME);
                scratch.extend(
                    tail[self.offset..end]
                        .as_chunks::<3>()
                        .0
                        .iter()
                        .flat_map(|&[r, g, b]| [r, g, b, 255]),
                );
                self.offset = end;
                scratch.as_slice()
            } else {
                let start = self.offset;
                self.offset += bytes;
                &tail[start..self.offset]
            };
            let height = rows as u32;
            write(self.level, self.row, Extent3d { height, ..dim }, data);
            left -= bytes;
            self.row += height;
            if self.row == dim.height {
                self.row = 0;
                self.level += 1;
            }
        }
        debug_assert_eq!(self.offset, tail.len());
        true
    }
}

#[cfg(test)]
mod tests;
