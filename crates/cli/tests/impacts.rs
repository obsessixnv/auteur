//! Material contacts enter the existing transactional edit and sound paths.
use kernel::{Edit, Effect, EffectKind, Input, Kernel, Scene, Snapshot};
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
