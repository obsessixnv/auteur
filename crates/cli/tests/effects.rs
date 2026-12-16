//! Trigger by real contact. Keep launches through epochs and guest joins.
use kernel::{Edit, Effect, EffectKind, Input, InputLog, Kernel, Scene, Snapshot};
use net::{Client, Conditions, Host, Line, link};
use std::path::Path;

#[test]
fn the_impact_triggers_once_and_particles_never_touch_the_solver() {
    let dir = Path::new("../../scenes/effects");
    let world = store::load(&dir.join("drop.world")).unwrap();
    let code = script::compile(
        &dir.join("rules"),
        &Path::new(env!("CARGO_TARGET_TMPDIR")).join("effects"),
    )
    .unwrap();
    let input = InputLog::load(&dir.join("both.log")).unwrap();
    for (release, epoch) in [(false, 0), (true, 0), (true, 75)] {
        let mut rules = script::Rules::load(&code).unwrap();
        let mut live = Kernel::with_epoch_ticks(&world.scene, epoch);
        live.keep_edits();
        let mut reference = Kernel::with_epoch_ticks(&world.scene, epoch);
        let mut launches = Vec::new();
        let mut active = [0, 0];
        let mut contacts = [false; 2];
        for t in 0..205 {
            let keys = if release {
                input.at(t)
            } else {
                Input::default()
            };
            let touching = live.touching();
            for (i, (a, b, kind)) in [(4, 10, EffectKind::Dust), (5, 11, EffectKind::Sparks)]
                .into_iter()
                .enumerate()
            {
                if touching.contains(&(a, b)) && !contacts[i] {
                    contacts[i] = true;
                    launches.push((t, kind));
                }
            }
            rules.run(&mut live, &keys).unwrap();
            let edits = live.take_edits();
            let motion: Vec<_> = edits
                .into_iter()
                .filter(|e| !matches!(e, Edit::Effect(_)))
                .collect();
            if !motion.is_empty() {
                reference.apply(&motion).unwrap();
            }
            live.step(keys.clone());
            reference.step(keys);
            assert_eq!(live.bodies(), reference.bodies(), "motion at tick {t}");
            assert_eq!(live.touching(), reference.touching());
            assert_eq!(live.disturbed_at(), reference.disturbed_at());
            let mut plain = live.structure().clone();
            let events = std::mem::take(&mut plain.effects);
            assert_eq!(&plain, reference.structure());
            let expected: Vec<_> = launches
                .iter()
                .copied()
                .filter(|&(tick, k)| t + 1 - tick <= k.ticks())
                .collect();
            assert_eq!(
                events.iter().map(|e| (e.tick, e.kind)).collect::<Vec<_>>(),
                expected
            );
            for e in &events {
                let i = usize::from(e.kind == EffectKind::Sparks);
                active[i] += 1;
                assert!((e.origin[0] - [-1.88, 1.88][i]).abs() < 0.01);
                assert_eq!(e.origin[1], 0.58);
                assert_eq!(e.normal, [0., 1., 0.]);
            }
            assert_eq!(
                live.state_hash() == reference.state_hash(),
                events.is_empty()
            );
            if [78, 153].contains(&t) {
                let snap = live.snapshot();
                let parsed = Snapshot::parse(&snap.to_text()).unwrap();
                assert_eq!(snap, parsed);
                let mut restored = Kernel::restore(&parsed).unwrap();
                assert_eq!(restored.structure().effects, events);
                assert_eq!(restored.state_hash(), live.state_hash());
            }
        }
        println!("release {release} epoch {epoch} launches {launches:?} active {active:?}");
        if release {
            assert_eq!(
                launches,
                [(67, EffectKind::Dust), (141, EffectKind::Sparks)]
            );
            assert_eq!(active, [42, 27]);
        } else {
            assert_eq!(active, [0, 0]);
            assert!(launches.is_empty());
        }
    }
}

#[test]
fn spray_keeps_its_launch_vector_through_save_and_restore() {
    let code = "rule('foam', w => {
        const p = {x: 1, y: 0, z: 2};
        w.effect('spray', p);
        w.effect('spray', p, {x: 0, y: 0.5, z: -0.75});
    });";
    let mut rules = script::Rules::load(&[("foam.js".into(), code.into())]).unwrap();
    let scene = Scene::parse("body 7 dynamic ball 0.3").unwrap();
    let mut live = Kernel::new(&scene);
    let mut plain = Kernel::new(&scene);
    rules.run(&mut live, &Input::default()).unwrap();
    for age in 1..=43 {
        live.step(Input::default());
        plain.step(Input::default());
        assert_eq!(live.bodies(), plain.bodies());
        assert_eq!(live.state_hash() != plain.state_hash(), age <= 42);
        if age == 10 {
            let snap = Snapshot::parse(&live.snapshot().to_text()).unwrap();
            live = Kernel::restore(&snap).unwrap();
            let launches = &live.structure().effects;
            assert_eq!(launches.len(), 2);
            assert!(launches.iter().all(|e| e.kind == EffectKind::Spray));
            assert_eq!(launches[0].normal, [0., 1., 0.]);
            assert_eq!(launches[1].normal, [0., 0.5, -0.75]);
        }
    }
}

#[test]
fn an_invalid_effect_aborts_every_command_in_the_tick() {
    let scene = Scene::parse("value score 0").unwrap();
    for (line, why) in [
        ("w.effect('rain',p)", "expected dust, sparks or spray"),
        ("w.effect('dust',p,p)", "non-zero surface normal"),
        ("w.effect('spray',p,p)", "non-zero surface normal"),
        ("w.effect('sparks',{x:1e90,y:0,z:0})", "not finite"),
        (
            "for (let i=0;i<8;i++) w.effect('dust',p)",
            "at most 8 effects",
        ),
        (
            "for (let i=0;i<8;i++) w.effect('spray',p)",
            "at most 8 effects",
        ),
        ("w.set('missing',42)", "no value"),
    ] {
        let code = format!(
            "rule('bad', w => {{ const p={{x:0,y:0,z:0}}; w.set('score',1); w.effect('dust',p); {line}; }});"
        );
        let mut rules = script::Rules::load(&[("bad.js".to_string(), code)]).unwrap();
        let mut live = Kernel::new(&scene);
        let before = live.snapshot();
        let message = rules
            .run(&mut live, &Input::default())
            .unwrap_err()
            .to_string();
        println!("{message}");
        assert!(message.contains(why));
        assert_eq!(before, live.snapshot());
        assert_eq!(live.structure(), &scene);
    }
}

#[test]
fn guests_see_the_launch_at_the_shown_tick_even_if_they_join_in_the_middle() {
    let scene = Scene::parse("body 7 dynamic ball 0.3").unwrap();
    let mut host = Host::new(Kernel::new(&scene));
    host.keep_record();
    let mut guests = Vec::new();
    let mut seen = [[false; 3]; 2];
    let mut retired = [false; 2];
    for t in 0..100 {
        if t == 0 || t == 31 {
            let (h, c) = link::pair();
            host.link(Line::new(h, Conditions::none()));
            guests.push(Client::new(Line::new(c, Conditions::none())));
        }
        host.frame(t, &Input::default(), |k, _| {
            if t == 22 || t == 28 || t == 43 {
                k.apply(&[Edit::Effect(Effect {
                    kind: match t {
                        22 => EffectKind::Dust,
                        28 => EffectKind::Spray,
                        _ => EffectKind::Sparks,
                    },
                    tick: t,
                    origin: [3., 1., -2.],
                    normal: [-2., 0., 0.],
                })])?;
            }
            Ok(())
        })
        .unwrap();
        for (i, g) in guests.iter_mut().enumerate() {
            g.frame(t, &Input::default()).unwrap();
            if let Some(frame) = g.shown() {
                let now = frame.tick as u64;
                let events = &g.world().unwrap().effects;
                let shown: Vec<_> = events
                    .iter()
                    .filter_map(|e| e.age(now).map(|a| (e.tick, a)))
                    .collect();
                let mut expected = Vec::new();
                for (j, (start, life)) in [(22, 42), (28, 42), (43, 27)].into_iter().enumerate() {
                    if now > start && now <= start + life {
                        expected.push((start, now - start));
                        seen[i][j] = true;
                    }
                }
                assert_eq!(shown, expected, "guest {i} at {now}");
                if now > 70 {
                    assert!(events.is_empty());
                    retired[i] = true;
                }
            }
        }
    }
    assert_eq!(seen, [[true; 3]; 2]);
    assert_eq!(retired, [true; 2]);
    net::check(&scene, host.record()).unwrap();
}

#[test]
fn no_future_launch_in_files_snapshots_or_transactions() {
    let a = "body 7 static ball 0.3\n";
    let dust = |tick| format!("effect {tick} dust 0 0 0 0 1 0\n");
    let later: String = (500..1000).map(dust).collect();
    let forged = format!("{a}{later}");
    assert!(
        Scene::parse(&forged)
            .unwrap_err()
            .to_string()
            .contains("future")
    );
    assert!(Scene::parse(&format!("{a}{}", dust(0))).is_err());
    let snap = "eng-snapshot 1\nepoch 0\ntick 5\n";
    assert!(Snapshot::parse(&format!("{snap}{forged}")).is_err());
    for tick in [4, 6] {
        assert!(Snapshot::parse(&format!("{snap}edit 5 {}{a}", dust(tick))).is_err());
    }
    assert!(Scene::parse_at(&dust(500), 542).is_ok());
    assert!(Scene::parse_at(&dust(500), 543).is_err());
    let mut k = Kernel::new(&Scene::parse(a).unwrap());
    let blank = k.state_hash();
    let launch = |t| Edit::parse(&dust(t), 1).unwrap();
    assert!(k.apply(&[launch(0), launch(500)]).is_err());
    assert!(k.structure().effects.is_empty());
    k.apply(&[launch(0)]).unwrap();
    assert_eq!(k.state_hash(), blank);
    let mut fork = k.cold_fork();
    let mut loaded =
        Kernel::restore(&Snapshot::parse(&fork.snapshot().to_text()).unwrap()).unwrap();
    for world in [&mut k, &mut fork, &mut loaded] {
        assert_eq!(world.state_hash(), blank);
        world.step(Input::default());
        let shown = world.state_hash();
        assert_ne!(shown, blank);
        let b = world.bodies();
        let s = world.structure();
        assert_eq!(s.frame_hash_at(&b, 0), blank);
        assert_eq!(s.frame_hash_at(&b, 42), shown);
        assert_eq!(s.frame_hash_at(&b, 43), blank);
    }
}
