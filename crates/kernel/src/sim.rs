//! The windowless world and its tick loop.

use crate::{BodyKind, Fnv64, Input, Scene, SceneJointKind, Shape};
use avian3d::prelude::*;
use bevy::{
    app::App,
    ecs::schedule::{ScheduleLabel, SingleThreadedExecutor},
    prelude::*,
    tasks::{ComputeTaskPool, TaskPoolBuilder},
};
use core::time::Duration;
use std::collections::BTreeMap;

pub const TICKS_PER_SECOND: u32 = 60;

/// Length of one tick. Chosen once, in nanoseconds, so no float division decides it.
const TICK: Duration = Duration::from_nanos(1_000_000_000 / TICKS_PER_SECOND as u64);

/// Our own identifier on every simulated entity. Bevy `Entity` values are never
/// stored, hashed or compared.
#[derive(Component, Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct StableId(pub u64);

/// Marks a body moved by the input log. Each tick its linear velocity changes by
/// `input * scale` metres per second.
#[derive(Component, Clone, Copy, Debug)]
struct InputDriven {
    scale: f32,
}

/// The input record for the step being run.
#[derive(Resource, Default)]
struct CurrentInput(Input);

/// The one schedule that advances the simulation. It runs only from [`Kernel::step`].
#[derive(ScheduleLabel, Clone, Debug, PartialEq, Eq, Hash)]
struct SimTick;

/// State of one body, as it goes into the state hash.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct BodyState {
    pub id: u64,
    pub position: [f32; 3],
    pub rotation: [f32; 4],
    pub linear_velocity: [f32; 3],
    pub angular_velocity: [f32; 3],
}

pub struct Kernel {
    app: App,
    tick: u64,
}

impl Kernel {
    /// Builds a world from a scene. Entities are spawned in stable-ID order.
    pub fn new(scene: &Scene) -> Self {
        // Avian asks for the global compute pool. One thread, on every machine,
        // so no result can depend on the core count.
        ComputeTaskPool::get_or_init(|| TaskPoolBuilder::new().num_threads(1).build());

        let mut app = App::new();
        app.init_resource::<Time>()
            .init_resource::<CurrentInput>()
            .init_schedule(SimTick);
        app.edit_schedule(SimTick, |s| {
            s.set_executor(SingleThreadedExecutor::new());
        });
        app.add_plugins(
            PhysicsPlugins::new(SimTick)
                .build()
                // Interpolation is for rendering and reads real-time clocks.
                .disable::<PhysicsInterpolationPlugin>(),
        );
        app.insert_resource(Gravity(Vec3::from_array(scene.gravity)));
        // Optimise the collider tree on the simulation thread, not in a task.
        app.world_mut()
            .resource_mut::<ColliderTreeOptimization>()
            .use_compute_task = false;
        app.add_systems(SimTick, apply_input.before(PhysicsSystems::First));
        app.finish();
        app.cleanup();

        let world = app.world_mut();
        let mut entities = BTreeMap::new();
        for b in &scene.bodies {
            let collider = match b.shape {
                Shape::Box([x, y, z]) => Collider::cuboid(x, y, z),
                Shape::Ball(r) => Collider::sphere(r),
            };
            let body = match b.kind {
                BodyKind::Static => RigidBody::Static,
                BodyKind::Dynamic => RigidBody::Dynamic,
            };
            let mut e = world.spawn((
                StableId(b.id),
                body,
                collider,
                Position(Vec3::from_array(b.position)),
                Rotation(Quat::from_array(b.rotation).normalize()),
            ));
            if let Some(scale) = b.driven {
                // A driven body never sleeps, so an input always has an effect.
                e.insert((InputDriven { scale }, SleepingDisabled));
            }
            entities.insert(b.id, e.id());
        }
        for j in &scene.joints {
            let (e1, e2) = (entities[&j.body1], entities[&j.body2]);
            let (a1, a2) = (Vec3::from_array(j.anchor1), Vec3::from_array(j.anchor2));
            let mut e = world.spawn((StableId(j.id), JointCollisionDisabled));
            match j.kind {
                SceneJointKind::Revolute { axis, limits } => e.insert(
                    RevoluteJoint::new(e1, e2)
                        .with_local_anchor1(a1)
                        .with_local_anchor2(a2)
                        .with_hinge_axis(Vec3::from_array(axis))
                        .with_angle_limits(limits[0], limits[1]),
                ),
                SceneJointKind::Spherical { swing, twist } => e.insert(
                    SphericalJoint::new(e1, e2)
                        .with_local_anchor1(a1)
                        .with_local_anchor2(a2)
                        .with_swing_limits(swing[0], swing[1])
                        .with_twist_limits(twist[0], twist[1]),
                ),
                SceneJointKind::Distance { limits } => e.insert(
                    DistanceJoint::new(e1, e2)
                        .with_local_anchor1(a1)
                        .with_local_anchor2(a2)
                        .with_limits(limits[0], limits[1]),
                ),
            };
        }
        world.flush();

        Self { app, tick: 0 }
    }

    /// The number of steps run since tick 0.
    pub fn tick(&self) -> u64 {
        self.tick
    }

    /// Advances the world by one tick, applying `input` during it.
    pub fn step(&mut self, input: Input) {
        let world = self.app.world_mut();
        world.resource_mut::<CurrentInput>().0 = input;
        world.resource_mut::<Time>().advance_by(TICK);
        world.run_schedule(SimTick);
        // Keeps Bevy's change ticks from overflowing on long runs.
        world.check_change_ticks();
        world.clear_trackers();
        self.tick += 1;
    }

    /// State of every rigid body, sorted by stable ID.
    pub fn bodies(&mut self) -> Vec<BodyState> {
        let world = self.app.world_mut();
        let mut q = world.query_filtered::<(
            &StableId,
            &Position,
            &Rotation,
            &LinearVelocity,
            &AngularVelocity,
        ), With<RigidBody>>();
        let mut out: Vec<BodyState> = q
            .iter(world)
            .map(|(id, p, r, lv, av)| BodyState {
                id: id.0,
                position: p.0.to_array(),
                rotation: r.0.to_array(),
                linear_velocity: lv.0.to_array(),
                angular_velocity: av.0.to_array(),
            })
            .collect();
        out.sort_by_key(|b| b.id);
        out
    }

    /// Hash of the world at this tick: position, rotation, linear and angular
    /// velocity of every body, raw float bits, in stable-ID order.
    pub fn state_hash(&mut self) -> u64 {
        let mut h = Fnv64::new();
        for b in self.bodies() {
            h.write_u64(b.id);
            h.write_f32s(&b.position);
            h.write_f32s(&b.rotation);
            h.write_f32s(&b.linear_velocity);
            h.write_f32s(&b.angular_velocity);
        }
        h.finish()
    }
}

fn apply_input(input: Res<CurrentInput>, mut driven: Query<(&InputDriven, &mut LinearVelocity)>) {
    let i = input.0;
    if i == Input::default() {
        return;
    }
    let v = Vec3::new(i.x as f32, i.y as f32, i.z as f32);
    for (d, mut vel) in &mut driven {
        vel.0 += v * d.scale;
    }
}
