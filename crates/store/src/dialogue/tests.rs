use super::*;
use kernel::Snapshot;

fn step(book: &Dialogue, kernel: &mut Kernel, raw: &Input) -> Result<()> {
    let before = book.recorded(kernel.last_input());
    let applied = book.route(kernel, &before, raw)?;
    let cursor = book.cursor(kernel.structure());
    kernel.step(applied);
    book.after_step(kernel, cursor)?;
    assert_eq!(&book.recorded(kernel.last_input()), raw);
    Ok(())
}

#[test]
fn restore_mid_reply_keeps_button_edges_across_epoch_boundaries() -> Result<()> {
    let mut scene = Scene::default();
    scene.values.insert("ticket".into(), -1.);
    let bank = "speaker Průvodčí\nask Kam dál?\nbuy Domů\nback Zpátky\npay Zaplatit";
    for seed in 71171..71195 {
        let start = seed % 9;
        let player = 1 + seed % 5;
        let text = format!(
            "dialogue 1\nstart {start} {player} a\nnode a speaker ask\nchoice back end ticket 1\nchoice buy b ticket {seed}\nnode b speaker ask\nchoice pay end ticket {next}\ndialogue.complete",
            next = seed + 1
        );
        let book = Dialogue::parse(&text, bank, &scene)?;
        let mut game = Kernel::with_epoch_ticks(&scene, u64::from(seed % 7));
        book.install(&mut game)?;
        let input = |names: &str| {
            let mut raw = Input::default();
            raw.hold(7, "right", 1);
            raw.hold(player, "stage_walk", 1);
            for name in names.split_whitespace() {
                raw.hold(player, name, 1);
            }
            raw
        };
        for _ in 0..start {
            step(&book, &mut game, &input(""))?;
        }
        step(&book, &mut game, &input("down z"))?;
        assert_eq!(book.panel(game.structure()).unwrap().selected, 1);
        step(&book, &mut game, &input("ok"))?;
        let text = game.snapshot().to_text();
        let mut restored = Kernel::restore(&Snapshot::parse(&text)?)?;
        for _ in 0..(2 + seed % 6) {
            for k in [&mut game, &mut restored] {
                assert_eq!(book.name(k.structure()), Some("b"));
                assert_eq!(k.structure().values["ticket"], f64::from(seed));
                assert_eq!(book.panel(k.structure()).unwrap().choices, ["Zaplatit"]);
                step(&book, k, &input("ok"))?;
                assert!(!k.last_input().held(player, "ok"));
                assert!(k.last_input().held(7, "right"));
                assert!(k.last_input().held(player, "stage_walk"));
            }
            assert_eq!(game.state_hash(), restored.state_hash());
        }
        for k in [&mut game, &mut restored] {
            step(&book, k, &input(""))?;
            step(&book, k, &input("ok"))?;
            assert!(book.panel(k.structure()).is_none());
            assert_eq!(k.structure().values["ticket"], f64::from(seed + 1));
            step(&book, k, &input("ok"))?;
            assert!(!k.last_input().held(player, "ok"));
            step(&book, k, &input(""))?;
            step(&book, k, &input("ok"))?;
            assert!(k.last_input().held(player, "ok"));
        }
        assert_eq!(game.state_hash(), restored.state_hash());
    }
    println!("24/24 restores, held input suppressed until released, all continuations match");
    Ok(())
}

#[test]
fn the_graph_owns_its_cursor() -> Result<()> {
    let scene = Scene::default();
    let bank = "s One\nl Two\nr Three";
    for seed in 80630..80654 {
        let text = format!(
            "dialogue 1\nstart 0 1 a\nnode a s l\nchoice r end\ndialogue.complete\n# {seed}"
        );
        let book = Dialogue::parse(&text, bank, &scene)?;
        let mut kernel = Kernel::new(&scene);
        book.install(&mut kernel)?;
        let mut forged = Input::default();
        forged.hold(1 + seed % 4, "_dialogue_ok", 1);
        let err = book
            .route(&mut kernel, &Input::default(), &forged)
            .unwrap_err();
        assert!(err.to_string().contains("reserved"));
        let cursor = book.cursor(kernel.structure());
        let target = if seed % 2 == 0 { FOCUS } else { NODE };
        kernel.apply(&[Edit::Value(target.into(), f64::from(seed))])?;
        kernel.step(Input::default());
        let err = book.after_step(&mut kernel, cursor).unwrap_err();
        assert!(err.to_string().contains("rules cannot change"));
    }
    Ok(())
}
