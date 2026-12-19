// Humanoid · version 1 for Auteur API 2. Requires motion version 1.
// Feet are persistent ground anchors. The solver bends the knee and adjusts
// the pelvis to the available reach before it solves either arm.
interface HumanoidDrive {
    actor: {id: number; height: number}
    position: Vec3
    yaw: number
    velocity: Vec3
    clock: number
    fresh: boolean
    guard: boolean
    move?: MotionTimedTravel & {id: number; recovery: number}
    age: number
    phase: number
    stagger: number
    fallen: number
    reaction: Vec3
}
type HumanoidStroke = "cut" | "return" | "chop" | "thrust"
/** Optional sampled controls in the actor's facing frame. Positions are
 * metres at the current character size. The feet, exact reach, grip and
 * reaction still come from the solver. The layer need not specify every
 * control, so an upper body clip can accompany procedural locomotion. */
interface HumanoidLayer {
    weight?: number
    pelvis?: MotionFrame
    chest?: Quat
    head?: Quat
    weapon?: MotionFrame
    guard?: MotionFrame
    /** Positive lift of the clavicles, 0 to 1. */
    lift?: number
    /** Minimum distance from a two-handed grip to the centre of the rib
     * cage along its forward axis. Defaults to .466 at standard size. */
    gripClearance?: number
}
/** Plant relative to the facing frame at landing. Pictures count from
 * zero before the move. Keep ground contact through lift, resume at land.
 * X and Z are metres at the current character size. Y comes from terrain. */
interface HumanoidPlant {
    side: -1 | 1
    lift: number
    land: number
    x: number
    z: number
    yaw: number
}
interface HumanoidStyle {
    layer?: HumanoidLayer
    /** Replace the default step pattern for this move. [] holds both feet. */
    plants?: readonly HumanoidPlant[]
    /** Stable body ID of the pelvis. Defaults to actor.id. */
    base?: number
    ground?: MotionGround
    /** Translation of a shared support since the last pose, in world metres.
     * The owner supplies a carried root and a velocity relative to the deck. */
    supportDelta?: Vec3
    stroke?: HumanoidStroke
    /** Signed distance from the dominant hand along the shaft, in metres. */
    secondGrip?: number
    /** Outer working tip in local weapon metres. Used for floor clearance. */
    tip?: Vec3
    /** Aim the eyes at a world point, independent of torso rotation. */
    look?: Vec3
}
const humanoidSlots = {
    pelvis: 0, waist: 1, chest: 2, head: 3,
    leftArm: 4, leftElbow: 5, leftHand: 6, rightArm: 7, rightElbow: 8, rightHand: 9,
    leftThigh: 10, leftKnee: 11, leftFoot: 12, rightThigh: 13, rightKnee: 14, rightFoot: 15,
    weapon: 16, guard: 17
}
const humanoidBlock = {
    height: 1.84, hip: .102, thigh: .438, shin: .427, ankle: .093, heel: .043,
    shoulder: .211, upper: .317, forearm: .342, waist: .106, chest: .287,
    clavicle: .102, collar: .198, neck: .132, toe: .151, rear: .126
}
/** Neutral joint centres for modelling and inverse binds. All translations
 * are measured from the ground, halfway between the ankle centres. */
function humanoidBind(height = humanoidBlock.height): Vec3[] {
    const b = humanoidBlock, h = b.thigh + b.shin + b.ankle
    const chest = h + b.waist + b.chest, y = chest + b.clavicle
    const points = [motionVec(0, h), motionVec(0, h + b.waist), motionVec(0, chest),
                    motionVec(0, chest + b.collar + b.neck, -.016)]
    for (const side of [-1, 1]) {
        const x = side * b.shoulder
        points.push(motionVec(x, y), motionVec(x, y - b.upper), motionVec(x, y - b.upper - b.forearm))
    }
    for (const side of [-1, 1]) {
        const x = side * b.hip
        points.push(motionVec(x, h), motionVec(x, b.ankle + b.shin), motionVec(x, 0, -b.heel))
    }
    points.push(points[9], points[6])
    return points.map(p => motionMul(p, height / b.height))
}

const humanoidMemory = {
    yaw: 0, speed: 0, run: 0, beat: 0, next: 1, since: 60, moving: 0, mode: 0, blend: 0,
    lgx: 0, lgz: 0, lgturn: 0, rgx: 0, rgz: 0, rgturn: 0,
    lx: 0, ly: 0, lz: 0, lyaw: 0, lage: 0, lspan: 0, ltoe: 0, lstep: 0,
    rx: 0, ry: 0, rz: 0, ryaw: 0, rage: 0, rspan: 0, rtoe: 0, rstep: 0
}
type HumanoidMemory = typeof humanoidMemory
type HumanoidKey = keyof HumanoidMemory
function humanoidPrefix(id: number): string { return "hm" + id + "_" }
function humanoidDeclarations(ids: readonly number[]): string {
    const lines: string[] = []
    for (const id of ids) for (const key of Object.keys(humanoidMemory)) {
        lines.push("value." + humanoidPrefix(id) + key + " 0")
    }
    return lines.join("\n") + "\n"
}
function humanoidMemoryAt(w: World, id: number): HumanoidMemory {
    const mem = {...humanoidMemory}, prefix = humanoidPrefix(id)
    for (const key of Object.keys(mem) as HumanoidKey[]) mem[key] = w.value(prefix + key)
    return mem
}
function humanoidSave(w: World, id: number, before: HumanoidMemory, after: HumanoidMemory): void {
    const prefix = humanoidPrefix(id)
    for (const key of Object.keys(after) as HumanoidKey[]) {
        if (before[key] !== after[key]) w.set(prefix + key, after[key])
    }
}
function humanoidPitch(a: number): Quat { return motionQuat(Math.sin(a/2), 0, 0, Math.cos(a/2)) }
function humanoidBank(a: number): Quat { return motionQuat(0, 0, Math.sin(a/2), Math.cos(a/2)) }
function humanoidTurn(a: number, b: number): number {
    return Math.atan2(Math.sin(b - a), Math.cos(b - a))
}
function humanoidRotation(yaw: number, bend: number, roll: number): Quat {
    return motionCompose(motionYaw(yaw), motionCompose(humanoidBank(roll), humanoidPitch(-bend)))
}
function humanoidPulse(x: number, a: number, b: number, c: number, d: number): number {
    return motionSmooth(x, a, b) * motionSmooth(x, d, c)
}
interface HumanoidAnchor {
    position: Vec3
    goal: Vec3
    turn: number
    yaw: number
    age: number
    span: number
    toe: number
    step: number
}
interface HumanoidSole extends MotionFrame { swing: number; landing: number }
function humanoidFootState(m: HumanoidMemory, side: number): HumanoidAnchor {
    return side < 0 ?
        {goal: motionVec(m.lgx,0,m.lgz), turn: m.lgturn,
         position: motionVec(m.lx,m.ly,m.lz), yaw: m.lyaw, age: m.lage, span: m.lspan,
         toe: m.ltoe, step: m.lstep} :
        {goal: motionVec(m.rgx,0,m.rgz), turn: m.rgturn,
         position: motionVec(m.rx,m.ry,m.rz), yaw: m.ryaw, age: m.rage, span: m.rspan,
         toe: m.rtoe, step: m.rstep}
}
function humanoidSetFoot(m: HumanoidMemory, side: number, foot: HumanoidAnchor): void {
    const {position, yaw, age, span, toe, step} = foot
    if (side < 0) {
        m.lgx = foot.goal.x; m.lgz = foot.goal.z; m.lgturn = foot.turn
        m.lx = position.x; m.ly = position.y; m.lz = position.z; m.lyaw = yaw
        m.lage = age; m.lspan = span; m.ltoe = toe; m.lstep = step
    } else {
        m.rgx = foot.goal.x; m.rgz = foot.goal.z; m.rgturn = foot.turn
        m.rx = position.x; m.ry = position.y; m.rz = position.z; m.ryaw = yaw
        m.rage = age; m.rspan = span; m.rtoe = toe; m.rstep = step
    }
}
interface HumanoidStride {
    left: HumanoidSole
    right: HumanoidSole
    walk: number
    run: number
    swing: number
    bob: number
    turn: number
}

function humanoidStep(f: HumanoidDrive, mem: HumanoidMemory, style: HumanoidStyle): HumanoidStride {
    const size = f.actor.height / humanoidBlock.height
    const yaw = f.yaw, facing = motionYaw(yaw)
    const turn = f.fresh ? 0 : humanoidTurn(mem.yaw, yaw)
    const stride = motionRotate(motionInverse(facing), motionMul(f.velocity, 1 / size))
    const speed = motionLength(stride)
    const sequence = f.move && style.plants
    const attack = f.move?.kind === "strike" || sequence ? f.move : undefined
    const active = !attack && !f.fallen && (speed > .14 || Math.abs(turn) > .026)
    const running = motionSmooth(speed, 1.9, 4.65)
    const moving = active ? motionSmooth(speed, .1, 1.1) : 0
    const start = active && !mem.moving
    mem.yaw = yaw
    mem.moving = active ? 1 : 0
    mem.run = motionMix(mem.run, attack ? 0 : running, .24)
    mem.speed = motionMix(mem.speed, moving, .34)
    const run = mem.run, walk = mem.speed
    const cadence = 60 / (2.12 + Math.min(2.42, speed * .42 + Math.abs(turn)*28))
    const period = Math.min(25, Math.max(9, Math.round(cadence)))
    const feet = [humanoidFootState(mem, -1), humanoidFootState(mem, 1)]
    if (style.supportDelta && !f.fresh) {
        const shift = style.supportDelta
        if (!Number.isFinite(motionLength(shift))) throw Error("Invalid support translation")
        for (const foot of feet) {
            foot.position = motionAdd(foot.position,shift)
            foot.goal = motionAdd(foot.goal,shift)
        }
    }
    const lead = style.stroke === "return" ? -1 : 1
    const surface = (at: Vec3): MotionSurface => style.ground?.(at)
                    ?? {point: motionVec(at.x, f.position.y, at.z), normal: motionVec(0, 1)}
    const local = (x: number, z: number) => motionLocal(motionFrame(f.position, facing),
                                                      motionVec(x * size, 0, z * size))
    function ready(side: number): Vec3 {
        return local(side * (f.guard ? .223 : .168), side * .107 - .043)
    }
    function launch(side: number, ticks: number, step: number): void {
        const foot = feet[side < 0 ? 0 : 1]
        if (foot.age > 0) return
        foot.age = 1
        foot.span = Math.max(3, Math.round(ticks))
        foot.step = step
        mem.next = -side
        mem.since = 0
    }
    ++mem.since
    for (let i = 0; i < 2; ++i) {
        const side = i ? 1 : -1, foot = feet[i]
        if (f.fresh) {
            foot.position = surface(ready(side)).point
            foot.yaw = yaw + .17 * side
        }
        if (foot.age > 0) ++foot.age
        else foot.age = Math.max(-60, foot.age - 1)
    }
    if (sequence && attack) {
        const picture = f.age + 1
        const end = attack.windup + attack.active + attack.recovery
        let left = 0, right = 0
        for (let i=0; i<sequence.length; ++i) {
            const plant = sequence[i], {side, lift, land} = plant
            if (side !== -1 && side !== 1 || !Number.isSafeInteger(lift) || !Number.isSafeInteger(land)
                || lift < (side < 0 ? left : right) || land-lift < 3 || land > end
                || !Number.isFinite(plant.x) || !Number.isFinite(plant.z) || !Number.isFinite(plant.yaw))
                throw Error("Invalid foot plant " + i + " in move " + attack.id)
            if (side < 0) left = land
            else right = land
            if (picture > lift && picture <= land && feet[side < 0 ? 0 : 1].step !== 5+i)
                launch(side,land + 1 - picture,5+i)
        }
    } else if (attack) {
        // Load the back leg, then land the leading heel at release. The
        // rear foot catches the lunge and the leading foot recovers last.
        const lift = Math.round(attack.windup * .513)
        if (f.age >= lift && f.age < attack.windup && feet[lead < 0 ? 0 : 1].step !== 2)
            launch(lead, attack.windup - f.age + 1, 2)
        if (f.age >= attack.windup && f.age < attack.windup + attack.active &&
            feet[lead < 0 ? 1 : 0].step !== 3) launch(-lead, attack.active * .88, 3)
        if (f.age === attack.windup + attack.active + Math.floor(attack.recovery * .22))
            launch(lead, Math.min(16, attack.recovery * .58), 4)
    } else if (active) {
        const forward = speed ? -stride.z / speed : 0
        if (start && feet.every(foot => foot.age <= 0))
            mem.next = Math.abs(stride.x) > Math.abs(stride.z) ? (stride.x > 0 ? 1 : -1) :
                       (forward > 0 ? -1 : 1)
        const anchor = feet[mem.next < 0 ? 0 : 1]
        const late = motionDot(motionSub(anchor.position, f.position), f.velocity) < -.451*speed*size*size
        if (start || mem.since >= period || late) {
            const span = start ? Math.min(period, 12) : period * (.89 + .495 * run)
            launch(mem.next, span, 1)
        }
    } else if (!f.fallen && feet.every(foot => foot.age <= 0)) {
        for (const side of [mem.next, -mem.next]) {
            const foot = feet[side < 0 ? 0 : 1]
            if (motionLength(motionSub(ready(side), foot.position)) > .058 * size ||
                Math.abs(humanoidTurn(foot.yaw, yaw + .17*side)) > .22) {
                launch(side, 13, 4)
                break
            }
        }
        for (const foot of feet) if (foot.age < 0) foot.step = 0
    }
    const soles: HumanoidSole[] = []
    for (let i = 0; i < 2; ++i) {
        const side = i ? 1 : -1, foot = feet[i]
        let center = foot.position, angle = foot.yaw
        const swing = foot.age > 0 ? motionClamp(foot.age / foot.span) : 0
        const arc = Math.sin(swing * Math.PI)
        let lift = 0, pitch = 0
        if (swing) {
            let goal = ready(side), endYaw = yaw + .17 * side
            const plant = sequence && sequence[foot.step-5]
            if (plant && attack) {
                const push = motionTravelDelta(attack, f.age + 1, plant.land)
                goal = local(plant.x / size, (plant.z - push) / size)
                endYaw = yaw + plant.yaw
            } else if (attack && (foot.step === 2 || foot.step === 3)) {
                const at = f.age + 1
                const push = motionTravelDelta(attack, at, at + foot.span - foot.age)
                const before = foot.step === 2
                goal = local(.211 * side, (before ? -.397 : .264) - motionClamp(push/size, -.256, .256))
                endYaw = yaw + side * (before ? .081 : .462)
            } else if (active && foot.step === 1) {
                const leadTime = Math.max(3, period - .5 * foot.span) + foot.span - foot.age
                const reach = Math.min(.87, .39 + .056*(foot.span - foot.age))
                const ahead = motionMul(stride, Math.min(leadTime / 60, reach / Math.max(.01, speed)))
                const width = .109 + .046 * Math.abs(stride.x) / Math.max(.1, speed)
                goal = local(ahead.x + side * width, ahead.z - .036)
                endYaw = yaw + motionClamp(leadTime * turn, -.4, .4) + .086 * side
            }
            // The closer a heel is to landing, the less it can be steered.
            // A stop or parry cannot relocate it across the stance in one tick.
            if (foot.age > 1) {
                const prior = motionVec(foot.goal.x, goal.y, foot.goal.z)
                const limit = size * (.015 + .186 * (1-swing)**2)
                goal = humanoidLimitReach(prior, goal, limit, false)
                endYaw = foot.turn + motionClamp(humanoidTurn(foot.turn,endYaw), -.119,.119)
            }
            foot.goal = goal
            foot.turn = endYaw
            const end = surface(goal).point
            const travel = motionLength(motionSub(end, foot.position)) / size
            const u = motionSmooth(swing)
            center = motionBlend(foot.position, end, u)
            angle += humanoidTurn(angle, endYaw) * u
            const strength = motionSmooth(travel, .012, .56)
            lift = arc * size * (.027 + strength*(.082 + run * (.196 - .132*swing)))
            const toe = -.54 * motionClamp(-stride.z / 2, -1, 1)
            pitch = motionMix(foot.toe, toe - .23 * run, motionSmooth(swing, 0, .35))
            pitch = motionMix(pitch, .15 * strength, motionSmooth(swing, .32, .86))
            pitch = motionClamp(pitch, foot.toe - .218, foot.toe + .218)
            foot.toe = pitch
            if (swing >= 1) {
                foot.position = center
                foot.yaw = endYaw
                foot.age = 0
            }
        } else {
            // Roll around the same point on the heel or toe throughout
            // support. Rotating about the ankle would drag the shoe.
            const plant = Math.max(2, period * (1.11 - .495*run))
            const load = active ? motionSmooth(-foot.age, plant * .57, plant) : 0
            const toe = -(.52 + run*.28) * motionClamp(-stride.z/1.5, -1, 1)
            pitch = motionMix(foot.toe, toe * load, .57)
            if (attack && side !== lead && (!sequence || sequence.some(p => p.side === side)))
                pitch -= .14 * humanoidPulse(f.phase, .61, .93, 1, 1.2)
            foot.toe = pitch
        }
        const sample = surface(center)
        const floor = motionAlign(sample.normal, motionRotate(motionYaw(angle), motionVec(1)))
        const rotation = motionCompose(floor, humanoidPitch(pitch))
        const b = humanoidBlock
        const edge = motionVec(0, 0, size * (pitch > 0 ? b.rear : -b.toe))
        const offset = motionSub(motionRotate(floor, edge), motionRotate(rotation, edge))
        const raised = Math.max(center.y, sample.point.y) + lift
        const position = motionAdd(motionVec(center.x, raised, center.z), offset)
        soles.push({position, rotation, swing: arc, landing: swing === 1 ? 1 : 0})
        humanoidSetFoot(mem, side, foot)
    }
    const cycle = Math.min(1, mem.since / period)
    const desired = mem.next * Math.cos(Math.PI * cycle)
    mem.beat = motionMix(mem.beat, desired, .54)
    const bob = walk * (.028 * Math.cos(2 * Math.PI * cycle + .78) - .019 * run)
    return {left: soles[0], right: soles[1], walk, run, swing: mem.beat * walk, bob, turn}
}

interface HumanoidGesture {
    hips: Vec3
    pelvis: number
    twist: number
    lean: number
    bank: number
    nod: number
    left: Vec3
    right: Vec3
    blade: Quat
    guard: number
    raise: number
    fall: number
    kneel: number
}
/** Local +Y along the haft, local +X toward the sharpened edge. */
function humanoidWeapon(yaw: number, elevation: number, edge: number): Quat {
    return motionCompose(motionYaw(yaw),
        motionCompose(humanoidPitch(elevation - Math.PI/2), motionYaw(-edge)))
}
function humanoidSlash(p: HumanoidGesture, t: number, reverse: boolean, both: boolean): void {
    // The leg drives the pelvis. Uncoil the rib cage after the pelvis, the
    // arm after the ribs and the blade after the arm. Follow through past
    // the centreline before lifting the sword back into its guard.
    const side = reverse ? -1 : 1
    const load = humanoidPulse(t, .02, .44, .54, .96)
    const wind = motionSmooth(t, .01, .87)
    const swing = wind * motionSmooth(t, 3, 2.09)
    const hips = motionSmooth(t, .635, 1.391)
    const ribs = motionSmooth(t, .712, 1.807)
    const arm = motionSmooth(t, .881, 1.897)
    const steel = reverse ? motionSmooth(t, 1.008, 2.047) :
                  both ? motionSmooth(t, 1.014, 2.094) : motionSmooth(t, .949, 2.016)
    const transfer = humanoidPulse(t, .837, 1.313, 1.542, 2.237)
    const weight = humanoidPulse(t, .46, .872, .926, 1.361)
    const follow = Math.sin(Math.PI * steel)
    p.hips = motionAdd(p.hips, motionVec(side * (.101 - .171*hips) * swing,
        -.117*load - .048*swing - .093*transfer, .107*weight - .145*transfer - .046*hips*swing))
    p.pelvis = motionMix(p.pelvis, side*(.582 - 1.105*hips), swing)
    p.twist = motionMix(p.twist, side*(.951 - 1.896*ribs) - .233, swing)
    p.lean = motionMix(p.lean, .008 + .318*ribs + .15*transfer + .246*load, swing)
    p.bank = motionMix(p.bank, side*(-.152 + .404*ribs), swing)
    p.nod += .191*load + .144*transfer
    p.right = motionBlend(p.right, motionVec(.094 + side*(.537 - .99*arm),
        1.483 - .625*arm + .063*transfer, .105 - .563*arm - .79*transfer), swing)
    p.left = motionBlend(p.left, motionVec(-.406 - .164*follow,
        1.382 - .405*ribs, -.624 + .734*ribs), swing)
    p.guard -= swing*.78
    const yaw = side * (1.962 - 3.868*steel) - .035
    const tilt = .323 - .816*steel
    const bank = reverse ? .18 : 2.97
    const carry = humanoidPulse(t, 2.04, 2.492, 2.547, 3)
    const q = humanoidWeapon(yaw, tilt, bank)
    p.blade = motionSlerp(p.blade, q, swing)
    if (t > 2.04) {
        const to = humanoidWeapon(.072, -.727, 1.683)
        p.blade = motionSlerp(p.blade, to, carry)
        p.right = motionAdd(p.right, motionVec(.154*carry, 0, -.361*carry))
    }
}
function humanoidChop(p: HumanoidGesture, t: number): void {
    const load = humanoidPulse(t, .025, .276, .423, .766)
    const hold = humanoidPulse(t, .047, .865, 2.197, 3)
    const high = humanoidPulse(t, .281, .882, 1.138, 1.833)
    const hip = motionSmooth(t, .68, 1.463)
    const strike = motionSmooth(t, 1.096, 2.021)
    const front = humanoidPulse(t, .875, 1.463, 1.648, 2.232)
    p.hips = motionAdd(p.hips, motionVec(.059*hold - .128*front,
        -.142*load + .022*high - .211*hip*hold, .097*high - .206*front))
    p.pelvis = motionMix(p.pelvis, .34 - .617*hip, hold)
    p.twist = motionMix(p.twist, .487 - .736*hip, hold)
    p.lean = motionMix(p.lean, -.175 + .976*hip, hold) + .283*load
    p.nod = motionMix(p.nod, -.193 + .583*hip, hold) + .11*load
    p.bank -= .099*high - .151*front
    p.raise = high
    p.right = motionBlend(p.right, motionVec(.213 - .14*strike, 2.026 - 1.241*strike,
        .053 - .816*strike - .323*front), hold)
    p.right = motionAdd(p.right, motionVec(.213*load, 0, 0))
    p.left = motionBlend(p.left, motionVec(-.437, 1.523 - .761*strike, -.35 + .286*strike), hold)
    const blade = humanoidWeapon(.151 - .198*strike, 2.386 - 3.28*strike, 1.57)
    p.blade = motionSlerp(p.blade, blade, hold)
}
function humanoidThrust(p: HumanoidGesture, t: number): void {
    const hold = humanoidPulse(t, .052, .761, 2.161, 3)
    const load = humanoidPulse(t, .055, .71, .857, 1.382)
    const push = humanoidPulse(t, .73, 1.426, 1.723, 2.487)
    const point = humanoidPulse(t, .986, 1.741, 1.833, 2.396)
    p.hips = motionAdd(p.hips, motionVec(.082*load, -.121*load - .178*push, .129*load - .16*push))
    p.pelvis += .431*load - .49*push
    p.twist += .526*load - 1.093*push
    p.lean += -.094*load + .461*push
    p.bank -= .105*push
    p.right = motionBlend(p.right, motionVec(.431 - .277*point, 1.017 + .147*point,
        -.027 - 1.142*point), hold)
    p.left = motionBlend(p.left, motionVec(-.323 - .218*push, 1.311 - .344*push,
        -.467 + .681*push), hold)
    p.blade = motionSlerp(p.blade, humanoidWeapon(-.372 + .237*point, .093 - .119*point, 1.128), hold)
}
function humanoidGesture(f: HumanoidDrive, g: HumanoidStride, style: HumanoidStyle): HumanoidGesture {
    const t = f.phase, wave = Math.sin(f.clock * .042 + f.actor.id * 1.713)
    const load = g.swing, stride = g.walk * g.run, guard = f.guard ? 1 : 0
    const v = motionRotate(motionInverse(motionYaw(f.yaw)), f.velocity)
    const p: HumanoidGesture = {
        hips: motionVec(.025*load, .902 + g.bob + .005*wave - .061*guard, 0),
        pelvis: .112*(1-g.walk) - .169*load,
        twist: .251*(1-g.walk) + .27*load + .265*guard,
        lean: .124 - .011*wave + .221*stride + .176*guard,
        bank: -.041*load - .027*v.x*stride - .667*g.turn*g.walk,
        nod: .071 + .022*wave - .019*g.walk,
        left: motionVec(-.33 - .073*stride, 1.051 + .132*stride + .073*load - .017*wave,
                         -.326 - .253*load),
        right: motionVec(.351 + .141*stride, 1.016 + .13*stride - .078*load + .013*wave,
                          -.154 + .215*load + .115*stride),
        blade: humanoidWeapon(.745 + 1.38*stride + .071*load,
                              -.539 + .143*stride - .079*load, 1.789),
        guard: -.713 + .108*load, raise: 0, kneel: 0, fall: 0
    }
    if (style.secondGrip) {
        p.right = motionVec(.098 + .061*stride, 1.132 + .071*stride + .028*load, -.573 + .061*load)
        p.blade = humanoidWeapon(.418 + .39*stride, -.328 + .47*stride - .056*load, 1.613)
    }
    const kind = f.move?.kind
    if (kind === "strike") {
        if (style.stroke === "chop") humanoidChop(p, t)
        else if (style.stroke === "thrust") humanoidThrust(p, t)
        else humanoidSlash(p, t, style.stroke === "return", !!style.secondGrip)
    } else if (kind === "evade") {
        const away = humanoidPulse(t, 0, 1.119, 1.826, 3)
        const spring = humanoidPulse(t, .936, 1.319, 1.571, 2.248)
        const side = motionClamp(v.x / 5, -1, 1)
        p.hips = motionAdd(p.hips, motionVec(.101*away*side, -.231*away + .093*spring, 0))
        p.twist += side*.522*away
        p.lean += .458*away
        p.bank -= .276*side*away
        p.nod += .284*away
        const tuck = style.secondGrip ? motionVec(.26, .878, -.672) : motionVec(.513, .792, -.078)
        p.right = motionBlend(p.right, tuck, away)
        p.left = motionBlend(p.left, motionVec(-.334, 1.153, -.584), away)
        p.blade = motionSlerp(p.blade, humanoidWeapon(1.33, -.29, 1.92), away)
    } else if (kind === "parry" || guard) {
        const push = guard ? 1 : humanoidPulse(t, .03, .82, 2.061, 3)
        const swat = guard ? 0 : humanoidPulse(t, .832, 1.568, 1.822, 2.543)
        p.left = motionBlend(p.left, motionVec(-.147 - .31*swat, 1.204 + .09*swat, -.621), push)
        const intercept = kind === "parry" ? motionVec(.292 - .528*swat, .941, -.559)
                                           : motionVec(.384, 1.218, -.155)
        p.right = motionBlend(p.right, intercept, push)
        const angle = kind === "parry" ? -.631 + 1.519*swat : .54
        if (style.secondGrip) p.twist -= push * .328
        p.blade = motionSlerp(p.blade, humanoidWeapon(angle, .713, 1.88), push)
        p.guard = motionMix(p.guard, -.032 - .533*swat, push)
    }
    if (f.stagger) {
        const shock = motionSmooth(f.stagger, 0, 17)
        p.hips = motionAdd(p.hips, motionVec(0, -.126*shock, .093*shock))
        p.lean += .213*shock
        p.twist -= .41*shock
        p.left = motionBlend(p.left, motionVec(-.709, 1.012, -.097), shock)
        p.right = motionBlend(p.right, motionVec(.589, .796, .164), shock)
        p.blade = motionSlerp(p.blade, humanoidWeapon(2.161, -.331, 2.37), shock)
    }
    if (f.fallen) {
        const kneel = motionSmooth(f.fallen, 2, 31), fall = motionSmooth(f.fallen, 19, 53)
        const bend = .223 - 1.692*fall
        p.hips = motionBlend(p.hips, motionVec(.011, .146 + .428*Math.cos(bend),
                                                -.035 + .43*Math.sin(bend)), kneel)
        p.pelvis *= 1-kneel
        p.twist = motionMix(p.twist, -.061, kneel)
        p.lean = motionMix(motionMix(p.lean, .458, kneel), 1.547, fall)
        p.nod = motionMix(motionMix(p.nod, .592, kneel), 1.453, fall)
        p.bank = motionMix(p.bank, .133, kneel)
        p.left = motionBlend(p.left, motionVec(-.536, .456, -.433), kneel)
        p.right = motionBlend(p.right, motionVec(.446, .474, -.229), kneel)
        p.left = motionBlend(p.left, motionVec(-.62, .094, -1.216), fall)
        p.right = motionBlend(p.right, motionVec(.591, .096, -.796), fall)
        p.blade = motionSlerp(p.blade, humanoidWeapon(1.528, -.052, 3.11), kneel)
        p.kneel = kneel
        p.fall = fall
    }
    return p
}

function humanoidSole(sole: HumanoidSole, root: MotionFrame, side: number, size: number,
                      p: HumanoidGesture, f: HumanoidDrive): MotionFrame {
    if (!p.kneel) return sole
    const fold = side > 0 ? p.kneel : motionSmooth(f.fallen, 14, 33)
    const q = motionCompose(root.rotation, motionCompose(motionYaw(.293*side), humanoidPitch(-1.463)))
    const landing = motionLocal(root, motionVec(side * .194*size, .155*size, .474*size))
    const z = .167*Math.sin(fold*Math.PI)
    const position = motionBlend(sole.position, landing, fold)
    return motionFrame(motionAlong(position, motionRotate(root.rotation, motionVec(side, .53)), z*size),
                       motionSlerp(sole.rotation, q, fold))
}
function humanoidLimitReach(a: Vec3, goal: Vec3, span: number, soften: boolean): Vec3 {
    const d = motionSub(goal, a), distance = motionLength(d)
    // Slow the wrist before extension. Clamping at full reach abruptly
    // snaps the elbow into line while the hand is still moving.
    const soft = soften ? .084 * span : 0
    if (distance <= span-soft) return goal
    const excess = distance - span + soft
    const reach = span - soft * soft / (soft + excess)
    return motionAlong(a, d, reach / distance)
}
function humanoidClearBlade(hand: Vec3, q: Quat, tip: Vec3, floor: number): Quat {
    const v = motionRotate(q, tip)
    const r = motionLength(v)
    if (r < .001 || v.y + hand.y >= floor) return q
    const turn = Math.asin(motionClamp((floor - hand.y) / r, -1, 1)) -
                 Math.asin(motionClamp(v.y / r, -1, 1))
    return motionCompose(motionAxis(motionVec(-v.z, 0, v.x), turn), q)
}
function humanoidArm(a: Vec3, target: Vec3, local: Quat, side: number, size: number,
                      raise: number, gripping: boolean, previous?: Quat): MotionFrame[] {
    const b = humanoidBlock, toward = motionUnit(motionSub(target, a), motionVec(0, -1))
    const d = motionRotate(motionInverse(local), toward)
    const lateral = d.x * d.x
    const across = gripping ? motionSmooth(-side * d.x, .04, .62) : 0
    const guide = motionRotate(local, motionVec(side * (.464 + .38 * raise + .672 * across),
                            d.z - .942*lateral, -d.y + .341*lateral - .978 * across))
    let right = motionUnit(motionCross(guide, toward))
    if (previous) {
        const axis = motionRotate(previous, motionVec(1))
        const old = motionUnit(motionAlong(axis, toward, -motionDot(toward, axis)), right)
        const turn = Math.atan2(motionDot(toward, motionCross(old, right)), motionDot(old, right))
        right = motionRotate(motionAxis(toward, motionClamp(turn, -.394, .394)), old)
    }
    const pole = motionCross(toward, right)
    const arm = motionHinge(a, target, pole, size*b.upper, size*b.forearm, .126)
    const up = motionAlign(motionSub(a, arm.joint), right)
    const down = motionAlign(motionSub(arm.joint, arm.end), right)
    return [motionFrame(a, up), motionFrame(arm.joint, down), motionFrame(arm.end, down)]
}
function humanoidGrip(arm: MotionFrame[], shaft: Quat, previous?: Quat): void {
    // Limit only the residual twist about the shaft. Never let the grip
    // slide off the shaft as the elbow comes into line with it.
    const axis = motionRotate(shaft, motionVec(0, 1))
    let q = motionAlign(axis, motionSub(arm[2].position, arm[1].position))
    if (previous) {
        const d = motionCompose(motionInverse(q), previous)
        const turn = 2 * Math.atan2(d.w < 0 ? -d.y : d.y, Math.abs(d.w))
        q = motionCompose(q, motionYaw(-(turn - motionClamp(turn, -.394, .394))))
    }
    arm[2].rotation = q
}
/** Resolve the whole pose at once. No part is published until the caller
 * accepts it. The ground anchors and transition timers go into world values. */
function humanoidPose(w: World, f: HumanoidDrive, style: HumanoidStyle = {}): MotionPart[] {
    const id = f.actor.id, base = style.base ?? id
    const b = humanoidBlock, size = f.actor.height / b.height
    const before = humanoidMemoryAt(w, id)
    const m = f.fresh ? {...humanoidMemory} : {...before}
    const mode = f.fallen ? -3 : f.stagger ? -2 : f.move?.id ?? (f.guard ? -1 : 0)
    if (mode !== m.mode) {
        m.mode = mode
        m.blend = 0
        m.lstep = m.rstep = 0
    }
    // Previous already contains part of this transition. Apply only
    // the remaining share to preserve the duration through interruption.
    const blend = f.fallen ? 12 : f.stagger ? 11 : f.move?.kind === "parry" ? 3 : 6
    m.blend = f.fresh ? blend : Math.min(blend, m.blend + 1)
    const last = motionSmooth(m.blend-1, 0, blend)
    const ease = m.blend >= blend ? 1 : (motionSmooth(m.blend,0,blend)-last)/(1-last)
    const g = humanoidStep(f, m, style)
    const p = humanoidGesture(f, g, style)
    const root = motionFrame(f.position, motionYaw(f.yaw))
    const at = (point: Vec3) => motionLocal(root, motionMul(point, size))
    const world = (q: Quat) => motionCompose(root.rotation, q)
    const prior = (slot: number) => w.body(base + slot)!
    const torso = motionAxis(f.reaction, Math.min(.647, motionLength(f.reaction)))
    const rib = world(humanoidRotation(p.twist, p.lean, p.bank))
    const gaze = style.look && motionRotate(motionInverse(root.rotation), motionSub(style.look, f.position))
    const sideLook = gaze ? motionClamp(Math.atan2(gaze.x, -gaze.z), -.67, .67) : 0
    const nod = gaze ? motionClamp(Math.atan2(1.62*size - gaze.y,
                                    Math.sqrt(gaze.x*gaze.x+gaze.z*gaze.z)), -.416, .452) : 0
    let pelvisQ = world(humanoidRotation(p.pelvis, .084 + 1.263*p.fall, g.swing * .031))
    let chestQ = motionCompose(torso, rib)
    let skullQ = motionCompose(motionSlerp(motionQuat(), torso, .61),
        world(humanoidRotation(.133*p.twist + (1-p.fall)*sideLook + .88*p.fall,
                              p.nod + (1-p.fall)*nod, .317*p.bank)))
    let hip = at(p.hips)
    let r = at(p.right), l = at(p.left)
    let blade = world(p.blade)
    let guard = world(humanoidRotation(p.guard, .04 - 1.527*p.fall, -.052))
    let clearance = .466
    const layer = style.layer
    if (layer && layer.weight !== 0) {
        const amount = motionClamp(layer.weight ?? 1)
        const place = (from: Vec3, frame: MotionFrame) =>
            motionBlend(from, motionLocal(root, frame.position), amount)
        const turn = (from: Quat, q: Quat) => motionSlerp(from, world(q), amount)
        if (layer.pelvis) {
            hip = place(hip, layer.pelvis)
            pelvisQ = turn(pelvisQ, layer.pelvis.rotation)
            const d = motionRotate(layer.pelvis.rotation, motionVec(0, 0, -1))
            p.pelvis += humanoidTurn(p.pelvis, Math.atan2(d.x, -d.z)) * amount
        }
        if (layer.chest) chestQ = motionSlerp(chestQ,
            motionCompose(torso, world(layer.chest)), amount)
        if (layer.head) skullQ = motionSlerp(skullQ,
            motionCompose(motionSlerp(motionQuat(), torso, .61), world(layer.head)), amount)
        if (layer.weapon) {
            r = place(r, layer.weapon)
            blade = turn(blade, layer.weapon.rotation)
        }
        if (layer.guard) {
            l = place(l, layer.guard)
            guard = turn(guard, layer.guard.rotation)
        }
        if (layer.lift !== undefined) p.raise = motionMix(p.raise, motionClamp(layer.lift), amount)
        if (layer.gripClearance !== undefined)
            clearance = motionMix(clearance, Math.max(0,layer.gripClearance / size), amount)
    }
    if (ease < 1) {
        // Blend from the actual interrupted pose, including its weapon.
        const carried = (slot: number) => motionAlong(prior(slot).position, f.velocity, 1/60)
        hip = motionBlend(carried(0), hip, ease)
        pelvisQ = motionSlerp(prior(0).rotation, pelvisQ, ease)
        chestQ = motionSlerp(prior(2).rotation, chestQ, ease)
        skullQ = motionSlerp(prior(3).rotation, skullQ, ease)
        r = motionBlend(carried(9), r, ease)
        l = motionBlend(carried(6), l, ease)
        blade = motionSlerp(prior(16).rotation, blade, ease)
        guard = motionSlerp(prior(17).rotation, guard, ease)
    }
    const soles = [humanoidSole(g.left, root, -1, size, p, f),
                   humanoidSole(g.right, root, 1, size, p, f)]
    const ankles = soles.map(s => motionLocal(s, motionVec(0, b.ankle*size, b.heel*size)))
    const sides = [-1, 1]
    const hipOffset = sides.map(side => motionRotate(pelvisQ, motionVec(side * b.hip * size)))
    const reach = (b.thigh + b.shin - .004) * size
    for (let i = 0; i < 2; ++i) {
        const d = motionSub(motionAdd(hip, hipOffset[i]), ankles[i])
        const limit = Math.sqrt(Math.max(.04, reach*reach - d.x*d.x - d.z*d.z))
        if (d.y > limit) hip = motionAdd(hip, motionVec(0, limit - d.y))
    }
    const pelvis = motionFrame(hip, pelvisQ)
    const waist = motionFrame(motionLocal(pelvis, motionVec(0, b.waist*size)),
                              motionSlerp(pelvisQ, chestQ, .754))
    const chest = motionFrame(motionLocal(waist, motionVec(0, b.chest*size)), chestQ)
    const head = motionFrame(motionAdd(motionLocal(chest, motionVec(0, b.collar*size)),
                              motionRotate(skullQ, motionVec(0,b.neck*size,-.016*size))), skullQ)
    const frames: MotionFrame[] = [pelvis, waist, chest, head]
    const shoulders = sides.map(side => motionLocal(chest,
        motionMul(motionVec(side*b.shoulder, b.clavicle + .043*p.raise, -.032*p.raise), size)))
    const armLength = (b.upper + b.forearm - .0025) * size
    const grip = style.secondGrip ?? 0
    if (grip) {
        // A two-handed weapon has to pass in front of the ribs. Keep the
        // centre of both palms in a common reachable volume as the chest
        // twists. Open the top of the volume for a high overhead guard.
        const half = motionRotate(blade, motionVec(0, grip * .5))
        const hand = motionSub(motionAdd(r,half), chest.position)
        const d = motionMul(motionRotate(motionInverse(chestQ), hand), 1 / size)
        const below = motionSmooth(d.y, .508, .19)
        const center = motionVec(motionClamp(d.x,-.181,.181),d.y,
                                 motionMix(d.z,Math.min(d.z,-clearance),below))
        r = motionSub(motionLocal(chest,motionMul(center,size)),half)
        for (let i=0; i<2; ++i) {
            const across = motionSmooth(-sides[i] * center.x, -.13, .169)
            const slide = motionVec(-.024*sides[i], .014, -.071)
            shoulders[i] = motionAlong(shoulders[i], motionRotate(chestQ,slide), size * across)
        }
    }
    for (let i = 0; i < (grip ? 6 : 1); ++i) {
        r = humanoidLimitReach(shoulders[1], r, armLength, !i)
        if (style.tip) blade = humanoidClearBlade(r, blade, style.tip, f.position.y + .025)
        if (grip) {
            const shift = motionRotate(blade, motionVec(0, grip))
            r = humanoidLimitReach(motionSub(shoulders[0], shift), r, armLength, !i)
            l = motionAdd(r, shift)
        }
    }
    const guide = grip ? chest.rotation : root.rotation
    const right = humanoidArm(shoulders[1], r, guide, 1, size, p.raise, !!grip, f.fresh ? undefined : prior(7).rotation)
    const left = humanoidArm(shoulders[0], l, guide, -1, size, p.raise, !!grip, f.fresh ? undefined : prior(4).rotation)
    humanoidGrip(right, blade, f.fresh ? undefined : prior(9).rotation)
    humanoidGrip(left, grip ? blade : guard, f.fresh ? undefined : prior(6).rotation)
    frames.push(...left, ...right)
    for (let i = 0; i < 2; ++i) {
        const start = motionAdd(hip, hipOffset[i]), ankle = ankles[i]
        const axis = motionRotate(world(motionYaw(sides[i] * .18 + p.pelvis*.21)), motionVec(1))
        const pole = motionCross(axis, motionSub(ankle, start))
        const chain = motionHinge(start, ankle, pole, b.thigh*size, b.shin*size)
        const sole = soles[i]
        frames.push(
            motionFrame(start, motionAlign(motionSub(start, chain.joint), axis)),
            motionFrame(chain.joint, motionAlign(motionSub(chain.joint, chain.end), axis)),
            motionFrame(motionAdd(sole.position, motionSub(chain.end, ankle)), sole.rotation)
        )
    }
    frames.push(motionFrame(right[2].position, blade), motionFrame(left[2].position, guard))
    humanoidSave(w, id, before, m)
    return frames.map((frame, i) => ({...frame, id: base + i}))
}
