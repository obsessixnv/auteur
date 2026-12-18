//! Material contacts enter the existing transactional edit and sound paths.
use kernel::{BodyPatch, Edit, Effect, EffectKind, Input, Kernel, Scene, Snapshot};
use net::{Client, Conditions, Host, Line, link};
use script::{Output, Rules};
use std::path::Path;

#[test]
fn local_blood_choice_rejects_mistakes_before_drawing() {
    let exe = env!("CARGO_BIN_EXE_eng");
    for (args, reason) in [
        (
            vec!["profile", "missing", "--blood", "low"],
            "--blood expects full",
        ),
        (
            vec!["profile", "missing", "--blood", "off", "--blood", "full"],
            "give --blood only once",
        ),
        (
            vec![
                "run", "missing", "--ticks", "10", "--hashes", "missing", "--blood", "off",
            ],
            "unknown option --blood",
        ),
        (
            vec![
                "player", "missing", "--ticks", "10", "--render", "state", "--blood", "off",
            ],
            "omit --blood",
        ),
    ] {
        let output = std::process::Command::new(exe).args(args).output().unwrap();
        assert!(!output.status.success());
        assert!(output.stdout.is_empty());
        let message = String::from_utf8_lossy(&output.stderr);
        assert!(message.contains(reason), "{message}");
    }
}

#[test]
fn material_direction_gain_and_budget_come_from_the_contact() {
    let mut code = script::compile(
        Path::new("../../authoring/impact"),
        &Path::new(env!("CARGO_TARGET_TMPDIR")).join("impact-rules"),
    )
    .unwrap();
    code.push((
        "probe.js".into(),
        r#"
rule("probe", w => {
  const hit = { point: {x: 2, y: 1.2, z: -1}, normal: {x: 0, y: 0, z: 1},
    direction: {x: 1, y: 0, z: -3}, speed: 3, damage: 1, kind: "hit", material: "flesh" };
  const n = emitImpacts(w, [
    {...hit, kind: "evade"}, {...hit, damage: 0}, {...hit, material: "oak"},
    {...hit, speed: 0}, hit, {...hit, kind: "parry", damage: 0},
    {...hit, material: "stone", kind: "wall", speed: 12},
    {...hit, material: "sea"}, hit
  ], { materials: { oak: null, sea: "water" }, limit: 4, gain: 0.8,
       sounds: { blood: ["wet", "cut"], chips: "crack" } });
  w.set("count", n);
});
"#
        .into(),
    ));
    let mut rules = Rules::load(&code).unwrap();
    let scene = Scene::parse("value count 0").unwrap();
    let mut k = Kernel::new(&scene);
    let input = Input::default();
    let before = k.snapshot();
    assert!(rules.run_with_sounds(&mut k, &input, |_| false).is_err());
    assert_eq!(k.snapshot(), before, "unknown cue must abort the launch");
    let cues = rules.run_with_sounds(&mut k, &input, |_| true).unwrap();
    assert_eq!(cues.len(), 2);
    assert_eq!(cues[0].name, "wet");
    assert_eq!(cues[1].name, "crack");
    for (cue, gain) in cues.iter().zip([400, 800]) {
        assert_eq!(cue.tick, 0);
        assert_eq!(
            cue.output,
            Output::At {
                mm: [2000, 1200, -1000],
                gain
            }
        );
    }
    assert_eq!(k.structure().values["count"], 4.);
    let launches = &k.structure().effects;
    assert_eq!(
        launches.iter().map(|e| e.kind).collect::<Vec<_>>(),
        [
            EffectKind::Pigment,
            EffectKind::HotMetal,
            EffectKind::Chips,
            EffectKind::Water
        ]
    );
    assert!(launches[0].normal[2] < -1.);
    assert!(launches[1..].iter().all(|e| e.normal[2] > 1.));
    assert!(launches.iter().all(|e| e.origin == [2., 1.2, -0.994]));
    let mut repeat = Kernel::new(&scene);
    assert_eq!(
        rules
            .run_with_sounds(&mut repeat, &input, |_| true)
            .unwrap(),
        cues
    );
    assert_eq!(k.snapshot(), repeat.snapshot());
}

#[test]
fn rejected_velocity_or_overflow_is_atomic() {
    for call in [
        "w.effect('pigment', p)",
        "w.effect('water', p, p)",
        "w.effect('chips', p, {x: Infinity,y: 0,z: 0})",
        "for(let i=0;i<8;i++)w.effect('hotmetal',p,{x:1,y:0,z:1})",
    ] {
        let code = format!(
            "rule('bad', w => {{
            const p={{x:0,y:0,z:0}};
            w.effect('dust',p); w.soundAt('ping',p); w.set('count',1);
            {call};
        }});"
        );
        let mut rules = Rules::load(&[("bad.js".into(), code)]).unwrap();
        let mut k = Kernel::new(&Scene::parse("value count 0").unwrap());
        let before = k.snapshot();
        assert!(
            rules
                .run_with_sounds(&mut k, &Input::default(), |_| true)
                .is_err()
        );
        assert_eq!(before, k.snapshot());
    }
}

#[test]
fn malformed_receiver_or_local_vector_rejects_the_whole_transaction() {
    let scene = Scene::parse("body 7 static box 1 1 1\nvalue count 0").unwrap();
    for call in [
        "w.effect('stain',p,v)",
        "w.stain(7,p)",
        "w.stain(7,p,v,1)",
        "w.stain(7,p,p)",
        "w.stain(-7,p,v)",
        "w.stain(7.5,p,v)",
        "w.stain(9007199254740992,p,v)",
        "w.stain(8,p,v)",
        "w.stain(7,{x:NaN,y:0,z:0},v)",
        "w.stain(7,{x:1e28,y:0,z:0},v)",
        "w.stain(7,{...p,who:1},v)",
        "w.stain(7,p,{...v,w:1})",
        "w.stain(7,p,{x:0,y:0,z:Infinity})",
        "w.stain(7,p,{x:1e-30,y:0,z:0})",
        "for(let i=0;i<8;i++) w.stain(7,p,v)",
    ] {
        let code = format!(
            "rule('sample', w => {{
               const p={{x:0,y:0,z:0}},v={{x:2,y:1,z:0}};
               w.set('count',1); w.effect('pigment',p,v); w.soundAt('ping',p);
               {call};
             }});"
        );
        let mut rules = Rules::load(&[("bad.js".into(), code)]).unwrap();
        let mut k = Kernel::new(&scene);
        let before = k.snapshot();
        assert!(
            rules
                .run_with_sounds(&mut k, &Input::default(), |_| true)
                .is_err(),
            "{call}"
        );
        assert_eq!(before, k.snapshot(), "{call}");
    }
}

#[test]
fn transfer_uses_the_fractional_sweep_while_respecting_primary_cues_and_limits() {
    let mut code = script::compile(
        Path::new("../../scenes/impact/rigid"),
        &Path::new(env!("CARGO_TARGET_TMPDIR")).join("impact-bridge"),
    )
    .unwrap();
    code.retain(|(file, _)| file != "pose.ts");
    code.push((
        "probe.js".into(),
        r#"
rule("contact", w => {
  const hit = {
    point: motionVec(1,.5,.5), normal: motionVec(0,0,1), direction: motionVec(1,0,0),
    speed:4, time:.5, separation:-.01, damage:1, kind:"hit", material:"leather",
    weapon:11, zone:22, attacker:10, target:20
  };
  const fresh = w.value("fresh") === 1;
  const actors = [
    {actor:{id:10}, parts:[{id:11, position:motionVec(2,.5,0), rotation:motionQuat(0,0,1,0)}]},
    {actor:{id:20}, fresh, parts:fresh
      ? [{id:22, position:motionVec(1.1,.5,.5), rotation:motionAxis(motionVec(0,0,1), Math.PI/2)}]
      : []}
  ];
  const options = {limit:w.value("limit"), sounds:{blood:"wet",hotmetal:"clang"}};
  const contacts = [hit, {...hit,kind:"parry",damage:0}];
  const count = w.value("plain") === 1 ? emitImpacts(w,contacts,options)
    : emitCombatImpacts(w,{actors,contacts},options);
  w.set("count",count);
});
"#
        .into(),
    ));
    let mut rules = Rules::load(&code).unwrap();
    let mut evaluate = |plain: u8, fresh: u8, limit: u8| {
        let scene = Scene::parse(&format!(
            "body 11 static box .2 1 .1 at 0 .5 0
             body 22 static box .4 .4 .4 at .8 .5 .5
             value plain {plain}\nvalue fresh {fresh}\nvalue limit {limit}\nvalue count 0"
        ))
        .unwrap();
        let mut k = Kernel::new(&scene);
        let cues = rules
            .run_with_sounds(&mut k, &Input::default(), |_| true)
            .unwrap();
        let events = k.structure().effects.clone();
        assert_eq!(k.structure().values["count"], events.len() as f64);
        (events, cues)
    };
    let (plain, sounds) = evaluate(1, 0, 8);
    assert_eq!(sounds.len(), 2);
    assert_eq!(plain.len(), 2);
    assert_eq!(evaluate(0, 0, 2), (plain.clone(), sounds.clone()));
    let (events, cues) = evaluate(0, 0, 8);
    assert_eq!(cues, sounds);
    assert_eq!(plain, &events[..2]);
    assert_eq!(events.len(), 4);
    assert_eq!(events[2].kind, EffectKind::Stain(22));
    assert_eq!(events[3].kind, EffectKind::Stain(11));
    let close = |v: [f32; 3], expected: [f32; 3]| {
        for (x, y) in v.into_iter().zip(expected) {
            assert!((x - y).abs() < 1e-5, "{v:?} vs {expected:?}");
        }
    };
    close(events[2].origin, [0.2, 0., 0.]);
    close(events[2].normal, [4., 0., 0.]);
    close(events[3].origin, [0., 0., 0.49]);
    close(events[3].normal, [0., 4., 0.]);
    let (fresh, _) = evaluate(0, 1, 3);
    assert_eq!(fresh.len(), 3);
    close(fresh[2].origin, [0., 0.1, 0.]);
    close(fresh[2].normal, [0., -4., 0.]);
}

fn launch(k: &mut Kernel, tick: u64) -> kernel::Result<()> {
    for (interval, kind) in [
        (3, EffectKind::Pigment),
        (11, EffectKind::HotMetal),
        (23, EffectKind::Chips),
        (29, EffectKind::Water),
    ] {
        if tick.is_multiple_of(interval) {
            k.apply(&[Edit::Effect(Effect {
                kind,
                tick,
                origin: [1., 1., 1.],
                normal: [3., 0.5, 0.],
            })])?;
        }
    }
    Ok(())
}

#[test]
fn turning_receivers_keep_their_anchors_on_restore_and_after_a_late_join() {
    check_transfer_link(true);
    check_transfer_link(false);
}

fn check_transfer_link(fixed: bool) {
    let scene = Scene::parse(if fixed {
        "body 11 static box .07 1.2 .023 collision off
         body 22 static box .3 .28 .29 collision off"
    } else {
        "gravity 0 0 0
         body 11 dynamic box .07 1.2 .023
         body 22 dynamic box .3 .28 .29"
    })
    .unwrap();
    let mut host = Host::new(Kernel::new(&scene));
    host.keep_record();
    let mut poses = Vec::new();
    let mut guest = None;
    let mut restored = None;
    let mut compared = 0;
    for t in 0..196 {
        if t == 71 {
            let (h, c) = link::pair();
            host.link(Line::new(h, Conditions::none()));
            guest = Some(Client::new(Line::new(c, Conditions::none())));
        }
        if t == 53 {
            let saved = Snapshot::parse(&host.world().snapshot().to_text()).unwrap();
            restored = Some(Kernel::restore(&saved).unwrap());
        }
        let move_parts = |k: &mut Kernel| {
            let mut edits = Vec::new();
            for (id, sign, point) in [(11, 1., [0., 0.46, 0.011]), (22, -1., [0.05, 0., 0.145])] {
                let turns = [[0., 0., 0., 1.], [0., 0., sign, 0.], [sign, 0., 0., 0.]];
                edits.push(Edit::Set(
                    id,
                    BodyPatch {
                        position: Some([sign * (1. + t as f32 / 96.), 0., 0.]),
                        rotation: Some(turns[(t / 15 % 3) as usize]),
                        ..BodyPatch::default()
                    },
                ));
                if t == 2 || t == 103 {
                    edits.push(Edit::Effect(Effect {
                        tick: t,
                        kind: EffectKind::Stain(id),
                        origin: point,
                        normal: [sign, 0., -7.],
                    }));
                }
            }
            k.apply(&edits)
        };
        host.frame(t, &Input::default(), |k, _| move_parts(k))
            .unwrap();
        poses.push(host.world().bodies());
        if let Some(k) = &mut restored {
            move_parts(k).unwrap();
            k.step(Input::default());
            assert_eq!(host.world().state_hash(), k.state_hash());
        }
        if let Some(p) = &mut guest {
            p.frame(t, &Input::default()).unwrap();
            if let Some(frame) = p.shown() {
                let now = frame.tick as u64;
                let scene = p.world().unwrap();
                let counts = [11, 22].map(|id| {
                    scene
                        .visible_effects(now)
                        .filter(|e| e.kind == EffectKind::Stain(id))
                        .count()
                });
                assert_eq!(counts, [if now > 103 { 2 } else { 1 }; 2]);
                // Static pose edits use the last reliable update, which the
                // simulated line flushes at the start of the next frame.
                // Dynamic poses play on the guest's delayed sample clock.
                let expected = &poses[now as usize - 1];
                assert_eq!(
                    &frame.bodies,
                    if fixed {
                        &poses[t as usize - 1]
                    } else {
                        expected
                    }
                );
                assert_eq!(
                    scene.frame_hash_at(expected, now),
                    host.record()[now as usize - 1].hash,
                    "late join at {now}"
                );
                compared += 1;
            }
        }
    }
    println!("compared {compared} moving receiver frames after joining");
    assert!(compared > 100);
    let guest = guest.as_mut().unwrap();
    let tick = host.tick();
    let hash = host.world().state_hash();
    host.frame(tick, &Input::default(), |_, _| Ok(())).unwrap();
    let end = guest.finish(tick).unwrap();
    assert_eq!(
        guest.world().unwrap().frame_hash_at(&end.bodies, tick),
        hash
    );
    net::check(&scene, host.record()).unwrap();
}

#[test]
fn late_join_and_cold_restore_match_all_displayed_launches_under_pressure() {
    let scene = Scene::parse("body 7 static box 16 1 16").unwrap();
    let mut host = Host::new(Kernel::new(&scene));
    host.keep_record();
    let mut peers = Vec::new();
    let mut evidence = [0; 2];
    let mut restored = None;
    for t in 0..600 {
        if t == 0 || t == 325 {
            let (h, c) = link::pair();
            host.link(Line::new(h, Conditions::none()));
            peers.push(Client::new(Line::new(c, Conditions::none())));
        }
        if t == 300 {
            let snap = Snapshot::parse(&host.world().snapshot().to_text()).unwrap();
            restored = Some(Kernel::restore(&snap).unwrap());
        }
        host.frame(t, &Input::default(), |k, _| launch(k, t))
            .unwrap();
        if let Some(k) = &mut restored {
            launch(k, t).unwrap();
            k.step(Input::default());
            assert_eq!(
                k.state_hash(),
                host.world().state_hash(),
                "restored {}",
                t + 1
            );
        }
        for (i, p) in peers.iter_mut().enumerate() {
            p.frame(t, &Input::default()).unwrap();
            if let Some(frame) = p.shown() {
                let now = frame.tick as u64;
                let scene = p.world().unwrap();
                let hash = scene.frame_hash_at(&frame.bodies, now);
                assert_eq!(
                    hash,
                    host.record()[now as usize - 1].hash,
                    "guest {i} at {now}"
                );
                let stains = scene
                    .visible_effects(now)
                    .filter(|e| e.kind == EffectKind::Pigment)
                    .count();
                assert_eq!(stains, now.div_ceil(3).min(96) as usize);
                evidence[i] += 1;
            }
        }
    }
    println!("compared displayed ticks {evidence:?}");
    assert!(evidence[0] >= 580 && evidence[1] >= 255);
    net::check(&scene, host.record()).unwrap();
}
