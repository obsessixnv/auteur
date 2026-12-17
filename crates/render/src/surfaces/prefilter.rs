//! Prepare a bounded set of mip tails for later views while the window
//! opens. Only already-checked source pixels cross the thread boundary.
use super::{Map, Pixels};
use bevy::{
    prelude::{Image, Resource},
    render::render_resource::Extent3d,
};
use std::{
    collections::{BTreeMap, BTreeSet},
    sync::{
        Arc, Mutex,
        atomic::{AtomicBool, Ordering},
    },
    thread::{self, JoinHandle},
};
use store::model::{Surface, Texture};

const MAX_MAPS: usize = 256;
const MAX_TAIL_BYTES: usize = 32 * 1024 * 1024;

#[derive(Default)]
pub(crate) struct Plan(Vec<Source>);

#[derive(Clone, PartialEq, Eq, PartialOrd, Ord)]
struct Source {
    kind: Map,
    width: u32,
    height: u32,
    pixels: Pixels,
    mask: Option<Pixels>,
}

impl Source {
    fn new(kind: Map, map: &Texture, mask: Option<&Texture>) -> Self {
        Self {
            kind,
            width: map.width,
            height: map.height,
            pixels: Pixels(map.rgba.clone()),
            mask: mask.map(|m| Pixels(m.rgba.clone())),
        }
    }

    fn size(&self) -> Extent3d {
        Extent3d {
            width: self.width,
            height: self.height,
            depth_or_array_layers: 1,
        }
    }

    fn filter(&self) -> Vec<u8> {
        let masked = self
            .mask
            .as_ref()
            .map(|mask| super::masked_pixels(&self.pixels.0, &mask.0));
        let source = masked.as_deref().unwrap_or(&self.pixels.0);
        let mut tail = vec![0; Map::tail_size(self.size())];
        self.kind.filter(self.size(), source, &mut tail);
        tail
    }
}

fn materials(world: &store::World) -> impl Iterator<Item = (&Surface, bool)> {
    let bodies = world.models.iter().map(|(id, model)| {
        let masked = world
            .lighting
            .bodies
            .get(id)
            .is_some_and(|look| look.finish.masked);
        (model, masked)
    });
    let mounts = world
        .lighting
        .mounts
        .values()
        .map(|part| (&part.model, part.appearance.finish.masked));
    bodies
        .chain(mounts)
        .filter_map(|(model, mask)| Some((model.material.as_ref()?, mask)))
}

fn maps((surface, masked): (&Surface, bool)) -> impl Iterator<Item = Source> {
    [
        Some((Map::Colour, &surface.colour, None)),
        Some((Map::Normal, &surface.normal, None)),
        Some((Map::Finish, &surface.roughness, None)),
        masked.then_some((Map::Colour, &surface.colour, Some(&surface.roughness))),
    ]
    .into_iter()
    .flatten()
    .filter(|(_, map, _)| !map.base_level_only && super::mipmap::large(map))
    .map(|(kind, map, mask)| Source::new(kind, map, mask))
}

impl Plan {
    pub(crate) fn new<'a>(
        mode: crate::RenderMode,
        mut worlds: impl Iterator<Item = &'a store::World>,
    ) -> Self {
        if mode == crate::RenderMode::Judge
            || thread::available_parallelism().map_or(1, |n| n.get()) < 2
        {
            return Self::default();
        }
        let Some(first) = worlds.next() else {
            return Self::default();
        };
        let mut later = worlds.peekable();
        if later.peek().is_none() {
            return Self::default();
        }
        let order = std::iter::once(first).chain(later);
        Self::collect(order.map(materials), MAX_TAIL_BYTES)
    }

    fn collect<'a, I: IntoIterator<Item = (&'a Surface, bool)>>(
        worlds: impl IntoIterator<Item = I>,
        mut remaining: usize,
    ) -> Self {
        let mut jobs = Vec::new();
        let mut queued = BTreeSet::new();
        let mut previous = BTreeSet::new();
        for (i, world) in worlds.into_iter().enumerate() {
            let mut here = BTreeSet::new();
            for source in world.into_iter().flat_map(maps) {
                if jobs.len() == MAX_MAPS {
                    return Self(jobs);
                }
                // A material may disappear for a world and return later,
                // even if its first use was on the opening frame.
                if !here.insert(source.clone()) || i == 0 || previous.contains(&source) {
                    continue;
                }
                let bytes = Map::tail_size(source.size());
                if bytes <= remaining && queued.insert(source.clone()) {
                    jobs.push(source);
                    remaining -= bytes;
                }
            }
            previous = here;
        }
        Self(jobs)
    }

    pub(crate) fn start(self, stop: Arc<AtomicBool>) -> Option<Ready> {
        if self.0.is_empty() {
            return None;
        }
        let tails = Arc::new(Mutex::new(BTreeMap::new()));
        let (done, results) = (stop.clone(), tails.clone());
        let worker = thread::Builder::new()
            .spawn(move || {
                for source in self.0 {
                    if done.load(Ordering::Acquire) {
                        break;
                    }
                    let tail = source.filter();
                    results.lock().unwrap().insert(source, tail);
                }
            })
            .ok()?;
        Some(Ready {
            worker: Some(worker),
            stop,
            tails,
        })
    }
}

type Tails = Arc<Mutex<BTreeMap<Source, Vec<u8>>>>;

#[derive(Resource)]
pub(crate) struct Ready {
    worker: Option<JoinHandle<()>>,
    stop: Arc<AtomicBool>,
    tails: Tails,
}

impl Ready {
    /// Never wait for a preparation job. Missing and unfinished maps take
    /// the normal path, as does a later edit to any source byte.
    pub(super) fn apply(
        &self,
        kind: Map,
        map: &Texture,
        mask: Option<&Texture>,
        image: &mut Image,
    ) {
        if !self.stop.load(Ordering::Acquire) {
            return;
        }
        let Ok(mut tails) = self.tails.try_lock() else {
            return;
        };
        let Some(tail) = tails.remove(&Source::new(kind, map, mask)) else {
            return;
        };
        drop(tails);
        let desc = &mut image.texture_descriptor;
        let data = image.data.as_mut().unwrap();
        data.reserve_exact(tail.len());
        data.extend_from_slice(&tail);
        desc.mip_level_count = desc.size.max_mips(desc.dimension);
    }
}

impl Drop for Ready {
    fn drop(&mut self) {
        self.stop.store(true, Ordering::Release);
        if let Some(worker) = self.worker.take() {
            let _ = worker.join();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        RenderMode,
        surfaces::{LiveImages, Maps},
    };
    use bevy::prelude::{Assets, World};

    fn surface(seed: u16) -> Surface {
        let map = Texture {
            width: 137,
            height: 139,
            base_level_only: false,
            rgba: (0..137 * 139)
                .flat_map(|i| [seed as u8, (seed >> 8) as u8, (i % 256) as u8, 255])
                .collect::<Vec<_>>()
                .into(),
        };
        Surface {
            colour: map.clone(),
            normal: map.clone(),
            roughness: map,
            ..Default::default()
        }
    }

    #[test]
    fn only_future_mipped_sources_fit_within_both_limits() {
        let current = surface(21);
        let mut changed = surface(22);
        changed.colour.base_level_only = true;
        changed.normal.width = 8;
        changed.normal.height = 8;
        changed.normal.rgba = vec![0; 8 * 8 * 4].into();
        let other = surface(23);
        let plan = |bytes| {
            Plan::collect(
                [
                    vec![(&current, false)],
                    vec![
                        (&current, false),
                        (&changed, false),
                        (&changed, false),
                        (&other, false),
                    ],
                ],
                bytes,
            )
        };
        let all = plan(MAX_TAIL_BYTES);
        assert_eq!(all.0.len(), 4);
        assert!(all.0[0].kind == Map::Finish);
        let one = Map::tail_size(all.0[0].size());
        assert_eq!(plan(one - 1).0.len(), 0);
        assert_eq!(plan(one).0.len(), 1);
        assert_eq!(plan(one * 3 - 1).0.len(), 2);
        let many = (0..100).map(surface).collect::<Vec<_>>();
        let by_count = Plan::collect(
            [vec![], many.iter().map(|s| (s, false)).collect()],
            MAX_TAIL_BYTES,
        );
        assert_eq!(by_count.0.len(), MAX_MAPS);
        assert!(
            by_count
                .0
                .iter()
                .map(|s| Map::tail_size(s.size()))
                .sum::<usize>()
                <= MAX_TAIL_BYTES
        );
    }

    #[test]
    fn masked_maps_after_a_gap_require_the_same_colour_and_finish() {
        let surface = surface(21);
        let plan = Plan::collect(
            [vec![(&surface, true)], vec![], vec![(&surface, true)]],
            MAX_TAIL_BYTES,
        );
        assert_eq!(plan.0.len(), 4);
        let flag = Arc::new(AtomicBool::new(false));
        let mut ready = plan.start(flag.clone()).unwrap();
        ready.worker.take().unwrap().join().unwrap();
        let mut world = World::new();
        world.init_resource::<Assets<Image>>();
        world.insert_resource(RenderMode::Pbr(Default::default()));
        world.insert_resource(ready);
        let mut edited = surface.clone();
        Arc::make_mut(&mut edited.roughness.rgba)[72] ^= 1;
        for (opening, input, remaining) in [
            (true, &surface, 4),
            (false, &edited, 2),
            (false, &surface, 0),
        ] {
            if !opening {
                flag.store(true, Ordering::Release);
            }
            let plain = Maps::new(&mut world, input);
            let pixels = super::super::masked_pixels(&input.colour.rgba, &input.roughness.rgba);
            let expected = Maps::load(
                &mut world,
                input,
                Some(pixels),
                Some(&plain),
                &mut Default::default(),
            )
            .colour;
            let mut batch = LiveImages::default().batch();
            batch.previous = None;
            let maps = Maps::load(&mut world, input, None, None, &mut batch.uploads);
            let result = super::super::emission_map(
                &mut world,
                input,
                &maps,
                true,
                &mut batch.emissive,
                &mut batch.uploads,
            );
            batch.finish(&mut world);
            assert_eq!(
                world.resource::<Ready>().tails.lock().unwrap().len(),
                remaining
            );
            let images = world.resource::<Assets<Image>>();
            assert_eq!(
                images.get(&result).unwrap().data,
                images.get(&expected).unwrap().data
            );
        }
    }

    #[test]
    fn every_mip_matches_an_ordinary_upload_through_changes_and_cancellation() {
        for cancelled in [false, true] {
            let item = surface(4243);
            let plan = Plan::collect([vec![], vec![(&item, false)]], MAX_TAIL_BYTES);
            let stop = Arc::new(AtomicBool::new(cancelled));
            let mut ready = plan.start(stop.clone()).unwrap();
            ready.worker.take().unwrap().join().unwrap();
            stop.store(true, Ordering::Release);
            let mut world = World::new();
            world.init_resource::<Assets<Image>>();
            world.insert_resource(RenderMode::Pbr(Default::default()));
            world.insert_resource(ready);
            let mut changed = surface(4243);
            Arc::make_mut(&mut changed.colour.rgba)[119] ^= 1;
            std::mem::swap(&mut changed.normal.width, &mut changed.normal.height);
            changed.roughness.base_level_only = true;
            let mut mixed = surface(4243);
            mixed.normal = surface(30).normal;
            for (input, remaining) in [(changed, 3), (mixed, 1), (surface(4243), 0)] {
                let serial = Maps::new(&mut world, &input);
                let mut batch = LiveImages::default().batch();
                batch.previous = None;
                let maps = Maps::load(&mut world, &input, None, None, &mut batch.uploads);
                batch.finish(&mut world);
                let tails = world.resource::<Ready>().tails.lock().unwrap();
                assert_eq!(tails.len(), if cancelled { 0 } else { remaining });
                let images = world.resource::<Assets<Image>>();
                for (id, reference) in [
                    (maps.colour, serial.colour),
                    (maps.normal, serial.normal),
                    (maps.roughness, serial.roughness),
                ] {
                    let a = images.get(&id).unwrap();
                    let b = images.get(&reference).unwrap();
                    assert_eq!(a.data, b.data);
                    assert_eq!(
                        a.texture_descriptor.mip_level_count,
                        b.texture_descriptor.mip_level_count
                    );
                    assert_eq!(a.sampler, b.sampler);
                }
            }
            drop(world);
            assert!(stop.load(Ordering::Acquire));
        }
    }
}
