//! Stage a transaction before touching physics or either edit history.
use super::pose_id;
use crate::{Edit, Result, Scene, edit::Saved};

// Only writes to existing slots and append-only launches are reversible.
// Validation sorts all three lists. A hand-built scene in any other order
// must take the copy path even for a single value edit.
fn reversible(scene: &Scene, edits: &[Edit]) -> bool {
    scene.bodies.is_sorted_by_key(|b| b.id)
        && scene.joints.is_sorted_by_key(|j| j.id)
        && scene.views.is_sorted_by_key(|v| v.id)
        && edits.iter().all(|edit| match edit {
            Edit::Set(..) => pose_id(edit).is_some(),
            Edit::View(view) => scene.views.binary_search_by_key(&view.id, |v| v.id).is_ok(),
            Edit::Value(..) | Edit::Effect(_) => true,
            _ => false,
        })
}

fn check<'a>(
    scene: &mut Scene,
    tick: u64,
    edits: &'a [Edit],
    mut before: Option<&mut Vec<Saved<'a>>>,
) -> Result<()> {
    for edit in edits {
        if let Edit::Effect(launch) = edit {
            launch.check_tick(tick)?;
        }
        // A new stain needs its receiver through the first visible tick.
        // Immediate removal would also let a later launch reuse its slot.
        if let Edit::Remove(id) = edit
            && scene
                .effects
                .iter()
                .rev()
                .take_while(|e| e.tick == tick)
                .any(|e| e.kind == crate::EffectKind::Stain(*id))
        {
            return Err(format!("cannot remove body {id} in the tick of its stain").into());
        }
        scene.apply_recording(edit, before.as_deref_mut())?;
    }
    scene.validate()
}

/// Leave the validated scene in place. If a copy was needed, return the
/// original so the caller can reconstruct intermediate states during commit.
pub(super) fn stage(scene: &mut Scene, tick: u64, edits: &[Edit]) -> Result<Option<Scene>> {
    if !reversible(scene, edits) {
        let mut next = scene.clone();
        check(&mut next, tick, edits, None)?;
        return Ok(Some(std::mem::replace(scene, next)));
    }
    let effects = scene.effects.len();
    let mut before = Vec::with_capacity(edits.len());
    if let Err(error) = check(scene, tick, edits, Some(&mut before)) {
        scene.effects.truncate(effects);
        // Repeated writes to the same slot must unwind in reverse order.
        for slot in before.into_iter().rev() {
            match slot {
                Saved::Pose(i, p, q) => {
                    scene.bodies[i].position = p;
                    scene.bodies[i].rotation = q;
                }
                Saved::Value(name, n) => *scene.values.get_mut(name).unwrap() = n,
                Saved::View(i, v) => scene.views[i] = v,
            }
        }
        return Err(error);
    }
    Ok(None)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn edit(s: &str) -> Edit {
        Edit::parse(s, 1).unwrap()
    }

    fn scene() -> Scene {
        Scene::parse(
            "body 1 static box 1 1 1 at -0 1 0
             body 2 dynamic ball 0.25
             value n -0
             view 7 45 at 0 0 1 target 0 0 0
             view 9 60 at 0 5 1 target 0 0 0",
        )
        .unwrap()
    }

    fn writes() -> Vec<Edit> {
        [
            "set 1 at 2 3 4",
            "value n 1",
            "effect 3 sparks 0 0 0 1 0 0",
            "view 9 45 at 3 0 0 target 0 0 0",
            "set 1 rot 0 1 0 0",
            "value n 2",
            "effect 3 dust 0 2 0 0 1 0",
            "set 1 at 3 4 5",
            "view 9 42 at 4 0 0 target 0 0 0",
        ]
        .map(edit)
        .into()
    }

    #[test]
    fn sparse_stage_restores_every_slot_on_rejection() {
        let mut scene = scene();
        let launch = edit("effect 3 spray 0 0 0 1 0 0");
        for _ in 0..6 {
            scene.apply(&launch).unwrap();
        }
        let original = scene.clone();
        let mut invalid = scene.views[1].clone();
        invalid.target = invalid.position;
        for (last, message) in [
            (launch, "at most 8"),
            (edit("effect 2 spray 0 0 0 1 0 0"), "launch at 2"),
            (Edit::Value("n".into(), f64::NAN), "finite number"),
            (Edit::View(invalid), "view 9 is not valid"),
        ] {
            let mut edits = writes();
            edits.push(last);
            assert!(reversible(&scene, &edits));
            let err = stage(&mut scene, 3, &edits).unwrap_err();
            assert!(err.to_string().contains(message), "{err}");
            assert_eq!(scene, original);
            // Equality alone cannot distinguish the two zeros.
            assert_eq!(scene.to_text(), original.to_text());
        }
        assert!(stage(&mut scene, 3, &writes()).unwrap().is_none());
        let mut expected = original;
        for e in writes() {
            expected.apply(&e).unwrap();
        }
        expected.validate().unwrap();
        assert_eq!(scene, expected);
    }

    #[test]
    fn a_stain_cannot_reclaim_its_launch_slot_by_retiring_the_part_in_the_same_tick() {
        let mut scene = scene();
        let stain = edit("effect 3 stain 1 0 .5 0 0 -3 0");
        let remove = edit("remove 1");
        let original = scene.clone();
        let fail = stage(&mut scene, 3, &[stain.clone(), remove.clone()]).unwrap_err();
        assert!(fail.to_string().contains("tick of its stain"));
        assert_eq!(scene, original);
        stage(&mut scene, 3, &[stain]).unwrap();
        let before = scene.clone();
        assert!(stage(&mut scene, 3, std::slice::from_ref(&remove)).is_err());
        assert_eq!(scene, before);
        stage(&mut scene, 4, &[remove]).unwrap();
        assert!(scene.effects.is_empty());
    }

    #[test]
    fn hand_built_scenes_keep_full_validation_and_original_order_on_error() {
        let mut broken = scene();
        broken.bodies[1].collision = false;
        for unsorted in [false, true] {
            if unsorted {
                broken.views.reverse();
            }
            let original = broken.clone();
            let mut edits = writes();
            // The reversed list is untouched by this batch, but validate
            // would sort it before reporting the invalid body.
            edits.retain(|e| !matches!(e, Edit::View(_)));
            assert_eq!(!reversible(&broken, &edits), unsorted);
            let error = stage(&mut broken, 3, &edits).unwrap_err();
            assert!(
                error.to_string().contains("collision off"),
                "{error} unsorted={unsorted}"
            );
            assert_eq!(broken, original);
            assert!(stage(&mut broken, 3, &[]).is_err());
            assert_eq!(broken, original);
        }
        // An ordinary structural edit can still fix a hand-built scene.
        let prior = broken.clone();
        let old = stage(&mut broken, 3, &[edit("set 2 collision on")]).unwrap();
        assert_eq!(old, Some(prior));
        assert_eq!(broken, scene());
    }
}
