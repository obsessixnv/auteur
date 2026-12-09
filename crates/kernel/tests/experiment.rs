use kernel::{Kernel, Scene};

/// Measurement, not a pass test: cost of epoch rebuilds in speed and in motion
/// of bodies that should be at rest. Run with `--ignored --nocapture`.
#[test]
#[ignore]
fn epoch_cost() {
    let chaos = Scene::load("../../scenes/m1_chaos.scene".as_ref()).unwrap();
    // A straight stack of 10 boxes: should come to rest and stay there.
    let mut text = String::from("body 1 static box 60 1 60 at 0 -0.5 0\n");
    for i in 0..10 {
        text += &format!(
            "body {} dynamic box 1 1 1 at 0 {} 0\n",
            10 + i,
            0.5 + i as f32
        );
    }
    let stack = Scene::parse(&text).unwrap();
    for (name, scene, ticks) in [("chaos", &chaos, 1800u64), ("stack", &stack, 1800)] {
        for epoch in [0u64, 600, 60, 10, 1] {
            let mut k = Kernel::with_epoch_ticks(scene, epoch);
            let start = std::time::Instant::now();
            let (mut peak, mut sum, mut n) = (0.0f32, 0.0f64, 0u32);
            for t in 0..ticks {
                k.step(Default::default());
                if t >= ticks - 600 {
                    for b in k.bodies() {
                        let v = b.linear_velocity.iter().map(|v| v * v).sum::<f32>().sqrt();
                        peak = peak.max(v);
                        sum += v as f64;
                        n += 1;
                    }
                }
            }
            let top = k.bodies().iter().map(|b| b.position[1]).fold(0.0, f32::max);
            println!(
                "{name} epoch {epoch:>3}: {:>5.0} ticks/s, last 600 ticks: mean speed {:.5} m/s, peak {:.4} m/s, top y {top:.4}",
                ticks as f64 / start.elapsed().as_secs_f64(),
                sum / n as f64,
                peak
            );
        }
    }
}
