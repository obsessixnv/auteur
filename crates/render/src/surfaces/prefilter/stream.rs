//! Upload a bounded number of rows between campaign draws. An incomplete
//! texture is private to this queue. Only the ordinary request for a fully
//! matching material can attach the finished image to a scene.
use super::{Job, Map, Ready, Source, Texture};
use crate::surfaces::{anisotropy, apply_mask, material_image};
use bevy::{
    prelude::*,
    render::{
        ExtractSchedule, MainWorld, RenderApp,
        render_asset::RenderAssets,
        render_resource::{Extent3d, TexelCopyBufferLayout, TextureDimension},
        renderer::{RenderDevice, RenderQueue},
        texture::GpuImage,
    },
};
use std::{
    collections::{BTreeMap, VecDeque},
    sync::atomic::Ordering,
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
    scratch: Vec<u8>,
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
    app.sub_app_mut(RenderApp)
        .add_systems(ExtractSchedule, advance);
}

impl Source {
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

    pub(in crate::surfaces) fn uploaded(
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
        let source = Source::new(kind, map, mask);
        let indices = self.places.get_mut(&source)?;
        let image = self.stream.complete.remove(&indices[0])?;
        self.stream.reserved -= source.upload_size();
        indices.pop_front();
        if indices.is_empty() {
            self.places.remove(&source);
        }
        Some(image)
    }

    fn step<T>(
        &mut self,
        world: &mut World,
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
                let size = source.size();
                let mut image = material_image(source.kind, size, None, anisotropy(world));
                image.texture_descriptor.mip_level_count = size.max_mips(TextureDimension::D2);
                stream.reserved += bytes;
                let handle = world.resource_mut::<Assets<Image>>().add(image);
                stream.writing = Some((handle, Rows::default()));
                return;
            };
            let Some(image) = lookup(handle) else {
                return;
            };
            let finished = rows.send(
                source,
                tail,
                *packed,
                &mut stream.scratch,
                |level, y, size, data| write(&image, level, y, size, data),
            );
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
) {
    if device.is_changed()
        && let Some(mut ready) = main.get_resource_mut::<Ready>()
    {
        ready.stream.reset_device();
    }
    if main
        .get_resource::<Ready>()
        .is_none_or(|ready| ready.stream.order.is_empty())
    {
        return;
    }
    main.resource_scope(|world: &mut World, mut ready: Mut<Ready>| {
        ready.step(
            world,
            |handle| gpu.get(handle),
            |image, level, y, size, data| {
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
            },
        );
    });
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
        let levels = size.max_mips(TextureDimension::D2);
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
