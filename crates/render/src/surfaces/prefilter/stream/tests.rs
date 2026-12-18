use super::super::{Plan, Task};
use super::*;
use crate::{RenderMode, surfaces::masked_pixels};
use std::sync::{Arc, atomic::AtomicBool};

fn map(seed: u8) -> Texture {
    let (width, height) = (513, 391);
    Texture {
        width,
        height,
        base_level_only: false,
        rgba: (0..width * height)
            .flat_map(|i| [i as u8 ^ seed, (i >> 8) as u8, 93, i as u8])
            .collect::<Vec<_>>()
            .into(),
    }
}

fn batch(source: &Source, packed: bool) -> (Ready, World) {
    let plan = Plan {
        jobs: vec![Task {
            source: source.clone(),
            packed,
        }],
        capacity: source.bytes(packed),
        places: BTreeMap::from([(source.clone(), VecDeque::from([0]))]),
    };
    let mut ready = plan.start(Arc::new(AtomicBool::new(false))).unwrap();
    ready.schedule();
    ready.worker.take().unwrap().join().unwrap();
    let mut world = World::new();
    world.init_resource::<Assets<Image>>();
    world.insert_resource(RenderMode::Pbr(Default::default()));
    (ready, world)
}

fn step(ready: &mut Ready, world: &mut World) -> usize {
    let mut bytes = 0;
    ready.step(
        world,
        &mut Vec::new(),
        |_| Some(()),
        |_, _, _, _, data| bytes += data.len(),
    );
    assert!(bytes <= PER_FRAME);
    bytes
}

#[test]
fn each_packed_or_plain_row_matches_an_immediate_image() {
    let colour = map(5);
    let finish = map(7);
    for (kind, mask) in [
        (Map::Colour, None),
        (Map::Colour, Some(&finish)),
        (Map::Normal, None),
        (Map::Finish, None),
    ] {
        let source = Source::new(kind, &colour, mask);
        let base = mask.map_or_else(
            || colour.rgba.to_vec(),
            |m| masked_pixels(&colour.rgba, &m.rgba),
        );
        let mut direct = material_image(kind, source.size(), Some(base), 2);
        kind.add_mips(&mut direct);
        for packed in [false, true] {
            let (mut ready, mut world) = batch(&source, packed);
            assert_eq!(step(&mut ready, &mut world), 0);
            assert_eq!(ready.stream.reserved, 0);
            ready.opening.store(true, Ordering::Release);
            assert_eq!(step(&mut ready, &mut world), 0);
            assert_eq!(ready.stream.reserved, source.upload_size());
            let mut scratch = Vec::new();
            ready.step(
                &mut world,
                &mut scratch,
                |_| None::<()>,
                |_, _, _, _, _| panic!("missing GPU image"),
            );
            let (mut level, mut y) = (0, 0);
            let mut actual = Vec::new();
            while ready.stream.complete.is_empty() {
                assert!(ready.uploaded(kind, &colour, mask).is_none());
                let start = actual.len();
                ready.step(
                    &mut world,
                    &mut scratch,
                    |_| Some(()),
                    |_, mip, row, extent, data| {
                        let size = source.size().mip_level_size(mip, TextureDimension::D2);
                        assert_eq!((mip, row, extent.width), (level, y, size.width));
                        assert_eq!(data.len(), (extent.width * extent.height * 4) as usize);
                        y += extent.height;
                        assert!(y <= size.height);
                        if y == size.height {
                            level += 1;
                            y = 0;
                        }
                        actual.extend_from_slice(data);
                    },
                );
                assert!((1..=PER_FRAME).contains(&(actual.len() - start)));
            }
            assert_eq!((level, y), (direct.texture_descriptor.mip_level_count, 0));
            assert_eq!(actual.len(), source.upload_size());
            assert!(actual == *direct.data.as_ref().unwrap());
            assert!(scratch.capacity() <= PER_FRAME);
            let handle = ready.uploaded(kind, &colour, mask).unwrap();
            assert!(ready.uploaded(kind, &colour, mask).is_none());
            assert_eq!(ready.stream.reserved, 0);
            let image = world.resource::<Assets<Image>>().get(&handle).unwrap();
            assert!(image.data.is_none());
            assert_eq!(image.texture_descriptor, direct.texture_descriptor);
            assert_eq!(image.sampler, direct.sampler);
        }
    }
}

#[test]
fn full_charge_and_early_request_do_not_publish_incomplete_textures() {
    let colour = map(32);
    let source = Source::new(Map::Colour, &colour, None);
    let (mut ready, mut world) = batch(&source, true);
    ready.opening.store(true, Ordering::Release);
    // A lower level kept as RGB on the worker still needs RGBA on the GPU.
    ready.stream.reserved = MAX_STAGED - source.upload_size() + 1;
    assert_eq!(step(&mut ready, &mut world), 0);
    assert!(ready.stream.writing.is_none());
    ready.stream.reserved -= 1;
    assert_eq!(step(&mut ready, &mut world), 0);
    assert_eq!(ready.stream.reserved, MAX_STAGED);
    assert!(step(&mut ready, &mut world) > 0);
    assert!(ready.uploaded(Map::Colour, &colour, None).is_none());
    let mut image = material_image(Map::Colour, source.size(), Some(colour.rgba.to_vec()), 2);
    let mut direct = image.clone();
    Map::Colour.add_mips(&mut direct);
    ready.apply(Map::Colour, &colour, None, &mut image);
    assert!(direct.data == image.data);
    assert_eq!(step(&mut ready, &mut world), 0);
    assert!(ready.stream.writing.is_none());
    assert!(ready.stream.complete.is_empty());
    assert!(ready.stream.order.is_empty());
    assert_eq!(ready.stream.reserved, MAX_STAGED - source.upload_size());
}

#[test]
fn an_edit_or_device_reset_cannot_reuse_old_pixels() {
    let original = map(61);
    let mask = map(39);
    let source = Source::new(Map::Colour, &original, Some(&mask));
    let (mut ready, mut world) = batch(&source, false);
    ready.opening.store(true, Ordering::Release);
    for _ in 0..8 {
        step(&mut ready, &mut world);
    }
    assert_eq!(ready.stream.complete.len(), 1);
    let mut reused = original.clone();
    let mut finish = mask.clone();
    let mut hit =
        |kind, colour: &Texture, mask: &Texture| ready.uploaded(kind, colour, Some(mask)).is_some();
    assert!(!hit(Map::Normal, &original, &mask));
    reused.base_level_only = true;
    assert!(!hit(Map::Colour, &reused, &mask));
    reused.base_level_only = false;
    std::mem::swap(&mut reused.width, &mut reused.height);
    assert!(!hit(Map::Colour, &reused, &mask));
    std::mem::swap(&mut reused.width, &mut reused.height);
    Arc::make_mut(&mut reused.rgba)[142] ^= 1;
    assert!(!hit(Map::Colour, &reused, &mask));
    Arc::make_mut(&mut finish.rgba)[644] ^= 1;
    assert!(!hit(Map::Colour, &original, &finish));
    assert_eq!(ready.stream.complete.len(), 1);
    ready.stream.reset_device();
    assert!(
        ready
            .uploaded(Map::Colour, &original, Some(&mask))
            .is_none()
    );
    let mut fresh = Image::default();
    let before = fresh.data.clone();
    ready.apply(Map::Colour, &original, Some(&mask), &mut fresh);
    assert!(ready.places.is_empty());
    assert_eq!(fresh.data, before);
    assert_eq!(ready.stream.reserved, 0);
}

#[test]
fn live_images_restart_a_partial_upload_and_return_credits_after_the_last_row() {
    let colour = map(13);
    let finish = map(29);
    for (kind, mask) in [
        (Map::Colour, None),
        (Map::Colour, Some(&finish)),
        (Map::Normal, None),
        (Map::Finish, None),
    ] {
        let source = Source::new(kind, &colour, mask);
        let base = mask.map_or_else(
            || colour.rgba.to_vec(),
            |m| masked_pixels(&colour.rgba, &m.rgba),
        );
        let mut direct = material_image(kind, source.size(), Some(base), 2);
        kind.add_mips(&mut direct);
        for packed in [false, true] {
            let (mut ready, mut world) = batch(&source, packed);
            let credits;
            (ready.release, credits) = mpsc::sync_channel(2);
            ready.stream.requests = Some(Vec::new());
            ready.opening.store(true, Ordering::Release);
            assert_eq!(step(&mut ready, &mut world), 0);
            assert!(step(&mut ready, &mut world) > 0);
            let partial = ready.stream.writing.as_ref().unwrap().0.id();
            let mut pending = Default::default();
            let mut edited = colour.clone();
            Arc::make_mut(&mut edited.rgba)[31] ^= 1;
            assert!(
                ready
                    .request(&world, &mut pending, kind, &edited, mask)
                    .is_none()
            );
            let image = ready
                .request(&world, &mut pending, kind, &colour, mask)
                .unwrap();
            assert_ne!(image.id(), partial);
            assert!(ready.places.is_empty());
            pending.finish(&mut world.resource_mut::<Assets<Image>>());
            let descriptor = world.resource::<Assets<Image>>().get(&image).unwrap();
            assert!(descriptor.data.is_none());
            assert_eq!(descriptor.texture_descriptor, direct.texture_descriptor);
            assert_eq!(descriptor.sampler, direct.sampler);
            assert_eq!(step(&mut ready, &mut world), 0);
            assert_eq!(ready.stream.reserved, 0);
            assert!(ready.stream.writing.is_none());

            let mut transfers = Transfers::default();
            transfers
                .requests
                .append(ready.stream.requests.as_mut().unwrap());
            transfers.submit(|_| None::<()>, |_, _, _, _, _| panic!("texture absent"));
            assert_eq!(transfers.requests.len(), 1);
            assert!(credits.try_recv().is_err());
            let (mut level, mut y) = (0, 0);
            let mut pixels = Vec::new();
            transfers.submit(
                |handle| Some(handle.id()),
                |id, mip, row, extent, data| {
                    let size = source.size().mip_level_size(mip, TextureDimension::D2);
                    assert_eq!(*id, image.id());
                    assert_eq!((mip, row, extent.width), (level, y, size.width));
                    assert_eq!(data.len(), (extent.width * extent.height * 4) as usize);
                    y += extent.height;
                    assert!(y <= size.height);
                    if y == size.height {
                        level += 1;
                        y = 0;
                    }
                    pixels.extend_from_slice(data);
                    assert!(credits.try_recv().is_err());
                },
            );
            assert_eq!((level, y), (direct.texture_descriptor.mip_level_count, 0));
            assert!(pixels == *direct.data.as_ref().unwrap());
            assert!(transfers.requests.is_empty());
            assert!(transfers.scratch.capacity() <= PER_FRAME);
            assert_eq!(credits.try_recv().unwrap(), source.bytes(packed));
            assert!(credits.try_recv().is_err());
        }
    }
}

#[test]
fn an_unavailable_transfer_keeps_the_worker_result_for_the_cpu_path() {
    let colour = map(53);
    let source = Source::new(Map::Colour, &colour, None);
    let (mut ready, world) = batch(&source, true);
    let mut pending = Default::default();
    ready.opening.store(true, Ordering::Release);
    assert!(
        ready
            .request(&world, &mut pending, Map::Colour, &colour, None)
            .is_none()
    );
    ready.stream.requests = Some(Vec::new());
    ready.opening.store(false, Ordering::Release);
    assert!(
        ready
            .request(&world, &mut pending, Map::Colour, &colour, None)
            .is_none()
    );
    ready.opening.store(true, Ordering::Release);
    let credits;
    (ready.release, credits) = mpsc::sync_channel(2);
    let prepared = std::mem::replace(&mut *ready.slots[0].lock().unwrap(), Job::Waiting);
    assert!(
        ready
            .request(&world, &mut pending, Map::Colour, &colour, None)
            .is_none()
    );
    assert_eq!(ready.places.len(), 1);
    assert!(credits.try_recv().is_err());
    *ready.slots[0].lock().unwrap() = prepared;
    let _image = ready
        .request(&world, &mut pending, Map::Colour, &colour, None)
        .unwrap();
    assert!(credits.try_recv().is_err());
    // Closing before the renderer receives the request also returns its space.
    ready.stream.requests.take();
    assert_eq!(credits.try_recv().unwrap(), source.bytes(true));
    assert!(credits.try_recv().is_err());
}

#[test]
fn requested_rows_outlive_their_world_and_release_both_sources_after_submission() {
    // At the importer's maximum row width, 32 complete rows fill the
    // scratch buffer. The last row crosses a second such boundary.
    let map = |shift: usize| Texture {
        width: 4096,
        height: 65,
        base_level_only: false,
        rgba: (0..4096 * 65 * 4)
            .map(|n| ((n >> shift) ^ n) as u8)
            .collect::<Vec<_>>()
            .into(),
    };
    let colour = map(4);
    let finish = map(10);
    let weak = [Arc::downgrade(&colour.rgba), Arc::downgrade(&finish.rgba)];
    let source = Source::new(Map::Colour, &colour, Some(&finish));
    let mut gold = material_image(
        Map::Colour,
        source.size(),
        Some(masked_pixels(&colour.rgba, &finish.rgba)),
        2,
    );
    Map::Colour.add_mips(&mut gold);
    let (mut ready, world) = batch(&source, true);
    ready.stream.requests = Some(Vec::new());
    ready.opening.store(true, Ordering::Release);
    let image = ready
        .request(
            &world,
            &mut Default::default(),
            Map::Colour,
            &colour,
            Some(&finish),
        )
        .unwrap();
    let mut transfers = Transfers::default();
    transfers
        .requests
        .append(ready.stream.requests.as_mut().unwrap());
    drop((source, colour, finish, ready, world));
    assert!(weak.iter().all(|w| w.strong_count() == 1));

    let mut base_rows = Vec::new();
    let mut bytes = Vec::new();
    transfers.submit(
        |handle| Some(handle.id()),
        |id, level, y, extent, data| {
            assert_eq!(*id, image.id());
            if level == 0 {
                base_rows.push((y, extent.height));
            }
            assert!(data.len() <= PER_FRAME);
            bytes.extend_from_slice(data);
        },
    );
    assert_eq!(base_rows, [(0, 32), (32, 32), (64, 1)]);
    assert!(bytes == gold.data.unwrap());
    assert!(weak.iter().all(|w| w.upgrade().is_none()));
}

#[test]
fn panel_rows_keep_their_alpha_and_use_the_foreground_sampler() {
    let sheet = map(147);
    let source = Source::panel(&sheet);
    let direct = panel_image(source.size(), Some(sheet.rgba.to_vec()));
    assert_eq!(source.bytes(false), 0);
    assert_eq!(source.upload_size(), sheet.rgba.len());
    let (mut ready, mut world) = batch(&source, false);
    assert!(ready.panel(&sheet).is_none());
    ready.opening.store(true, Ordering::Release);
    assert_eq!(step(&mut ready, &mut world), 0);
    let mut actual = Vec::new();
    for _ in 0..2 {
        let start = actual.len();
        ready.step(
            &mut world,
            &mut Vec::new(),
            |_| Some(()),
            |_, level, y, size, data| {
                assert_eq!(level, 0);
                assert_eq!(size.width, sheet.width);
                assert_eq!(actual.len(), (y * sheet.width * 4) as usize);
                actual.extend_from_slice(data);
            },
        );
        assert!((1..=PER_FRAME).contains(&(actual.len() - start)));
    }
    assert!(actual == *direct.data.as_ref().unwrap());
    assert!(ready.uploaded(Map::Colour, &sheet, None).is_none());
    let mut changed = map(147);
    std::mem::swap(&mut changed.width, &mut changed.height);
    assert!(ready.panel(&changed).is_none());
    std::mem::swap(&mut changed.width, &mut changed.height);
    Arc::make_mut(&mut changed.rgba)[31] ^= 1;
    assert!(ready.panel(&changed).is_none());
    let handle = ready.panel(&map(147)).unwrap();
    assert_eq!(ready.stream.reserved, 0);
    assert!(ready.panel(&sheet).is_none());
    let staged = world.resource::<Assets<Image>>().get(&handle).unwrap();
    assert!(staged.data.is_none());
    assert_eq!(staged.texture_descriptor, direct.texture_descriptor);
    assert_eq!(staged.texture_descriptor.mip_level_count, 1);
    assert_eq!(staged.sampler, direct.sampler);
}

#[test]
fn panels_share_the_limits_and_a_partial_sheet_never_reaches_a_draw() {
    let sheet = map(46);
    let panel = Source::panel(&sheet);
    let surface = Source::new(Map::Colour, &sheet, None);
    let plan = Plan::collect_sources(
        [
            vec![],
            vec![surface.clone(), panel.clone()],
            vec![panel.clone()],
            vec![],
            vec![panel.clone()],
        ],
        surface.bytes(false),
    );
    assert_eq!(plan.jobs.len(), 3);
    assert_eq!(plan.places[&panel], [1, 2]);
    assert_eq!(plan.places[&surface], [0]);
    let (mut ready, mut world) = batch(&panel, true);
    ready.opening.store(true, Ordering::Release);
    let other = MAX_STAGED - panel.upload_size();
    ready.stream.reserved = other + 1;
    assert_eq!(step(&mut ready, &mut world), 0);
    assert!(ready.stream.writing.is_none());
    ready.stream.reserved -= 1;
    assert_eq!(step(&mut ready, &mut world), 0);
    assert_eq!(ready.stream.reserved, MAX_STAGED);
    assert!(step(&mut ready, &mut world) > 0);
    assert!(ready.panel(&sheet).is_none());
    assert_eq!(step(&mut ready, &mut world), 0);
    assert!(ready.stream.writing.is_none());
    assert!(ready.stream.complete.is_empty());
    assert!(ready.stream.order.is_empty());
    assert_eq!(ready.stream.reserved, other);
}
