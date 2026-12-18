use super::*;
use std::fs;

pub(super) const DIRECTORY_SUFFIXES: [&str; 10] = [
    "/", "/.", "/./", "//", "//.", r"\", r"\.", r"\.\", r"\\", r"\\.",
];

fn button(name: &str) -> Input {
    let mut i = Input::default();
    i.hold(1, name, 1);
    i
}

#[test]
fn a_finished_journey_cannot_reopen_progress_or_change_its_score() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../target")
        .join(format!("finished-{}", std::process::id()));
    fs::create_dir(&root).unwrap();
    let rules = root.join("rules");
    fs::create_dir(&rules).unwrap();
    fs::write(
        root.join("game.world"),
        "7.view 40\n7.position 3 2 0\n7.target 0 0 0\nvalue.first 0\nvalue.late 0\nworld.complete\n",
    ).unwrap();
    fs::write(
        root.join("game.levels"),
        "levels 1\nlevel dock game.world\ncheckpoint dock first\ncheckpoint dock late\nlevels.complete\n",
    ).unwrap();
    fs::write(
        rules.join("finish.ts"),
        r#"
rule("finish", w => {
    const p = w.player(1);
    if (w.tick === 0) w.set("first", 1);
    if (p.pressed("late")) w.set("late", 1);
    if (p.pressed("win")) w.report("won", 7);
    if (p.pressed("drop")) w.report("lost", 0);
    if (p.pressed("bonus")) w.report("won", 8);
    if (p.pressed("reset") || w.tick === 0) w.report("playing", 1);
});
"#,
    )
    .unwrap();
    let save = root.join("progress.save");
    let file = |name| root.join(name).display().to_string();
    let args = Args::parse(&[
        file("game.world"),
        "--levels".into(),
        file("game.levels"),
        "--rules".into(),
        file("rules"),
        "--progress".into(),
        file("progress.save"),
    ])
    .unwrap();
    let open = || Journey::open(&args).unwrap().0;
    for (finish, change) in [
        ("drop", "reset"),
        ("win", "reset"),
        ("drop", "win"),
        ("win", "drop"),
        ("win", "bonus"),
    ] {
        let mut game = open();
        game.advance(Input::default()).unwrap();
        let initial = game.hash;
        game.advance(button(finish)).unwrap();
        let earned = fs::read(&save).unwrap();
        let expected = if finish == "win" {
            (2, game.hash)
        } else {
            (1, initial)
        };

        // A postgame may repeat the result or raise a flag. Neither saves.
        game.advance(Input::default()).unwrap();
        game.advance(button(finish)).unwrap();
        game.advance(button("late")).unwrap();
        let error = game.advance(button(change)).unwrap_err();
        assert!(
            error
                .to_string()
                .contains("level dock changed terminal outcome"),
            "{error}"
        );
        assert_eq!(fs::read(&save).unwrap(), earned);
        drop(game);
        let restored = open();
        assert_eq!((restored.now, restored.hash), expected);
        fs::remove_file(&save).unwrap();
    }
    fs::remove_dir_all(&root).unwrap();
}

#[test]
fn optional_contact_trace_preserves_the_original_frames_and_hashes() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../target")
        .join(format!("observations-{}", std::process::id()));
    fs::create_dir(&root).unwrap();
    let rules = root.join("rules");
    fs::create_dir(&rules).unwrap();
    fs::write(
        root.join("game.world"),
        "1.body static\n1.shape box 8 1 8\n2.body dynamic\n2.shape ball 0.5\n2.position 0 1 0\n7.view 40\n7.position 3 2 0\n7.target 0 0 0\nworld.complete\n",
    ).unwrap();
    fs::write(
        root.join("game.levels"),
        "levels 1\nlevel dock game.world\nlevels.complete\n",
    )
    .unwrap();
    fs::write(
        rules.join("finish.ts"),
        r#"rule("finish", w => {
          if (w.tick === 2) w.report("lost", 0);
          w.button("pick", w.tick === 1 ? "123456" : "12345", {x:0,y:0,width:68,height:24});
        });"#,
    )
    .unwrap();
    let file = |name| root.join(name).display().to_string();
    let mut args = vec![
        file("game.world"),
        "--levels".into(),
        file("game.levels"),
        "--rules".into(),
        file("rules"),
        "--ticks".into(),
        "8".into(),
        "--hashes".into(),
        file("hashes"),
        "--trace".into(),
        file("trace"),
    ];
    let run = |args: &[String]| {
        present(&Args::parse(args).unwrap(), false).unwrap();
        (
            fs::read_to_string(file("trace")).unwrap(),
            fs::read(file("hashes")).unwrap(),
        )
    };
    let (plain, states) = run(&args);
    args.extend(["--details".into(), "full".into()]);
    let (rich, observed) = run(&args);
    assert_eq!(states, observed);
    assert_eq!(plain.lines().count(), rich.lines().count());
    for (a, b) in plain.lines().zip(rich.lines()) {
        assert_eq!(a, b.rsplitn(3, '\t').nth(2).unwrap());
    }
    assert!(
        rich.lines()
            .next()
            .unwrap()
            .ends_with("\tcontacts\toutcome")
    );
    assert!(rich.lines().nth(1).unwrap().ends_with("\t\t"));
    assert!(
        rich.lines().nth(4).unwrap().ends_with("\t1:2\tlost 0"),
        "{rich}"
    );
    *args.last_mut().unwrap() = "interface".into();
    let (ui, ui_hashes) = run(&args);
    assert_eq!(observed, ui_hashes);
    assert_eq!(rich.lines().count(), ui.lines().count());
    for (a, b) in rich.lines().zip(ui.lines()) {
        assert_eq!(a, b.rsplitn(3, '\t').nth(2).unwrap());
    }
    assert!(ui.lines().next().unwrap().ends_with("\tcontrols\tclipped"));
    assert!(ui.lines().nth(2).unwrap().ends_with("\tpick\t"));
    assert!(ui.lines().nth(3).unwrap().ends_with("\tpick\tpick:6:5"));
    assert!(ui.lines().nth(4).unwrap().ends_with("\tpick\t"));
    *args.last_mut().unwrap() = "layout".into();
    let (layout, layout_hashes) = run(&args);
    assert_eq!(observed, layout_hashes);
    assert_eq!(ui.lines().count(), layout.lines().count());
    for (a, b) in ui.lines().zip(layout.lines()) {
        assert_eq!(a, b.rsplit_once('\t').unwrap().0);
    }
    assert!(layout.lines().next().unwrap().ends_with("\tlayout"));
    assert!(
        layout
            .lines()
            .nth(3)
            .unwrap()
            .ends_with(":31,32,33,34,35,36")
    );
    *args.last_mut().unwrap() = "coverage".into();
    let (coverage, coverage_hashes) = run(&args);
    assert_eq!(observed, coverage_hashes);
    assert_eq!(layout.lines().count(), coverage.lines().count());
    for (i, (a, b)) in layout.lines().zip(coverage.lines()).enumerate() {
        let (prefix, centers) = b.rsplit_once('\t').unwrap();
        assert_eq!(a, prefix);
        assert_eq!(centers, if i == 0 { "static_centers" } else { "1 0 0 0" });
    }
    *args.last_mut().unwrap() = "spatial".into();
    let (spatial, spatial_hashes) = run(&args);
    assert_eq!(observed, spatial_hashes);
    assert_eq!(ui.lines().count(), spatial.lines().count());
    for (i, (a, b)) in ui.lines().zip(spatial.lines()).enumerate() {
        let (prefix, update) = b.rsplit_once('\t').unwrap();
        assert_eq!(a, prefix);
        match i {
            0 => assert_eq!(update, "static_updates"),
            1 => assert_eq!(update, "1 0 0 0 0 0 0 1"),
            _ => assert_eq!(update, ""),
        }
    }
    fs::write(
        rules.join("move.ts"),
        r#"rule("move", w => {
        if(w.tick === 1) w.body(1)!.place(8,0,0);
        if(w.tick === 4) w.body(1)!.place(0,0,0);
    });"#,
    )
    .unwrap();
    let (moved, _) = run(&args);
    let at = |i| moved.lines().nth(i).unwrap().rsplit_once('\t').unwrap().1;
    assert_eq!(at(3), "1 8 0 0 0 0 0 1");
    assert_eq!(at(4), "");
    assert_eq!(at(6), "1 0 0 0 0 0 0 1");
    args.extend(["--from".into(), "3".into()]);
    let (window, _) = run(&args);
    assert!(
        window
            .lines()
            .nth(1)
            .unwrap()
            .ends_with("\t1 8 0 0 0 0 0 1")
    );
    fs::remove_dir_all(&root).unwrap();
}

#[test]
fn observed_answers_include_same_node_choices_and_the_source_of_a_level_exit() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../target")
        .join(format!("dialogue-observations-{}", std::process::id()));
    fs::create_dir_all(root.join("rules")).unwrap();
    fs::write(
        root.join("rules/main.ts"),
        r#"rule("story", w => { if(w.value("leave")===1) w.set("exit",1); });"#,
    )
    .unwrap();
    fs::write(root.join("scene.world"),"1.view 40\n1.position 3 2 0\n1.target 0 0 0\nvalue.leave 0\nvalue.exit 0\nworld.complete\n").unwrap();
    fs::write(root.join("game.levels"),"levels 1\nlevel dock scene.world\nlevel boat scene.world\ndialogue dock talk.dialogue\nexit dock exit boat\nlevels.complete\n").unwrap();
    fs::write(root.join("talk.dialogue"),"dialogue 1\nstart 0 1 ask\nnode ask pilot question\nchoice wait ask\nchoice again ask\nchoice sail end leave 1\ndialogue.complete\n").unwrap();
    fs::write(
        root.join("talk.strings"),
        "pilot Pilot\nquestion Shall we go?\nwait Wait\nagain Repeat\nsail Sail\n",
    )
    .unwrap();
    fs::write(root.join("input.log"), "0 1 +ok\n2 1 -ok\n3 1 +pointer_inside +pointer_x=120 +pointer_y=290 +pointer_click\n4 1 -pointer_click\n5 1 +up\n6 1 -up\n7 1 +ok\n8 1 -ok\n").unwrap();
    let file = |name| root.join(name).display().to_string();
    let mut args = vec![
        file("scene.world"),
        "--levels".into(),
        file("game.levels"),
        "--rules".into(),
        file("rules"),
        "--inputs".into(),
        file("input.log"),
        "--ticks".into(),
        "9".into(),
        "--hashes".into(),
        file("states"),
        "--trace".into(),
        file("trace"),
        "--details".into(),
        "interface".into(),
    ];
    let run = |args: &[String]| {
        present(&Args::parse(args).unwrap(), false).unwrap();
        (
            fs::read_to_string(file("trace")).unwrap(),
            fs::read(file("states")).unwrap(),
        )
    };
    let (base, hashes) = run(&args);
    *args.last_mut().unwrap() = "story".into();
    let (story, observed) = run(&args);
    assert_eq!(hashes, observed);
    assert_eq!(story.lines().count(), 11);
    for (i, (a, b)) in base.lines().zip(story.lines()).enumerate() {
        let (prefix, answer) = b.rsplit_once('\t').unwrap();
        assert_eq!(prefix, a);
        assert_eq!(
            answer,
            match i {
                0 => "answer",
                2 => "dock:4",
                5 => "dock:5",
                9 => "dock:6",
                _ => "",
            },
            "{i} {b}"
        );
    }
    args.extend(["--from".into(), "8".into()]);
    let (window, _) = run(&args);
    let cut = window.lines().nth(1).unwrap();
    assert!(
        cut.contains("\tboat\t0\t") && cut.ends_with("\tdock:6"),
        "{cut}"
    );
    fs::remove_dir_all(&root).unwrap();
}

#[test]
fn window_cleanup_never_queues_a_second_world() {
    let world = |count| {
        let mut scene = kernel::Scene::default();
        scene.values.insert("n".into(), 0.);
        let mut old = Kernel::new(&scene);
        old.apply(&vec![Edit::Value("n".into(), 1.); count])
            .unwrap();
        old
    };
    let mut retirement = Retirement::default();
    retirement.release(world(1));
    assert!(retirement.0.is_none());
    retirement.release(world(Retirement::MIN_EDITS));
    assert!(retirement.0.is_some());
    retirement.finish();

    let (release, wait) = std::sync::mpsc::channel::<()>();
    let pending = thread::spawn(move || {
        let _ = wait.recv();
    });
    let worker = pending.thread().id();
    retirement.0 = Some(pending);
    retirement.release(world(Retirement::MIN_EDITS));
    assert_eq!(retirement.0.as_ref().unwrap().thread().id(), worker);
    release.send(()).unwrap();
    retirement.finish();
    assert!(retirement.0.is_none());
}
