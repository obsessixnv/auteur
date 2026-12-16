//! The renderer draws what it is given, the same way every time.
//!
//! These tests need a graphics adapter. On a machine with none they print
//! `SKIPPED` and pass; `eng film` reports the same.

use kernel::{Input, Kernel, Scene};
use render::{Colours, Label, Picture, Renderer, Size, View, colour};

const VIEW: View = View {
    id: 9,
    position: [0.0, 2.0, 6.0],
    target: [0.0, 0.5, 0.0],
    fov: 45.0,
};

fn renderer() -> Option<Renderer> {
    let renderer = Renderer::new(Size::default()).unwrap();
    if renderer.is_none() {
        println!("SKIPPED: no graphics adapter on this machine, nothing was drawn");
    }
    renderer
}

fn scene() -> Scene {
    Scene::parse(
        "gravity 0 -9.81 0\n\
         body 1 static box 20 1 20 at 0 -0.5 0\n\
         body 2 dynamic box 1 1 1 at -1.5 0.5 0\n\
         body 3 dynamic ball 0.5 at 1.5 0.5 0\n",
    )
    .unwrap()
}

/// How far a pixel is from a colour, largest channel, in 1/255.
fn off(pixel: [u8; 4], srgb: [f32; 3]) -> i32 {
    (0..3)
        .map(|i| (pixel[i] as i32 - (srgb[i] * 255.0) as i32).abs())
        .max()
        .unwrap()
}

/// The middle of the pixels that have the hue of `srgb`, if there are any.
fn middle_of(picture: &Picture, srgb: [f32; 3]) -> Option<(f32, f32, usize)> {
    let hue = |c: [f32; 3]| {
        let sum = c[0] + c[1] + c[2];
        [c[0] / sum, c[1] / sum]
    };
    let want = hue(srgb);
    let (mut x, mut y, mut n) = (0.0, 0.0, 0usize);
    for py in 0..picture.size.height {
        for px in 0..picture.size.width {
            let p = picture.pixel(px, py);
            let got = hue([p[0] as f32 + 1.0, p[1] as f32 + 1.0, p[2] as f32 + 1.0]);
            if (got[0] - want[0]).abs() < 0.03 && (got[1] - want[1]).abs() < 0.03 {
                x += px as f32;
                y += py as f32;
                n += 1;
            }
        }
    }
    (n > 0).then(|| (x / n as f32, y / n as f32, n))
}

#[test]
fn a_picture_shows_the_bodies_where_they_are() {
    let Some(mut renderer) = renderer() else {
        return;
    };
    println!("adapter: {}", renderer.adapter());
    let scene = scene();
    let mut kernel = Kernel::new(&scene);
    let picture = renderer
        .frame(&scene, &kernel.bodies(), &VIEW, &[], &Colours::new())
        .unwrap();
    assert_eq!(picture.rgba.len(), 640 * 360 * 4);
    // The sky at the top, the ground at the bottom.
    assert!(
        off(picture.pixel(320, 5), [0.86, 0.88, 0.90]) <= 1,
        "{:?}",
        picture.pixel(320, 5)
    );
    let ground = picture.pixel(320, 350);
    assert!(
        ground[0].abs_diff(ground[2]) < 12 && ground[0] > 60,
        "{ground:?}"
    );
    // The box is left of the middle and the ball right of it, both drawn in
    // their colours and both above the bottom third.
    let (bx, by, bn) =
        middle_of(&picture, colour(scene.bodies[1].kind, 2)).expect("the box is drawn");
    let (sx, sy, sn) =
        middle_of(&picture, colour(scene.bodies[2].kind, 3)).expect("the ball is drawn");
    assert!(bx < 260.0 && sx > 380.0, "box at {bx}, ball at {sx}");
    assert!(
        (100.0..240.0).contains(&by) && (100.0..240.0).contains(&sy),
        "{by} {sy}"
    );
    assert!(bn > 2000 && sn > 2000, "{bn} {sn} pixels");

    // A body that moved is drawn where it now is: lift the ball by an edit.
    kernel
        .apply(&[kernel::Edit::parse("set 3 at 1.5 2.5 0", 1).unwrap()])
        .unwrap();
    let lifted = renderer
        .frame(&scene, &kernel.bodies(), &VIEW, &[], &Colours::new())
        .unwrap();
    let (lx, ly, _) = middle_of(&lifted, colour(scene.bodies[2].kind, 3)).unwrap();
    assert!(
        (lx - sx).abs() < 25.0 && ly < sy - 60.0,
        "ball was at {sx} {sy}, is at {lx} {ly}"
    );
}

#[test]
#[cfg(target_os = "linux")]
fn simultaneous_offscreen_views_draw_and_exit_independently() {
    use std::{sync::mpsc, thread};
    let draw = |send: mpsc::Sender<()>, receive: mpsc::Receiver<()>, height: f32| {
        let Some(mut view) = Renderer::new(Size {
            width: 193,
            height: 109,
        })
        .unwrap() else {
            println!("SKIPPED: no graphics adapter for concurrent views");
            return None;
        };
        // Both views must be alive before the first frame compiles pipelines.
        // A dropped channel releases the other worker if a probe fails.
        send.send(()).unwrap();
        receive.recv().unwrap();
        let scene = scene();
        let mut bodies = Kernel::new(&scene).bodies();
        let mut shot = |poses: &[kernel::BodyState]| {
            view.frame(&scene, poses, &VIEW, &[], &Colours::new())
                .unwrap()
                .rgba
        };
        let before = shot(&bodies);
        bodies[2].position[1] += height;
        let after = shot(&bodies);
        Some((before, after))
    };
    let (a, ready_a) = mpsc::channel();
    let (b, ready_b) = mpsc::channel();
    let first = thread::spawn(move || draw(a, ready_b, 0.));
    let second = thread::spawn(move || draw(b, ready_a, 1.));
    match (first.join().unwrap(), second.join().unwrap()) {
        (None, None) => (),
        (Some((a, b)), Some((c, d))) => {
            assert!(a == c && a == b, "a view changed its neighbour's pixels");
            assert!(c != d, "the second view did not move its ball");
        }
        _ => panic!("only one renderer found the graphics adapter"),
    }
}

#[test]
fn the_same_world_gives_the_same_pictures_twice() {
    let scene = scene();
    let film = || -> Option<Vec<Vec<u8>>> {
        let mut renderer = renderer()?;
        let mut kernel = Kernel::new(&scene);
        kernel
            .apply(&[kernel::Edit::parse("set 3 vel -2 4 0", 1).unwrap()])
            .unwrap();
        let mut frames = Vec::new();
        for _ in 0..20 {
            kernel.step(Input::default());
            frames.push(
                renderer
                    .frame(&scene, &kernel.bodies(), &VIEW, &[], &Colours::new())
                    .unwrap()
                    .png()
                    .unwrap(),
            );
        }
        frames.push(overlapping_tiles(&mut renderer));
        Some(frames)
    };
    let (Some(first), Some(second)) = (film(), film()) else {
        return;
    };
    assert!(first[0] != first[19], "the ball moves");
    for (tick, (a, b)) in first.iter().zip(&second).enumerate() {
        assert!(a == b, "the pictures of tick {} differ", tick + 1);
        assert!(a.starts_with(b"\x89PNG"));
    }
    // A non-aligned width forces extra GPU bytes at the end of every
    // row. Poison both returned buffers to catch a partial overwrite.
    let mut renderer = Renderer::new(Size {
        width: 353,
        height: 201,
    })
    .unwrap()
    .unwrap();
    let mut kernel = Kernel::new(&scene);
    let still = kernel.bodies();
    let mut shifted = still.clone();
    shifted[2].position[1] += 1.0;
    let draw = |r: &mut Renderer, b: &[kernel::BodyState]| {
        r.single_frame(&scene, b, &VIEW, &[], &Colours::new())
            .unwrap()
    };
    let mut original = renderer
        .frame(&scene, &still, &VIEW, &[], &Colours::new())
        .unwrap();
    assert_eq!(original.rgba.len(), 353 * 201 * 4);
    let expected = original.png().unwrap();
    let ptr = original.rgba.as_ptr();
    original.rgba.fill(0xa5);
    renderer.recycle(original);
    let other = draw(&mut renderer, &shifted);
    assert_eq!(other.rgba.as_ptr(), ptr);
    assert_ne!(other.png().unwrap(), expected);
    let mut returned = draw(&mut renderer, &still);
    assert_eq!(returned.png().unwrap(), expected);
    let shifted_png = other.png().unwrap();
    returned.rgba.fill(0x5a);
    renderer.recycle(returned);
    renderer.recycle(other);
    assert_eq!(draw(&mut renderer, &shifted).png().unwrap(), shifted_png);
    assert_eq!(draw(&mut renderer, &still).png().unwrap(), expected);
}

#[test]
fn drawing_does_not_change_the_world() {
    let scene = Scene::load("../../scenes/m1_chaos.scene".as_ref()).unwrap();
    let hashes = |draw: bool| -> Option<Vec<u64>> {
        let mut renderer = if draw { Some(renderer()?) } else { None };
        let mut kernel = Kernel::new(&scene);
        let mut hashes = Vec::new();
        for _ in 0..120 {
            kernel.step(Input::default());
            if let Some(renderer) = &mut renderer {
                renderer
                    .frame(&scene, &kernel.bodies(), &VIEW, &[], &Colours::new())
                    .unwrap();
            }
            hashes.push(kernel.state_hash());
        }
        Some(hashes)
    };
    let Some(drawn) = hashes(true) else { return };
    assert_eq!(drawn, hashes(false).unwrap());
}

/// F2 pass test 3: a film of the M4 world before and after the fix shows the
/// hand off the bar, then on it. Measured in the picture of tick 180: the
/// rows of sky straight under the hand. Before the fix there is sky between
/// the hand and the bar; after it there is none.
#[test]
fn the_film_shows_the_hand_off_the_bar_and_then_on_it() {
    let Some(mut renderer) = renderer() else {
        return;
    };
    let text = std::fs::read_to_string("../../scenes/m4_handle.world").unwrap();
    let director = std::fs::read_to_string("../../scenes/m4_handle.director").unwrap();
    let fix = ("22.anchor2 0 0.3 0", "22.anchor2 0 0.03 0");
    assert!(text.contains(fix.0));
    let mut sky_under_the_hand = |text: &str| -> u32 {
        let world = store::parse_files(text, &director).unwrap();
        let mut kernel = Kernel::new(&world.scene);
        for _ in 0..180 {
            kernel.step(Input::default());
        }
        let picture = renderer
            .frame(
                &world.scene,
                &kernel.bodies(),
                &world.scene.views[0],
                &[],
                &Colours::new(),
            )
            .unwrap();
        // The hand is body 4.
        let hand = colour(kernel::BodyKind::Dynamic, 4);
        let (x, _, n) = middle_of(&picture, hand).expect("the hand is in the picture");
        assert!(n > 500, "the hand is {n} pixels");
        let x = x as u32;
        let is_hand = |y: u32| {
            let p = picture.pixel(x, y);
            p[2] as i32 > p[1] as i32 + 30 && p[0] as i32 > p[1] as i32 + 15
        };
        let lowest = (0..picture.size.height)
            .rev()
            .find(|y| is_hand(*y))
            .expect("the hand is in this column");
        let sky = |y: u32| off(picture.pixel(x, y), [0.86, 0.88, 0.90]) <= 2;
        (lowest + 1..picture.size.height)
            .take_while(|y| sky(*y))
            .count() as u32
    };
    let before = sky_under_the_hand(&text);
    let after = sky_under_the_hand(&text.replace(fix.0, fix.1));
    println!("rows of sky under the hand at tick 180: {before} before the fix, {after} after");
    assert!(
        before >= 40,
        "before the fix: {before} rows of sky under the hand"
    );
    assert_eq!(after, 0, "after the fix the hand is on the bar");
}

/// The world file can give a body a colour, and a label is drawn as text
/// that shows a value of the world.
#[test]
fn a_picture_shows_the_colours_and_labels_of_the_world_file() {
    let Some(mut renderer) = renderer() else {
        return;
    };
    let mut scene = scene();
    scene.values.insert("turns".to_string(), 7.0);
    let kernel_bodies = Kernel::new(&scene).bodies();
    let plain = renderer
        .frame(&scene, &kernel_bodies, &VIEW, &[], &Colours::new())
        .unwrap();

    // A colour no body gets from its ID.
    let pink = [1.0, 0.0, 1.0];
    assert!(middle_of(&plain, pink).is_none());
    let id = scene
        .bodies
        .iter()
        .find(|b| b.kind == kernel::BodyKind::Dynamic)
        .unwrap()
        .id;
    let colours = Colours::from([(id, pink)]);
    let painted = renderer
        .frame(&scene, &kernel_bodies, &VIEW, &[], &colours)
        .unwrap();
    assert!(middle_of(&plain, colour(kernel::BodyKind::Dynamic, id)).is_some());
    assert!(middle_of(&painted, colour(kernel::BodyKind::Dynamic, id)).is_none());
    let (_, _, pixels) = middle_of(&painted, pink).expect("the body is drawn in its colour");
    assert!(pixels > 50, "{pixels}");

    // A label: dark dots where there were none, and more of them for a
    // longer text. The ink is one flat colour.
    let ink = [0.07, 0.09, 0.10];
    let dots = |picture: &Picture| {
        let size = picture.size;
        (0..size.height)
            .flat_map(|y| (0..size.width).map(move |x| (x, y)))
            .filter(|(x, y)| off(picture.pixel(*x, *y), ink) < 10)
            .count()
    };
    assert_eq!(dots(&plain), 0);
    let label = |text: &str| Label {
        id: 900,
        text: text.to_string(),
        // Above the bodies: a label behind a body is hidden by it.
        position: [VIEW.target[0], VIEW.target[1] + 1.5, VIEW.target[2]],
        size: 0.4,
    };
    let short = renderer
        .frame(
            &scene,
            &kernel_bodies,
            &VIEW,
            &[label("T")],
            &Colours::new(),
        )
        .unwrap();
    let long = renderer
        .frame(
            &scene,
            &kernel_bodies,
            &VIEW,
            &[label("TURNS: {turns}")],
            &Colours::new(),
        )
        .unwrap();
    assert!(dots(&short) > 20, "{}", dots(&short));
    assert!(
        dots(&long) > 4 * dots(&short),
        "{} and {}",
        dots(&long),
        dots(&short)
    );
    // The label shows the value: another number is another picture.
    scene.values.insert("turns".to_string(), 8.0);
    let other = renderer
        .frame(
            &scene,
            &kernel_bodies,
            &VIEW,
            &[label("TURNS: {turns}")],
            &Colours::new(),
        )
        .unwrap();
    assert!(other != long);
    // Without the label the picture is the plain one again, bit for bit.
    let again = renderer
        .frame(&scene, &kernel_bodies, &VIEW, &[], &Colours::new())
        .unwrap();
    assert!(again == plain);
}

/// A quarter turn must turn the long axis in the image as well as in physics.
#[test]
fn the_drawn_box_turns_with_its_body() {
    let Some(mut renderer) = renderer() else {
        return;
    };
    let scene = Scene::parse("body 2 dynamic box 3 0.5 0.5 at 0 0 0\n").unwrap();
    let mut kernel = Kernel::new(&scene);
    let view = View {
        position: [0.0, 0.0, 6.0],
        target: [0.0; 3],
        ..VIEW
    };
    let colours = Colours::from([(2, [1.0, 0.0, 1.0])]);
    let mut pixels = |kernel: &mut Kernel| {
        let picture = renderer
            .frame(&scene, &kernel.bodies(), &view, &[], &colours)
            .unwrap();
        // 70 pixels from the centre is about a metre at this depth.
        let pink = |[r, g, b, _]: [u8; 4]| r.saturating_sub(g) > 40 && b.saturating_sub(g) > 40;
        (pink(picture.pixel(390, 180)), pink(picture.pixel(320, 110)))
    };
    assert_eq!(pixels(&mut kernel), (true, false));
    kernel
        .apply(&[kernel::Edit::parse("set 2 rot 0 0 0.70710677 0.70710677", 1).unwrap()])
        .unwrap();
    assert_eq!(pixels(&mut kernel), (false, true));
}

#[test]
fn a_model_replaces_only_the_visible_collider_and_a_capsule_has_round_ends() {
    let Some(mut renderer) = renderer() else {
        return;
    };
    let world = store::load("../../scenes/models.world".as_ref()).unwrap();
    let scene = &world.scene;
    let mut kernel = Kernel::new(scene);
    let hash = kernel.state_hash();
    let bodies = kernel.bodies();
    let view = &scene.views[0];
    let actual = renderer.frame(scene, &bodies, view, &[], &world).unwrap();
    let control = renderer
        .frame(scene, &bodies, view, &[], &world.colours)
        .unwrap();
    let returned = renderer.frame(scene, &bodies, view, &[], &world).unwrap();
    assert!(
        returned == actual,
        "putting back the look should restore the picture"
    );
    assert_eq!(hash, kernel.state_hash());
    let gold = |p: [u8; 4]| p[0] > 100 && p[0] > p[1] && p[2] < 55;
    let blue = |p: [u8; 4]| p[2] > 100 && p[1] > 90 && p[0] < 65;
    for (x, y) in [(217, 100), (154, 152), (282, 152), (178, 230), (255, 230)] {
        assert!(
            gold(actual.pixel(x, y)),
            "missing star ray at {x},{y}: {:?}",
            actual.pixel(x, y)
        );
        assert!(
            !gold(control.pixel(x, y)),
            "the collider is a much smaller ball"
        );
    }
    assert!(gold(control.pixel(217, 180)));
    // A round cap tapers at the top and the straight section does not.
    assert!(blue(actual.pixel(426, 88)));
    assert!(!blue(actual.pixel(392, 88)));
    assert!(blue(actual.pixel(392, 180)));
    assert!(blue(actual.pixel(426, 269)));
}

#[test]
fn controls_stay_at_their_input_coordinates_and_vanish_when_dismissed() {
    let Some(mut renderer) = renderer() else {
        return;
    };
    let mut scene = scene();
    let bodies = Kernel::new(&scene).bodies();
    let before = renderer
        .frame(&scene, &bodies, &VIEW, &[], &Colours::new())
        .unwrap();
    let mut button = kernel::Control {
        player: 1,
        rect: [32, 30, 120, 40],
        hovered: false,
        active: false,
        label: "GO".into(),
        text: None,
    };
    scene.controls.insert("go".into(), button.clone());
    let draw = |r: &mut Renderer, s: &Scene, v: &View| {
        r.frame(s, &bodies, v, &[], &Colours::new()).unwrap()
    };
    let a = draw(&mut renderer, &scene, &VIEW);
    let b = draw(
        &mut renderer,
        &scene,
        &View {
            position: [4., 3., 5.],
            fov: 68.,
            ..VIEW
        },
    );
    assert_eq!(a.pixel(20, 40), before.pixel(20, 40));
    let bg = a.pixel(41, 40);
    assert_ne!(bg, before.pixel(41, 40));
    assert_eq!(bg, b.pixel(41, 40));
    let ink = (68..116)
        .flat_map(|x| (38..61).map(move |y| (x, y)))
        .filter(|&(x, y)| a.pixel(x, y)[0] > 200)
        .count();
    assert!(ink > 70, "missing caption, {ink} light pixels");
    button.hovered = true;
    scene.controls.insert("go".into(), button);
    assert_ne!(draw(&mut renderer, &scene, &VIEW).pixel(41, 40), bg);
    scene.controls.clear();
    assert_eq!(draw(&mut renderer, &scene, &VIEW).rgba, before.rgba);
}

#[test]
fn a_moving_shadow_crosses_the_ground_and_roughness_changes_the_glint() {
    let Some(mut r) = renderer() else { return };
    let mut world = store::parse(
        "world.gravity 0 0 0
1.body static
1.shape box 25 0.1 25
1.position 0 -0.05 0
1.colour 0.8 0.8 0.8
2.body dynamic
2.shape ball 0.65
2.position 0 2 0
2.colour 0.7 0.11 0.07
2.roughness 0.24
2.velocity 2.8 0 0
world.complete",
    )
    .unwrap();
    let view = View {
        position: [0., 3.8, 8.4],
        target: [0., 0.7, 0.],
        fov: 42.,
        id: 3,
    };
    let mut k = Kernel::new(&world.scene);
    let mut shot = |world: &store::World, k: &mut Kernel| {
        let hash = k.state_hash();
        let picture = r
            .frame(&world.scene, &k.bodies(), &view, &[], world)
            .unwrap();
        assert_eq!(hash, k.state_hash());
        picture
    };
    let glossy = shot(&world, &mut k);
    world.roughness.insert(2, 1.);
    let matte = shot(&world, &mut k);
    let (mut changed, mut glint, mut base) = (0, 0, 0);
    for y in 70..160 {
        for x in 270..370 {
            let g = glossy.pixel(x, y);
            let m = matte.pixel(x, y);
            if g[1].abs_diff(m[1]) >= 5 {
                changed += 1;
            }
            glint = glint.max(g[1].saturating_sub(m[1]));
            if i32::from(g[0]) > i32::from(g[1]) * 3 {
                base += 1;
            }
        }
    }
    println!("red pixels {base}, changed {changed}, green channel peak difference {glint}");
    assert!(base > 1500 && changed > 100 && glint > 60);
    world.roughness.insert(2, 0.24);
    let again = shot(&world, &mut k);
    assert!(
        glossy == again,
        "restoring the material must restore every pixel"
    );
    for _ in 0..60 {
        k.step(Input::default());
    }
    let moved = shot(&world, &mut k);
    // The projected shadows are on the grey floor, well below the red
    // sphere. Both test areas must reverse their brightness after motion.
    let mut left = 0;
    let mut right = 0;
    for y in 184..226 {
        for x in 218..450 {
            let before = glossy.pixel(x, y);
            let after = moved.pixel(x, y);
            if x < 307 && after[0].saturating_sub(before[0]) > 25 {
                left += 1;
            }
            if x > 365 && before[0].saturating_sub(after[0]) > 25 {
                right += 1;
            }
        }
    }
    println!("ground pixels lightened {left} darkened {right}");
    assert!(left > 450 && right > 450);
}

/// A pole and a chimney in an authored game overlapped on exactly the
/// same plane. Repeated reads of one still image alternated colours.
fn overlapping_tiles(renderer: &mut Renderer) -> Vec<u8> {
    let mut text = String::from("gravity 0 0 0\n");
    let mut paint = Colours::new();
    for i in 0..192 {
        let x = (i % 16) as f32 - 7.5;
        let y = (i / 16) as f32 - 5.5;
        for layer in 0..2 {
            // Separate the two layers in submission order so a pair
            // can fall in different GPU workgroups.
            let id = (i + 192 * layer + 1) as u64;
            // Each pair shares a strip. Only the middle rows are coplanar.
            let z = match (i / 16, layer) {
                (0, 0) | (11, 1) => 0.02,
                _ => 0.,
            };
            let x = x + (layer as f32 - 0.5) * 0.2;
            text.push_str(&format!(
                "body {id} static box 0.7 0.8 0.1 at {x} {y} {z}\n"
            ));
            paint.insert(
                id,
                if layer == 0 {
                    [1., 0., 0.]
                } else {
                    [0., 0., 1.]
                },
            );
        }
    }
    let scene = Scene::parse(&text).unwrap();
    let bodies = Kernel::new(&scene).bodies();
    let view = View {
        position: [0., 0., 16.],
        target: [0.; 3],
        ..VIEW
    };
    let still = renderer.frame(&scene, &bodies, &view, &[], &paint).unwrap();
    // A genuinely closer face always wins, regardless of creation order.
    let top = still.pixel(334, 30);
    let bottom = still.pixel(334, 330);
    assert!(
        top[2] > top[0] && bottom[0] > bottom[2],
        "{top:?}, {bottom:?}"
    );
    for _ in 0..12 {
        let next = renderer
            .single_frame(&scene, &bodies, &view, &[], &paint)
            .unwrap();
        assert!(still == next, "static tiles have changed");
    }
    still.png().unwrap()
}

#[test]
fn queued_film_finishes_each_write_and_reports_the_last_failure() {
    let dir = std::env::temp_dir().join(format!("queued-film-{}", std::process::id()));
    std::fs::create_dir(&dir).unwrap();
    let Some(mut film) = render::Film::new(&dir, Size::default()).unwrap() else {
        std::fs::remove_dir(dir).unwrap();
        println!("SKIPPED: no graphics adapter on this machine, nothing was drawn");
        return;
    };
    let scene = scene();
    let mut kernel = Kernel::new(&scene);
    let bodies = kernel.bodies();
    let colours = Colours::new();
    let first = film
        .shot_at(7, 0, &scene, &bodies, &VIEW, &[], &colours)
        .unwrap();
    let expected = std::fs::read(first).unwrap();
    let mut queue = film.recording();
    queue
        .shot_at(8, 0, &scene, &bodies, &VIEW, &[], &colours)
        .unwrap();
    assert!(
        queue
            .shot_at(10, 0, &scene, &bodies, &VIEW, &[], &colours)
            .is_err()
    );
    queue
        .shot_at(9, 0, &scene, &bodies, &VIEW, &[], &colours)
        .unwrap();
    let film = queue.finish().unwrap();
    assert_eq!(film.pictures().len(), 3);
    for (i, path) in film.pictures().iter().enumerate() {
        assert_eq!(*path, dir.join(format!("tick_{:06}.png", i + 7)));
        assert_eq!(std::fs::read(path).unwrap(), expected);
    }
    let mut queue = film.recording();
    let blocked = dir.join("tick_000010.png");
    std::fs::create_dir(&blocked).unwrap();
    queue
        .shot_at(10, 0, &scene, &bodies, &VIEW, &[], &colours)
        .unwrap();
    let error = queue.finish().err().unwrap().to_string();
    assert!(error.contains("tick_000010.png"), "{error}");
    std::fs::remove_dir_all(dir).unwrap();
}
