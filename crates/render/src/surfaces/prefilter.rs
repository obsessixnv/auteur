//! Prepare mip tails for later views and replenish a bounded supply as
//! they are consumed. Only checked source pixels cross the thread boundary.
mod stream;
pub(crate) use stream::install;

use super::{Map, Pixels};
use bevy::{
    prelude::{Image, Resource},
    render::render_resource::Extent3d,
};
use std::{
    collections::{BTreeMap, BTreeSet, VecDeque},
    sync::{
        Arc, Mutex,
        atomic::{AtomicBool, Ordering},
        mpsc,
    },
    thread::{self, JoinHandle},
};
use store::{
    lighting::Finish,
    model::{Surface, Texture},
};

const MAX_MAPS: usize = 256;
const MAX_TAIL_BYTES: usize = 32 * 1024 * 1024;

#[derive(Default)]
pub(crate) struct Plan {
    jobs: Vec<Task>,
    places: BTreeMap<Source, VecDeque<usize>>,
    capacity: usize,
}

struct Task {
    source: Source,
    packed: bool,
}

#[derive(Clone, PartialEq, Eq, PartialOrd, Ord)]
struct Source {
    panel: bool,
    kind: Map,
    width: u32,
    height: u32,
    pixels: Pixels,
    mask: Option<Pixels>,
}

impl Source {
    fn new(kind: Map, map: &Texture, mask: Option<&Texture>) -> Self {
        Self {
            panel: false,
            kind,
            width: map.width,
            height: map.height,
            pixels: Pixels(map.rgba.clone()),
            mask: mask.map(|m| Pixels(m.rgba.clone())),
        }
    }

    fn panel(map: &Texture) -> Self {
        Self {
            panel: true,
            ..Self::new(Map::Colour, map, None)
        }
    }

    fn size(&self) -> Extent3d {
        Extent3d {
            width: self.width,
            height: self.height,
            depth_or_array_layers: 1,
        }
    }

    // Every lower level is opaque by definition of Map::encode.
    // Keep only RGB here. Neither the base level nor GPU images change.
    fn bytes(&self, packed: bool) -> usize {
        if self.panel {
            return 0;
        }
        let rgba = Map::tail_size(self.size());
        if packed { rgba / 4 * 3 } else { rgba }
    }

    fn filter(&self, packed: bool) -> Vec<u8> {
        if self.panel {
            return Vec::new();
        }
        let masked = self
            .mask
            .as_ref()
            .map(|mask| super::masked_pixels(&self.pixels.0, &mask.0));
        let source = masked.as_deref().unwrap_or(&self.pixels.0);
        let mut tail = vec![0; self.bytes(packed)];
        if packed {
            self.kind.filter::<3>(self.size(), source, &mut tail);
        } else {
            self.kind.filter::<4>(self.size(), source, &mut tail);
        }
        tail
    }
}

fn materials(world: &store::World) -> impl Iterator<Item = (&Surface, Finish)> {
    let bodies = world.models.iter().map(|(id, model)| {
        let finish = world
            .lighting
            .bodies
            .get(id)
            .map(|look| look.finish)
            .unwrap_or_default();
        (model, finish)
    });
    let mounts = world
        .lighting
        .mounts
        .values()
        .map(|part| (&part.model, part.appearance.finish));
    bodies
        .chain(mounts)
        .filter_map(|(model, finish)| Some((model.material.as_ref()?, finish)))
        .chain(
            world
                .deforms
                .values()
                .filter_map(|part| Some((part.asset.mesh.material.as_ref()?, Finish::default()))),
        )
}

fn maps((surface, finish): (&Surface, Finish)) -> impl Iterator<Item = Source> {
    let emission_only = super::emission_only(&finish);
    let masked = finish.masked;
    [
        (!emission_only || !masked).then_some((Map::Colour, &surface.colour, None)),
        (!emission_only).then_some((Map::Normal, &surface.normal, None)),
        (!emission_only).then_some((Map::Finish, &surface.roughness, None)),
        match &surface.occlusion {
            Some(store::model::Occlusion::Separate(map)) if !emission_only => {
                Some((Map::Finish, map, None))
            }
            _ => None,
        },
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
        Self::collect_sources(
            order.map(|world| {
                let panel = world
                    .lighting
                    .atlas
                    .as_ref()
                    .filter(|sheet| super::mipmap::large(&sheet.texture))
                    .map(|sheet| Source::panel(&sheet.texture));
                materials(world).flat_map(maps).chain(panel)
            }),
            MAX_TAIL_BYTES,
        )
    }

    #[cfg(test)]
    fn collect<'a, I: IntoIterator<Item = (&'a Surface, Finish)>>(
        worlds: impl IntoIterator<Item = I>,
        capacity: usize,
    ) -> Self {
        Self::collect_sources(
            worlds
                .into_iter()
                .map(|world| world.into_iter().flat_map(maps)),
            capacity,
        )
    }

    fn collect_sources<I: IntoIterator<Item = Source>>(
        worlds: impl IntoIterator<Item = I>,
        capacity: usize,
    ) -> Self {
        let mut plan = Plan {
            capacity,
            ..Default::default()
        };
        let mut previous = BTreeSet::new();
        for (i, world) in worlds.into_iter().enumerate() {
            let start = plan.jobs.len();
            let mut here = BTreeSet::new();
            let mut allocations = BTreeSet::new();
            for source in world {
                // All source slices are immutable and live throughout this
                // visit. Skip a repeated allocation only within this world.
                // Independent allocations still compare by every byte.
                if !allocations.insert((
                    source.panel,
                    source.kind,
                    source.width,
                    source.height,
                    Arc::as_ptr(&source.pixels.0),
                    source.mask.as_ref().map(|pixels| Arc::as_ptr(&pixels.0)),
                )) {
                    continue;
                }
                // A material may disappear for a world and return later,
                // even if its first use was on the opening frame.
                if !here.insert(source.clone()) || i == 0 || previous.contains(&source) {
                    continue;
                }
                if source.bytes(true) <= capacity {
                    plan.jobs.push(Task {
                        source,
                        packed: false,
                    });
                    if plan.jobs.len() == MAX_MAPS {
                        break;
                    }
                }
            }
            let batch = &mut plan.jobs[start..];
            if batch
                .iter()
                .map(|task| task.source.bytes(false))
                .sum::<usize>()
                > capacity
            {
                // In a large change, prepare expensive sRGB and normal
                // maps before finish maps. Keep ordinary upload order.
                batch.sort_by_key(|task| (task.source.panel, task.source.kind));
                for task in batch {
                    task.packed = true;
                }
            }
            if plan.jobs.len() == MAX_MAPS {
                break;
            }
            previous = here;
        }
        for (index, task) in plan.jobs.iter().enumerate() {
            plan.places
                .entry(task.source.clone())
                .or_default()
                .push_back(index);
        }
        plan
    }

    pub(crate) fn start(self, opening: Arc<AtomicBool>) -> Option<Ready> {
        if self.jobs.is_empty() {
            return None;
        }
        let slots: Arc<[_]> = (0..self.jobs.len())
            .map(|_| Mutex::new(Job::Waiting))
            .collect();
        // One nonblocking credit return per planned job, plus one
        // wakeup for cancellation. Only the worker may wait for room.
        let (release, credits) = mpsc::sync_channel(self.jobs.len() + 1);
        let cancel = Arc::new(AtomicBool::new(opening.load(Ordering::Acquire)));
        let (done, results) = (cancel.clone(), slots.clone());
        let worker = thread::Builder::new()
            .spawn(move || {
                let mut free = self.capacity;
                'jobs: for (Task { source, packed }, slot) in
                    self.jobs.into_iter().zip(results.iter())
                {
                    let bytes = source.bytes(packed);
                    loop {
                        if done.load(Ordering::Acquire) {
                            return;
                        }
                        if !matches!(*slot.lock().unwrap(), Job::Waiting) {
                            continue 'jobs;
                        }
                        if bytes <= free {
                            break;
                        }
                        let Ok(returned) = credits.recv() else { return };
                        free += returned;
                    }
                    // One producer. The reserved space covers the tail
                    // while filtering as well as after publication.
                    let tail = source.filter(packed);
                    let mut state = slot.lock().unwrap();
                    if matches!(*state, Job::Waiting) {
                        free -= bytes;
                        *state = Job::Ready { tail, packed };
                    }
                }
            })
            .ok()?;
        Some(Ready {
            stream: stream::Stream::default(),
            worker: Some(worker),
            opening,
            cancel,
            slots,
            places: self.places,
            release,
        })
    }
}

enum Job {
    Waiting,
    Ready { tail: Vec<u8>, packed: bool },
    Taken,
}

#[derive(Resource)]
pub(crate) struct Ready {
    stream: stream::Stream,
    worker: Option<JoinHandle<()>>,
    opening: Arc<AtomicBool>,
    cancel: Arc<AtomicBool>,
    slots: Arc<[Mutex<Job>]>,
    places: BTreeMap<Source, VecDeque<usize>>,
    release: mpsc::SyncSender<usize>,
}

impl Ready {
    // A live request can take a finished chain immediately. The CPU
    // fallback can also retire unfinished work once its base is ready.
    fn take(&mut self, source: &Source, ready_only: bool) -> Option<(Vec<u8>, bool)> {
        let indices = self.places.get_mut(source)?;
        let mut state = self.slots[indices[0]].try_lock().ok()?;
        if ready_only && !matches!(*state, Job::Ready { .. }) {
            return None;
        }
        let job = std::mem::replace(&mut *state, Job::Taken);
        drop(state);
        indices.pop_front();
        if indices.is_empty() {
            self.places.remove(source);
        }
        match job {
            Job::Ready { tail, packed } => Some((tail, packed)),
            Job::Waiting => {
                // Wake the worker to skip the job handled here.
                let _ = self.release.try_send(0);
                None
            }
            // A staged image was discarded after returning its credit.
            Job::Taken => None,
        }
    }

    /// Never wait for a preparation job. Missing and unfinished maps take
    /// the normal path, as does a later edit to any source byte.
    pub(super) fn apply(
        &mut self,
        kind: Map,
        map: &Texture,
        mask: Option<&Texture>,
        image: &mut Image,
    ) {
        if !self.opening.load(Ordering::Acquire) {
            return;
        }
        let source = Source::new(kind, map, mask);
        let Some((tail, packed)) = self.take(&source, false) else {
            return;
        };
        let desc = &mut image.texture_descriptor;
        let data = image.data.as_mut().unwrap();
        let bytes = tail.len();
        if packed {
            // Expand directly into the final upload, with no second
            // temporary chain. Preserve the existing base pixels.
            data.reserve_exact(bytes / 3 * 4);
            data.extend(
                tail.as_chunks::<3>()
                    .0
                    .iter()
                    .flat_map(|&[r, g, b]| [r, g, b, 255]),
            );
        } else {
            data.reserve_exact(bytes);
            data.extend_from_slice(&tail);
        }
        desc.mip_level_count = desc.size.max_mips(desc.dimension);
        drop(tail);
        let _ = self.release.try_send(bytes);
    }
}

impl Drop for Ready {
    fn drop(&mut self) {
        self.cancel.store(true, Ordering::Release);
        let _ = self.release.try_send(0);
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

    fn solid(surface: &Surface) -> (&Surface, Finish) {
        (surface, Finish::default())
    }

    fn masked(surface: &Surface) -> (&Surface, Finish) {
        (
            surface,
            Finish {
                masked: true,
                emission: Some([1.; 3]),
                ..Default::default()
            },
        )
    }

    fn resident(ready: &Ready) -> (usize, usize) {
        let mut count = 0;
        let mut bytes = 0;
        for slot in ready.slots.iter() {
            if let Job::Ready { tail, .. } = &*slot.lock().unwrap() {
                count += 1;
                bytes += tail.len();
            }
        }
        (count, bytes)
    }

    fn wait_for(ready: &Ready, count: usize) {
        use std::time::{Duration, Instant};
        let deadline = Instant::now() + Duration::from_secs(5);
        while resident(ready).0 < count {
            assert!(Instant::now() < deadline, "texture worker stalled");
            thread::sleep(Duration::from_millis(1));
        }
    }

    #[test]
    fn one_slot_replenishes_after_consumption_and_skips_a_missed_job() {
        let only_colour = |seed| {
            let mut item = surface(seed);
            item.normal.base_level_only = true;
            item.roughness.base_level_only = true;
            item
        };
        let a = only_colour(1);
        let b = only_colour(2);
        let c = only_colour(3);
        let source = |item: &Surface| Source::new(Map::Colour, &item.colour, None);
        let one = source(&a).bytes(true);
        let plan = Plan::collect(
            [
                vec![],
                vec![solid(&a), solid(&a)],
                vec![solid(&b)],
                vec![solid(&c)],
                vec![solid(&a)],
            ],
            one,
        );
        assert_eq!(plan.jobs.len(), 4);
        let opening = Arc::new(AtomicBool::new(false));
        let mut ready = plan.start(opening.clone()).unwrap();
        let take = |ready: &mut Ready, item: &Surface| {
            let mut image = Image::default();
            image.texture_descriptor.size = source(item).size();
            image.data = Some(Vec::new());
            ready.apply(Map::Colour, &item.colour, None, &mut image);
            image.data.unwrap()
        };
        wait_for(&ready, 1);
        assert!(take(&mut ready, &a).is_empty());
        opening.store(true, Ordering::Release);
        // Neither the unfinished map nor a busy slot may block the caller.
        assert!(take(&mut ready, &c).is_empty());
        let slots = ready.slots.clone();
        let held = slots[0].lock().unwrap();
        assert!(take(&mut ready, &a).is_empty());
        drop(held);
        for item in [&a, &b, &a] {
            wait_for(&ready, 1);
            assert_eq!(resident(&ready), (1, one));
            let actual = take(&mut ready, item);
            let source = source(item);
            let mut expected = vec![0; Map::tail_size(source.size())];
            source
                .kind
                .filter::<4>(source.size(), &source.pixels.0, &mut expected);
            assert_eq!(actual, expected);
        }
        ready.worker.take().unwrap().join().unwrap();
        assert!(ready.places.is_empty());
        assert_eq!(resident(&ready), (0, 0));
        assert!(take(&mut ready, &a).is_empty());
    }

    #[test]
    fn only_oversized_batches_pack_and_preserve_every_base_alpha() {
        let mut item = surface(23);
        for map in [&mut item.colour, &mut item.normal, &mut item.roughness] {
            for (index, pixel) in Arc::make_mut(&mut map.rgba).chunks_exact_mut(4).enumerate() {
                pixel[3] = index as u8;
            }
        }
        let source = Source::new(Map::Colour, &item.colour, None);
        let capacity = 3 * source.bytes(true);
        assert!(capacity < 3 * source.bytes(false));
        for (limit, packed) in [(capacity, true), (MAX_TAIL_BYTES, false)] {
            let plan = Plan::collect([vec![], vec![solid(&item)]], limit);
            assert_eq!(plan.jobs.len(), 3);
            assert!(plan.jobs.iter().all(|task| task.packed == packed));
            let opening = Arc::new(AtomicBool::new(false));
            let mut ready = plan.start(opening.clone()).unwrap();
            ready.worker.take().unwrap().join().unwrap();
            assert_eq!(resident(&ready), (3, 3 * source.bytes(packed)));
            opening.store(true, Ordering::Release);
            for (kind, map) in [
                (Map::Colour, &item.colour),
                (Map::Normal, &item.normal),
                (Map::Finish, &item.roughness),
            ] {
                let mut image = Image::default();
                image.texture_descriptor.size = source.size();
                image.data = Some(map.rgba.to_vec());
                let mut direct = image.clone();
                kind.add_mips(&mut direct);
                ready.apply(kind, map, None, &mut image);
                assert_eq!(
                    image.texture_descriptor.mip_level_count,
                    direct.texture_descriptor.mip_level_count
                );
                let actual = image.data.unwrap();
                assert_eq!(&actual[..map.rgba.len()], &*map.rgba);
                assert_eq!(actual, direct.data.unwrap());
            }
            assert_eq!(resident(&ready), (0, 0));
        }
    }

    #[test]
    fn additive_only_requests_do_not_reserve_unused_images() {
        let item = surface(92);
        for use_mask in [true, false] {
            let only_light = Finish {
                emission: Some([1.; 3]),
                additive: true,
                masked: use_mask,
                ..Default::default()
            };
            let additive = vec![(&item, only_light)];
            let plan = Plan::collect(
                [vec![], additive.clone(), vec![masked(&item)], additive],
                MAX_TAIL_BYTES,
            );
            assert_eq!(plan.jobs.len(), 4);
            let first = &plan.jobs[0].source;
            assert!(first.kind == Map::Colour);
            assert_eq!(first.mask.is_some(), use_mask);
            assert!(plan.jobs.iter().skip(1).all(|task| task.source != *first));
        }
    }

    #[test]
    fn one_allocation_can_need_several_filters_and_masks() {
        let base = surface(991);
        let mut edited = base.clone();
        Arc::make_mut(&mut edited.roughness.rgba)[72] ^= 1;
        std::mem::swap(&mut edited.normal.width, &mut edited.normal.height);
        let separate = surface(991);
        let plan = Plan::collect(
            [
                vec![],
                vec![
                    masked(&base),
                    masked(&base),
                    masked(&edited),
                    masked(&separate),
                ],
            ],
            MAX_TAIL_BYTES,
        );
        // Four base maps, the exchanged dimensions, edited finish and
        // new masked colour. The independent copy matches by contents.
        assert_eq!(plan.jobs.len(), 7);
        assert_eq!(plan.places.len(), 7);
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
                    vec![solid(&current)],
                    vec![
                        solid(&current),
                        solid(&changed),
                        solid(&changed),
                        solid(&other),
                    ],
                ],
                bytes,
            )
        };
        let all = plan(MAX_TAIL_BYTES);
        assert_eq!(all.jobs.len(), 4);
        assert!(all.jobs[0].source.kind == Map::Finish);
        let one = all.jobs[0].source.bytes(true);
        assert!(plan(one - 1).jobs.is_empty());
        for (capacity, count) in [(one, 1), (one * 3 - 1, 2)] {
            let ready = plan(capacity)
                .start(Arc::new(AtomicBool::new(false)))
                .unwrap();
            wait_for(&ready, count);
            assert_eq!(resident(&ready), (count, count * one));
            assert!(!ready.worker.as_ref().unwrap().is_finished());
            // Cancellation wakes and joins a worker waiting for space.
            drop(ready);
        }
        let many = (0..100).map(surface).collect::<Vec<_>>();
        let by_count = Plan::collect([vec![], many.iter().map(solid).collect()], MAX_TAIL_BYTES);
        assert_eq!(by_count.jobs.len(), MAX_MAPS);
        assert!(
            by_count
                .jobs
                .iter()
                .map(|task| task.source.bytes(task.packed))
                .sum::<usize>()
                <= MAX_TAIL_BYTES
        );
    }

    #[test]
    fn masked_maps_after_a_gap_require_the_same_colour_and_finish() {
        let surface = surface(21);
        let plan = Plan::collect(
            [vec![masked(&surface)], vec![], vec![masked(&surface)]],
            MAX_TAIL_BYTES,
        );
        assert_eq!(plan.jobs.len(), 4);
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
            let _maps = Maps::load(&mut world, input, None, None, &mut batch.uploads);
            let result = super::super::emission_map(
                &mut world,
                input,
                true,
                &mut batch.emissive,
                &mut batch.uploads,
            );
            batch.finish(&mut world);
            assert_eq!(resident(world.resource::<Ready>()).0, remaining);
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
            let plan = Plan::collect([vec![], vec![solid(&item)]], MAX_TAIL_BYTES);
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
                assert_eq!(
                    resident(world.resource::<Ready>()).0,
                    if cancelled { 0 } else { remaining }
                );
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
