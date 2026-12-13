//! Opt-in physical constraints from the approved intents. Only the director
//! can request a drive. A judge's tolerance never sets a solver parameter.

use crate::{Intent, IntentKind};
use kernel::{Result, Scene, SceneJoint, SceneJointKind};

pub(crate) fn install(scene: &mut Scene, intents: &[Intent]) -> Result<()> {
    for intent in intents {
        let Some(id) = intent.drive else { continue };
        if intent.kind != IntentKind::Hold {
            return Err(format!("intent {}: only a hold can drive a joint", intent.id).into());
        }
        scene.joints.push(SceneJoint {
            id,
            body1: intent.body1,
            body2: intent.body2,
            anchor1: intent.anchor1,
            anchor2: intent.anchor2,
            motor: None,
            ball_motor: None,
            kind: SceneJointKind::Distance { limits: [0., 0.] },
        });
    }
    Ok(())
}
