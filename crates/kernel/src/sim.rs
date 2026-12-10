//! The windowless world and its tick loop.

use crate::{
    BodyKind, Edit, Fnv64, Input, Result, Scene, SceneBody, SceneJoint, SceneJointKind, Shape,
    Snapshot,
};
use avian3d::{dynamics::solver::islands::WakeBody, prelude::*};
use bevy::{
    app::App,
    ecs::{
        schedule::{ScheduleLabel, SingleThreadedExecutor},
        system::Command,
    },
    prelude::*,
    tasks::{ComputeTaskPool, TaskPoolBuilder},
};
use core::time::Duration;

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
    /// The world as it was at the start of the current epoch.
    epoch_start: Scene,
    /// Inputs applied since the start of the current epoch, in tick order.
    epoch_inputs: Vec<Input>,
    /// Edits made since the start of the current epoch, in order, each with
    /// the number of `epoch_inputs` applied before it.
    epoch_edits: Vec<(usize, Edit)>,
    /// What the world is made of now: `epoch_start` with `epoch_edits` applied.
    /// Kept so that an edit can be checked without going through them all
    /// again. Position, rotation and velocities in it are not those of the
    /// running world.
    structure: Scene,
    /// The tick at which the world was last built cold or given an edit that
    /// can move bodies. For some ticks after it the solver is not settled.
    disturbed: Option<u64>,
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
            epoch_edits: Vec::new(),
            structure: scene.clone(),
            disturbed: None,
        }
    }

    /// A new world built from the position, rotation and velocities of every
    /// body of this one, at the same tick: a new timeline. It is cheap and it
    /// is not exact: what the solver keeps between ticks is lost, so the
    /// fork differs from this world from the next tick on (decision 0002).
    /// The fork has no history: a snapshot of it starts here.
    pub fn cold_fork(&mut self) -> Kernel {
        let mut k = Self::with_epoch_ticks(&self.capture(), self.epoch_ticks);
        k.tick = self.tick;
        k.disturbed = Some(self.tick);
        k
    }

    /// The tick at which this world was last built from body state alone (a
    /// cold fork, an epoch, a restore of either) or given an edit other than
    /// of velocities. `None` if never since tick 0.
    pub fn disturbed_at(&self) -> Option<u64> {
        self.disturbed
    }

    /// A value from which [`Kernel::restore`] builds a world equal to this one.
    pub fn snapshot(&self) -> Snapshot {
        Snapshot {
            epoch_ticks: self.epoch_ticks,
            tick: self.tick - self.epoch_inputs.len() as u64,
            replay: self.epoch_inputs.clone(),
            edits: self.epoch_edits.clone(),
            scene: self.epoch_start.clone(),
        }
    }

    /// Builds the world a snapshot describes: the world at the start of its
    /// epoch, taken through the inputs and edits recorded since.
    pub fn restore(snapshot: &Snapshot) -> Result<Self> {
        let mut k = Self::with_epoch_ticks(&snapshot.scene, snapshot.epoch_ticks);
        k.tick = snapshot.tick;
        // A snapshot that does not start at tick 0 starts at a cold build.
        k.disturbed = (snapshot.tick > 0).then_some(snapshot.tick);
        let mut edits = snapshot.edits.iter().peekable();
        for i in 0..=snapshot.replay.len() {
            while let Some((_, e)) = edits.next_if(|(at, _)| *at == i) {
                k.apply(std::slice::from_ref(e))?;
            }
            if let Some(&input) = snapshot.replay.get(i) {
                k.step(input);
            }
        }
        Ok(k)
    }

    /// Applies edits to the running world as one transaction: all of them, or
    /// none if any is not valid. They take effect in the next step.
    pub fn apply(&mut self, edits: &[Edit]) -> Result<()> {
        let mut scene = self.structure.clone();
        for e in edits {
            scene.apply(e)?;
        }
        scene.validate()?;
        self.structure = scene;
        let world = self.app.world_mut();
        for e in edits {
            apply_edit(world, e);
        }
        // An edit that moves or reshapes a body, changes a joint or changes
        // gravity can disturb bodies it does not name: a sleeping arm must
        // follow the fixed bar it is tied to. Such an edit wakes every body.
        // An edit of velocities alone does not; what that body then hits,
        // Avian wakes itself.
        let velocities_only = |e: &Edit| {
            matches!(e, Edit::Set(_, p) if p.kind.is_none()
                && p.shape.is_none()
                && p.position.is_none()
                && p.rotation.is_none())
        };
        if !edits.iter().all(velocities_only) {
            let mut positions = world.query::<(Entity, &mut Position)>();
            let mut all = Vec::new();
            for (e, mut position) in positions.iter_mut(world) {
                position.set_changed();
                all.push(e);
            }
            for e in all {
                wake(world, e);
            }
            self.disturbed = Some(self.tick);
        }
        world.flush();
        let at = self.epoch_inputs.len();
        self.epoch_edits
            .extend(edits.iter().map(|e| (at, e.clone())));
        Ok(())
    }

    /// The world as a scene: what [`build_app`] needs to build it again.
    fn capture(&mut self) -> Scene {
        let mut scene = self.structure.clone();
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
        self.structure = scene.clone();
        self.disturbed = Some(self.tick);
        self.epoch_start = scene;
        self.epoch_inputs.clear();
        self.epoch_edits.clear();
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
    for b in &scene.bodies {
        spawn_body(world, b);
    }
    for j in &scene.joints {
        spawn_joint(world, j);
    }
    world.flush();
    app
}

fn collider(shape: Shape) -> Collider {
    match shape {
        Shape::Box([x, y, z]) => Collider::cuboid(x, y, z),
        Shape::Ball(r) => Collider::sphere(r),
    }
}

fn rigid_body(kind: BodyKind) -> RigidBody {
    match kind {
        BodyKind::Static => RigidBody::Static,
        BodyKind::Dynamic => RigidBody::Dynamic,
    }
}

fn spawn_body(world: &mut World, b: &SceneBody) {
    let mut e = world.spawn((
        StableId(b.id),
        rigid_body(b.kind),
        collider(b.shape),
        Position(Vec3::from_array(b.position)),
        Rotation(Quat::from_array(b.rotation)),
        LinearVelocity(Vec3::from_array(b.linear_velocity)),
        AngularVelocity(Vec3::from_array(b.angular_velocity)),
    ));
    if let Some(scale) = b.driven {
        // A driven body never sleeps, so an input always has an effect.
        e.insert((InputDriven { scale }, SleepingDisabled));
    }
}

/// The entity that carries a stable ID. Found by search each time, so no
/// `Entity` value is ever kept.
fn entity_of(world: &mut World, id: u64) -> Option<Entity> {
    let mut q = world.query::<(Entity, &StableId)>();
    q.iter(world).find(|(_, s)| s.0 == id).map(|(e, _)| e)
}

fn spawn_joint(world: &mut World, j: &SceneJoint) {
    let e1 = entity_of(world, j.body1).expect("joint body exists");
    let e2 = entity_of(world, j.body2).expect("joint body exists");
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

/// Wakes a body and the bodies that rest on it, if they sleep. A body that
/// is in no island yet (it was added since the last step) is awake already.
fn wake(world: &mut World, body: Entity) {
    let _ = WakeBody(body).apply(world);
}

/// Changes the running world. The edit was checked against the scene first,
/// so every ID it names is there.
fn apply_edit(world: &mut World, edit: &Edit) {
    match edit {
        Edit::Gravity(g) => world.resource_mut::<Gravity>().0 = Vec3::from_array(*g),
        Edit::Body(b) => spawn_body(world, b),
        Edit::Set(id, p) => {
            let e = entity_of(world, *id).expect("edited body exists");
            let mut e = world.entity_mut(e);
            if let Some(k) = p.kind {
                e.insert(rigid_body(k));
            }
            if let Some(s) = p.shape {
                // Avian reuses the contacts of two bodies that have not moved,
                // whatever their shapes are now. Taking the collider off first
                // drops those contacts, so the new shape is used at once.
                e.remove::<Collider>();
                e.insert(collider(s));
            }
            if let Some(v) = p.position {
                e.insert(Position(Vec3::from_array(v)));
            }
            if let Some(v) = p.rotation {
                e.insert(Rotation(Quat::from_array(v)));
            }
            if let Some(v) = p.linear_velocity {
                e.insert(LinearVelocity(Vec3::from_array(v)));
            }
            if let Some(v) = p.angular_velocity {
                e.insert(AngularVelocity(Vec3::from_array(v)));
            }
            match p.driven {
                Some(Some(scale)) => {
                    e.insert((InputDriven { scale }, SleepingDisabled));
                }
                Some(None) => {
                    e.remove::<(InputDriven, SleepingDisabled)>();
                }
                None => {}
            }
            // An edit of any value must wake a sleeping body, so the change
            // takes effect in the next step. Avian wakes a body whose position
            // is marked changed, but only late in a step, after the solver has
            // run: the body would keep its place for one tick. So it is woken
            // here, now.
            e.get_mut::<Position>()
                .expect("a body has a position")
                .set_changed();
            let e = e.id();
            wake(world, e);
        }
        Edit::Joint(j) => {
            if let Some(old) = entity_of(world, j.id) {
                world.despawn(old);
            }
            spawn_joint(world, j);
        }
        Edit::Remove(id) => {
            let e = entity_of(world, *id).expect("removed entity exists");
            world.despawn(e);
        }
    }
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

    /// What the world is made of now: gravity, shapes, joints, and which
    /// bodies there are. Position, rotation and velocities in it are not those
    /// of the running world; [`Kernel::bodies`] has those.
    pub fn structure(&self) -> &Scene {
        &self.structure
    }

    /// The distance between the surfaces of two bodies, in metres. 0 if they
    /// touch or overlap. `None` if either ID is not a body.
    pub fn gap(&mut self, a: u64, b: u64) -> Option<f32> {
        let world = self.app.world_mut();
        let (a, b) = (entity_of(world, a)?, entity_of(world, b)?);
        let mut q = world.query::<(&Collider, &Position, &Rotation)>();
        let (c1, p1, r1) = q.get(world, a).ok()?;
        let (c2, p2, r2) = q.get(world, b).ok()?;
        avian3d::collision::collider::contact_query::distance(c1, p1.0, *r1, c2, p2.0, *r2).ok()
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
