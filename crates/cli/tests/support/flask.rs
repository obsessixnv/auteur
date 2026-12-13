//! Same varied poses and source files for the simulation and picture probes.
use std::{
    fs,
    path::{Path, PathBuf},
};
use store::{World, model};

pub const FIRST: u64 = 50501;
pub const COUNT: u64 = 20;
pub const ORIGINAL: usize = 3456;
pub const EPS: f32 = 0.00001;

pub struct Case {
    pub seed: u64,
    pub budget: usize,
    pub metres: f32,
    pub folder: PathBuf,
    pub world: World,
    pub source: World,
    pub bytes: u64,
    pub text: String,
}

impl Case {
    pub fn new(parent: &Path, seed: u64) -> Self {
        let mut state = seed;
        let mut sample = |bound: u64| {
            state = state
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            (state >> 32) % bound
        };
        let folder = parent.join(seed.to_string());
        fs::create_dir_all(&folder).unwrap();
        let kind = ["juniper", "ember", "lagoon"][sample(3) as usize];
        let metres = 0.215 + sample(205) as f32 / 1000.;
        let budget = 1740 + sample(251) as usize * 2;
        let prompt = format!(
            "provider enamel\nprompt flask {kind}\nseed {seed}\nlongest {metres}\ncost 0\n"
        );
        let recipe = folder.join("cup.recipe");
        fs::write(
            &recipe,
            format!("{prompt}triangles {budget}\nsimplify yes\n"),
        )
        .unwrap();
        let built = model::rebuild(&recipe).unwrap();
        assert_eq!(built.source_triangles, ORIGINAL);
        assert!(built.triangles <= budget && built.triangles < ORIGINAL);
        // Keep exactly the same raw artwork and positions for the reference.
        fs::copy(&built.file, folder.join("source.gltf")).unwrap();
        fs::write(
            folder.join("source.recipe"),
            format!("{prompt}triangles {ORIGINAL}\n"),
        )
        .unwrap();
        let x = sample(2001) as f32 / 1000. - 1.;
        let z = sample(2001) as f32 / 1000. - 1.;
        let yaw = (sample(821) as f32 - 410.) / 1000.;
        let (sy, cy) = (yaw / 2.).sin_cos();
        let y = metres / 2. + 0.027 + sample(54) as f32 / 1000.;
        let text = format!(
            "world.substeps 16\nworld.gravity 0 -9.81 0\n1.body static\n1.shape box 6 0.1 6\n1.position 0 -0.05 0\n1.colour 0.24 0.31 0.36\n2.body dynamic\n2.position {x} {y} {z}\n2.rotation 0 {sy} 0 {cy}\n2.shape fit\n2.mass 0.52\n2.model cup.gltf\nworld.complete\n"
        );
        let world = store::parse_in(&folder, &text, "").unwrap();
        let source =
            store::parse_in(&folder, &text.replace("cup.gltf", "source.gltf"), "").unwrap();
        assert_eq!(
            world.scene, source.scene,
            "seed {seed} changed physics on reduction"
        );
        assert_eq!(world.models[&2].size(), built.size);
        assert_eq!(world.models[&2].indices.len(), 3 * built.triangles);
        assert_eq!(source.models[&2].indices.len(), 3 * ORIGINAL);
        Self {
            seed,
            budget,
            metres,
            folder,
            world,
            source,
            bytes: built.hash,
            text,
        }
    }
}
