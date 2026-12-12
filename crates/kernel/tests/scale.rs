//! The scale fixture is generated locally. CI uploads one complete tick
//! trace per size and compares all three operating systems byte for byte.
#[path = "../../../scenes/scale.rs"]
mod scale;
use kernel::{BodyKind, Input, Kernel, Scene};
use std::{collections::BTreeSet, fmt::Write as _, fs, path::Path};

const TICKS: u64 = 600;

#[test]
fn moving_worlds_repeat_every_tick() {
    let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../target/scale");
    fs::create_dir_all(&dir).unwrap();
    for count in [500, 2000, 5000] {
        let scene = scale::moving(count);
        let source = scene.to_text();
        fs::write(dir.join(format!("{count}.scene")), &source).unwrap();
        let other = Scene::parse(&source).unwrap();
        assert_eq!(other, scene);
        assert!(scene.bodies.iter().all(|b| b.kind == BodyKind::Dynamic));
        assert_eq!(scene.bodies.len(), count);
        let (mut original, mut replay) = (Kernel::new(&scene), Kernel::new(&other));
        let mut previous = original.bodies();
        let mut touched = BTreeSet::new();
        let mut hashes = String::new();
        for tick in 0..=TICKS {
            if tick > 0 {
                original.step(Input::default());
                replay.step(Input::default());
                let now = original.bodies();
                assert_eq!(now.len(), count);
                for (a, b) in previous.iter().zip(&now) {
                    assert!(
                        a.id == b.id
                            && a.position != b.position
                            && b.position.iter().all(|x| x.is_finite()),
                        "{count} bodies, tick {tick}, body {} stopped moving or became invalid",
                        a.id
                    );
                }
                previous = now;
                touched.extend(original.touching());
            }
            let hash = original.state_hash();
            assert_eq!(
                hash,
                replay.state_hash(),
                "{count} bodies diverged at {tick}"
            );
            writeln!(hashes, "{tick} {hash:016x}").unwrap();
        }
        for i in 0..count as u64 / 2 {
            assert!(
                touched.contains(&(10 + 2 * i, 11 + 2 * i)),
                "no contact for pair {i}"
            );
        }
        println!(
            "{count} bodies moving for all {TICKS} ticks, {} pairs touched, {} hashes equal, last {:016x}",
            touched.len(),
            hashes.lines().count(),
            original.state_hash()
        );
        fs::write(dir.join(format!("{count}.txt")), hashes).unwrap();
    }
}
