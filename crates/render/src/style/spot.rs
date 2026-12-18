//! Stationary authored light cones share the cluster lists with surface
//! lamps. Update the source and its frustum together on the first new frame.
use super::order::Lamp;
use bevy::{light::SpotLight, prelude::*};
use std::collections::BTreeMap;
use store::lighting::{Lighting, Spot};

#[derive(Default)]
pub(super) struct Spots(BTreeMap<u64, (Spot, Entity)>);

fn source(s: Spot) -> (SpotLight, Transform) {
    let origin = Vec3::from_array(s.position);
    let target = Vec3::from_array(s.target);
    let direction = (target - origin).normalize();
    let up = if direction.y.abs() > 0.999 {
        Vec3::Z
    } else {
        Vec3::Y
    };
    let [r, g, b] = s.colour;
    let light = SpotLight {
        color: Color::srgb(r, g, b),
        // Bevy 0.20.1 divides by 4π before passing intensity to the
        // shader. Specify the beam by its peak candela at full strength.
        intensity: s.candela * (4. * std::f32::consts::PI),
        range: s.range,
        radius: s.radius,
        inner_angle: s.inner.to_radians(),
        outer_angle: s.outer.to_radians(),
        shadow_maps_enabled: s.shadow_near.is_some(),
        shadow_map_near_z: s
            .shadow_near
            .unwrap_or(SpotLight::DEFAULT_SHADOW_MAP_NEAR_Z),
        ..default()
    };
    (
        light,
        Transform::from_translation(origin).looking_at(target, up),
    )
}

impl Spots {
    pub(super) fn set(&mut self, world: &mut World, look: Option<&Lighting>) {
        self.0.retain(|id, (_, entity)| {
            if look.is_some_and(|l| l.spots.contains_key(id)) {
                return true;
            }
            world.despawn(*entity);
            false
        });
        let Some(look) = look else { return };
        for (&id, &spot) in &look.spots {
            if let Some((old, entity)) = self.0.get_mut(&id) {
                if *old != spot {
                    world.entity_mut(*entity).insert(source(spot));
                    *old = spot;
                }
            } else {
                let entity = world.spawn((Lamp(id), source(spot))).id();
                self.0.insert(id, (spot, entity));
            }
        }
    }
}
