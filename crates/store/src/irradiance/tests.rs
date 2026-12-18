use super::*;
use kernel::{Input, Kernel};
use std::fs;

fn field() -> Field {
    Field {
        plan: Plan {
            min: [-2., -3., -4.],
            max: [6., 2., 3.],
            size: [4, 3, 2],
            samples: 64,
            include: vec![[1, 4], [8, 8], [42, u64::MAX]],
        },
        source: 0xabcdef0123456789,
        cubes: (0..24)
            .map(|i| std::array::from_fn(|j| [i as f32, j as f32, 0.125]))
            .collect(),
    }
}

#[test]
fn directional_light_records_are_portable_and_checksum_each_cell() {
    let input = field();
    let bytes = input.encode().unwrap();
    assert_eq!(Field::decode(&bytes).unwrap(), input);
    assert_eq!(bytes.len(), 68 + 16 * 3 + 72 * 24);
    assert_eq!(&bytes[..8], b"AUTIRR01");
    assert_eq!(&bytes[8..16], &input.source.to_le_bytes());
    for id in [1, 4, 8, 42, 45, u64::MAX] {
        assert!(input.plan.contains(id))
    }
    for id in [0, 5, 7, 9, 41] {
        assert!(!input.plan.contains(id))
    }
    for i in [0, 13, 51, 60, 107, 500, bytes.len() - 1] {
        let mut bad = bytes.clone();
        bad[i] ^= 1;
        assert!(Field::decode(&bad).is_err());
    }
    for i in [0, 16, 67, 68, 124, bytes.len() - 1] {
        assert!(Field::decode(&bytes[..i]).is_err());
    }
    let signed = |mut data: Vec<u8>| {
        data.extend(checksum(&data).to_le_bytes());
        assert!(Field::decode(&data).is_err());
    };
    signed(bytes[..bytes.len() - 9].to_vec());
    for (offset, invalid) in [
        (56, u32::MAX),
        (40, 7000),
        (16, f32::INFINITY.to_bits()),
        (108, f32::NAN.to_bits()),
    ] {
        let mut bad = bytes[..bytes.len() - 8].to_vec();
        bad[offset..offset + 4].copy_from_slice(&invalid.to_le_bytes());
        signed(bad)
    }
}

#[test]
fn sizes_energy_and_inputs_are_bounded_before_allocating_the_grid() {
    for size in [[u32::MAX; 3], [192; 3], [0, 2, 2], [193, 1, 1]] {
        let mut p = field().plan;
        p.size = size;
        assert!(p.cells().is_err());
    }
    let mut p = field().plan;
    p.samples = 4096;
    p.size = [35; 3];
    assert!(p.cells().is_err());
    p.samples = 64;
    assert_eq!(p.cells().unwrap(), 35 * 35 * 35);
    for ids in [
        vec![],
        vec![[1, 2], [2, 4]],
        vec![[5, 4]],
        vec![[1, 1]; 129],
    ] {
        p.include = ids;
        assert!(p.cells().is_err());
    }
    for v in [-0.5, f32::INFINITY, f32::NAN, 65505.] {
        let mut f = field();
        f.cubes[4][3][1] = v;
        assert!(f.encode().is_err());
    }
    let mut f = field();
    f.cubes.pop();
    assert!(f.encode().is_err());
}

#[test]
fn one_local_asset_survives_packaging_hot_reload_and_fixed_fields() {
    let work = std::env::temp_dir().join(format!("auteur-irradiance-{}", std::process::id()));
    fs::create_dir(&work).unwrap();
    struct Cleanup(std::path::PathBuf);
    impl Drop for Cleanup {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.0);
        }
    }
    let _drop = Cleanup(work.clone());
    let file = work.join("room.world");
    let grid = work.join("dusk.irr");
    let base = "1.body static\n1.shape box .3 2 4\n1.position 0 1 0\nworld.complete\n";
    let world = format!("world.irradiance dusk.irr .75\n{base}");
    fs::write(&file, &world).unwrap();
    let mut f = field();
    fs::write(&grid, f.encode().unwrap()).unwrap();
    let (a, files) = crate::package::load_with_files(&file).unwrap();
    assert!(files.iter().any(|p| p == Path::new("dusk.irr")));
    let original = crate::parse(base).unwrap();
    assert_eq!(a.scene, original.scene);
    assert_eq!(crate::changes(&original, &a)[0].key, "world.irradiance");
    assert_eq!(crate::parse_in(&work, &crate::to_text(&a), "").unwrap(), a);
    let mut store = crate::Store::open(&file).unwrap();
    let mut sim = Kernel::new(&a.scene);
    sim.step(Input::default());
    let hash = sim.state_hash();
    f.cubes[2][4][1] += 1.;
    fs::write(&grid, f.encode().unwrap()).unwrap();
    let edits = store.sync(&mut sim).unwrap();
    assert_eq!(edits.len(), 1);
    assert_eq!(edits[0].key, "world.irradiance");
    assert_ne!(edits[0].old, edits[0].new);
    fs::write(work.join("room.director"), "45.fixed world.irradiance\n").unwrap();
    let mut store = crate::Store::open(&file).unwrap();
    fs::write(&grid, field().encode().unwrap()).unwrap();
    assert!(
        store
            .sync(&mut sim)
            .unwrap_err()
            .to_string()
            .contains("fixed by 45")
    );
    for spec in [
        "dusk.irr 0",
        "dusk.irr NaN",
        "dusk.irr 9",
        "dusk.irr",
        "../dusk.irr 1",
        "dusk.irr 1 2",
        "dusk.irr 1\nworld.irradiance dusk.irr 2",
    ] {
        assert!(
            crate::parse_in(&work, &format!("world.irradiance {spec}\n{base}"), "").is_err(),
            "{spec}"
        );
    }
    fs::write(&grid, b"broken").unwrap();
    fs::write(&file, world.replace("0 1 0", "2 1 0")).unwrap();
    assert!(
        store
            .sync(&mut sim)
            .unwrap_err()
            .to_string()
            .contains("AUTIRR01")
    );
    assert_eq!(sim.state_hash(), hash);
}
