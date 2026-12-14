use super::*;
use std::path::Path;

fn actor() -> World {
    crate::load(Path::new("../../scenes/body/signal/game.world")).unwrap()
}

fn perform(world: &World, commands: &str) -> Result<Timeline> {
    Timeline::parse_for(
        &format!("timeline 1\n{commands}\ntimeline.complete"),
        &world.scene,
        &world.sounds,
        || panic!("unexpected subtitles"),
        Some(world),
    )
}

#[test]
fn the_same_motors_receive_the_clip_at_twenty_other_speeds_and_after_seek() {
    let w = actor();
    let mut random = 57334_u32;
    for _ in 0..20 {
        random = random.wrapping_mul(1664525).wrapping_add(1013904223);
        let start = u64::from(random) + 1;
        let half = 2 + u64::from(random % 202);
        let mid = start + half;
        let last = mid + half;
        let track = perform(&w, &format!("clip {start} {} 3 10 point", last + 1)).unwrap();
        let other = Input::parse("3:forward 2:stage_clip_jump").unwrap();
        let mut input = other.clone();
        let goal = |inputs: &Input| inputs.value(3, "stage_motor_63_angle");
        for t in [last, mid, start, mid, last, start, mid] {
            input.merge(
                &Input::parse("3:stage_motor_54=1 3:stage_motor_63_angle=666 3:stage_clip_jump")
                    .unwrap(),
            );
            track.apply(t, &mut input);
            assert_eq!(input.value(3, "stage_clip_age"), (t - start) as i32);
            assert!(input.held(3, "stage_clip_point") && input.held(3, "stage_clip"));
            assert!(input.held(3, "forward") && input.held(2, "stage_clip_jump"));
            assert!(!input.held(3, "stage_clip_jump") && !input.held(3, "stage_motor_54"));
            assert_eq!(input.value(3, "stage_motor_63"), 1);
            // The first and last samples have a real zero shoulder request.
            assert_eq!(goal(&input), if t == mid { -1_600_000 } else { 0 });
            assert_eq!(
                input.value(3, "stage_motor_64_angle"),
                if t == mid { -25_000 } else { -230_000 }
            );
            assert_eq!(Input::parse(&input.to_text()).unwrap(), input);
        }
        track.apply(last + 1, &mut input);
        assert_eq!(input, other);
        track.apply(mid, &mut input);
        track.apply(start - 1, &mut input);
        assert_eq!(input, other);
    }
}

#[test]
fn two_adjacent_clips_share_a_skeleton_and_bound_tracks_survive_world_drop() {
    let timeline = perform(&actor(), "clip 3 5 1 10 sit\nclip 5 7 2 10 wave").unwrap();
    let mut input = Input::default();
    timeline.apply(4, &mut input);
    let at = |name: &str| input.value(1, name);
    assert_eq!(at("stage_motor_51_angle"), 1_490_000);
    assert_eq!(at("stage_motor_50"), 2);
    assert_eq!(at("stage_motor_50_y"), 0);
    assert_eq!(at("stage_motor_60_x"), at("stage_motor_50_x"));
    let angle = 2. * (at("stage_motor_50_x") as f64).atan2(at("stage_motor_50_w") as f64);
    assert!((angle + 1.66).abs() < 2e-6);
    timeline.apply(5, &mut input);
    assert_eq!(input.of(1), Input::default().of(1));
    assert!(input.held(2, "stage_clip_wave"));
    assert_eq!(input.value(2, "stage_motor_64_angle"), -230_000);
    assert!(!input.held(2, "stage_motor_50"));
    timeline.apply(7, &mut input);
    assert!(input.is_empty());
}

#[test]
fn a_clip_cannot_use_an_unknown_actor_or_ambiguously_target_a_single_rig() {
    let world = actor();
    for (cue, reason) in [
        ("clip 3 4 1 10 wave", "duration"),
        ("clip 0 2147483649 1 10 wave", "duration"),
        ("clip 0 5 0 10 wave", "player"),
        ("clip 1 6 1 10 wave\nclip 5 7 1 10 point", "clip overlaps"),
        (
            "clip 1 6 1 10 wave\nclip 5 7 2 10 point",
            "body 10 overlaps",
        ),
        ("clip 0 4 2 chest wave", "chest ID"),
        ("clip 0 4 2 11 wave", "skin on body 11"),
        ("clip 0 4 2 10 age", "reserved"),
        ("clip 0 4 2 10 shrug", "no clip shrug"),
    ] {
        let message = perform(&world, cue).unwrap_err().to_string();
        assert!(message.contains(reason), "{cue} produced {message}");
    }
    let missing = Timeline::parse(
        "timeline 1\nclip 1 4 1 10 point\ntimeline.complete",
        &world.scene,
        &world.sounds,
        || unreachable!(),
    )
    .unwrap_err()
    .to_string();
    assert!(missing.contains("needs a world"), "{missing}");
}

#[test]
fn reject_illegal_keyframes_before_the_first_tick() {
    let mut w = actor();
    let id = w.scene.joints.iter().position(|j| j.id == 63).unwrap();
    for (axis, limits, why) in [
        ([0., 0., 1.], [-2.85, 1.3], "outside the hinge axis"),
        ([1., 0., 0.], [-1.2, 1.3], "outside -1.2"),
    ] {
        w.scene.joints[id].kind = SceneJointKind::Revolute { axis, limits };
        // Two ticks sample the endpoints. Still reject a bad middle key.
        let error = perform(&w, "clip 0 2 1 10 point").unwrap_err().to_string();
        assert!(error.contains(why), "{error}");
    }
    w.scene.joints[id].motor = None;
    let missing = perform(&w, "clip 0 2 1 10 point").unwrap_err().to_string();
    assert!(missing.contains("motor on joint 63"), "{missing}");
    w.scene.joints.remove(id);
    let error = perform(&w, "clip 0 2 1 10 point").unwrap_err().to_string();
    assert!(error.contains("joint from 10 to 33"), "{error}");
}

#[test]
fn rounding_does_not_request_motion_outside_the_hard_stops() {
    for k in 1..=20 {
        let h = k as f32 * 0.01 + 0.000_000_7;
        let [lo, hi] = micro_limits([-h, h]).unwrap();
        assert!(((lo as f64 / UNITS) as f32) >= -h);
        assert!(((hi as f64 / UNITS) as f32) <= h);
        assert_eq!(hi, k * 10000);
        assert_eq!(lo, -hi);
    }
    assert!(micro_limits([0.100_000_2, 0.100_000_4]).is_err());
    assert_eq!(micro_limits([-2.85, 1.30]).unwrap(), [-2850000, 1300000]);
}
