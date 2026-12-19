// Combat · version 1 for Auteur API 2, requires motion version 1.
// Inputs ask for an action. Movement and poses run before contact. Every
// sweep sees those exact poses, never a second approximation of an attack.

interface CombatVolume extends MotionCapsule {
    /** Stable body ID. Capsule endpoints are in this body's local frame. */
    body: number
    /** Optional label when one body has several parts. */
    name?: string
}
interface CombatZone extends CombatVolume {
    material: string
    damageScale?: number
}
interface CombatGuard {
    /** Total angle, in radians, centred on the defender's forward vector. */
    angle: number
    /** Optional physical guard. If given, an edge must reach it before the body. */
    surfaces?: readonly CombatZone[]
    material: string
    /** Fraction of ordinary damage that gets through an intact guard. */
    chip?: number
}
interface CombatTiming extends MotionTravel {
    /** Positive integer used in inputs and in combat state. Zero means rest. */
    id: number
    windup: number
    active: number
    recovery: number
    cost: number
    /** Fraction of normal turning speed in windup. Tracking stops at release. */
    tracking?: number
    /** Permit a specific chain at this zero-based age in recovery. */
    cancel?: {after: number; into: readonly number[]}
}
interface CombatStrike extends CombatTiming {
    kind: "strike"
    /** Only these parts can do damage. Leave an inert haft out of this list. */
    edges: readonly CombatVolume[]
    damage: number
    poise: number
    /** Effective moving mass at the edge, in kilograms. Defaults to one. */
    effectiveMass?: number
    /** Momentum delivered to the target, in N·s. */
    impulse: number
    /** Ticks of lost control after poise runs out. */
    stagger: number
    /** How much stamina a block costs. Defaults to the poise damage. */
    guardCost?: number
    /** Impact hold in ticks after the contacting picture. */
    stop?: number
}
interface CombatEvade extends CombatTiming { kind: "evade" }
interface CombatParry extends CombatTiming { kind: "parry"; stagger: number }
/** A timed, interruptible action. The project owns its effect. */
interface CombatAction extends CombatTiming { kind: "action" }
type CombatMove = CombatStrike | CombatEvade | CombatParry | CombatAction

interface CombatActor {
    /** Stable positive ID. Independent of body order and of control source. */
    id: number
    spawn: Vec3
    yaw: number
    radius: number
    height: number
    mass: number
    health: number
    poise: number
    stamina: number
    /** Speed in metres per second. Turn rate in radians per second. */
    speed: number
    turn: number
    acceleration?: number
    braking?: number
    /** Regeneration per second and time after expenditure in ticks. */
    staminaRegen?: number
    staminaDelay?: number
    poiseRegen?: number
    poiseDelay?: number
    /** Fighters on the same defined team cannot hurt one another. */
    team?: number
    hurt: readonly CombatZone[]
    guard?: CombatGuard
    moves: readonly CombatMove[]
}
interface CombatIntent {
    /** Analogue world XZ direction. Length 1 means full speed. */
    move?: Vec3
    /** World point to face. Without one, face the travel direction. */
    aim?: Vec3
    /** A pressed action ID, not a held button. */
    action?: number
    guard?: boolean
    /** Return this actor to its starting state without sweeping across the jump. */
    reset?: boolean
}
interface CombatView {
    actor: CombatActor
    /** Elapsed non-frozen steps since spawn. */
    clock: number
    position: Vec3
    yaw: number
    /** Actual travel after spacing, impulses and scenery, in m/s. */
    velocity: Vec3
    health: number
    stamina: number
    poise: number
    guard: boolean
    move?: CombatMove
    /** Zero-based age of the current move. */
    age: number
    /** End of this step, in windup [0,1], contact [1,2], recovery [2,3]. */
    phase: number
    active: boolean
    /** Remaining ticks of interruption and held impact. */
    stagger: number
    freeze: number
    /** Elapsed steps of the fall, zero when upright. */
    fallen: number
    /** Inertial rotation about the waist in world radians. */
    reaction: Vec3
    fresh: boolean
}
interface CombatContact extends MotionContact {
    /** Picture number after the tick, matching film PNGs and traces. */
    tick: number
    kind: "hit" | "block" | "parry" | "evade" | "wall"
    attacker: number
    /** The target actor ID, or zero for scenery. */
    target: number
    /** Stable IDs of the attacking and contacted bodies. */
    weapon: number
    zone: number
    edgeName: string
    zoneName: string
    move: number
    material: string
    /** Actual losses after clamping. */
    damage: number
    poise: number
    stamina: number
    /** Available kinetic energy in joules, based on the relative contact speed. */
    energy: number
    impulse: Vec3
    /** On a parry, held guard or wall, stagger applies to the attacker. */
    stagger: number
    broken: boolean
    lethal: boolean
}
interface CombatFrame extends CombatView { parts: readonly MotionPart[] }
interface CombatResult { actors: CombatFrame[]; contacts: CombatContact[] }
interface CombatObstacle {
    body: number
    material: string
    /** Tick-end pose of a kinematic collider. combatStep publishes this pose. */
    to?: MotionFrame
    /** Local vector from a moving pivot to the centre of a box. */
    offset?: Vec3
}
interface CombatPush extends MotionContact {
    target: number
    body: number
    material: string
    /** World velocity of the touching surface, in metres per second. */
    velocity: Vec3
}
interface CombatHazard {
    target: number
    point: Vec3
    impulse: Vec3
    damage: number
    poise: number
    stagger: number
    /** Optional guard expenditure, applied even if the damage is zero. */
    stamina?: number
}
/** First surface along a requested path. Zero target identifies scenery. */
interface CombatIntercept extends MotionContact {
    target: number
    zone: number
    zoneName: string
    kind: CombatContact["kind"]
    material: string
    multiplier: number
}
/** Sample the same moving surfaces as the weapon exchange. Pass actor IDs
 * to omit, for example the caster or the recipients of an earlier hit. */
type CombatCast = (path: MotionSweep, ignore?: readonly number[]) => CombatIntercept | undefined

interface CombatOptions {
    /** Solid colliders. Exclude the walkable floor from this list. */
    obstacles?: readonly CombatObstacle[]
    /** Evaluate traps and other external impacts after weapon exchanges.
     * The project chooses damage, guard policy and any repeat delay. */
    environment?: (frames: readonly CombatFrame[], pushes: readonly CombatPush[],
                   cast: CombatCast) => readonly CombatHazard[]
    /** The same surface sampler can place the root and the feet. */
    ground?: MotionGround
    /** Maximum allowed upward or downward step. */
    step?: number
    /** Keep a pressed move this many additional unfrozen ticks. */
    buffer?: number
}
type CombatControl = (self: CombatView, all: readonly CombatView[]) => CombatIntent
type CombatAnimate = (actor: CombatView) => readonly MotionPart[]

// These keys are also the source of the world declarations printed by
// combatDeclarations. Motion buffers in a rule exist for one tick only.
const combatDefaults = {
    ready: 0, clock: 0, x: 0, y: 0, z: 0, yaw: 0, vx: 0, vz: 0,
    dx: 0, dz: 0, kickx: 0, kickz: 0, rx: 0, ry: 0, rz: 0, wx: 0, wy: 0, wz: 0,
    health: 0, stamina: 0, poise: 0, rest: 0, calm: 0,
    move: 0, age: 0, guard: 0, dodge: 0, started: 0, queued: 0, expiry: 0,
    stun: 0, pause: 0, fallen: 0
}
type CombatState = typeof combatDefaults
type CombatKey = keyof CombatState
function combatPrefix(id: number): string { return "cb" + id + "_" }
function combatDeclarations(ids: readonly number[]): string {
    const lines: string[] = []
    for (const id of ids) {
        const prefix = "value." + combatPrefix(id)
        for (const key of Object.keys(combatDefaults)) lines.push(prefix + key + " 0")
        for (const target of ids) if (target !== id) lines.push(prefix + "hit" + target + " 0")
    }
    return lines.join("\n") + "\n"
}
function combatLoad(w: World, id: number): CombatState {
    const s = {...combatDefaults}, p = combatPrefix(id)
    for (const key of Object.keys(s) as CombatKey[]) s[key] = w.value(p + key)
    return s
}
function combatStore(w: World, id: number, before: CombatState, after: CombatState): void {
    const prefix = combatPrefix(id)
    for (const key of Object.keys(after) as CombatKey[]) {
        if (before[key] !== after[key]) w.set(prefix + key, after[key])
    }
}
function combatSpawn(actor: CombatActor): CombatState {
    const {x, y, z} = actor.spawn
    return {...combatDefaults, ready: 1, x, y, z, yaw: actor.yaw,
            health: actor.health, stamina: actor.stamina, poise: actor.poise}
}
function combatValidate(actor: CombatActor): void {
    const valid = (n: number) => Number.isSafeInteger(n) && n > 0
    const positive = (n: number) => Number.isFinite(n) && n > 0
    const amount = (n = 0) => Number.isFinite(n) && n >= 0
    const volume = (v: CombatVolume) => valid(v.body) && motionFinite(v.a)
        && motionFinite(v.b) && amount(v.radius)
    const zone = (v: CombatZone) => volume(v) && !!v.material && amount(v.damageScale)
    const g = actor.guard
    if (!valid(actor.id) || !motionFinite(actor.spawn) || !Number.isFinite(actor.yaw)
        || !positive(actor.radius) || !positive(actor.height) || actor.height < 2 * actor.radius
        || !positive(actor.mass) || !positive(actor.health) || !positive(actor.poise)
        || !amount(actor.stamina) || !amount(actor.speed) || !amount(actor.turn)
        || !amount(actor.acceleration) || !amount(actor.braking) || !amount(actor.staminaRegen)
        || !amount(actor.poiseRegen) || !valid((actor.staminaDelay ?? 0) + 1)
        || !valid((actor.poiseDelay ?? 0) + 1) || !actor.hurt.every(zone)
        || g && (!g.material || !amount(g.angle) || g.angle > 2 * Math.PI
            || !amount(g.chip) || (g.chip ?? 0) > 1 || g.surfaces && !g.surfaces.every(zone)))
        throw Error("Invalid combat actor " + actor.id)
    const ids = new Set<number>()
    for (const m of actor.moves) {
        if (!valid(m.id) || ids.has(m.id) || !valid(m.active) || !valid(m.windup + 1)
            || !valid(m.recovery + 1) || !amount(m.cost) || !amount(m.tracking)
            || !motionValidTravel(m)
            || (m.kind === "strike" && (!m.edges.length || !m.edges.every(volume)
                || !positive(m.effectiveMass ?? 1) || !amount(m.impulse) || !amount(m.damage)
                || !amount(m.poise) || !amount(m.guardCost) || !valid((m.stop ?? 0) + 1)))
            || (m.kind !== "evade" && m.kind !== "action" &&
                ((m.kind !== "parry" && m.kind !== "strike") || !valid(m.stagger)))) {
            throw Error("Invalid or duplicate combat move " + m.id + " on actor " + actor.id)
        }
        ids.add(m.id)
    }
    for (const move of actor.moves) if (move.cancel) {
        if (!valid(move.cancel.after + 1) || move.cancel.after >= move.recovery ||
            move.cancel.into.some(id => !ids.has(id))) throw Error("Invalid recovery chain " + move.id)
    }
}
function combatMove(actor: CombatActor, id: number): CombatMove | undefined {
    if (!id) return undefined
    const move = actor.moves.find(m => m.id === id)
    if (!move) throw Error("Missing combat move " + id + " on actor " + actor.id)
    return move
}
function combatPhase(move: CombatMove, age: number): number {
    if (age < move.windup) return (age + 1) / move.windup
    const contact = age - move.windup
    if (contact < move.active) return 1 + (contact + 1) / move.active
    return 2 + (contact + 1 - move.active) / Math.max(1, move.recovery)
}
function combatView(actor: CombatActor, state: CombatState, fresh: boolean): CombatView {
    const s = state, move = combatMove(actor, s.move)
    const active = !!move && s.age >= move.windup && s.age < move.windup + move.active
    return {actor, clock: s.clock, position: motionVec(s.x, s.y, s.z), yaw: s.yaw,
            velocity: motionVec(s.dx, 0, s.dz), health: s.health, stamina: s.stamina,
            poise: s.poise, guard: !!s.guard, move, age: s.age,
            phase: move ? combatPhase(move, s.age) : 0, active,
            stagger: s.stun, freeze: s.pause, fallen: s.fallen,
            reaction: motionVec(s.rx, s.ry, s.rz), fresh}
}
interface CombatStep {
    actor: CombatActor
    old: CombatState
    state: CombatState
    wish: CombatIntent
    fresh: boolean
    frozen: boolean
    start: Vec3
    end: Vec3
    frame: CombatFrame
}
interface CombatSolid { body: number; material: string; geometry: MotionTarget }
function combatPlan(w: World, fighter: CombatStep, buffer: number): void {
    const f = fighter, a = f.actor, s = f.state, input = f.wish
    if (input.action && s.health) {
        combatMove(a, input.action)
        s.queued = input.action
        s.expiry = buffer + 1
    }
    if (f.frozen) { --s.pause; return }
    ++s.clock
    if (!s.health) ++s.fallen
    let move = combatMove(a, s.move)
    if (move && ++s.age >= move.windup + move.active + move.recovery) {
        move = undefined
        s.move = s.age = 0
    }
    const wish = input.move ?? motionVec()
    const stick = motionVec(wish.x, 0, wish.z)
    const aim = input.aim ? motionSub(input.aim, f.start) : stick
    const heading = aim.x * aim.x + aim.z * aim.z > 1e-8 ? Math.atan2(aim.x, -aim.z) : s.yaw
    if (s.queued && !s.stun && s.health) {
        const action = combatMove(a, s.queued)!
        const chain = move?.cancel
        if ((!move || chain && s.age >= move.windup + move.active + chain.after &&
            chain.into.includes(action.id)) && action.cost <= s.stamina) {
            move = action
            s.move = move.id
            s.started = w.tick + 1
            s.age = s.queued = s.expiry = 0
            s.stamina -= move.cost
            s.rest = a.staminaDelay ?? 26
            s.dodge = motionLength(stick) > .05 ? Math.atan2(stick.x, -stick.z) : s.yaw
        }
    }
    if (s.expiry && --s.expiry === 0) s.queued = 0
    const free = !s.stun && s.health > 0
    s.guard = free && !move && a.guard && input.guard ? 1 : 0
    if (s.calm) --s.calm
    else if (free) s.poise = Math.min(a.poise, s.poise + (a.poiseRegen ?? 24) / 60)
    if (!move && free) {
        if (s.rest) --s.rest
        else s.stamina = Math.min(a.stamina, s.stamina + (a.staminaRegen ?? 22) * (s.guard ? .25 : 1) / 60)
    }
    const turn = !free ? 0 : !move ? 1 : s.age < move.windup ? (move.tracking ?? .45) : 0
    const limit = turn * a.turn / 60, diff = heading - s.yaw
    s.yaw += motionClamp(Math.atan2(Math.sin(diff), Math.cos(diff)), -limit, limit)
    s.yaw = Math.atan2(Math.sin(s.yaw), Math.cos(s.yaw))

    // Acceleration, committed motion and external impacts have separate
    // budgets. Releasing the stick cannot cancel recoil or an active lunge.
    const desired = !move && free ? motionMul(stick,
        a.speed * (s.guard ? .52 : 1) / Math.max(1, motionLength(stick))) : motionVec()
    const velocity = motionVec(s.vx, 0, s.vz), dv = motionSub(desired, velocity)
    const acceleration = motionDot(velocity, dv) < 0 ? (a.braking ?? 30) : (a.acceleration ?? 19)
    const v = motionAlong(velocity, motionUnit(dv), Math.min(motionLength(dv), acceleration / 60))
    s.vx = v.x
    s.vz = v.z
    let travel = motionMul(motionAdd(v, motionVec(s.kickx, 0, s.kickz)), 1/60)
    s.kickx *= .847
    s.kickz *= .847
    if (move?.advance || move?.travel) {
        const step = motionTravelDelta(move, s.age, s.age + 1)
        const yaw = move.kind === "evade" ? s.dodge : s.yaw
        travel = motionAlong(travel, motionVec(Math.sin(yaw), 0, -Math.cos(yaw)), step)
    }
    f.end = motionAdd(f.start, travel)
    // Damped torsion around the waist. The angular velocity comes from
    // the lever arm at the contact point, not just the direction of aim.
    const rate = motionVec(s.wx, s.wy, s.wz), tilt = motionVec(s.rx, s.ry, s.rz)
    const next = motionAlong(motionMul(rate, 1 - 14/60), tilt, -144/60)
    const angle = motionAlong(tilt, next, 1/60)
    s.wx = next.x; s.wy = next.y; s.wz = next.z
    s.rx = angle.x; s.ry = angle.y; s.rz = angle.z
}

function combatPlace(all: CombatStep[], solids: CombatSolid[], options: CombatOptions): CombatPush[] {
    const pushes: CombatPush[] = []
    const paths = solids.map(obstacle => obstacle.geometry)
    const moving = paths.some(motionCarrier)
    for (const f of all) if (!f.frozen && !f.state.fallen) {
        const push: MotionPush | undefined = moving && options.environment ?
            (i,hit,velocity) => {
                const {body,material} = solids[i], target = f.actor.id
                if (!pushes.some(p=>p.target===target && p.body===body))
                    pushes.push({...hit,target,body,material,velocity})
            } : undefined
        f.end = motionSlide(f.start, f.end, f.actor.height, f.actor.radius, paths,push)
    }
    // Corrections operate on the final poses. Never sweep a moving wall twice.
    const walls = moving ? paths.map(p=>motionWindow(p,1)) : paths
    // Resolve a crossing along the incoming normal even when the travellers
    // have exchanged sides in a single fast step. Sweep displaced feet back
    // against the same walls, so a shove cannot force a passage through one.
    for (let pass = 0; pass < 6; ++pass) {
        let changed = false
        for (let i = 0; i < all.length; ++i) {
            const a = all[i]
            if (a.state.fallen) continue
            for (let j = i + 1; j < all.length; ++j) {
                const b = all[j]
                if (b.state.fallen || a.frozen && b.frozen ||
                    a.start.y >= b.start.y + b.actor.height ||
                    b.start.y >= a.start.y + a.actor.height) continue
                const gap = a.actor.radius + b.actor.radius
                const p = motionVec(b.start.x - a.start.x, 0, b.start.z - a.start.z)
                const q = motionVec(b.end.x - a.end.x, 0, b.end.z - a.end.z)
                let n = motionUnit(q, motionUnit(p))
                if (pass === 0 && motionDot(p, q) < 0) {
                    const d = motionSub(q, p)
                    const t = motionClamp(-motionDot(p, d) / Math.max(1e-12, motionDot(d, d)))
                    const near = motionAlong(p, d, t)
                    if (motionLength(near) < gap) {
                        const dt = Math.sqrt((gap * gap - motionDot(near, near)) / motionDot(d, d))
                        n = motionUnit(motionAlong(p, d, Math.max(0, t - dt)))
                    }
                }
                const depth = gap - motionDot(q, n)
                if (depth < .00005) continue
                const share = a.frozen ? 0 : b.frozen ? 1 : b.actor.mass / (a.actor.mass + b.actor.mass)
                if (share) a.end = motionSlide(a.end, motionAlong(a.end, n, -share * depth),
                                              a.actor.height, a.actor.radius, walls)
                if (share < 1) b.end = motionSlide(b.end, motionAlong(b.end, n, (1-share) * depth),
                                                  b.actor.height, b.actor.radius, walls)
                changed = true
            }
        }
        if (!changed) break
    }
    for (const f of all) {
        if (f.frozen) continue
        if (options.ground) {
            const ground = options.ground(f.end)
            f.end = ground && ground.normal.y > .55 &&
                Math.abs(ground.point.y - f.start.y) <= (options.step ?? .32) ?
                motionVec(f.end.x, ground.point.y, f.end.z) : f.start
        }
        const s = f.state
        s.dx = 60 * (f.end.x - f.start.x)
        s.dz = 60 * (f.end.z - f.start.z)
        s.x = f.end.x; s.y = f.end.y; s.z = f.end.z
    }
    return pushes
}

interface CombatSurface {
    zone: number
    zoneName: string
    material: string
    multiplier: number
    touch: MotionContact
    kind: CombatContact["kind"]
}
interface CombatTrace extends CombatSurface {
    source: CombatStep
    victim?: CombatStep
    edge: CombatVolume
}
const combatPriority = {wall: 0, parry: 1, block: 2, evade: 3, hit: 4}

function combatPath(w: World, fighter: CombatStep, part: CombatVolume): MotionSweep {
    const before = w.body(part.body)
    if (!before) throw Error("Missing combat body " + part.body)
    const posed = fighter.frame.parts.find(p => p.id === part.body)
    if (!fighter.frozen && !posed) throw Error("Missing pose for combat body " + part.body)
    const end = posed ?? before
    return motionSweep(part, fighter.fresh ? end : before, end)
}
function combatResolveGuard(s: CombatStep | undefined, v: CombatStep, touch: MotionContact): CombatContact["kind"] {
    const defender = v.frame
    if (defender.active && defender.move?.kind === "evade") return "evade"
    const guard = v.actor.guard
    const parry = defender.active && defender.move?.kind === "parry"
    if (!parry && !defender.guard) return "hit"
    // A held edge uses its owner's side. A free projectile arrives from
    // the opposite of the relative velocity at the touched surface.
    const time = touch.time
    const p = s ? motionSub(motionBlend(s.start, s.end, time), motionBlend(v.start, v.end, time)) :
        motionMul(touch.direction,-1)
    const forward = motionVec(Math.sin(defender.yaw), 0, -Math.cos(defender.yaw))
    if (motionDot(forward, motionUnit(motionVec(p.x, 0, p.z))) <
        Math.cos(.5 * (guard?.angle ?? Math.PI))) return "hit"
    return parry ? "parry" : "block"
}
function combatSurfaces(w: World, path: MotionSweep, v: CombatStep, f?: CombatStep) {
    const hits: CombatSurface[] = []
    const guard = v.actor.guard
    const guardZones = guard?.surfaces
    const guarding = v.frame.guard || v.frame.active && v.frame.move?.kind === "parry"
    const volumes = guarding && guardZones?.length ?
        [...guardZones, ...v.actor.hurt] : v.actor.hurt
    for (const zone of volumes) {
        const touch = motionImpact(path, combatPath(w, v, zone))
        if (!touch) continue
        let kind = combatResolveGuard(f, v, touch)
        if (guardZones?.length) {
            if (guardZones.includes(zone)) {
                if (kind === "hit" || kind === "evade") continue
            } else if (kind !== "evade") kind = "hit"
        }
        const metal = kind === "parry" || kind === "block"
        const material = metal && guard && !guardZones?.length ? guard.material : zone.material
        hits.push({zone: zone.body, zoneName: zone.name ?? "",
            material, multiplier: zone.damageScale ?? 1, touch, kind})
    }
    return hits
}
function combatIntercept(w: World, path: MotionSweep, all: CombatStep[], solids: CombatSolid[],
                         ignore: readonly number[] = []): CombatIntercept | undefined {
    const result: CombatIntercept[] = []
    for (const wall of solids) {
        const hit = motionImpact(path,wall.geometry)
        if (hit) result.push({...hit,kind:"wall",target:0,zone:wall.body,zoneName:"",
                            material:wall.material,multiplier:0})
    }
    for (const v of all) {
        if (!v.state.health || ignore.includes(v.actor.id)) continue
        for (const hit of combatSurfaces(w,path,v)) {
            const {touch,zone,zoneName,kind,material,multiplier} = hit
            result.push({...touch,zone,zoneName,kind,material,multiplier,target:v.actor.id})
        }
    }
    return result.sort((a,b) => a.time-b.time || combatPriority[a.kind]-combatPriority[b.kind] ||
                       a.target-b.target || a.zone-b.zone)[0]
}
function combatTraces(w: World, all: CombatStep[], solids: CombatSolid[]): CombatTrace[] {
    const traces: CombatTrace[] = []
    for (const f of all) {
        const move = f.frame.move
        if (f.frozen || !f.frame.active || move?.kind !== "strike") continue
        for (const edge of move.edges) {
            const path = combatPath(w, f, edge)
            for (const wall of solids) {
                const touch = motionImpact(path, wall.geometry)
                if (touch) traces.push({source: f, edge, zone: wall.body, zoneName: "",
                    material: wall.material, multiplier: 0, touch, kind: "wall"})
            }
            for (const v of all) {
                if (f === v || !v.state.health ||
                    f.actor.team !== undefined && f.actor.team === v.actor.team) continue
                const key = combatPrefix(f.actor.id) + "hit" + v.actor.id
                if (!v.fresh && w.value(key) === f.state.started) continue
                for (const hit of combatSurfaces(w,path,v,f))
                    traces.push({source:f,victim:v,edge,...hit})
            }
        }
    }
    return traces.sort((a, b) => a.touch.time - b.touch.time ||
        combatPriority[a.kind] - combatPriority[b.kind] || a.source.actor.id - b.source.actor.id ||
        (a.victim?.actor.id ?? 0) - (b.victim?.actor.id ?? 0) ||
        a.edge.body - b.edge.body || a.zone - b.zone)
}

function combatInterrupt(f: CombatStep, ticks: number): void {
    const s = f.state
    s.stun = Math.max(s.stun, ticks)
    s.guard = s.move = s.age = s.queued = s.expiry = 0
}
function combatRecoil(f: CombatStep, point: Vec3, impulse: Vec3): void {
    const mass = f.actor.mass, h = f.actor.height, s = f.state
    s.kickx += impulse.x / mass
    s.kickz += impulse.z / mass
    const lever = motionSub(point, motionAdd(f.end, motionVec(0, .54 * h)))
    const rate = motionMul(motionCross(lever, impulse), 1 / (.046 * mass * h * h))
    const bounded = motionMul(rate, Math.min(1, 12 / Math.max(1e-8, motionLength(rate))))
    s.wx += bounded.x; s.wy += bounded.y; s.wz += bounded.z
}
function combatRespond(w: World, trace: CombatTrace): CombatContact {
    const {source, victim, edge, zone, zoneName, material, touch, kind} = trace
    const strike = source.frame.move as CombatStrike
    const contact: CombatContact = {
        ...touch, tick: w.tick + 1, attacker: source.actor.id, target: victim?.actor.id ?? 0,
        weapon: edge.body, edgeName: edge.name ?? "", move: strike.id, zone, zoneName, material, kind,
        damage: 0, poise: 0, stamina: 0, energy: .5 * (strike.effectiveMass ?? 1) * touch.speed ** 2,
        impulse: motionVec(), stagger: 0, broken: false, lethal: false
    }
    if (kind === "evade") return contact
    const hold = strike.stop ?? 0
    source.state.pause = Math.max(source.state.pause, hold)
    if (victim) victim.state.pause = Math.max(victim.state.pause, hold)
    if (kind === "wall" || kind === "parry") {
        const counter = victim?.frame.move
        contact.stagger = counter?.kind === "parry" ? counter.stagger : Math.max(4, strike.recovery)
        combatInterrupt(source, contact.stagger)
        combatRecoil(source, touch.point, motionMul(touch.normal, .6 * strike.impulse))
        return contact
    }
    if (!victim) throw Error("Combat contact lacks a target")
    const v = victim.state, target = victim.actor
    const blocked = kind === "block"
    if (blocked) {
        contact.stamina = Math.min(v.stamina, strike.guardCost ?? strike.poise)
        v.stamina -= contact.stamina
        contact.broken = v.stamina === 0
        v.rest = target.staminaDelay ?? 26
    }
    const held = blocked && !contact.broken
    // A held guard stops the attack. Recoil into its recovery budget so a
    // long active window cannot continue through the defender on the next step.
    if (held) {
        contact.stagger = strike.recovery
        combatInterrupt(source, strike.recovery)
    }
    const scale = held ? motionClamp(target.guard?.chip ?? 0) : 1
    contact.damage = Math.min(v.health, strike.damage * scale * trace.multiplier)
    contact.poise = held ? 0 : Math.min(v.poise, strike.poise)
    v.health -= contact.damage
    v.poise -= contact.poise
    v.calm = target.poiseDelay ?? 46
    const forward = motionVec(Math.sin(source.frame.yaw), 0, -Math.cos(source.frame.yaw))
    const direction = motionUnit(motionBlend(touch.direction, forward, .33), forward)
    contact.impulse = motionMul(direction, strike.impulse * (held ? .38 : 1))
    combatRecoil(victim, touch.point, contact.impulse)
    combatRecoil(source, touch.point, motionMul(contact.impulse, held ? -.7 : -.11))
    contact.lethal = v.health === 0
    if (contact.lethal || contact.broken || !held && v.poise === 0) {
        contact.stagger = strike.stagger
        combatInterrupt(victim, contact.stagger)
    }
    return contact
}
function combatContacts(w: World, all: CombatStep[], solids: CombatSolid[]): CombatContact[] {
    const traces = combatTraces(w, all, solids), result: CombatContact[] = []
    const used = new Set<string>(), stopped = new Set<number>()
    // Admit trades on simultaneous contact. An earlier interruption
    // cancels later strikes, independent of the order of the input array.
    let first = 0
    while (first < traces.length) {
        let last = first + 1
        while (last < traces.length && traces[last].touch.time - traces[first].touch.time <= .0001) ++last
        const interrupt: number[] = []
        for (let i = first; i < last; ++i) {
            const trace = traces[i], src = trace.source, victim = trace.victim
            if (stopped.has(src.actor.id) || victim && !victim.state.health) continue
            const key = combatPrefix(src.actor.id) + "hit" + (victim?.actor.id ?? 0)
            if (used.has(key)) continue
            used.add(key)
            if (victim) w.set(key, src.state.started)
            const c = combatRespond(w, trace)
            result.push(c)
            if (c.kind === "wall" || c.kind === "parry" || c.kind === "block" && !c.broken)
                stopped.add(c.attacker)
            else if (c.stagger) interrupt.push(c.target)
        }
        for (const id of interrupt) stopped.add(id)
        first = last
    }
    return result
}

function combatResultFrame(step: CombatStep): CombatFrame {
    const s = step.state
    return {...step.frame, health:s.health, stamina:s.stamina, poise:s.poise,
            stagger:s.stun, freeze:s.pause}
}

function combatHazard(steps: CombatStep[], hit: CombatHazard) {
    const victim = steps.find(step=>step.actor.id===hit.target)
    if (!victim || !motionFinite(hit.point) || !motionFinite(hit.impulse) ||
        !Number.isSafeInteger(hit.stagger) || hit.stagger<=0 ||
        [hit.damage,hit.poise,hit.stamina ?? 0].some(n=>!Number.isFinite(n) || n<0))
        throw Error("Invalid environment hit for actor "+hit.target)
    const s = victim.state
    if (s.health<=0) return
    s.health = Math.max(0,s.health-hit.damage)
    s.poise = Math.max(0,s.poise-hit.poise)
    s.calm = victim.actor.poiseDelay ?? 46
    if (hit.stamina) {
        s.stamina = Math.max(0,s.stamina-hit.stamina)
        s.rest = victim.actor.staminaDelay ?? 26
    }
    combatRecoil(victim,hit.point,hit.impulse)
    if (!s.health || !s.poise || hit.stamina && !s.stamina) combatInterrupt(victim,hit.stagger)
}

/** One call per tick. The control callback sees the previous committed state
 * of every fighter. Return posed parts without moving them in the animation
 * callback. The solver publishes those transforms and tests the same paths.
 * Results preserve this picture's action and report resources after contact. */
function combatStep(w: World, roster: readonly CombatActor[], control: CombatControl,
                    animate: CombatAnimate, options: CombatOptions = {}): CombatResult {
    const buffer = options.buffer ?? 6
    if (!Number.isSafeInteger(buffer) || buffer < 0 ||
        !Number.isFinite(options.step ?? 0) || (options.step ?? 0) < 0)
        throw Error("Invalid combat buffer or step height")
    const actors = [...roster].sort((a, b) => a.id - b.id)
    const memory = actors.map(a => combatLoad(w, a.id))
    const prior = actors.map((a, i) => {
        if (i && actors[i-1].id === a.id) throw Error("Duplicate combat actor " + a.id)
        combatValidate(a)
        return combatView(a, memory[i].ready ? memory[i] : combatSpawn(a), !memory[i].ready)
    })
    const steps: CombatStep[] = actors.map((actor, i) => {
        const old = memory[i], wish = control(prior[i], prior)
        const fresh = !!wish.reset || !old.ready
        const state = fresh ? combatSpawn(actor) : {...old}
        const start = motionVec(state.x, state.y, state.z)
        return {actor, old, state, wish, fresh, frozen: state.pause > 0, start, end: start,
                frame: {...prior[i], parts: []}}
    })
    const owners = new Set<number>()
    const solids = (options.obstacles ?? []).map(item => {
        const body = w.body(item.body)
        if (!body || body.moves) throw Error("Expected a static combat obstacle " + item.body)
        if (item.offset && !item.to) throw Error("An offset pivot needs a goal pose")
        const geometry = motionObstacle(body,item.to,item.offset)
        if (item.to) {
            if (owners.has(item.body)) throw Error("Two combat paths own obstacle " + item.body)
            owners.add(item.body)
            const p = item.to.position, q = motionNormalize(item.to.rotation)
            body.place(p.x,p.y,p.z)
            body.turn(q.x,q.y,q.z,q.w)
        }
        return {...item,geometry}
    }).sort((a, b) => a.body - b.body)
    for (const step of steps) combatPlan(w, step, buffer)
    const pushes = combatPlace(steps, solids, options)
    for (const step of steps) {
        if (step.frozen) continue
        const view = combatView(step.actor, step.state, step.fresh)
        const parts = animate(view)
        for (const part of parts) {
            if (owners.has(part.id)) throw Error("Two combat poses own body " + part.id)
            owners.add(part.id)
            const body = w.body(part.id)
            if (!body || body.moves) throw Error("Expected static pose body " + part.id)
            const p = part.position, q = motionNormalize(part.rotation)
            body.place(p.x, p.y, p.z)
            body.turn(q.x, q.y, q.z, q.w)
        }
        step.frame = {...view, parts}
        const s = step.state
        if (s.stun && --s.stun === 0 && !s.poise && s.health) s.poise = step.actor.poise
    }
    const contacts = combatContacts(w, steps, solids)
    if (options.environment) {
        const cast: CombatCast = (path,ignore) => combatIntercept(w,path,steps,solids,ignore)
        const hits = options.environment(steps.map(combatResultFrame),pushes,cast)
        for (const hit of hits) combatHazard(steps,hit)
    }
    const frames = steps.map(step => {
        combatStore(w, step.actor.id, step.old, step.state)
        return combatResultFrame(step)
    })
    return {actors: frames, contacts}
}
