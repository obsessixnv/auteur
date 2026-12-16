use super::*;
#[cfg(unix)]
use std::os::unix::fs::{symlink as symlink_dir, symlink as symlink_file};
#[cfg(windows)]
use std::os::windows::fs::{symlink_dir, symlink_file};
use std::sync::atomic::{AtomicUsize, Ordering};

const HIGH: &[u8] = include_bytes!("../../../../../scenes/sound/high.wav");
const WORLD: &str = "\
20.view 48
20.position 0 2 3
20.target 0 0 0
7.view 52
7.position 3 2 0
7.target 0 0 0
value.go 0
value._save 0
value.choice 0
value.tickets 1
world.complete
";
const ONE: &str = "level first game.world";
const TWO: &str = "level first game.world\nlevel next b/hill.world\nexit first go next";
const DIALOGUE: &str = "\
dialogue 1
start 0 1 hello
node hello speaker question
choice yes end choice 1
dialogue.complete";
const STRINGS: &str = "speaker Scout\nquestion Continue?\nyes Yes";
const CUT: &str = "timeline 1\ncut 0 20\ntimeline.complete";
const SUBS: &str = "timeline 1\nsubtitle 1 4 question\ntimeline.complete";

struct Game(PathBuf);

impl Game {
    fn new() -> Self {
        static NEXT: AtomicUsize = AtomicUsize::new(0);
        let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../target/level-map");
        fs::create_dir_all(&root).unwrap();
        let dir = root.canonicalize().unwrap().join(format!(
            "{}-{}",
            std::process::id(),
            NEXT.fetch_add(1, Ordering::Relaxed)
        ));
        fs::create_dir(&dir).unwrap();
        let game = Self(dir);
        game.write("game.world", WORLD);
        game.write("b/hill.world", WORLD);
        game
    }

    fn write(&self, name: &str, data: impl AsRef<[u8]>) {
        let path = self.0.join(name);
        fs::create_dir_all(path.parent().unwrap()).unwrap();
        fs::write(path, data).unwrap();
    }

    fn raw(&self, text: &str) -> Result<Manifest> {
        self.write("game.levels", text);
        Manifest::load(&self.0.join("game.world"), &self.0.join("game.levels"))
    }

    fn load(&self, body: &str) -> Result<Manifest> {
        self.raw(&format!("levels 1\n{body}\nlevels.complete"))
    }

    fn rejects(&self, body: &str, want: &str) {
        let err = self.load(body).unwrap_err().to_string();
        assert!(err.contains(want), "{body} expected {want}, got {err}");
    }
}

impl Drop for Game {
    fn drop(&mut self) {
        fs::remove_dir_all(&self.0).unwrap();
    }
}

#[test]
fn declaration_order_is_stable_across_twenty_four_shuffled_routes() -> Result<()> {
    let game = Game::new();
    for seed in 72401usize..72425 {
        let n = 3 + seed % 13;
        let mut order: Vec<_> = (0..n).collect();
        let mut body = String::new();
        for i in 0..n {
            let path = if i == 0 { "game.world" } else { "b/hill.world" };
            body.push_str(&format!("level room_{i} {path}\n"));
            if i > 0 {
                order.swap(i, 1 + (seed * 71 + i * 19) % i);
            }
        }
        body.push_str("carry tickets\n");
        for (i, room) in order.iter().enumerate() {
            let next = order[(i + 1) % n];
            body.push_str(&format!(
                "exit room_{room} go room_{next}\ncheckpoint room_{room} _save\n"
            ));
        }
        let manifest = game.load(&body)?;
        assert_eq!(manifest.carry, ["tickets"]);
        assert_eq!(manifest.levels.len(), n);
        assert_eq!(manifest.files()?.len(), 3);
        for (i, &room) in order.iter().enumerate() {
            let at = &manifest.levels[room];
            assert_eq!(at.name, format!("room_{room}"));
            assert_eq!(at.exits, [("go".into(), order[(i + 1) % n])]);
            assert_eq!(at.checkpoints, ["_save"]);
            assert_eq!(at.view, 7);
        }
    }
    Ok(())
}

#[test]
fn comments_blank_lines_and_crlf_keep_the_authored_choices() -> Result<()> {
    let game = Game::new();
    let m = game.raw(&format!(
        "# a route\r\nlevels 1\r\n\r\n{ONE}\r\n  # entry\r\nview first 20\r\nlevels.complete\r\n"
    ))?;
    assert_eq!(m.levels[0].view, 20);
    assert_eq!(m.levels[0].path, game.0.join("game.world"));
    assert!(m.carry.is_empty());
    assert!(m.levels[0].exits.is_empty());
    Ok(())
}

#[test]
fn a_fork_can_use_the_same_source_twice_and_return_to_the_start() -> Result<()> {
    let game = Game::new();
    let m = game.load(&format!(
        "{ONE}\nlevel a ./b/hill.world\nlevel b b/hill.world\n\
         exit first choice b\nexit first go a\nview a 20\nexit a go first"
    ))?;
    assert_eq!(m.levels[0].exits, [("choice".into(), 2), ("go".into(), 1)]);
    assert_eq!(m.levels[1].exits, [("go".into(), 0)]);
    assert_eq!(m.levels[1].view, 20);
    assert_eq!(m.levels[2].view, 7);
    assert_eq!(m.levels[2].path, game.0.join("b/hill.world"));
    assert_eq!(m.files()?.len(), 3);
    Ok(())
}

#[test]
fn the_inventory_contains_only_consumed_files_once_under_the_correct_parent() -> Result<()> {
    let game = Game::new();
    game.write("b/notes/a.wav", HIGH);
    game.write("game.director", "world.joint_tolerance 0.006");
    game.write("b/hill.director", "world.joint_tolerance 0.009");
    game.write("b/hill.world", format!("sound.note notes/a.wav\n{WORLD}"));
    game.write("c/talk.dialogue", DIALOGUE);
    game.write("c/talk.strings", STRINGS);
    game.write("c/talk.timeline", SUBS);
    game.write("intro.timeline", CUT);
    game.write("intro.strings", "broken unused file");
    game.write("other.world", "incomplete");
    let m = game.load(&format!(
        "{TWO}\ntimeline first intro.timeline\ndialogue next c/talk.dialogue\ntimeline next c/talk.timeline"
    ))?;
    assert_eq!(
        m.files()?,
        [
            "b/hill.director",
            "b/hill.world",
            "b/notes/a.wav",
            "c/talk.dialogue",
            "c/talk.strings",
            "c/talk.timeline",
            "game.director",
            "game.levels",
            "game.world",
            "intro.timeline",
        ]
        .map(PathBuf::from)
    );
    let hill = &m.levels[1];
    assert!(hill.world.sounds.contains_key("note"));
    assert_eq!(hill.world.joint_tolerance, 0.009);
    assert_eq!(
        hill.timeline.as_ref().unwrap().subtitle(1),
        Some("Continue?")
    );
    assert!(!hill.world.scene.values.contains_key("dialogue_node"));
    let mut kernel = Kernel::new(&hill.world.scene);
    let talk = hill.dialogue.as_ref().unwrap();
    talk.install(&mut kernel)?;
    assert_eq!(talk.name(kernel.structure()), Some("hello"));
    assert_eq!(talk.panel(kernel.structure()).unwrap().speaker, "Scout");
    Ok(())
}

#[test]
fn incomplete_or_concatenated_text_cannot_open() {
    let game = Game::new();
    for (text, want) in [
        ("", "levels 1"),
        ("levels 1", "levels.complete"),
        ("# evening route\nlevels 1\n", "levels.complete"),
        ("levels 2\nlevels.complete", "levels 1"),
        ("levels 1 extra\nlevels.complete", "levels 1"),
        ("levels 1\nlevel a game.world", "levels.complete"),
        ("levels 1\nlevels.complete", "at least one"),
        (
            "levels 1\nlevel a game.world\nlevels.complete\n# stale text",
            "last line",
        ),
        (
            "levels 1\nlevel a game.world\nlevels.complete\ncarry go",
            "last line",
        ),
        (
            "levels 1\nlevel a game.world\nlevels.complete\nlevels.complete",
            "malformed",
        ),
    ] {
        let err = game.raw(text).unwrap_err().to_string();
        assert!(err.contains(want), "{text} expected {want}, got {err}");
    }
}

#[test]
fn malformed_records_point_to_their_file_and_line() {
    let game = Game::new();
    for line in [
        "level two",
        "carry go other",
        "carry",
        "exit first go",
        "checkpoint first go first",
        "view first 7 20",
        "story first intro.timeline",
        "dialogue first",
        "timeline first intro.timeline intro.strings",
        "unknown",
    ] {
        game.rejects(&format!("{ONE}\n{line}"), "game.levels: line 3");
    }
    game.rejects(
        &format!("{ONE}\ncarry tickets\nlevel next b/hill.world"),
        "declare all levels first",
    );
}

#[test]
fn names_are_distinct_lower_snake_case() {
    let game = Game::new();
    for name in ["Main", "3rd", "cold-day", "hoch!", "_a", "a_", "a__b", "é"] {
        game.rejects(&format!("level {name} game.world"), "invalid level name");
    }
    game.rejects(
        &format!("{ONE}\nlevel first b/hill.world"),
        "duplicate level",
    );
}

#[test]
fn the_entry_world_and_manifest_must_match_the_cli_arguments() {
    let game = Game::new();
    game.rejects("level first b/hill.world", "first level must be");
    game.write("b/map.levels", format!("levels 1\n{ONE}\nlevels.complete"));
    let err = Manifest::load(&game.0.join("game.world"), &game.0.join("b/map.levels")).unwrap_err();
    assert!(err.to_string().contains("same folder"));
    game.write("map.txt", format!("levels 1\n{ONE}\nlevels.complete"));
    let err = Manifest::load(&game.0.join("game.world"), &game.0.join("map.txt")).unwrap_err();
    assert!(err.to_string().contains("local .levels path"));
    // Feed the literal command arguments to the reader. A verbatim
    // Windows base from canonicalize() can normalize away the invalid
    // trailing component during PathBuf::join, before the reader sees it.
    let argument = |text: &str| {
        let mut path = game.0.as_os_str().to_os_string();
        path.push(std::path::MAIN_SEPARATOR_STR);
        path.push(text);
        assert!(path.as_encoded_bytes().ends_with(text.as_bytes()));
        PathBuf::from(path)
    };
    for (world, levels) in [
        ("game.world/", "game.levels"),
        ("game.world", "game.levels/."),
    ] {
        let err = Manifest::load(&argument(world), &argument(levels)).unwrap_err();
        assert!(err.to_string().contains("expected a file path"));
    }
    for suffix in crate::levels::tests::DIRECTORY_SUFFIXES {
        for (world, levels) in [
            (format!("game.world{suffix}"), "game.levels".to_owned()),
            ("game.world".to_owned(), format!("game.levels{suffix}")),
        ] {
            let err = Manifest::load(&argument(&world), &argument(&levels)).unwrap_err();
            assert!(
                err.to_string().contains("expected a file path"),
                "{world} {levels} gave {err}"
            );
        }
    }
    println!("20/20 literal directory suffixes refused on both arguments");
}

#[test]
fn no_record_can_silently_create_a_level() {
    let game = Game::new();
    for line in [
        "exit typo go first",
        "exit first go typo",
        "view typo 20",
        "dialogue typo talk.dialogue",
        "timeline typo cut.timeline",
        "checkpoint typo choice",
    ] {
        game.rejects(&format!("{ONE}\n{line}"), "unknown level `typo`");
    }
}

#[test]
fn even_a_cycle_with_incoming_edges_can_be_unreachable() {
    let game = Game::new();
    game.rejects(
        &format!("{ONE}\nlevel a b/hill.world\nlevel b b/hill.world\nexit a go b\nexit b go a"),
        "level `a` is unreachable",
    );
}

#[test]
fn an_exit_or_checkpoint_needs_its_own_declared_zero_flag() {
    let game = Game::new();
    for (line, flag) in [
        ("checkpoint first missing", "missing"),
        ("exit first missing first", "missing"),
        ("exit first tickets first", "tickets"),
        ("checkpoint first tickets", "tickets"),
    ] {
        game.rejects(&format!("{ONE}\n{line}"), &format!("value.{flag} 0"));
    }
    game.write("b/hill.world", WORLD.replace("go 0", "go -1"));
    game.rejects(&format!("{TWO}\nexit next go first"), "value.go 0");
}

#[test]
fn an_event_cannot_save_and_exit_or_choose_two_destinations() {
    let game = Game::new();
    for line in [
        "exit first go first",
        "exit first go next",
        "checkpoint first go",
        "checkpoint next go\ncheckpoint next go",
        "checkpoint next go\nexit next go first",
    ] {
        game.rejects(&format!("{TWO}\n{line}"), "duplicate flag");
    }
}

#[test]
fn carrying_an_event_is_rejected_in_either_order() {
    let game = Game::new();
    for records in [
        "carry go\ncheckpoint first go",
        "checkpoint first go\ncarry go",
        "carry go\nexit first go first",
        "exit first go first\ncarry go",
    ] {
        game.rejects(&format!("{ONE}\n{records}"), "cannot carry flag");
    }
}

#[test]
fn a_carried_value_must_exist_in_every_level_and_be_named_once() {
    let game = Game::new();
    game.rejects(
        &format!("{TWO}\ncarry tickets\ncarry tickets"),
        "duplicate carry",
    );
    game.write("b/hill.world", WORLD.replace("value.tickets 1", ""));
    game.rejects(
        &format!("{TWO}\ncarry tickets"),
        "level `next` has no value `tickets`",
    );
}

#[test]
fn a_view_is_validated_even_in_a_later_room() {
    let game = Game::new();
    for (record, want) in [
        ("view next 8", "has no view 8"),
        ("view next -4", "invalid view ID"),
        ("view next 7\nview next 20", "duplicate view"),
    ] {
        game.rejects(&format!("{TWO}\n{record}"), want);
    }
    game.write("b/hill.world", "value.go 0\nworld.complete");
    game.rejects(TWO, "has no view");
}

#[test]
fn an_unreadable_or_unfinished_world_fails_before_play() {
    let game = Game::new();
    game.rejects(&format!("{ONE}\nlevel a missing.world"), "missing.world");
    game.write("b/hill.world", WORLD.replace("world.complete", ""));
    game.rejects(TWO, "incomplete world");
}

#[test]
fn only_local_dependencies_with_the_correct_extension_are_accepted() {
    let game = Game::new();
    for path in [
        "../game.world",
        "b/../game.world",
        "/game.world",
        "b\\hill.world",
        "C:/game.world",
        "game.txt",
        "a:b.world",
        "game.world/",
        "game.world/.",
    ] {
        game.rejects(&format!("{ONE}\nlevel b {path}"), "local .world path");
    }
    for (line, ext) in [
        ("timeline first ../intro.timeline", "timeline"),
        ("dialogue first /a.dialogue", "dialogue"),
        ("dialogue first story.timeline", "dialogue"),
        ("timeline first story.txt", "timeline"),
    ] {
        game.rejects(&format!("{ONE}\n{line}"), &format!("local .{ext} path"));
    }
}

#[test]
fn every_world_must_own_all_its_asset_dependencies() {
    let game = Game::new();
    game.write("tone.wav", HIGH);
    game.write("b/hill.world", format!("sound.tone ../tone.wav\n{WORLD}"));
    game.rejects(TWO, "local relative asset path");
    game.write("b/hill.world", format!("sound.tone tone.wav\n{WORLD}"));
    game.rejects(TWO, "tone.wav");
}

#[test]
fn story_files_are_singular_and_require_their_own_strings() {
    let game = Game::new();
    for (file, data, kind) in [
        ("show.timeline", SUBS, "timeline"),
        ("talk.dialogue", DIALOGUE, "dialogue"),
    ] {
        game.write(file, data);
        let record = format!("{kind} next {file}");
        let strings = Path::new(file).with_extension("strings");
        let strings = strings.to_str().unwrap();
        game.rejects(&format!("{TWO}\n{record}"), strings);
        game.write(strings, STRINGS);
        game.rejects(
            &format!("{TWO}\n{record}\n{record}"),
            &format!("duplicate {kind}"),
        );
    }
}

#[test]
fn a_timeline_and_translation_must_bind_in_the_owning_world() {
    let game = Game::new();
    game.write("show.timeline", CUT);
    game.write("b/hill.world", WORLD.replace("20.", "30."));
    let body = format!("{TWO}\ntimeline next show.timeline");
    game.rejects(&body, "unknown view 20");
    game.write("show.timeline", SUBS);
    game.write("show.strings", "other A line");
    game.rejects(&body, "unknown subtitle key");
}

#[test]
fn dialogue_installation_cannot_hide_a_world_conflict() {
    let game = Game::new();
    game.write("talk.dialogue", DIALOGUE);
    game.write("talk.strings", STRINGS);
    let body = format!("{TWO}\ndialogue next talk.dialogue");
    game.write("b/hill.world", WORLD.replace("value.choice 0", ""));
    game.rejects(&body, "no value `choice`");
    game.write("b/hill.world", format!("value.dialogue_node 0\n{WORLD}"));
    game.rejects(&body, "reserved");
}

#[test]
fn linked_files_and_parent_folders_fail_before_import() {
    let game = Game::new();
    let link = |from: &str, to: &str| symlink_file(game.0.join(from), game.0.join(to)).unwrap();
    symlink_dir(game.0.join("b"), game.0.join("linked")).unwrap();
    link("b/hill.world", "link.world");
    for path in ["linked/hill.world", "link.world"] {
        game.rejects(&format!("{ONE}\nlevel b {path}"), "crosses a link");
    }
    game.write("show.timeline", SUBS);
    game.write("b/text.strings", STRINGS);
    link("b/text.strings", "show.strings");
    game.rejects(
        &format!("{ONE}\ntimeline first show.timeline"),
        "crosses a link",
    );
    link("show.timeline", "link.timeline");
    game.rejects(
        &format!("{ONE}\ntimeline first link.timeline"),
        "crosses a link",
    );
    link("game.levels", "link.levels");
    let err = Manifest::load(&game.0.join("game.world"), &game.0.join("link.levels")).unwrap_err();
    assert!(err.to_string().contains("crosses a link"));
}

#[test]
fn even_internal_asset_and_director_links_are_rejected() {
    let game = Game::new();
    game.write("b/music.wav", HIGH);
    symlink_file("music.wav", game.0.join("b/song.wav")).unwrap();
    game.write("b/hill.world", format!("sound.song song.wav\n{WORLD}"));
    game.rejects(TWO, "crosses a link");
    game.write("b/hill.world", WORLD);
    symlink_file("missing.director", game.0.join("b/hill.director")).unwrap();
    game.rejects(TWO, "crosses a link");
}

#[test]
fn a_relocated_world_keeps_the_mesh_recipe_and_all_three_texture_maps() -> Result<()> {
    let game = Game::new();
    let source = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../scenes/body/post/models");
    for name in [
        "deck.gltf",
        "deck.recipe",
        "deck.png",
        "normal.png",
        "matte.png",
    ] {
        game.write(&format!("b/art/{name}"), fs::read(source.join(name))?);
    }
    game.write(
        "b/hill.world",
        format!("1.body static\n1.shape box 1 1 1\n1.model art/deck.gltf\n{WORLD}"),
    );
    let original = game.load(TWO)?;
    let dest = game.0.join("moved");
    for local in original.files()? {
        let path = dest.join(&local);
        fs::create_dir_all(path.parent().unwrap())?;
        fs::copy(game.0.join(local), path)?;
    }
    fs::remove_file(game.0.join("b/art/normal.png"))?;
    game.rejects(TWO, "normal.png");
    let copy = Manifest::load(&dest.join("game.world"), &dest.join("game.levels"))?;
    assert_eq!(copy.files()?, original.files()?);
    assert_eq!(copy.levels[1].world, original.levels[1].world);
    Ok(())
}

#[test]
fn neither_a_world_nor_a_translation_can_be_a_folder() -> Result<()> {
    let game = Game::new();
    fs::create_dir(game.0.join("folder.world"))?;
    for path in ["folder.world", "game.world/real.world"] {
        game.rejects(
            &format!("{ONE}\nlevel other {path}"),
            "plain game file or folder",
        );
    }
    game.write("guide.dialogue", DIALOGUE);
    fs::create_dir(game.0.join("guide.strings"))?;
    game.rejects(
        &format!("{TWO}\ndialogue next guide.dialogue"),
        "plain game file or folder",
    );
    Ok(())
}

#[test]
fn the_shared_mixer_accepts_copies_of_a_clip_but_rejects_a_changed_sample() -> Result<()> {
    let game = Game::new();
    game.write("one.wav", HIGH);
    game.write("b/two.wav", HIGH);
    game.write("game.world", format!("sound.bell one.wav\n{WORLD}"));
    game.write("b/hill.world", format!("sound.bell two.wav\n{WORLD}"));
    let map = game.load(TWO)?;
    assert_eq!(map.sounds.len(), 1);
    assert_eq!(
        map.sounds["bell"].revision,
        map.levels[0].world.sounds["bell"].revision
    );
    assert_eq!(map.files()?.len(), 5);
    game.write(
        "b/two.wav",
        include_bytes!("../../../../../scenes/sound/low.wav"),
    );
    game.rejects(TWO, "different sounds share the name bell");
    Ok(())
}

#[test]
fn repeated_meshes_share_only_within_one_directory_and_one_load() -> Result<()> {
    use std::sync::Arc;
    const ROUTE: &str = "level first game.world\nlevel next next.world\nlevel hill b/hill.world\nexit first go next\nexit next go hill";
    let mesh = include_bytes!("../../../../../scenes/models/star.gltf");
    let recipe = include_str!("../../../../../scenes/models/star.recipe");
    let game = Game::new();
    let world = format!("10.body static\n10.shape ball 1\n10.model star.gltf\n{WORLD}");
    for name in ["game.world", "next.world", "b/hill.world"] {
        game.write(name, &world);
    }
    game.write("star.gltf", mesh);
    game.write("star.recipe", recipe);
    game.write("b/star.recipe", recipe);
    game.write("b/star.gltf", "invalid");
    game.rejects(ROUTE, "invalid glTF JSON");
    game.write("b/star.gltf", mesh);
    game.write("b/star.recipe", recipe.replace("scale 1", "scale 2"));
    let old = game.load(ROUTE)?;
    let first = &old.levels[0].world.models[&10];
    assert!(Arc::ptr_eq(first, &old.levels[1].world.models[&10]));
    assert_ne!(first.size(), old.levels[2].world.models[&10].size());

    // A one-byte edit must change the fingerprint even at the same path.
    game.write("star.recipe", recipe.replace("seed 0", "seed 1"));
    let fresh = game.load(ROUTE)?;
    let changed = &fresh.levels[0].world.models[&10];
    assert_ne!(first.revision, changed.revision);
    assert!(Arc::ptr_eq(changed, &fresh.levels[1].world.models[&10]));

    game.write("next.world", world.replace("star.gltf", "other.gltf"));
    game.rejects(ROUTE, "other.recipe");
    game.write("other.recipe", recipe);
    game.write("other.gltf", mesh);
    let relinked = game.load(ROUTE)?;
    assert_eq!(relinked.levels[1].world.models[&10].file, "other.gltf");
    assert_eq!(
        relinked.levels[1].world.models[&10].revision,
        first.revision
    );
    assert_eq!(
        relinked.levels[0].world.models[&10].revision,
        changed.revision
    );
    Ok(())
}
