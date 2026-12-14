//! A manifest is sufficient only if its files alone reproduce the full
//! imported world, including the director's settings and decoded assets.
use rmcp::serde_json::json;
use std::{
    fs,
    path::{Path, PathBuf},
};
use store::package::files;

struct Scratch(PathBuf);
impl Scratch {
    fn new(name: &str) -> Self {
        let path =
            std::env::temp_dir().join(format!("auteur package {} {name}", std::process::id()));
        fs::create_dir(&path).unwrap();
        Self(path)
    }
}
impl Drop for Scratch {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

fn relocate(source: &Path, dest: &Path, mut expected: Vec<PathBuf>) {
    expected.sort();
    let (imported, names) = store::package::load_with_files(source).unwrap();
    assert!(imported == store::load(source).unwrap());
    assert_eq!(names, expected);
    for name in &names {
        let to = dest.join(name);
        fs::create_dir_all(to.parent().unwrap()).unwrap();
        fs::copy(source.parent().unwrap().join(name), to).unwrap();
    }
    let copy = dest.join(source.file_name().unwrap());
    assert_eq!(files(&copy).unwrap(), names);
    assert!(store::load(&copy).unwrap() == imported);
}

fn flag(dir: &Path, seed: u32) {
    fs::create_dir_all(dir).unwrap();
    let width = 0.25 + (seed % 200) as f32 * 0.01;
    let mut bytes = Vec::new();
    for [x, y] in [[0., 0.], [width, 0.], [0., 1.]] {
        for v in [x, y, 0., 0., 0., 1.] {
            bytes.extend(v.to_le_bytes());
        }
    }
    let model = json!({
        "asset":{"version":"2.0"},"scene":0, "scenes":[{"nodes":[0]}],
        "nodes":[{"mesh":0}],"meshes":[{"primitives":[{"attributes":{"POSITION":0,"NORMAL":1}}]}],
        "buffers":[{"uri":"vertices.bin","byteLength":bytes.len()}],
        "bufferViews":[{"buffer":0,"byteLength":bytes.len(),"byteStride":24}],
        "accessors":[
            {"bufferView":0,"count":3,"type":"VEC3","componentType":5126,"min":[0,0,0],"max":[width,1,0]},
            {"bufferView":0,"count":3,"type":"VEC3","componentType":5126,"byteOffset":12}
        ]
    });
    fs::write(dir.join("flag.gltf"), model.to_string()).unwrap();
    fs::write(dir.join("vertices.bin"), bytes).unwrap();
    fs::write(
        dir.join("flag.recipe"),
        format!("provider fixture\nprompt signal flag\nseed {seed}\nscale 1\ntriangles 1\n"),
    )
    .unwrap();
}

fn relocate_flag(seed: u32) {
    let scratch = Scratch::new(&seed.to_string());
    let root = &scratch.0;
    let salt = seed.wrapping_mul(1664525).wrapping_add(1013904223);
    let rel = format!("media/{salt:08x}");
    let assets = root.join(&rel);
    flag(&assets, salt);
    fs::copy("../../scenes/sound/low.wav", assets.join("ping.wav")).unwrap();
    fs::write(assets.join("unused.png"), b"unrelated asset").unwrap();
    fs::write(root.join("other.director"), "not this world").unwrap();
    let world = root.join("start.world");
    fs::write(
        &world,
        format!(
            "sound.one {rel}/ping.wav\nsound.two ./{rel}/ping.wav\n\
         1.body dynamic\n1.shape ball 0.1\n1.position {seed} 0 0\n1.model {rel}/flag.gltf\n\
         2.body static\n2.shape box 1 1 1\n2.model ./{rel}/flag.gltf\nworld.complete\n"
        ),
    )
    .unwrap();
    let mut expected = vec![PathBuf::from("start.world")];
    if seed.is_multiple_of(2) {
        fs::write(root.join("start.director"), "9.fixed 1.shape\n").unwrap();
        expected.push("start.director".into());
    }
    expected.extend(
        ["ping.wav", "flag.gltf", "flag.recipe", "vertices.bin"]
            .map(|file| Path::new(&rel).join(file)),
    );
    let dest = root.join("build");
    relocate(&world, &dest, expected);
    fs::remove_file(assets.join("vertices.bin")).unwrap();
    assert!(
        files(&world)
            .unwrap_err()
            .to_string()
            .contains("vertices.bin")
    );
    files(&dest.join("start.world")).unwrap();
}

#[test]
fn shared_resources_relocate_without_leaking_across_parallel_builds_or_failed_loads() {
    std::thread::scope(|scope| {
        for lane in 0..4 {
            scope.spawn(move || {
                for seed in ((87001 + lane)..=87020).step_by(4) {
                    relocate_flag(seed);
                }
            });
        }
    });
    println!("20/20 seeded worlds reopened with identical content after relocation");
}

#[test]
fn real_rigs_clips_shared_nested_textures_and_sounds_relocate() {
    let scratch = Scratch::new("scenes");
    let game = Path::new("../../scenes/body/signal/game.world");
    assert_eq!(store::load(game).unwrap().rigs[&10].clips.len(), 3);
    let signal = [
        "game.world",
        "game.director",
        "mara.gltf",
        "mara.recipe",
        "mara.png",
        "mara-finish.png",
        "mara-relief.png",
    ];
    relocate(
        game,
        &scratch.0.join("signal"),
        signal.map(PathBuf::from).to_vec(),
    );

    let mut post = ["game.world", "game.director", "air.wav", "bell.wav"]
        .map(PathBuf::from)
        .to_vec();
    for model in [
        "car",
        "chain",
        "deck",
        "fir0",
        "fir1",
        "fir2",
        "foothills",
        "sheave",
        "snowfields",
    ] {
        for ext in ["gltf", "recipe"] {
            post.push(format!("models/{model}.{ext}").into());
        }
    }
    for map in ["deck", "gloss", "inks", "livery", "matte", "normal"] {
        post.push(format!("models/{map}.png").into());
    }
    relocate(
        Path::new("../../scenes/body/post/game.world"),
        &scratch.0.join("post"),
        post,
    );
}

#[test]
fn refuses_incomplete_world_missing_and_non_local_assets() {
    let scratch = Scratch::new("invalid");
    let root = &scratch.0;
    fs::copy("../../scenes/sound/low.wav", root.join("other.wav")).unwrap();
    fs::create_dir(root.join("game")).unwrap();
    let world = root.join("game/demo.world");
    for name in [
        "missing.wav",
        "../other.wav",
        "https://example.invalid/track.wav",
        root.join("other.wav").to_str().unwrap(),
    ] {
        fs::write(&world, format!("sound.cue {name}\nworld.complete\n")).unwrap();
        assert!(files(&world).is_err(), "{name}");
    }
    fs::write(&world, "1.body dynamic\n1.shape ball 0.5\n").unwrap();
    assert!(files(&world).is_err());
}

#[test]
fn rejects_authored_backslashes_even_when_this_host_can_open_the_file() {
    let scratch = Scratch::new("separators");
    let root = &scratch.0;
    fs::create_dir(root.join("audio")).unwrap();
    // Windows reads this as a nested file, Unix as a single name.
    let cue = r"audio\cue.wav";
    fs::copy("../../scenes/sound/low.wav", root.join(cue)).unwrap();
    let world = root.join("demo.world");
    fs::write(&world, format!("sound.cue {cue}\nworld.complete\n")).unwrap();
    store::load(&world).unwrap();
    let error = files(&world).unwrap_err().to_string();
    assert!(error.contains("invalid package path"), "{error}");
}

#[test]
fn refuses_links_in_source_director_asset_and_intermediate_directory() {
    #[cfg(unix)]
    use std::os::unix::fs::{symlink as symlink_dir, symlink as symlink_file};
    #[cfg(windows)]
    use std::os::windows::fs::{symlink_dir, symlink_file};
    let scratch = Scratch::new("links");
    let root = &scratch.0;
    let world = root.join("demo.world");
    let rejected = |path: &Path| {
        let err = files(path).unwrap_err().to_string();
        assert!(err.contains("crosses a link"), "{err}");
    };
    fs::create_dir(root.join("audio")).unwrap();
    fs::copy("../../scenes/sound/low.wav", root.join("audio/cue.wav")).unwrap();
    symlink_dir("audio", root.join("alias")).unwrap();
    symlink_file("audio/cue.wav", root.join("link.wav")).unwrap();
    for name in ["alias/cue.wav", "link.wav"] {
        fs::write(&world, format!("sound.cue {name}\nworld.complete\n")).unwrap();
        rejected(&world);
    }
    fs::write(&world, "sound.cue audio/cue.wav\nworld.complete\n").unwrap();
    files(&world).unwrap();
    symlink_file("demo.world", root.join("copy.world")).unwrap();
    rejected(&root.join("copy.world"));
    symlink_file("missing.director", root.join("demo.director")).unwrap();
    rejected(&world);
}
