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
    ready.step(world, |_| Some(()), |_, _, _, _, data| bytes += data.len());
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
            ready.step(
                &mut world,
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
            assert!(ready.stream.scratch.capacity() <= PER_FRAME);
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
