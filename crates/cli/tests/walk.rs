//! Active walking on the same dynamic rig as the standing test. No direct
//! pose edits, hidden settle windows, handle motor or ground constraints.
#[path = "../../../scenes/walk/fixture.rs"]
mod fixture;

use fixture::*;
use judges::Watch;
use kernel::{BodyKind, BodyState, Edit, Input, Kernel};
use std::path::Path;

fn sole(body: &BodyState, anchor_y: f32) -> [f32; 2] {
    let [x, y, z, w] = body.rotation;
    [
        body.position[0] + anchor_y * 2. * (x * y - z * w),
        body.position[2] + anchor_y * 2. * (y * z + x * w),
    ]
}

// The standing test requires both soles on the floor. Here the supporting
// sole still targets zero gap, while its partner traces this arc. Measure
// both errors every tick using the same two director tolerances.
fn clearance(t: u64, spacing: f64) -> f32 {
    fn smooth(u: f64) -> f64 {
        let s = u.clamp(0., 1.);
        s * s * (3. - 2. * s)
    }
    let shift = t.min(PERIOD - t) as f64 - REST as f64;
    let a = TRANSFER_ANGLE * smooth(shift / TRANSFER as f64)
        + (ROLL - TRANSFER_ANGLE) * smooth((shift - TRANSFER as f64) / RISE as f64);
    (2. * spacing * a.sin()) as f32
}

#[test]
fn five_alternating_steps_stand_on_flat_ground_without_sliding_or_losing_the_handle() {
    let out = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../target/walk");
    let stand = store::load("../../scenes/stand.world".as_ref()).unwrap();
    let w = fixture::build(&stand, &out);
    assert_eq!(w.scene.gravity, [0., -9.81, 0.]);
    assert!(
        w.scene
            .bodies
            .iter()
            .all(|b| (b.kind == BodyKind::Static) == (b.id == 1))
    );
    assert!(w.scene.joints.iter().all(|j| j.body1 != 1 && j.body2 != 1));
    let files = script::compile("../../scenes/walk/rules".as_ref(), &out.join("build")).unwrap();
    let mut rules = script::Rules::load(&files).unwrap();
    let mut k = Kernel::new(&w.scene);
    k.keep_edits();
    let mut watch = Watch::new();
    let mut heights = Watch::new();
    let anchors = [32, 33].map(|id| w.intents.iter().find(|i| i.id == id).unwrap().anchor1[1]);
    let mut low = f32::INFINITY;
    let mut up = f32::INFINITY;
    let mut handle = f32::INFINITY;
    let mut z = 0.;
    let mut prior = [true; 2];
    let mut pairs = [0; 2];
    let mut landed = Vec::new();
    let mut lifted = Vec::new();
    let mut support_gap = 0_f32;
    let mut drift = 0_f32;
    let mut contacts = 0;
    let mut prev_z = [0_f32; 2];
    let mut strides = Vec::new();
    for step in 0..STEPS {
        let air = step as usize % 2;
        let support = 1 - air;
        let mut start = None;
        let mut peak = 0_f32;
        let mut progress = 0.;
        let mut air_ticks = 0;
        for t in 1..=PERIOD {
            rules.run(&mut k, &Input::default()).unwrap();
            for edit in k.take_edits() {
                assert!(
                    edit.leaves_bodies_in_place()
                        && matches!(edit, Edit::Value(..) | Edit::Set(10..=16, _)),
                    "unexpected drive: {edit:?}"
                );
            }
            k.step(Input::default());
            assert!(k.disturbed_at().is_none());
            watch.observe(&mut k, &w);
            let bodies = k.bodies();
            let b = |id| bodies.iter().find(|b| b.id == id).unwrap();
            let torso = b(10);
            low = low.min(torso.position[1]);
            z = torso.position[2];
            let [rx, _, rz, _] = torso.rotation;
            up = up.min(1. - 2. * (rx * rx + rz * rz));
            handle = handle.min(b(17).position[1]);
            let support_id = 15 + support as u64;
            let [x0, z0] = *start.get_or_insert_with(|| sole(b(support_id), anchors[support]));
            let [x1, z1] = sole(b(support_id), anchors[support]);
            drift = drift.max((x1 - x0).hypot(z1 - z0));
            if k.touching().contains(&(1, support_id)) {
                contacts += 1;
            }
            let measures = judges::measure(&mut k, &stand);
            for (foot, subject) in [34, 35].into_iter().enumerate() {
                let mut m = measures
                    .iter()
                    .find(|m| m.subject == subject && m.judge == "mesh_gaps")
                    .unwrap()
                    .clone();
                let gap = m.value.unwrap();
                let goal = if foot == support {
                    support_gap = support_gap.max(gap);
                    0.
                } else {
                    peak = peak.max(gap);
                    if gap > judges::TOUCHING {
                        air_ticks += 1;
                    }
                    clearance(t, w.scene.values["hip"])
                };
                m.judge = "sole_height_error";
                m.value = Some((gap - goal).abs());
                heights.record(k.tick(), &[m]);
                let touching = gap <= judges::TOUCHING;
                let id = 15 + foot as u64;
                if touching && prior[foot] && k.tick() > 1 {
                    pairs[foot] += 1;
                }
                if !touching && prior[foot] {
                    lifted.push((id, k.tick()));
                }
                if touching && !prior[foot] {
                    landed.push((id, k.tick()));
                }
                prior[foot] = touching;
                if t == PERIOD {
                    let end = sole(b(id), anchors[foot])[1];
                    if foot == air {
                        progress = end - prev_z[foot];
                    }
                    prev_z[foot] = end;
                }
            }
        }
        println!(
            "step {} foot {}: clearance {peak:.5} m, airborne {air_ticks} ticks, sole forward {progress:.5} m, torso z {z:.5} m",
            step + 1,
            15 + air
        );
        strides.push((peak, air_ticks, progress));
    }
    println!("lifted {lifted:?}\nlanded {landed:?}");
    println!(
        "minimum torso y {low:.5}, up {up:.5}, handle y {handle:.5}, support gap {support_gap:.6} m, stance drift {drift:.6} m, support contacts {contacts}/{}",
        k.tick()
    );
    let mut checks = watch.verdicts();
    checks.extend(heights.verdicts());
    for v in &checks {
        println!("{v}");
    }
    println!("ok tick {} hash {:016x}", k.tick(), k.state_hash());
    let expected = [15, 16, 15, 16, 15];
    assert_eq!(lifted.iter().map(|p| p.0).collect::<Vec<_>>(), expected);
    assert_eq!(landed.iter().map(|p| p.0).collect::<Vec<_>>(), expected);
    assert!(lifted.iter().zip(&landed).all(|(a, b)| a.1 < b.1));
    assert!(
        strides
            .iter()
            .all(|&(gap, ticks, advance)| gap > 0.03 && ticks >= SWING && advance > 0.04)
    );
    assert!(up > 0.98 && low > 1.10 && handle > 1.0 && z > 0.18);
    assert!(support_gap < 0.001 && drift < 0.005);
    assert_eq!(contacts, k.tick());
    assert_eq!(k.structure().values["landed"], STEPS as f64);
    assert_eq!(checks.len(), 13);
    for v in checks {
        assert!(v.pass, "{v}");
        assert_eq!(v.ticks, k.tick());
        if v.judge == "foot_sliding" {
            assert_eq!(v.measured, pairs[(v.subject - 32) as usize]);
            assert!(v.measured > 2 * PERIOD);
        } else {
            assert_eq!(v.measured, k.tick());
        }
    }
}
