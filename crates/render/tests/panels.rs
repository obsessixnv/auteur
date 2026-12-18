use render::{Looks, PbrSettings, RenderMode, Renderer, Size};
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
fn translated_artwork_preserves_gutters_across_clipped_corners_and_cold_seeks() {
    let mode = RenderMode::Pbr(PbrSettings {
        bloom: false,
        ..Default::default()
    });
    let size = Size {
        width: 1280,
        height: 720,
    };
    let Some(mut renderer) = Renderer::with_mode(size, mode).unwrap() else {
        println!("SKIPPED: no graphics adapter for translated panels");
        return;
    };
    let source = "world.atlas models/inks.png
value.dx 0
value.dy 0
value.index 1
value.number 246
value.charge .625
1.panel 178 112 72 56
1.crop 16 16 4 3
1.frame index 3
2.panel 258 112 64 56
2.crop 20 16 4 3
2.fill charge x
3.panel 330 112 64 56
3.crop 20 16 4 3
3.fill charge y
4.panel 402 112 96 56
4.crop 16 24 4 3
4.digits number 3
5.panel 280 182 88 16
5.crop 4 4 1 1
90.view 45
90.position 0 0 5
90.target 0 0 0
world.complete";
    let folder = "../../scenes/body/post".as_ref();
    let plain = store::parse_in(folder, source, "").unwrap();
    let mut bindings = String::new();
    for id in 1..=5 {
        bindings.push_str(&format!("{id}.offset dx dy\n"));
    }
    let mut scene = store::parse_in(folder, &(bindings + source), "").unwrap();
    let atlas = Arc::make_mut(scene.lighting.atlas.as_mut().unwrap());
    // Magenta surrounds every active tile. Gradients reveal stretching
    // and a one-texel swatch checks the degenerate filtering interval.
    for (i, p) in Arc::make_mut(&mut atlas.texture.rgba)
        .chunks_mut(4)
        .enumerate()
    {
        let (x, y) = (i % 128, i / 128);
        let ink = if (x, y) == (4, 4) {
            [113, 207, 0, 255]
        } else if (20..24).contains(&x) && (16..19).contains(&y)
            || (24..44).contains(&x) && (24..27).contains(&y) && x % 8 < 4
        {
            [52 + (x % 4 * 59) as u8, 30 + (y % 3 * 90) as u8, 0, 255]
        } else {
            [255, 0, 255, 255]
        };
        p.copy_from_slice(&ink);
    }
    let mut draw = |w: &mut store::World, tick, dx, dy| {
        w.scene.values.insert("dx".into(), dx);
        w.scene.values.insert("dy".into(), dy);
        renderer
            .frame(
                &w.scene,
                &[],
                &w.scene.views[0],
                &[],
                Looks::from(&*w).at_tick(tick),
            )
            .unwrap()
    };
    let cold = draw(&mut scene, 80, -203., -130.);
    let bare = draw(&mut scene, 0, f64::MAX, 0.);
    let base = draw(&mut scene, 1, 0., 0.);
    let mut original = scene.clone();
    original.lighting.panels = plain.lighting.panels;
    assert!(
        draw(&mut original, 1, 0., 0.) == base,
        "zero offset changed an original panel"
    );
    for (tick, dx, dy) in [
        (10, 0.5, -0.5),
        (30, 190., 207.),
        (50, -279., 186.),
        (70, 300., -153.),
        (80, -203., -130.),
    ] {
        let shifted = draw(&mut scene, tick, dx, dy);
        let (sx, sy) = ((2. * dx) as i32, (2. * dy) as i32);
        let mut visible = 0;
        let mut worst = 0;
        for y in 0..size.height {
            for x in 0..size.width {
                let expected = bare.pixel(x, y);
                let (u, v) = ((x as i32 - sx) as u32, (y as i32 - sy) as u32);
                let actual = shifted.pixel(x, y);
                if u >= size.width || v >= size.height || base.pixel(u, v) == bare.pixel(u, v) {
                    assert_eq!(actual, expected, "stray ink at {tick} ({x},{y})");
                    continue;
                }
                visible += 1;
                assert_eq!(actual[2], 0, "tile bleed at {tick} ({x},{y})");
                for (a, b) in actual.into_iter().zip(base.pixel(u, v)) {
                    worst = worst.max(a.abs_diff(b));
                }
            }
        }
        println!("picture {tick}, {visible} visible pixels, largest channel delta {worst}");
        assert!(visible > 1000 && worst <= 1);
        if tick == 80 {
            assert!(shifted == cold, "cold cut differed from moving artwork");
        }
    }
    assert!(draw(&mut scene, 1, 0., 0.) == base);
    assert!(draw(&mut scene, 0, 0., -360.) == bare);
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
