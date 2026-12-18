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

/// Our own identifier on every simulated entity. A Bevy `Entity` handle
/// is local to the operation using it, never saved, hashed or compared.
#[derive(Component, Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct StableId(pub u64);

/// Marks a body moved by the input log. Each tick its linear velocity changes by
/// `input * scale` metres per second, where the input is the actions `x`, `y`
/// and `z` of one player.
#[derive(Component, Clone, Copy, Debug)]
struct InputDriven {
    scale: f32,
    player: u32,
}

#[derive(Component)]
pub(super) struct LoadStream(u32);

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

#[path = "batch.rs"]
mod batch;
#[path = "contact_meter.rs"]
mod contact_meter;
#[path = "rolling.rs"]
mod rolling;
#[path = "surfaces.rs"]
pub(crate) mod surfaces;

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
    /// The input of the last step, so that it can be seen which actions
    /// began or ended in the next.
    last_input: Input,
    /// The input of the step before the current epoch began.
    epoch_last: Input,
    /// Every edit applied since it was last taken, if they are kept.
    kept_edits: Option<Vec<Edit>>,
}

/// A local save point for trial runs and undoing failed commands.
/// The replay file alone cannot distinguish a cold fork at tick zero
/// from an undisturbed start. Keep the exact settling clock here.
pub struct Checkpoint {
    history: Snapshot,
    disturbed: Option<u64>,
    kept_edits: Option<Vec<Edit>>,
}

impl Checkpoint {
    pub fn restore(&self) -> Result<Kernel> {
        let mut game = Kernel::restore(&self.history)?;
        game.disturbed = self.disturbed;
        game.kept_edits = self.kept_edits.clone();
        Ok(game)
    }
}

// A snapshot stores individual edits, without transaction boundaries.
// Replaying a moving set one body at a time used to clone and validate
// the entire scene and wake every body for every part of the set. Pure
// pose edits on distinct bodies leave constraints and membership alone.
// Group sorted runs only, retaining the original order and tick. Never
// let an overwritten or structural edit hide an invalid intermediate state.
fn pose_id(edit: &Edit) -> Option<u64> {
    let Edit::Set(id, patch) = edit else {
        return None;
    };
    let pose = crate::BodyPatch {
        position: patch.position,
        rotation: patch.rotation,
        ..Default::default()
    };
    (pose == *patch && !pose.is_empty()).then_some(*id)
}

fn same_pose_run(a: &(usize, Edit), b: &(usize, Edit)) -> bool {
    a.0 == b.0 && matches!((pose_id(&a.1), pose_id(&b.1)), (Some(x), Some(y)) if x < y)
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
            last_input: Input::default(),
            epoch_last: Input::default(),
            kept_edits: None,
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
        k.last_input = self.last_input.clone();
        k.epoch_last = self.last_input.clone();
        k
    }

    /// From now on, keeps every edit that is applied until
    /// [`Kernel::take_edits`] takes it. For a host that tells others what
    /// changed in its world.
    pub fn keep_edits(&mut self) {
        self.kept_edits.get_or_insert_with(Vec::new);
    }

    /// The edits applied since the last call, in order.
    pub fn take_edits(&mut self) -> Vec<Edit> {
        self.kept_edits
            .as_mut()
            .map(std::mem::take)
            .unwrap_or_default()
    }

    /// The world as it is now, as a scene: what it is made of, and where
    /// every body is and how fast it goes.
    pub fn world(&mut self) -> Scene {
        self.capture()
    }

    /// The input of the last step. Empty before the first.
    pub fn last_input(&self) -> &Input {
        &self.last_input
    }

    /// The tick at which this world was last built from body state alone (a
    /// cold fork, an epoch, a restore of either) or given an edit other than
    /// of velocities. `None` if never since tick 0.
    pub fn disturbed_at(&self) -> Option<u64> {
        self.disturbed
    }

    /// Keep replay history and the session's additional bookkeeping.
    pub fn checkpoint(&self) -> Checkpoint {
        Checkpoint {
            history: self.snapshot(),
            disturbed: self.disturbed,
            kept_edits: self.kept_edits.clone(),
        }
    }

    /// A value from which [`Kernel::restore`] replays the simulation.
    pub fn snapshot(&self) -> Snapshot {
        Snapshot {
            epoch_ticks: self.epoch_ticks,
            tick: self.tick - self.epoch_inputs.len() as u64,
            last: self.epoch_last.clone(),
            replay: self.epoch_inputs.clone(),
            edits: self.epoch_edits.clone(),
            scene: self.epoch_start.clone(),
        }
    }

    /// Consume the world and move its replay history into a snapshot.
    /// The simulation app is still destroyed on the calling thread.
    pub fn into_snapshot(self) -> Snapshot {
        Snapshot {
            epoch_ticks: self.epoch_ticks,
            tick: self.tick - self.epoch_inputs.len() as u64,
            last: self.epoch_last,
            replay: self.epoch_inputs,
            edits: self.epoch_edits,
            scene: self.epoch_start,
        }
    }

    /// Builds the world a snapshot describes: the world at the start of its
    /// epoch, taken through the inputs and edits recorded since.
    pub fn restore(snapshot: &Snapshot) -> Result<Self> {
        let mut k = Self::with_epoch_ticks(&snapshot.scene, snapshot.epoch_ticks);
        k.tick = snapshot.tick;
        k.last_input = snapshot.last.clone();
        k.epoch_last = snapshot.last.clone();
        // A snapshot that does not start at tick 0 starts at a cold build.
        k.disturbed = (snapshot.tick > 0).then_some(snapshot.tick);
        let mut edits = snapshot.edits.chunk_by(same_pose_run).peekable();
        for i in 0..=snapshot.replay.len() {
            while let Some(group) = edits.next_if(|g| g[0].0 == i) {
                if let [(_, single)] = group {
                    k.apply(std::slice::from_ref(single))?;
                } else {
                    let poses: Vec<_> = group.iter().map(|(_, e)| e.clone()).collect();
                    k.apply(&poses)?;
                }
            }
            if let Some(input) = snapshot.replay.get(i) {
                k.step(input.clone());
            }
        }
        Ok(k)
    }

    /// Applies edits to the running world as one transaction: all of them, or
    /// none if any is not valid. They take effect in the next step.
    pub fn apply(&mut self, edits: &[Edit]) -> Result<()> {
        let prior = batch::stage(&mut self.structure, self.tick, edits)?;
        let scene = &self.structure;
        // Pure poses use only the body lookup in apply_edit. The pose
        // itself comes from each patch, even for repeated IDs. Keep the
        // intermediate scene for the entire batch if any edit needs it.
        let mut after = prior.filter(|_| {
            edits.iter().any(|e| match e {
                Edit::Set(..) => pose_id(e).is_none(),
                Edit::Value(..)
                | Edit::Declare(..)
                | Edit::View(_)
                | Edit::Effect(_)
                | Edit::Control(..)
                | Edit::Outcome(_) => false,
                _ => true,
            })
        });
        let moved = !edits.iter().all(Edit::leaves_bodies_in_place);
        // A batch with no intermediate scene can only change existing
        // bodies' poses. When every body is a static prop without a
        // collider and no joints exist, there is nothing to wake. Check
        // the entire scene, including the bodies outside the batch.
        let static_poses = moved
            && after.is_none()
            && scene.joints.is_empty()
            && scene
                .bodies
                .iter()
                .all(|b| b.kind == BodyKind::Static && !b.collision);
        let world = self.app.world_mut();
        rolling::invalidate(world, edits);
        let targets = patch_targets(world, edits);
        for e in edits {
            if let Some(after) = &mut after {
                after.apply(e).expect("checked above");
            }
            apply_edit(
                world,
                e,
                after.as_ref().unwrap_or(scene),
                &targets,
                static_poses,
            );
        }
        if moved && !static_poses {
            crate::motor::configure(world, scene);
            crate::joint_inertia::configure(world, scene);
        }
        if let Some(kept) = &mut self.kept_edits {
            kept.extend(edits.iter().cloned());
        }
        // An edit that moves or reshapes a body, changes a joint or changes
        // gravity can disturb bodies it does not name: a sleeping arm must
        // follow the fixed bar it is tied to. Such an edit wakes every body.
        // An edit of velocities alone does not; what that body then hits,
        // Avian wakes itself.
        if moved && !static_poses {
            let mut positions = world.query::<(Entity, &mut Position)>();
            let mut all = Vec::new();
            for (e, mut position) in positions.iter_mut(world) {
                position.set_changed();
                all.push(e);
            }
            for e in all {
                wake(world, e);
            }
        }
        if moved {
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
        let mut next = build_app(&scene);
        contact_meter::transfer(&mut self.app, &mut next);
        self.app = next;
        self.structure = scene.clone();
        self.disturbed = Some(self.tick);
        self.epoch_start = scene;
        self.epoch_last = self.last_input.clone();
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
    scene.contacts.configure(app.world_mut());
    app.insert_resource(scene.impacts);
    crate::joint_inertia::configure(app.world_mut(), scene);
    crate::motor::add_systems(&mut app);
    crate::ball_motor::install(&mut app);
    crate::sleep::install(&mut app);
    rolling::install(&mut app);
    app.add_systems(
        SimTick,
        crate::ball_motor::reset.before(PhysicsSystems::First),
    );
    crate::motor::configure(app.world_mut(), scene);
    app.insert_resource(Gravity(Vec3::from_array(scene.gravity)));
    app.insert_resource(SubstepCount(scene.substeps.count()));
    // Optimise the collider tree on the simulation thread, not in a task.
    app.world_mut()
        .resource_mut::<ColliderTreeOptimization>()
        .use_compute_task = false;
    app.add_systems(SimTick, apply_input.before(PhysicsSystems::First));
    app.add_systems(
        SimTick,
        crate::impact::predict
            .after(apply_input)
            .before(PhysicsSystems::First),
    );
    app.add_systems(
        PhysicsSchedule,
        crate::impact::anticipate
            .after(PhysicsStepSystems::BroadPhase)
            .before(PhysicsStepSystems::NarrowPhase),
    );
    app.add_systems(
        SimTick,
        crate::impact::rolling.before(PhysicsSystems::First),
    );
    // Forces reads the computed inverse mass immediately, including tick 0.
    app.add_systems(
        SimTick,
        apply_loads
            .after(PhysicsSystems::Prepare)
            .before(PhysicsSystems::StepSimulation),
    );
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
        Shape::Capsule { radius, length } => Collider::capsule(radius, length),
    }
}

fn rigid_body(kind: BodyKind) -> RigidBody {
    match kind {
        BodyKind::Static => RigidBody::Static,
        BodyKind::Dynamic => RigidBody::Dynamic,
    }
}

fn spawn_body(world: &mut World, b: &SceneBody) {
    let pose = (
        Position(Vec3::from_array(b.position)),
        Rotation(Quat::from_array(b.rotation)),
        LinearVelocity(Vec3::from_array(b.linear_velocity)),
        AngularVelocity(Vec3::from_array(b.angular_velocity)),
    );
    let mut e = if b.collision {
        world.spawn((StableId(b.id), rigid_body(b.kind), collider(b.shape), pose))
    } else {
        world.spawn((StableId(b.id), rigid_body(b.kind), pose))
    };
    if let Some(mass) = b.mass {
        e.insert(Mass(mass));
    }
    if let Some(stream) = b.load {
        e.insert(LoadStream(stream));
    }
    if let Some(scale) = b.driven {
        // A driven body never sleeps, so an input always has an effect.
        let player = b.player;
        e.insert((InputDriven { scale, player }, SleepingDisabled));
    }
}

/// Resolve body handles once for a large transaction that cannot replace
/// entities. The scratch list has the same stable-ID order as scene bodies.
/// Small batches cost less to scan directly. A removal and recreation can
/// give the same ID a new handle halfway through a transaction.
fn patch_targets(world: &mut World, edits: &[Edit]) -> Vec<(u64, Entity)> {
    const MIN_PATCHES: usize = 64;
    if edits.len() < MIN_PATCHES {
        return Vec::new();
    }
    let mut patches = 0;
    for edit in edits {
        match edit {
            Edit::Body(_) | Edit::Joint(_) | Edit::Remove(_) => return Vec::new(),
            Edit::Set(..) => patches += 1,
            _ => {}
        }
    }
    if patches < MIN_PATCHES {
        return Vec::new();
    }
    let mut query = world.query_filtered::<(Entity, &StableId), With<RigidBody>>();
    let mut targets: Vec<_> = query
        .iter(world)
        .map(|(entity, id)| (id.0, entity))
        .collect();
    targets.sort_unstable_by_key(|row| row.0);
    targets
}

/// Resolve a stable ID against the world as it is now.
fn entity_of(world: &mut World, id: u64) -> Option<Entity> {
    let mut q = world.query::<(Entity, &StableId)>();
    q.iter(world).find(|(_, s)| s.0 == id).map(|(e, _)| e)
}

fn spawn_joint(world: &mut World, j: &SceneJoint) {
    let e1 = entity_of(world, j.body1).expect("joint body exists");
    let e2 = entity_of(world, j.body2).expect("joint body exists");
    let (a1, a2) = (Vec3::from_array(j.anchor1), Vec3::from_array(j.anchor2));
    let dt = TICK.as_secs_f32() / world.resource::<SubstepCount>().0 as f32;
    let mut e = world.spawn((StableId(j.id), JointCollisionDisabled));
    if let Some(m) = j.ball_motor {
        e.insert((crate::ball_motor::Peak::default(), m));
    }
    match j.kind {
        SceneJointKind::Revolute { axis, limits } => {
            let mut hinge = RevoluteJoint::new(e1, e2)
                .with_local_anchor1(a1)
                .with_local_anchor2(a2)
                .with_hinge_axis(Vec3::from_array(axis))
                .with_angle_limits(limits[0], limits[1]);
            if let Some(m) = j.motor {
                hinge.motor = m.servo(dt);
                e.insert((JointForces::new(), m));
            }
            e.insert(hinge)
        }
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
fn apply_edit(
    world: &mut World,
    edit: &Edit,
    scene: &Scene,
    targets: &[(u64, Entity)],
    static_poses: bool,
) {
    match edit {
        Edit::Gravity(g) => world.resource_mut::<Gravity>().0 = Vec3::from_array(*g),
        Edit::Contacts(mode) => mode.configure(world),
        Edit::JointInertia(_) => {} // Recompute eligible links after the transaction.
        Edit::Impacts(mode) => world.insert_resource(*mode),
        Edit::Substeps(n) => {
            world.resource_mut::<SubstepCount>().0 = n.count();
            for joint in &scene.joints {
                if let Some(m) = joint.motor {
                    let e = entity_of(world, joint.id).unwrap();
                    world.get_mut::<RevoluteJoint>(e).unwrap().motor =
                        m.servo(TICK.as_secs_f32() / n.count() as f32);
                }
            }
        }
        Edit::BallMotor(id, target, rate) => {
            let e = entity_of(world, *id).unwrap();
            let joint = world.get::<SphericalJoint>(e).unwrap();
            let bodies = [joint.body1, joint.body2];
            let mut m = world.get_mut::<crate::BallMotor>(e).unwrap();
            m.target = *target;
            m.rate = *rate;
            for body in bodies {
                if world.get::<Sleeping>(body).is_some() {
                    wake(world, body);
                }
            }
        }
        Edit::Motor(id, angle, speed) => {
            let e = entity_of(world, *id).unwrap();
            let hinge = world.get::<RevoluteJoint>(e).unwrap();
            let bodies = [hinge.body1, hinge.body2];
            let mut m = world.get_mut::<crate::Motor>(e).unwrap();
            m.angle = *angle;
            m.speed = *speed;
            for body in bodies {
                if world.get::<Sleeping>(body).is_some() {
                    wake(world, body);
                }
            }
        }
        Edit::Body(b) => spawn_body(world, b),
        Edit::Set(id, p) => {
            // The body as the edit leaves it.
            let at = scene
                .bodies
                .binary_search_by_key(id, |body| body.id)
                .expect("edited body exists");
            let made = &scene.bodies[at];
            let e = match targets.get(at) {
                Some((owner, entity)) if owner == id => *entity,
                _ => entity_of(world, *id).expect("edited body exists"),
            };
            let mut e = world.entity_mut(e);
            if let Some(k) = p.kind {
                e.insert(rigid_body(k));
            }
            if p.shape.is_some() || p.collision.is_some() {
                // Avian reuses the contacts of two bodies that have not moved,
                // whatever their shapes are now. Taking the collider off first
                // drops those contacts, so the new shape is used at once.
                e.remove::<Collider>();
                if made.collision {
                    e.insert(collider(made.shape));
                }
            }
            // The transform is given the same place and turn. Before the
            // first step of a world, Avian takes a body's position from its
            // transform: an edit of the position alone would be lost there.
            if let Some(v) = p.position {
                if static_poses {
                    e.get_mut::<Position>().expect("a body has a position").0 = Vec3::from_array(v);
                } else {
                    e.insert(Position(Vec3::from_array(v)));
                }
                if let Some(mut transform) = e.get_mut::<Transform>() {
                    transform.translation = Vec3::from_array(v);
                }
            }
            if let Some(v) = p.rotation {
                if static_poses {
                    e.get_mut::<Rotation>().expect("a body has a rotation").0 = Quat::from_array(v);
                } else {
                    e.insert(Rotation(Quat::from_array(v)));
                }
                if let Some(mut transform) = e.get_mut::<Transform>() {
                    transform.rotation = Quat::from_array(v);
                }
            }
            if let Some(v) = p.linear_velocity {
                e.insert(LinearVelocity(Vec3::from_array(v)));
            }
            if let Some(v) = p.angular_velocity {
                e.insert(AngularVelocity(Vec3::from_array(v)));
            }
            if p.mass.flatten().is_some() || p.load.flatten().is_some() {
                crate::sleep::start_measuring(&mut e);
            }
            if let Some(mass) = p.mass {
                if let Some(m) = mass {
                    e.insert(Mass(m));
                } else {
                    e.remove::<(Mass, SpeculativeCcd)>();
                }
            }
            if let Some(load) = p.load {
                if let Some(n) = load {
                    e.insert(LoadStream(n));
                } else {
                    e.remove::<LoadStream>();
                }
            }
            match p.driven {
                Some(Some(scale)) => {
                    let player = made.player;
                    e.insert((InputDriven { scale, player }, SleepingDisabled));
                }
                Some(None) => {
                    e.remove::<(InputDriven, SleepingDisabled)>();
                }
                None => {}
            }
            if let (Some(player), Some(mut driven)) = (p.player, e.get_mut::<InputDriven>()) {
                driven.player = player;
            }
            // An edit of any value must wake a sleeping body, so the change
            // takes effect in the next step. Avian wakes a body whose position
            // is marked changed, but only late in a step, after the solver has
            // run: the body would keep its place for one tick. So it is woken
            // here, now.
            e.get_mut::<Position>()
                .expect("a body has a position")
                .set_changed();
            if !static_poses {
                let e = e.id();
                wake(world, e);
            }
        }
        Edit::Joint(j) => {
            if let Some(old) = entity_of(world, j.id) {
                world.despawn(old);
            }
            spawn_joint(world, j);
        }
        Edit::Remove(id) => {
            // A view is not in the simulated world.
            if let Some(e) = entity_of(world, *id) {
                world.despawn(e);
            }
        }
        // State that is not simulated: it is in the kernel's scene only.
        Edit::Value(..)
        | Edit::Declare(..)
        | Edit::View(_)
        | Edit::Effect(_)
        | Edit::Control(..)
        | Edit::Outcome(_) => {}
    }
}

impl Kernel {
    /// Torque in N m on the last tick, by joint ID. Hinge drives report
    /// the tick mean. Ball drives report the peak over all substeps.
    pub fn motor_torques(&mut self) -> Vec<(u64, f32)> {
        let w = self.app.world_mut();
        let mut q = w.query::<(&StableId, &JointForces)>();
        let mut readings: Vec<_> = q.iter(w).map(|(id, f)| (id.0, f.motor_force())).collect();
        let mut peaks = w.query::<(&StableId, &crate::ball_motor::Peak)>();
        readings.extend(peaks.iter(w).map(|(id, peak)| (id.0, peak.0)));
        readings.sort_by_key(|r| r.0);
        readings
    }

    /// The number of steps run since tick 0.
    pub fn tick(&self) -> u64 {
        self.tick
    }

    /// Advances the world by one tick, applying `input` during it.
    pub fn step(&mut self, input: Input) {
        let world = self.app.world_mut();
        // A sleeping island otherwise enters the solver only on the next
        // tick. Even a single non-zero load sample must act immediately.
        if input
            .iter()
            .any(|(_, key, _)| matches!(key, "force_x" | "force_y" | "force_z"))
        {
            let sleepers: Vec<_> = world
                .query_filtered::<(Entity, &LoadStream), With<Sleeping>>()
                .iter(world)
                .filter(|(_, s)| {
                    ["force_x", "force_y", "force_z"]
                        .iter()
                        .any(|key| input.held(s.0, key))
                })
                .map(|(e, _)| e)
                .collect();
            for entity in sleepers {
                wake(world, entity);
            }
        }
        world.resource_mut::<CurrentInput>().0 = input.clone();
        world.resource_mut::<Time>().advance_by(TICK);
        world.run_schedule(SimTick);
        // Keeps Bevy's change ticks from overflowing on long runs.
        world.check_change_ticks();
        world.clear_trackers();
        self.tick += 1;
        self.structure.expire_effects(self.tick);
        self.last_input = input.clone();
        self.epoch_inputs.push(input);
        if self.epoch_ticks != 0 && self.tick.is_multiple_of(self.epoch_ticks) {
            self.start_epoch();
        }
    }

    /// Read the diagnostics Avian has already recorded for the last tick.
    /// No clock or profiling work is added to the simulation schedule.
    pub fn system_times(&self) -> Vec<(&'static str, Duration)> {
        use avian3d::{
            collider_tree::ColliderTreeDiagnostics, collision::CollisionDiagnostics,
            diagnostics::PhysicsDiagnostics, dynamics::solver::SolverDiagnostics,
            spatial_query::SpatialQueryDiagnostics,
        };
        let world = self.app.world();
        fn add<T: PhysicsDiagnostics>(world: &World, out: &mut Vec<(&'static str, Duration)>) {
            if let Some(stats) = world.get_resource::<T>() {
                out.extend(
                    stats
                        .timer_paths()
                        .into_iter()
                        .map(|(path, d)| (path.as_str(), d)),
                );
            }
        }
        let mut out = Vec::new();
        add::<ColliderTreeDiagnostics>(world, &mut out);
        add::<CollisionDiagnostics>(world, &mut out);
        add::<SolverDiagnostics>(world, &mut out);
        add::<SpatialQueryDiagnostics>(world, &mut out);
        out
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
    /// touch or overlap. `None` if either ID has no collider.
    pub fn gap(&mut self, a: u64, b: u64) -> Option<f32> {
        let world = self.app.world_mut();
        let (a, b) = (entity_of(world, a)?, entity_of(world, b)?);
        let mut q = world.query::<(&Collider, &Position, &Rotation)>();
        let (c1, p1, r1) = q.get(world, a).ok()?;
        let (c2, p2, r2) = q.get(world, b).ok()?;
        avian3d::collision::collider::contact_query::distance(c1, p1.0, *r1, c2, p2.0, *r2).ok()
    }

    /// The pairs of bodies that touch: those the physics found a contact
    /// between in the last step. Each pair has the smaller ID first, and the
    /// pairs are in order. Empty before the first step of a world.
    pub fn touching(&mut self) -> Vec<(u64, u64)> {
        let world = self.app.world_mut();
        let graph = world.resource::<ContactGraph>();
        let pairs: Vec<(Entity, Entity)> = (graph.iter_active_touching())
            .chain(graph.iter_sleeping_touching())
            .filter_map(|p| Some((p.body1?, p.body2?)))
            .collect();
        let mut ids = world.query::<&StableId>();
        let mut out: Vec<(u64, u64)> = pairs
            .into_iter()
            .filter_map(|(a, b)| {
                let (a, b) = (ids.get(world, a).ok()?.0, ids.get(world, b).ok()?.0);
                Some((a.min(b), a.max(b)))
            })
            .collect();
        out.sort_unstable();
        out.dedup();
        out
    }

    /// Hash of the world at this tick: position, rotation, linear and angular
    /// velocity of every body, raw float bits, in stable-ID order; then the
    /// named values and the outcome, if the world has any. Views are not in
    /// it: they do not change what is simulated.
    pub fn state_hash(&mut self) -> u64 {
        let bodies = self.bodies();
        self.structure.frame_hash_at(&bodies, self.tick)
    }
}

impl Scene {
    /// Hash the bodies actually shown, in stable ID order, with this
    /// scene's values, effects, controls and outcome. No step or prediction.
    pub fn frame_hash(&self, bodies: &[BodyState]) -> u64 {
        self.hash_with_effects(bodies, self.effects.iter())
    }

    /// Select visible launches when a guest has read ahead or an edit
    /// has arrived before the current simulation step.
    pub fn frame_hash_at(&self, bodies: &[BodyState], tick: u64) -> u64 {
        self.hash_with_effects(
            bodies,
            self.effects.iter().filter(|e| e.age(tick).is_some()),
        )
    }

    fn hash_with_effects<'a>(
        &self,
        bodies: &[BodyState],
        effects: impl Iterator<Item = &'a crate::Effect>,
    ) -> u64 {
        let mut h = Fnv64::new();
        for b in bodies {
            h.write_u64(b.id);
            h.write_f32s(&b.position);
            h.write_f32s(&b.rotation);
            h.write_f32s(&b.linear_velocity);
            h.write_f32s(&b.angular_velocity);
        }
        // A world with no values and no outcome hashes as it did before
        // there were any (M1).
        for (name, value) in &self.values {
            h.write(name.as_bytes());
            h.write_u64(value.to_bits());
        }
        for effect in effects {
            h.write(effect.line().as_bytes());
            h.write(b"\n");
        }
        for (name, control) in &self.controls {
            h.write(control.line(name).as_bytes());
            h.write(b"\n");
        }
        if let Some(outcome) = &self.outcome {
            h.write(outcome.result.as_bytes());
            h.write_u64(outcome.score.to_bits());
        }
        h.finish()
    }
}

fn apply_input(input: Res<CurrentInput>, mut driven: Query<(&InputDriven, &mut LinearVelocity)>) {
    if input.0.is_empty() {
        return;
    }
    for (d, mut vel) in &mut driven {
        let [x, y, z] = input.0.axes(d.player);
        // A player who holds none of the three does not touch the body.
        if (x, y, z) == (0, 0, 0) {
            continue;
        }
        vel.0 += Vec3::new(x as f32, y as f32, z as f32) * d.scale;
    }
}

// An external load is applied at the centre of mass throughout the tick.
// A zero or missing sample makes no contribution, including after release.
fn apply_loads(input: Res<CurrentInput>, mut loads: Query<(&LoadStream, Forces)>) {
    if input.0.is_empty() {
        return;
    }
    for (stream, mut forces) in &mut loads {
        let load = ["force_x", "force_y", "force_z"].map(|a| input.0.value(stream.0, a) as f32);
        if load != [0.; 3] {
            forces.apply_force(Vec3::from_array(load));
        }
    }
}
