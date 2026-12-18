use render::{Looks, Renderer, Size};
use std::sync::Arc;

const HUD: &str = "world.atlas models/inks.png
value.enabled 1
value.fraction .5
1.panel 20 24 200 60
1.crop 0 0 64 128
1.fill fraction x
1.show enabled 1
2.panel 50 42 100 50
2.crop 64 0 64 128
2.show enabled
90.view 45
90.position 0 0 5
90.target 0 0 0
world.complete";

fn fixture() -> store::World {
    let mut scene = store::parse_in("../../scenes/body/post".as_ref(), HUD, "").unwrap();
    let atlas = Arc::make_mut(scene.lighting.atlas.as_mut().unwrap());
    for (i, p) in Arc::make_mut(&mut atlas.texture.rgba)
        .chunks_mut(4)
        .enumerate()
    {
        p.copy_from_slice(if i % 128 < 64 {
            &[254, 4, 0, 255]
        } else {
            &[0, 255, 1, 128]
        });
    }
    scene
}

#[test]
fn magnified_crops_never_sample_the_adjacent_tile() {
    let Some(mut renderer) = Renderer::new(Size::default()).unwrap() else {
        println!("SKIPPED: no graphics adapter for magnified panels");
        return;
    };
    let source = "world.atlas models/inks.png
value.index 1
value.charge .625
1.panel 0 0 640 38
1.crop 4 4 1 1
2.panel 128 90 384 120
2.crop 12 16 4 3
2.frame index 3
3.panel 4 230 128 80
3.crop 16 16 4 3
3.fill charge x
4.panel 144 230 128 80
4.crop 16 16 4 3
5.panel 280 230 128 80
5.crop 16 16 4 3
5.fill charge y
6.panel 412 230 128 80
6.crop 16 16 4 3
7.panel 12 320 4 3
7.crop 16 16 4 3
90.view 45
90.position 0 0 5
90.target 0 0 0
world.complete";
    let mut scene = store::parse_in("../../scenes/body/post".as_ref(), source, "").unwrap();
    let atlas = Arc::make_mut(scene.lighting.atlas.as_mut().unwrap());
    for (i, p) in Arc::make_mut(&mut atlas.texture.rgba)
        .chunks_mut(4)
        .enumerate()
    {
        let (x, y) = (i % 128, i / 128);
        let ink = if (x, y) == (4, 4) {
            [1, 4, 7, 255]
        } else if (16..20).contains(&x) && (16..19).contains(&y) {
            [((x - 16) * 80) as u8, ((y - 16) * 120) as u8, 0, 255]
        } else {
            [255, 0, 255, 255]
        };
        p.copy_from_slice(&ink);
    }
    let image = renderer
        .frame(
            &scene.scene,
            &[],
            &scene.scene.views[0],
            &[],
            Looks::from(&scene),
        )
        .unwrap();
    let ink = image.pixel(320, 19);
    assert_eq!(ink, [1, 4, 7, 255]);
    for y in 0..38 {
        for x in 0..640 {
            assert_eq!(image.pixel(x, y), ink, "single texel at {x},{y}");
        }
    }
    for y in 90..210 {
        for x in 128..512 {
            assert_eq!(image.pixel(x, y)[2], 0, "frame at {x},{y}");
        }
    }
    for y in 0..3 {
        for x in 0..4 {
            let [r, g, b, _] = image.pixel(12 + x, 320 + y);
            assert!(
                r.abs_diff(80 * x as u8) <= 1 && g.abs_diff(120 * y as u8) <= 1 && b == 0,
                "native texel {x},{y}: {r} {g} {b}"
            );
        }
    }
    // A shrinking bar is a clip of the same pixels, not a rescaled gradient.
    for y in 0..80 {
        for x in 0..128 {
            let same = |a: u32, b: u32| {
                let a = image.pixel(a + x, 230 + y);
                let b = image.pixel(b + x, 230 + y);
                a.into_iter().zip(b).all(|(m, n)| m.abs_diff(n) <= 1)
            };
            if x < 80 {
                assert!(same(4, 144), "horizontal fill at {x},{y}");
            }
            if y >= 30 {
                assert!(same(280, 412), "vertical fill at {x},{y}");
            }
        }
    }
}

#[test]
fn artwork_stays_in_screen_coordinates_and_clears_after_a_seek_or_a_level_change() {
    let Some(mut renderer) = Renderer::new(Size::default()).unwrap() else {
        println!("SKIPPED: no graphics adapter for screen artwork");
        return;
    };
    let mut scene = fixture();
    let mut draw = |world: &store::World, note: Option<&str>| {
        renderer
            .frame(
                &world.scene,
                &[],
                &world.scene.views[0],
                &[],
                Looks::from(world).with_director_note(note),
            )
            .unwrap()
    };
    let set = |s: &mut store::World, k: &str, n: f64| {
        s.scene.values.insert(k.into(), n);
    };
    let frame = draw(&scene, None);
    let [r, g, b, _] = frame.pixel(32, 34);
    assert!(r > 245 && g < 10 && b < 10, "red plate {r} {g} {b}");
    let [r, g, b, _] = frame.pixel(69, 50);
    assert!(r > 90 && g > 90 && b < 10, "blend in ID order {r} {g} {b}");
    set(&mut scene, "enabled", 0.);
    let hidden = draw(&scene, None);
    assert_eq!(frame.pixel(155, 30), hidden.pixel(155, 30));
    assert_ne!(frame.pixel(90, 30), hidden.pixel(90, 30));
    set(&mut scene, "enabled", 1.);
    assert!(frame == draw(&scene, None));
    set(&mut scene, "fraction", 1.);
    let full = draw(&scene, None);
    assert_eq!(frame.pixel(32, 34), full.pixel(155, 30));
    scene.scene.views[0].target = [1., 4., 0.];
    assert_eq!(draw(&scene, None).pixel(155, 30), full.pixel(155, 30));
    let note = draw(&scene, Some("Testing"));
    let mut empty = scene.clone();
    empty.lighting = Default::default();
    assert!(note == draw(&empty, Some("Testing")));
    assert!(draw(&empty, None) != draw(&scene, None));
    scene.scene.views[0].target = [0., 0., 0.];
    set(&mut scene, "fraction", 0.5);
    assert!(frame == draw(&scene, None));
    assert!(
        hidden
            == draw(
                &store::parse("90.view 45\n90.position 0 0 5\n90.target 0 0 0\nworld.complete")
                    .unwrap(),
                None
            )
    );
}
