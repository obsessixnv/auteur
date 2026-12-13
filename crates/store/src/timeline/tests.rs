use super::*;

fn scene() -> Scene {
    Scene {
        views: vec![
            View {
                id: 1,
                position: [0., 0., 8.],
                target: [0.; 3],
                fov: 42.,
            },
            View {
                id: 2,
                position: [8., 4., 0.],
                target: [4., 2., -4.],
                fov: 74.,
            },
            View {
                id: 3,
                position: [0., 0., -8.],
                target: [0.; 3],
                fov: 60.,
            },
        ],
        ..Scene::default()
    }
}

fn sounds() -> Sounds {
    crate::load(Path::new("../../scenes/sound/game.world"))
        .unwrap()
        .sounds
}

fn read(records: &str) -> Result<Timeline> {
    Timeline::parse(
        &format!("timeline 1\n{records}\ntimeline.complete"),
        &scene(),
        &sounds(),
        || parse_strings("a First\nb Second"),
    )
}

#[test]
fn cameras_ease_hold_cut_and_release_on_exact_ticks() {
    let scene = scene();
    let timeline = read("release 18\nmove 4 12 1 2\ncut 2 3\ncut 15 1").unwrap();
    let view = |t| timeline.view(t, &scene).unwrap();
    for (t, id) in [
        (0, None),
        (1, None),
        (2, Some(3usize)),
        (3, Some(3)),
        (4, Some(1)),
        (12, Some(2)),
        (14, Some(2)),
        (15, Some(1)),
        (17, Some(1)),
        (18, None),
        (u64::MAX, None),
    ] {
        assert_eq!(
            view(t),
            id.map(|id| scene.views[id - 1].clone()),
            "tick {t}"
        );
    }
    // At 1/4 of the duration the cubic easing curve has covered 5/32.
    for (t, s) in [(6, 5. / 32.), (8, 0.5), (10, 27. / 32.)] {
        assert_eq!(
            view(t).unwrap(),
            View {
                id: 1,
                position: [8. * s, 4. * s, 8. - 8. * s],
                target: [4. * s, 2. * s, -4. * s],
                fov: 42. + 32. * s,
            }
        );
    }
    let adjacent = read("cut 5 3\nmove 0 2 2 1\nmove 2 5 1 2").unwrap();
    assert_eq!(adjacent.view(2, &scene).unwrap().unwrap(), scene.views[0]);
    assert_eq!(adjacent.view(5, &scene).unwrap().unwrap(), scene.views[2]);
}

#[test]
fn camera_reads_live_views_and_rejects_missing_or_degenerate_paths() {
    let mut scene = scene();
    for command in ["move 0 8 1 3", "move 0 1 1 3"] {
        assert!(
            read(command)
                .unwrap_err()
                .to_string()
                .contains("same point")
        );
    }
    // The target and eye meet off-centre, between sampled frames.
    scene.views[2].position[2] = -16.;
    let text = "timeline 1\nmove 0 3 1 3\ntimeline.complete";
    assert!(Timeline::parse(text, &scene, &Sounds::new(), || unreachable!()).is_err());
    // A one-unit-in-the-last-place separation can vanish at the midpoint
    // when the eye and target round to the same even mantissa.
    let mut large = scene.clone();
    large.views[0].position[2] = 16_777_218.;
    large.views[0].target[2] = 16_777_220.;
    large.views[2].position[2] = 16_777_220.;
    large.views[2].target[2] = 16_777_222.;
    assert!(Timeline::parse(text, &large, &Sounds::new(), || unreachable!()).is_err());
    let timeline = read("move 0 8 1 2").unwrap();
    scene.views[1].position[0] = 12.;
    assert_eq!(timeline.view(4, &scene).unwrap().unwrap().position[0], 6.);
    scene.views[1].position = [0., 0., -8.];
    scene.views[1].target = [0.; 3];
    assert!(timeline.view(4, &scene).is_err());
    scene.views[1].fov = 180.;
    assert!(timeline.view(8, &scene).is_err());
    scene.views[1].fov = 40.;
    scene.views[1].position[0] = f32::NAN;
    assert!(timeline.view(8, &scene).is_err());
    scene.views.remove(1);
    assert!(timeline.view(4, &scene).is_err());
    assert!(timeline.view(8, &scene).is_err());
}

#[test]
fn subtitle_and_sound_boundaries_are_independent() {
    let timeline = Timeline::load(
        Path::new("src/timeline/tests/cabin.timeline"),
        &scene(),
        &sounds(),
    )
    .unwrap();
    assert!(!timeline.has_intents());
    assert_eq!(timeline.sounds(0).collect::<Vec<_>>(), ["low", "high"]);
    for t in 1..9 {
        assert_eq!(timeline.sounds(t).count(), 0);
    }
    assert_eq!(timeline.sounds(9).collect::<Vec<_>>(), ["high"]);
    assert_eq!(timeline.sounds(10).count(), 0);
    for (tick, text) in [
        None,
        Some("Cabin #2!"),
        Some("Cabin #2!"),
        Some("Cabin #2!"),
        Some("We've arrived."),
        Some("We've arrived."),
        None,
    ]
    .into_iter()
    .enumerate()
    {
        assert_eq!(timeline.subtitle(tick as u64), text);
    }
    let mut input = Input::parse("1:stage_walk").unwrap();
    timeline.apply(5, &mut input);
    assert_eq!(input.value(1, "stage_walk"), 1);
}

#[test]
fn actions_combine_without_leaking_into_other_players_or_gaps() {
    let timeline = read(
        "gesture 6 8 1 nod\nwalk_to 3 7 1 -0.0005 0.00049\nlook_at 4 6 1 -2.5004 0 3.0005\n\
         gesture 2 6 1 wave\nlook_at 2 5 2 0 2 3\nwalk_to 4 5 2 0 0\ngesture 4 5 2 wave",
    )
    .unwrap();
    assert!(timeline.has_intents());
    let ordinary = Input::parse("1:jump 2:stagecoach 3:stage_gesture_nod 3:x=-4").unwrap();
    let mut input = ordinary.clone();
    input.merge(&Input::parse("1:stage_walk_z=99 1:stage_gesture_yell 2:stage_look_x=13").unwrap());
    timeline.apply(4, &mut input);
    let mut combined = ordinary.clone();
    combined.merge(
        &Input::parse(
            "1:stage_walk 1:stage_walk_x=-1 1:stage_look 1:stage_look_x=-2500 1:stage_look_z=3001 \
         1:stage_gesture_wave 1:stage_gesture_age=2 2:stage_look 2:stage_look_y=2000 \
         2:stage_look_z=3000 2:stage_walk 2:stage_gesture_wave",
        )
        .unwrap(),
    );
    assert_eq!(input, combined);
    assert_eq!(Input::parse(&input.to_text()).unwrap(), combined);
    timeline.apply(4, &mut input);
    assert_eq!(input, combined);
    timeline.apply(6, &mut input);
    assert!(input.held(1, "stage_gesture_nod"));
    assert!(!input.held(1, "stage_gesture_wave"));
    assert_eq!(input.value(1, "stage_gesture_age"), 0);
    assert!(!input.held(1, "stage_look"));
    assert_eq!(input.of(2), ordinary.of(2));
    timeline.apply(7, &mut input);
    assert_eq!(input.value(1, "stage_gesture_age"), 1);
    assert!(!input.held(1, "stage_walk"));
    timeline.apply(8, &mut input);
    assert_eq!(input, ordinary);
    timeline.apply(4, &mut input);
    assert_eq!(input, combined);
    timeline.apply(1, &mut input);
    assert_eq!(input, ordinary);
}

#[test]
fn malformed_or_incomplete_takes_never_become_playable() {
    let scene = scene();
    let sounds = sounds();
    let parse = |text| Timeline::parse(text, &scene, &sounds, || unreachable!());
    for (text, line, why) in [
        ("", 1, "timeline 1"),
        ("# note\n\ntimeline 2", 3, "timeline 1"),
        ("cut 0 1\ntimeline.complete", 1, "timeline 1"),
        ("timeline 1\n# no commands\ntimeline.complete", 3, "empty"),
        ("timeline 1\ncut 0 1\n", 3, "timeline.complete"),
        (
            "timeline 1\ncut 0 1\ntimeline.complete\nrelease 8",
            4,
            "after",
        ),
        (
            "timeline 1\ncut 0 1\ntimeline.complete\ntimeline.complete",
            4,
            "after",
        ),
        ("timeline 1\n# note\n\ncut 0 1 # inline", 4, "malformed"),
        ("timeline 1\ntimeline 1\ntimeline.complete", 2, "malformed"),
    ] {
        let error = parse(text).unwrap_err().to_string();
        assert!(
            error.contains(&format!("line {line}:")) && error.contains(why),
            "{error}"
        );
    }
    // The string bank isn't read at all for a sound-only take.
    parse("\n  # A take\r\n timeline\t1\r\n sound 2  low\r\n timeline.complete  ").unwrap();
    let missing = Timeline::parse(
        "timeline 1\nsubtitle 3 4 line\ntimeline.complete",
        &scene,
        &sounds,
        || Err("missing .strings".into()),
    )
    .unwrap_err()
    .to_string();
    assert!(missing.contains("line 2: missing .strings"), "{missing}");
}

#[test]
fn invalid_cues_identify_their_line_and_cause() {
    for (record, why) in [
        ("pose 0 1 2", "malformed"),
        ("cut 1", "malformed"),
        ("cut -1 1", "tick"),
        ("release 18446744073709551616", "tick"),
        ("cut 0 hidden", "view ID"),
        ("cut 0 99", "unknown view"),
        ("move 1 4 99 2", "unknown view"),
        ("move 1 4 1 99", "unknown view"),
        ("move 2 1 1 2", "end tick"),
        ("subtitle 1 1 a", "end tick"),
        ("subtitle 1 2 never", "unknown subtitle"),
        ("subtitle 1 2 1a", "invalid subtitle"),
        ("sound 3 door", "unknown sound"),
        ("gesture 1 1 1 nod", "end tick"),
        ("gesture 0 2147483649 1 nod", "overflow"),
        ("gesture 1 5 1 age", "reserved"),
        ("gesture 1 5 1 not-a-name", "gesture name"),
        ("gesture 1 5 4294967296 wave", "player"),
        ("walk_to 1 2 0 1 2", "player"),
        ("look_at 0 1 -1 1 2 3", "player"),
        ("walk_to 4 3 1 1 2", "end tick"),
        ("look_at 2 2 1 1 2 3", "end tick"),
        ("look_at 2 3 1 inf 0 3", "finite"),
        ("look_at 2 3 1 1 NaN 3", "finite"),
        ("look_at 2 3 1 1 3 -inf", "finite"),
        ("walk_to 1 2 1 1e400 0", "finite"),
        ("walk_to 1 2 1 x 0", "coordinate"),
        ("walk_to 1 2 1 -2147483.649 0", "millimetres"),
        ("walk_to 1 2 1 0 2147483.648", "millimetres"),
    ] {
        let error = read(record).unwrap_err().to_string();
        assert!(
            error.contains("line 2:") && error.contains(why),
            "{record}: {error}"
        );
    }
}

#[test]
fn reject_collisions_in_either_file_order() {
    for (a, b) in [
        ("cut 2 1", "cut 2 1"),
        ("cut 2 1", "release 2"),
        ("move 2 8 1 2", "cut 2 1"),
        ("move 2 8 1 2", "release 7"),
        ("move 2 8 1 2", "move 3 4 2 1"),
        ("move 2 8 1 2", "move 7 9 2 1"),
        ("subtitle 1 3 a", "subtitle 2 4 b"),
        ("walk_to 0 2 2 0 0", "walk_to 1 5 2 9 1"),
        ("look_at 5 9 1 0 0 0", "look_at 7 9 1 1 2 3"),
        ("gesture 0 3 2 wave", "gesture 1 3 2 nod"),
    ] {
        for records in [format!("{a}\n{b}"), format!("{b}\n{a}")] {
            let error = read(&records).unwrap_err().to_string();
            assert!(
                error.contains("line 2") && error.contains("line 3") && error.contains("overlaps"),
                "{records}: {error}"
            );
        }
    }
    let error = read("sound 3 high\nsound 3 low\nsound 3 high")
        .unwrap_err()
        .to_string();
    assert!(error.contains("line 4: duplicate sound"), "{error}");
}

#[test]
fn strings_preserve_printable_text_and_limit_the_display_width() {
    let text = "  # comment\r\n\n  greeting\t \"Hello  there!\" #1  \r\n";
    assert_eq!(
        parse_strings(text).unwrap()["greeting"],
        "\"Hello  there!\" #1"
    );
    for c in b'!'..=b'~' {
        let value = char::from(c).to_string().repeat(88);
        assert_eq!(
            parse_strings(&format!("key {value}")).unwrap()["key"],
            value
        );
    }
    for invalid in [
        "hello ",
        "hello twice",
        "3bad key",
        "b café",
        "c text\tgap",
        "d \0",
    ] {
        let text = format!("# bank\nhello Welcome\n{invalid}");
        let error = parse_strings(&text).unwrap_err().to_string();
        assert!(error.contains("line 3:"), "{error}");
    }
    let too_long = format!("long {}", "a".repeat(89));
    assert!(
        parse_strings(&too_long)
            .unwrap_err()
            .to_string()
            .contains("88")
    );
}

#[test]
fn numerical_limits_round_trip_through_input_without_wrapping() {
    let timeline = read(
        "walk_to 0 1 4294967295 -2147483.648 2147483.647\n\
         gesture 0 2147483648 1 nod\n\
         move 18446744073709551613 18446744073709551615 1 2",
    )
    .unwrap();
    let mut input = Input::default();
    timeline.apply(0, &mut input);
    assert_eq!(input.value(u32::MAX, "stage_walk_x"), i32::MIN);
    assert_eq!(input.value(u32::MAX, "stage_walk_z"), i32::MAX);
    timeline.apply(i32::MAX as u64, &mut input);
    assert_eq!(input.value(1, "stage_gesture_age"), i32::MAX);
    timeline.apply(i32::MAX as u64 + 1, &mut input);
    assert!(input.is_empty());
    let scene = scene();
    assert_eq!(
        timeline.view(u64::MAX - 1, &scene).unwrap().unwrap().fov,
        58.
    );
    assert_eq!(
        timeline.view(u64::MAX, &scene).unwrap().unwrap(),
        scene.views[1]
    );
}

#[test]
fn twenty_takes_match_their_marks_in_continuous_and_shuffled_playback() {
    let scene = scene();
    let mut samples = 0;
    for seed in 52121u32..=52140 {
        let mut state = seed;
        let mut draw = |bound: u64| {
            state = state.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
            u64::from(state >> 8) % bound
        };
        let cut = draw(12);
        let start = cut + 1 + draw(16);
        let duration = 4 + draw(55);
        let end = start + duration;
        let wave = start + draw(duration);
        let release = end + 1 + draw(12);
        let player = 1 + draw(4) as u32;
        let x = draw(8001) as i32 - 4000;
        let metres = f64::from(x) / 1000.;
        let mut records = [
            format!("cut {cut} 3"),
            format!("move {start} {end} 1 2"),
            format!("release {release}"),
            format!("subtitle {cut} {wave} a"),
            format!("subtitle {wave} {end} b"),
            format!("sound {start} high"),
            format!("sound {end} low"),
            format!("walk_to {cut} {wave} {player} {metres} -0.5"),
            format!("look_at {start} {end} {player} 0 1.5 {metres}"),
            format!("gesture {wave} {release} {player} wave"),
        ];
        let ordered = read(&records.join("\n")).unwrap();
        for i in (1..records.len()).rev() {
            records.swap(i, draw(i as u64 + 1) as usize);
        }
        let shuffled = read(&records.join("\n")).unwrap();
        let mut seeks: Vec<u64> = (0..=release + 1).collect();
        for i in (1..seeks.len()).rev() {
            seeks.swap(i, draw(i as u64 + 1) as usize);
        }
        let mut input = Input::xyz(1, 0, -4);
        for (timeline, ticks) in [(&ordered, (0..=release + 1).collect()), (&shuffled, seeks)] {
            for tick in ticks {
                let at = format!("seed {seed}, tick {tick}");
                let mut expected = Input::xyz(1, 0, -4);
                let subtitle = if (cut..wave).contains(&tick) {
                    expected.hold(player, "stage_walk", 1);
                    expected.hold(player, "stage_walk_x", x);
                    expected.hold(player, "stage_walk_z", -500);
                    Some("First")
                } else if (wave..end).contains(&tick) {
                    Some("Second")
                } else {
                    None
                };
                if (start..end).contains(&tick) {
                    expected.hold(player, "stage_look", 1);
                    expected.hold(player, "stage_look_y", 1500);
                    expected.hold(player, "stage_look_z", x);
                }
                if (wave..release).contains(&tick) {
                    expected.hold(player, "stage_gesture_wave", 1);
                    expected.hold(player, "stage_gesture_age", (tick - wave) as i32);
                }
                timeline.apply(tick, &mut input);
                assert_eq!(input, expected, "{at}");
                assert_eq!(timeline.subtitle(tick), subtitle, "{at}");
                let sounds = [(start, "high"), (end, "low")]
                    .into_iter()
                    .filter_map(|(t, name)| (tick == t).then_some(name));
                assert!(timeline.sounds(tick).eq(sounds), "{at}");
                let view = timeline.view(tick, &scene).unwrap();
                if (start..end).contains(&tick) {
                    let view = view.unwrap();
                    // Evaluate the cubic with integral coefficients before
                    // division. Bound the largest f32 measurement to 0.00001.
                    let n = tick - start;
                    let s = (n * n * (3 * duration - 2 * n)) as f64 / duration.pow(3) as f64;
                    let actual = [
                        view.position[0],
                        view.position[1],
                        view.position[2],
                        view.target[0],
                        view.target[1],
                        view.target[2],
                        view.fov,
                    ];
                    let wanted = [
                        8. * s,
                        4. * s,
                        8. - 8. * s,
                        4. * s,
                        2. * s,
                        -4. * s,
                        42. + 32. * s,
                    ];
                    assert_eq!(view.id, 1, "{at}");
                    for (a, b) in actual.into_iter().zip(wanted) {
                        assert!((f64::from(a) - b).abs() <= 1e-5, "{at}: {a} versus {b}");
                    }
                } else if (cut..start).contains(&tick) {
                    assert_eq!(view.as_ref(), Some(&scene.views[2]), "{at}");
                } else if (end..release).contains(&tick) {
                    assert_eq!(view.as_ref(), Some(&scene.views[1]), "{at}");
                } else {
                    assert_eq!(view, None, "{at}");
                }
                samples += 1;
            }
        }
    }
    println!("20 of 20 timelines matched all marks across {samples} tick queries");
}
