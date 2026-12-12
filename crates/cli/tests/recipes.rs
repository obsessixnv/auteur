use std::{
    fs,
    path::{Path, PathBuf},
    process::Command,
};

fn project(name: &str) -> PathBuf {
    let dir = Path::new(env!("CARGO_TARGET_TMPDIR")).join(format!("recipes-{name}"));
    fs::create_dir_all(&dir).unwrap();
    dir
}

fn build(recipe: &Path, success: bool) -> String {
    let output = Command::new(env!("CARGO_BIN_EXE_eng"))
        .arg("rebuild")
        .arg(recipe)
        .output()
        .unwrap();
    let message = String::from_utf8_lossy(&output.stdout) + String::from_utf8_lossy(&output.stderr);
    assert_eq!(output.status.success(), success, "{message}");
    println!("{}", message.trim());
    message.into_owned()
}

#[test]
fn the_three_local_shapes_rebuild_byte_for_byte_from_recipes_alone() {
    let source = Path::new("../../scenes/recipes");
    let dir = project("independent");
    for (name, faces) in [("star", 28), ("crystal", 18), ("prism", 24)] {
        let recipe = dir.join(format!("{name}.recipe"));
        let asset = recipe.with_extension("gltf");
        fs::copy(source.join(recipe.file_name().unwrap()), &recipe).unwrap();
        if asset.exists() {
            fs::remove_file(&asset).unwrap();
        }
        let first = build(&recipe, true);
        assert!(first.contains(&format!("triangles {faces} hash ")));
        let expected = fs::read(source.join(asset.file_name().unwrap())).unwrap();
        assert_eq!(fs::read(&asset).unwrap(), expected);
        fs::write(&asset, b"cut off").unwrap();
        assert_eq!(build(&recipe, true), first);
        assert_eq!(fs::read(&asset).unwrap(), expected);
        assert_eq!(build(&recipe, true), first);
        let mesh = store::model::load(&dir, asset.file_name().unwrap().to_str().unwrap()).unwrap();
        assert_eq!(mesh.indices.len(), faces * 3);
        assert_eq!(mesh.normals.len(), mesh.positions.len());
    }
}

#[test]
fn the_seed_and_prompt_change_geometry_but_import_does_not_run_a_provider() {
    let dir = project("changes");
    let file = dir.join("item.recipe");
    let target = dir.join("item.gltf");
    if target.exists() {
        fs::remove_file(&target).unwrap();
    }
    let spec = "provider shapes\nprompt star 5\nseed 0\n";
    fs::write(&file, spec).unwrap();
    assert!(store::model::load(&dir, "item.gltf").is_err());
    assert!(!target.exists());
    let shape = |recipe: &str| {
        fs::write(&file, recipe).unwrap();
        build(&file, true);
        store::model::load(&dir, "item.gltf").unwrap().positions
    };
    let a = shape(spec);
    let b = shape(&spec.replace("seed 0", "seed 1"));
    let c = shape(&spec.replace("star", "prism"));
    assert_eq!(a.len(), b.len());
    assert_eq!(a.len(), c.len());
    assert_ne!(a, b);
    assert_ne!(a, c);
    assert_eq!(a, shape(spec));
}

#[test]
fn bad_recipes_refuse_the_build_and_leave_the_last_file_intact() {
    let dir = project("failure");
    let spec = "provider shapes\nprompt star 5\nseed 7\n";
    let file = dir.join("good.recipe");
    let target = dir.join("good.gltf");
    fs::write(&file, spec).unwrap();
    build(&file, true);
    let expected = fs::read(&target).unwrap();
    for (bad, want) in [
        (
            spec.replace("shapes", "unregistered"),
            "unknown local provider",
        ),
        (
            spec.replace("star 5", "download http://example.invalid"),
            "shapes prompt",
        ),
        (spec.replace("star 5", "prism 65"), "3..64"),
        (spec.replace("star 5", "crystal 2"), "3..64"),
        (spec.replace("seed 7", "seed -1"), "unsigned"),
        (spec.replace("seed 7", ""), "needs `seed`"),
        (format!("{spec}triangles 19\n"), "triangle budget exceeded"),
        (format!("{spec}scale 80\n"), "scale"),
        (format!("{spec}seed 9\n"), "duplicate"),
    ] {
        fs::write(&file, bad).unwrap();
        assert!(build(&file, false).contains(want));
        assert_eq!(fs::read(&target).unwrap(), expected);
    }
    assert!(build(&target, false).contains(".recipe"));
    assert_eq!(fs::read_dir(dir).unwrap().count(), 2);
}

#[cfg(unix)]
#[test]
fn a_recipe_cannot_change_a_symlink_target() {
    let dir = project("link");
    let other = dir.join("untouched.gltf");
    let file = dir.join("item.recipe");
    let link = file.with_extension("gltf");
    fs::write(&other, "unchanged").unwrap();
    fs::write(&file, "provider shapes\nprompt star 5\nseed 1\n").unwrap();
    if link.is_symlink() {
        fs::remove_file(&link).unwrap();
    }
    std::os::unix::fs::symlink(&other, &link).unwrap();
    assert!(build(&file, false).contains("non-regular"));
    assert!(link.is_symlink());
    assert_eq!(fs::read_to_string(other).unwrap(), "unchanged");
}
