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
