//! The windowless world and its tick loop.

use crate::{BodyKind, Fnv64, Input, Scene, SceneJointKind, Shape, Snapshot};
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
    epoch_ticks: u64,
    /// The world as it was at the start of the current epoch. Shapes, joints and
    /// gravity never change during a run and are only ever read from here.
    epoch_start: Scene,
    /// Inputs applied since the start of the current epoch, in tick order.
    epoch_inputs: Vec<Input>,
}

impl Kernel {
    /// Builds a world at tick 0 from a scene. The world is never rebuilt, so a
    /// snapshot of it holds the scene and every input since tick 0.
    pub fn new(scene: &Scene) -> Self {
        Self::with_epoch_ticks(scene, 0)
    }

    /// Like [`Kernel::new`], but at every tick that is a multiple of
    /// `epoch_ticks` the world is thrown away and built again from the values a
    /// snapshot holds. A snapshot then holds at most `epoch_ticks` inputs, at
    /// the cost described in docs/decisions/0002. `0` means never.
    pub fn with_epoch_ticks(scene: &Scene, epoch_ticks: u64) -> Self {
        Self {
            app: build_app(scene),
            tick: 0,
            epoch_ticks,
            epoch_start: scene.clone(),
            epoch_inputs: Vec::new(),
        }
    }

    /// A value from which [`Kernel::restore`] builds a world equal to this one.
    pub fn snapshot(&self) -> Snapshot {
        Snapshot {
            epoch_ticks: self.epoch_ticks,
            tick: self.tick - self.epoch_inputs.len() as u64,
            replay: self.epoch_inputs.clone(),
            scene: self.epoch_start.clone(),
        }
    }

    /// Builds the world a snapshot describes: the world at the start of its
    /// epoch, stepped through the inputs recorded since.
    pub fn restore(snapshot: &Snapshot) -> Self {
        let mut k = Self::with_epoch_ticks(&snapshot.scene, snapshot.epoch_ticks);
        k.tick = snapshot.tick;
        for &input in &snapshot.replay {
            k.step(input);
        }
        k
    }

    /// The world as a scene: what [`build_app`] needs to build it again.
    fn capture(&mut self) -> Scene {
        let mut scene = self.epoch_start.clone();
        let states = self.bodies();
        assert_eq!(states.len(), scene.bodies.len());
        for (b, s) in scene.bodies.iter_mut().zip(states) {
            assert_eq!(b.id, s.id);
            b.position = s.position;
            b.rotation = s.rotation;
            b.linear_velocity = s.linear_velocity;
            b.angular_velocity = s.angular_velocity;
        }
        scene
    }

    /// Ends the epoch: throws the world away and builds it again from the
    /// values a snapshot holds. See docs/decisions/0002.
    fn start_epoch(&mut self) {
        let scene = self.capture();
        self.app = build_app(&scene);
        self.epoch_start = scene;
        self.epoch_inputs.clear();
    }
}

/// Builds a fresh world from a scene. Entities are spawned in stable-ID order.
fn build_app(scene: &Scene) -> App {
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
            Rotation(Quat::from_array(b.rotation)),
            LinearVelocity(Vec3::from_array(b.linear_velocity)),
            AngularVelocity(Vec3::from_array(b.angular_velocity)),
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
    app
}

impl Kernel {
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
        self.epoch_inputs.push(input);
        if self.epoch_ticks != 0 && self.tick.is_multiple_of(self.epoch_ticks) {
            self.start_epoch();
        }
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
