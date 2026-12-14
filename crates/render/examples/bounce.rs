//! C3. Can a floor outside the picture throw coloured light onto a grey wall?
//! cargo run --locked -p render --example bounce [output-directory]
//! Save the first set of pictures and every miss if a directory is supplied.
use kernel::{Kernel, Scene};
use render::{Colours, Picture, RenderMode, Renderer, Result, Size, View};
use std::path::PathBuf;
use std::time::{Duration, Instant};

const SIZE: Size = Size {
    width: 512,
    height: 288,
};
const SEEDS: std::ops::Range<u32> = 72501..72521;
const PAINT: [&str; 6] = ["red", "blue", "black", "open", "shaded-red", "shaded-blue"];
const BUDGET: Duration = Duration::from_secs(180);

struct Shot {
    scene: Scene,
    view: View,
    grey: f32,
    near: u32,
    far: u32,
}

impl Shot {
    fn new(seed: u32) -> Result<Self> {
        let mut bits = seed.wrapping_mul(0x9e37_79b9);
        let mut draw = || {
            bits = bits.wrapping_mul(1664525).wrapping_add(1013904223);
            (bits >> 8) as f32 / 16777216.
        };
        let grey = 0.39 + 0.15 * draw();
        let side = if seed.is_multiple_of(2) { 1. } else { -1. };
        let x = side * (3.12 + 0.33 * draw());
        let width = 2. + 0.65 * draw();
        let depth = 2. + draw();
        let z = depth / 2. + 0.01 + 0.05 * draw();
        // Wall front z=0. The whole floor is at y<=0 and z>0.
        // The third box is an optional awning. At its underside y=10,
        // sunlight from (+0.5, 1, +0.35) projects the floor to (+5, +3.5).
        // Even a ray from the lowest wall point reaches the TOP of the
        // awning behind its rear edge. The wall stays in direct sun.
        let roof_width = width + 0.1;
        let roof_depth = depth + 0.006;
        let roof_x = x + 5.;
        let roof_z = z + 3.5;
        assert!(roof_z - roof_depth / 2. > 0.35 * 10.01);
        let scene = Scene::parse(&format!(
            "body 1 static box 16 8 0.2 at 0 4 -0.1
             body 2 static box {width} 0.2 {depth} at {x} -0.1 {z}
             body 3 static box {roof_width} 0.01 {roof_depth} at {roof_x} 10.005 {roof_z}"
        ))?;

        let fov = 42. + 14. * draw();
        let half_height = 2.6 + 0.4 * draw();
        let eye_x = 0.7 * draw() - 0.35;
        let eye_y = half_height + 0.06 + 0.08 * draw();
        let slope = (0.5_f32 * fov.to_radians()).tan();
        let eye_z = half_height / slope;
        let view = View {
            id: 1,
            position: [eye_x, eye_y, eye_z],
            target: [eye_x, eye_y, 0.],
            fov,
        };
        // A level camera looking along -Z. Even the bottom ray ends
        // above the floor at the wall. It is higher still at the patch.
        assert!(eye_y - eye_z * slope > 0.05);
        assert!(eye_y + eye_z * slope < 10.);
        let pixels_per_m = SIZE.height as f32 / (2. * eye_z * slope);
        let column =
            |wx: f32| (0.5 * SIZE.width as f32 + (wx - eye_x) * pixels_per_m).round() as u32;
        // The entire opposite strip, including rounding, lies beyond
        // the 4 m bounce radius, at exactly the same heights.
        assert!(2. * x.abs() - width / 2. - 21. / pixels_per_m > 4.25);
        Ok(Self {
            scene,
            view,
            grey,
            near: column(x),
            far: column(-x),
        })
    }

    fn draw(&self, renderer: &mut Renderer) -> Result<[Picture; 6]> {
        let bodies = Kernel::new(&self.scene).bodies();
        let mut paint = |scene: &Scene, colour| {
            renderer.frame(
                scene,
                &bodies[..scene.bodies.len()],
                &self.view,
                &[],
                &Colours::from([(1, [self.grey; 3]), (2, colour)]),
            )
        };
        let mut sunny = self.scene.clone();
        sunny.bodies.truncate(2);
        let mut bare = sunny.clone();
        bare.bodies.truncate(1);
        // Only the floor albedo changes within each set. Black still
        // blocks the sky. Removing the floor opens the hemisphere.
        let red = [1., 0., 0.];
        let blue = [0., 0., 1.];
        Ok([
            paint(&sunny, red)?,
            paint(&sunny, blue)?,
            paint(&sunny, [0.; 3])?,
            paint(&bare, [0.; 3])?,
            paint(&self.scene, red)?,
            paint(&self.scene, blue)?,
        ])
    }

    fn score(&self, images: &[Picture; 6]) -> (bool, String) {
        let [red, blue, black, open, shaded_red, shaded_blue] = images;
        let mut gains = [0; 3];
        let mut sun = [0; 2];
        let mut shade = [0; 2];
        let mut tinted = 0;
        let mut worst = 0;
        let mut count = 0;
        for y in SIZE.height - 23..SIZE.height - 7 {
            for dx in 0..40 {
                let x = self.near - 20 + dx;
                let [rr, _, rb, _] = red.pixel(x, y).map(i32::from);
                let [br, _, bb, _] = blue.pixel(x, y).map(i32::from);
                let [kr, kg, kb, _] = black.pixel(x, y).map(i32::from);
                // Both colours must add light relative to the black
                // blocker AND the opposite pigment on the same pixel.
                let r = rr - br.max(kr);
                let b = bb - rb.max(kb);
                gains[0] += r;
                gains[1] += b;
                gains[2] += i32::from(open.pixel(x, y)[1]) - kg;
                tinted += i32::from(r >= 4 && b >= 4 && rr < 248 && bb < 248);
                count += 1;

                let [sr, _, sb, _] = shaded_red.pixel(x, y).map(i32::from);
                let [tr, _, tb, _] = shaded_blue.pixel(x, y).map(i32::from);
                sun[0] += rr - br;
                sun[1] += bb - rb;
                shade[0] += sr - tr;
                shade[1] += tb - sb;

                let x = self.far - 20 + dx;
                let samples = images.each_ref().map(|p| p.pixel(x, y));
                for channel in 0..3 {
                    let values = samples.map(|p| p[channel]);
                    worst = worst.max(values.iter().max().unwrap() - values.iter().min().unwrap());
                }
            }
        }
        // Block only secondary sunlight. Each pigment's separation from
        // its opposite must fall by at least 25% and three display levels.
        let dimmed = sun
            .into_iter()
            .zip(shade)
            .all(|(lit, dim)| dim >= 0 && 4 * dim <= 3 * lit && lit - dim >= 3 * count);
        let pass = gains[0] >= 6 * count
            && gains[1] >= 6 * count
            && gains[2] >= 2 * count
            && tinted * 2 >= count
            && worst <= 1
            && dimmed;
        let mean = |g| g as f32 / count as f32;
        let [r, b, sky] = gains.map(mean);
        let [sun_r, sun_b] = sun.map(mean);
        let [dim_r, dim_b] = shade.map(mean);
        (
            pass,
            format!(
                "column {} red {r:.2} blue {b:.2} open_green {sky:.2} tinted {tinted}/{count} far_max {worst} shadow_r {sun_r:.2}->{dim_r:.2} shadow_b {sun_b:.2}->{dim_b:.2} dimmed {dimmed}",
                self.near
            ),
        )
    }
}

fn main() -> Result<()> {
    let start = Instant::now();
    let output = std::env::args_os().nth(1).map(PathBuf::from);
    if let Some(path) = &output {
        std::fs::create_dir_all(path)?;
    }
    let mut failures = Vec::new();
    for (name, mode) in [
        ("pbr", RenderMode::Pbr(Default::default())),
        ("rays", RenderMode::Rays),
    ] {
        let mut renderer = Renderer::with_mode(SIZE, mode)?.ok_or("bounce requires a GPU")?;
        println!("{name} {}", renderer.adapter());
        let mut held = 0;
        for seed in SEEDS {
            let shot = Shot::new(seed)?;
            let images = shot.draw(&mut renderer)?;
            let (pass, message) = if mode == RenderMode::Rays {
                shot.score(&images)
            } else {
                // Screen-space processing sees the exact same picture.
                let [red, blue, black, open, shaded_red, shaded_blue] = &images;
                let pigments = red == blue && red == black;
                let bare = black == open;
                let shaded = shaded_red == shaded_blue;
                (
                    pigments && bare && shaded,
                    format!("same_pigments {pigments} same_open {bare} same_shaded {shaded}"),
                )
            };
            println!("{seed} {name} {message} pass {pass}");
            if pass {
                held += 1;
            } else {
                failures.push((name, seed));
            }
            if (seed == SEEDS.start || !pass)
                && let Some(path) = &output
            {
                for (paint, picture) in PAINT.into_iter().zip(images) {
                    picture.save(&path.join(format!("{seed}-{name}-{paint}.png")))?;
                }
            }
        }
        println!("{name} held {held} of {}", SEEDS.len());
    }
    let elapsed = start.elapsed();
    println!("elapsed {elapsed:.2?} budget {BUDGET:?} misses {failures:?}");
    if !failures.is_empty() || elapsed > BUDGET {
        return Err("off-screen bounce check failed".into());
    }
    Ok(())
}
