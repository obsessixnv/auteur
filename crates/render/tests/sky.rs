//! C2. Check pixels in an empty scene and on the side in shade.
use kernel::{Kernel, Scene};
use render::{Colours, Renderer, Size, View};

#[test]
fn the_sky_has_direction_and_no_parallax_and_the_unlit_face_gets_cool_fill() {
    let Some(mut r) = Renderer::new(Size::default()).unwrap() else {
        println!("SKIPPED: no graphics adapter");
        return;
    };
    let scene = Scene::default();
    let view = View {
        id: 1,
        position: [0., 0., 0.],
        target: [0., 0.25, -1.],
        fov: 54.,
    };
    let mut shot = |v: &View| r.frame(&scene, &[], v, &[], &Colours::new()).unwrap();
    let a = shot(&view);
    let b = shot(&View {
        position: [8., 3., 1.],
        target: [8., 3.25, 0.],
        ..view.clone()
    });
    assert!(a == b, "the sky followed the player");
    let east = shot(&View {
        target: [1., 0.25, 0.],
        ..view.clone()
    });
    let sun = shot(&View {
        target: [0.5, 1., 0.35],
        ..view.clone()
    });
    assert!(a == shot(&view), "turning back changed the sky");
    let mut clouds = 0;
    let mut azure = 0;
    let mut rotated = 0;
    let mut gold = 0;
    for y in 0..360 {
        for x in 0..640 {
            let p = a.pixel(x, y);
            if p[0] > 245 && p[1] > 242 && p[2] > 214 {
                clouds += 1;
            }
            if p[0] < 150 && p[2] > 185 && p[1] > 135 {
                azure += 1;
            }
            if p != east.pixel(x, y) {
                rotated += 1;
            }
            let [r, g, b, _] = sun.pixel(x, y);
            if r > 245 && g > 230 && b < 194 {
                gold += 1;
            }
        }
    }
    println!("sky cream {clouds}, blue {azure}, changed {rotated}, sun {gold}");
    assert!(clouds > 3000 && azure > 30000 && rotated > 12000 && gold > 1800);
    // Sun in +X +Y +Z. This camera sees the -Z face only.
    let scene = Scene::parse("body 8 static box 2 2 2").unwrap();
    let mut k = Kernel::new(&scene);
    let hash = k.state_hash();
    let back = View {
        position: [0., 0., -5.],
        target: [0.; 3],
        ..view
    };
    let fill = r
        .frame(
            &scene,
            &k.bodies(),
            &back,
            &[],
            &Colours::from([(8, [0.65; 3])]),
        )
        .unwrap();
    let [red, green, blue, _] = fill.pixel(320, 180);
    println!("shadow side {red} {green} {blue}");
    assert!(red > 55 && blue > red + 3 && green >= red);
    assert_eq!(hash, k.state_hash());
}
