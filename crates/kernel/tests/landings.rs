//! Carry the depot's rest check into the kernel suite. Keep velocity and
//! observed travel separate. A sleeping body can retain velocity.
use kernel::{BodyState, Input, Kernel, Scene, Shape, Snapshot};

fn length([x, y, z]: [f32; 3]) -> f32 {
    (x * x + y * y + z * z).sqrt()
}

fn bottom(b: BodyState, shape: Shape) -> f32 {
    let Shape::Box([a, c, d]) = shape else {
        panic!("expected a box")
    };
    // Project the three half edges onto world Y.
    let [x, y, z, w] = b.rotation;
    b.position[1]
        - a * (x * y + z * w).abs()
        - c * (0.5 - x * x - z * z).abs()
        - d * (y * z - x * w).abs()
}

fn drop_and_replay(scene: Scene, count: usize) {
    let mut k = Kernel::new(&scene);
    let mut previous = k.bodies();
    assert_eq!(previous.len(), count + 1);
    for (b, shape) in previous.iter().zip(&scene.bodies).skip(1) {
        assert!(bottom(*b, shape.shape) > 0.49);
    }

    let mut replay: Option<Kernel> = None;
    for tick in 1..=180 {
        k.step(Input::default());
        let bodies = k.bodies();
        assert_eq!(bodies.len(), count + 1);
        if tick == 15 {
            assert!(bodies.iter().skip(1).all(|b| b.linear_velocity[1] < -2.));
        }
        // Save during settling, while the contact history matters.
        if tick == 83 {
            let snap = Snapshot::parse(&k.snapshot().to_text()).unwrap();
            replay = Some(Kernel::restore(&snap).unwrap());
        } else if let Some(other) = &mut replay {
            other.step(Input::default());
            assert_eq!(other.state_hash(), k.state_hash(), "replayed tick {tick}");
        }
        if tick >= 120 {
            for ((before, b), definition) in previous.iter().zip(&bodies).zip(&scene.bodies).skip(1)
            {
                let gap = bottom(*b, definition.shape).abs();
                let speed = length(b.linear_velocity);
                let spin = length(b.angular_velocity);
                let travel =
                    length(std::array::from_fn(|i| b.position[i] - before.position[i])) * 60.;
                assert!(
                    gap <= 0.001
                        && speed <= 0.01
                        && spin <= 0.05
                        && (tick == 120 || travel <= 0.01),
                    "body {} tick {tick}: gap {gap} speed {speed} spin {spin} travel/s {travel}",
                    b.id
                );
            }
        }
        previous = bodies;
    }
}

#[test]
fn tilted_boxes_settle_after_free_fall() {
    drop_and_replay(
        Scene::parse(include_str!("data/clock-drops.scene")).unwrap(),
        20,
    );
}

#[test]
fn an_unstable_edge_cannot_sleep_through_a_fall() {
    // The snowshoe in seed 99928 used to freeze on its edge at tick 57.
    drop_and_replay(Scene::parse(
        "gravity 0 -9.81 0
         body 1 static box 10 0.4 10 at 0 -0.2 0
         body 8 dynamic box 0.33899998664855957 0.7759999930858612 0.12046999670565128 at -0.39904252553719965 1.0632464966329174 0.7079993186208664 rot -0.3263359813320678 -0.10995757608962359 0.6071140447848713 0.7161191907591111",
    ).unwrap(),1);
}

#[test]
fn boxes_rocking_about_a_corner_settle_too() {
    drop_and_replay(
        Scene::parse(include_str!("data/rucksack-drops.scene")).unwrap(),
        20,
    );
}

#[test]
fn an_unstable_corner_must_finish_tipping() {
    // The bedroll in seed 238002 was still rotating at tick 138.
    drop_and_replay(Scene::parse(
        "gravity 0 -9.81 0
         body 1 static box 10 0.4 10 at 0 -0.2 0
         body 8 dynamic box 0.5509999990463257 0.29600000381469727 0.24726000428199768 at -0.01662593233266163 1.2585570874455096 -0.8726715811052055 rot -0.5261245693795484 0.6850312872198164 -0.4023508461683356 0.3033790856548462",
    ).unwrap(),1);
}
