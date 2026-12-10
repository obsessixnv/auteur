//! The renderer draws what it is given, the same way every time.
//!
//! These tests need a graphics adapter. On a machine with none they print
//! `SKIPPED` and pass; `eng film` reports the same.

use kernel::{Input, Kernel, Scene};
use render::{Picture, Renderer, Size, View, colour};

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
    let picture = renderer.frame(&scene, &kernel.bodies(), &VIEW).unwrap();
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
    let lifted = renderer.frame(&scene, &kernel.bodies(), &VIEW).unwrap();
    let (lx, ly, _) = middle_of(&lifted, colour(scene.bodies[2].kind, 3)).unwrap();
    assert!(
        (lx - sx).abs() < 25.0 && ly < sy - 60.0,
        "ball was at {sx} {sy}, is at {lx} {ly}"
    );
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
                    .frame(&scene, &kernel.bodies(), &VIEW)
                    .unwrap()
                    .png()
                    .unwrap(),
            );
        }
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
                renderer.frame(&scene, &kernel.bodies(), &VIEW).unwrap();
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
            .frame(&world.scene, &kernel.bodies(), &world.views[0])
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
