// Keep the three original bind points. Two free corners let the mantle
// twist across its width and the torn riding coat open below the purse.
function briarTailBind(): Vec3[] {
    return [motionVec(-.183, .987, .264), motionVec(-.421, .604, .425),
            motionVec(-.148, .484, .277), motionVec(-.269, .592, .438), motionVec(-.373, .429, .293)]
}

interface BriarClothPose {
    hip: MotionFrame
    chest: MotionFrame
    yoke: MotionFrame
    foot: number
}

type BriarFold = (k: number, target: Vec3, carrier: Quat, old: Quat) => Vec3

function briarDrape(parts: readonly MotionPart[], tick: number, travel: Vec3,
                    spring?: BriarFold, previous?: BriarClothPose): MotionFrame[] {
    const hip = parts[0], chest = parts[2], root = humanoidBind()[0]
    const axis = motionRotate(hip.rotation, motionVec(0, 1))
    const fallen = motionSmooth(axis.y, .94, .29)
    const foot = Math.min(parts[12].position.y, parts[15].position.y)
    const floor = motionMix(foot, hip.position.y - .175, fallen)
    const local = motionRotate(motionInverse(hip.rotation), travel)
    const speed = motionClamp(-local.z * 12.6)
    const side = motionClamp(local.x * 11, -1, 1)
    const dip = motionSmooth(hip.position.y - floor, .74, .41)
    const air = 1 - fallen
    const fold = motionSmooth(hip.position.y - foot, .654, .235)*air
    const lastFold = previous ? motionSmooth(previous.hip.position.y - previous.foot, .654, .235)
        * motionSmooth(motionRotate(previous.hip.rotation, motionVec(0, 1)).y, .29, .94) : fold
    const bind = briarTailBind()
    const carrier = motionSlerp(hip.rotation, chest.rotation, .38)
    const old = previous ? motionSlerp(previous.hip.rotation, previous.chest.rotation, .38) : carrier
    const gust = Math.sin(.042*tick) + .38*Math.sin(.091*tick + .23)
    const wave = Math.sin(.061*tick - .61)
    const twist = Math.sin(.119*tick - .18)
    const desired = [
        motionVec(-.019 - .083*speed - .024*gust, .014*wave, .014*gust - .027*side),
        motionVec(-.053 - .365*speed - .071*wave - .092*dip, .077*gust - .046*side,
                  .093*wave - .211*side - .063*speed),
        motionVec(-.055 - .574*speed - .076*gust - .071*dip, .035*wave - .038*side,
                  .071*gust - .207*side - .055*speed),
        motionVec(-.055 - .309*speed - .072*wave - .079*twist - .093*dip, -.027*gust,
                  .087*wave - .155*side + .053*twist),
        motionVec(-.086 - .513*speed - .112*gust - .089*twist - .1*dip, .059*wave,
                  .109*gust - .195*side - .041*speed)
    ]
    // Turn the fabric around its gathered seam. Anchor each free end
    // in the frame that carries it so the cloth cannot translate away.
    const hang = (k: number, pivot: Vec3, at: Vec3, q: Quat, before: Quat): MotionFrame => {
        // Open the cloth around its hem seam on a deep crouch. A
        // vertical offset alone would shorten the panel into the belt.
        if (k) {
            q = motionCompose(q, humanoidPitch(-.93*fold))
            before = motionCompose(before, humanoidPitch(-.93*lastFold))
        }
        const wind = motionMul(desired[k], air)
        const a = spring ? spring(k, wind, q, before) : wind
        const local = motionQuat(.5*a.x, .5*a.y, .5*a.z, Math.sqrt(1 - .25*motionDot(a, a)))
        const rotation = motionCompose(q, local)
        const goal = motionAdd(at, motionRotate(rotation, motionSub(bind[k], pivot)))
        const level = Math.max(floor + (k === 0 ? .25 : .19 - .092*fold),
            motionMix(goal.y, floor + (k === 0 ? .34 : k === 1 || k === 3 ? .177 : .214), fallen))
        return motionFrame(motionVec(goal.x, level, goal.z), rotation)
    }
    // A low elbow lifts the cloth behind it. When the glove crosses
    // high, the same folds gather towards the spine. Recover the old
    // contact from the carried seam so pressure releases over time.
    const back = motionVec(-.094, 1.231, .197), inverse = motionInverse(carrier)
    const elbow = motionRotate(inverse, motionSub(parts[5].position, hip.position))
    const wrist = motionRotate(inverse, motionSub(parts[6].position, hip.position))
    const cross = motionSmooth(wrist.y, .061, .261) * motionSmooth(elbow.x, -.451, -.234)
        * motionSmooth(elbow.z, .021, .162) * motionSmooth(elbow.y, .593, .437)
    const pressure = motionSmooth(elbow.y, .521, .319) * motionSmooth(elbow.x, -.461, -.307) *
        Math.max(motionSmooth(elbow.z, .058, .253), motionSmooth(wrist.z, -.052, .179)) * (1-cross)
    const base = motionSub(back, root)
    const contact = previous ? motionSub(motionRotate(motionInverse(old),
        motionSub(motionLocal(previous.yoke, motionSub(back, bind[0])), previous.hip.position)), base) : motionVec()
    const tuck = air * Math.max(.129*cross + .029*pressure, .823*Math.min(contact.x, .13))
    const push = air * Math.max(.093*pressure + .025*speed, .855*Math.min(contact.z, .12))
    const shoulder = motionAdd(hip.position, motionRotate(carrier,
        motionAdd(base, motionVec(tuck, .37*push + .004*cross, push))))
    const yoke = hang(0, back, shoulder, carrier, old)
    const coat = motionVec(-.303, .904, .333)
    const loop = motionLocal(yoke, motionSub(coat, bind[0]))
    const belt = motionVec(-.111, .792, .207)
    const seam = motionLocal(hip, motionSub(belt, root))
    const upper = (k: number) => hang(k, coat, loop, yoke.rotation, previous ? previous.yoke.rotation : yoke.rotation)
    const lower = (k: number) => hang(k, belt, seam, hip.rotation, previous ? previous.hip.rotation : hip.rotation)
    return [yoke, upper(1), lower(2), upper(3), lower(4)]
}

function briarCloth(w: World, kind: BriarKind, base: number, parts: readonly MotionPart[], salute = -1): void {
    if (kind !== "grafter") return
    const hip = parts[0], before = w.body(base)
    if (!before) return
    briarFingers(w, base, parts[6], salute)
    const drift = motionSub(hip.position, before.position)
    const jump = motionLength(drift) > .376
    const history = {
        hip: before, chest: w.body(base + 2)!, yoke: w.body(base + 70)!,
        foot: Math.min(w.body(base + 12)!.position.y, w.body(base + 15)!.position.y)
    }
    // Integrate twice the vector part of the shortest local rotation.
    // The old pivot supplies the angle. Only the angular step is stored.
    // The bound on that step also keeps the square root real.
    const bend: BriarFold = (k, target, carrier, old) => {
        const id = base + 70 + k, pivot = w.body(id)!
        const key = "pleat_" + id + "_"
        const rest = motionSlerp(old, carrier, k ? .18 : .065)
        const q = motionCompose(motionInverse(rest), pivot.rotation)
        const e = motionMul(motionVec(q.x, q.y, q.z), q.w < 0 ? -2 : 2)
        const reset = jump || motionLength(e) > 1.18
        const v = motionVec(w.value(key + "x"), w.value(key + "y"), w.value(key + "z"))
        const dv = motionAlong(motionMul(v, k === 0 ? .595 : .782),
                               motionSub(target, e), k === 0 ? .199 : k === 1 || k === 2 ? .074 : .052)
        const step = reset ? motionVec() : motionMul(dv, 1/Math.max(1, motionLength(dv)/.071))
        w.set(key + "x", step.x)
        w.set(key + "y", step.y)
        w.set(key + "z", step.z)
        return reset ? target : motionAdd(e, step)
    }
    const goal = briarDrape(parts, w.tick, jump ? motionVec() : drift, bend, jump ? undefined : history)
    for (let k = 0; k < goal.length; k++) {
        const pivot = w.body(base + 70 + k)!, p = goal[k].position, q = goal[k].rotation
        pivot.place(p.x, p.y, p.z)
        pivot.turn(q.x, q.y, q.z, q.w)
    }
}

// The closed glove is the bind pose. Every pivot follows the same wrist
// outside the salute. The free fingers uncurl in order and fold back in reverse.
function briarFingers(w: World, base: number, hand: MotionFrame, age: number): void {
    const set = (slot: number, pose: MotionFrame) => {
        const pivot = w.body(base + 75 + slot)!, p = pose.position, q = pose.rotation
        pivot.place(p.x, p.y, p.z)
        pivot.turn(q.x, q.y, q.z, q.w)
    }
    if (age <= 86 || age >= 151) {
        for (let i=0; i<7; i++) set(i, hand)
        return
    }
    const turn = (parent: MotionFrame, center: Vec3, local: Quat) => {
        const rotation = motionCompose(parent.rotation, local)
        return motionFrame(motionSub(motionLocal(parent, center), motionRotate(rotation, center)), rotation)
    }
    const spread = (curl: number, fan: number) => motionCompose(
        motionAxis(motionVec(0,0,1), fan), motionAxis(motionVec(0,1,0), curl)
    )
    set(0, hand)
    const thumb = humanoidPulse(age,86,109,117,151)
    set(6, turn(hand, motionVec(-.035,.021,.022), spread(-.269*thumb, .803*thumb)))
    const reach = humanoidPulse(age,92,113,119,145)
    const knuckles = turn(hand, motionVec(.040,0,-.017), spread(.698*reach, 0))
    set(1, knuckles)
    for (let i=0; i<4; i++) {
        const open = humanoidPulse(age,96+2*i,111+2*i,122-i,146-2*i)
        const joint = motionVec([.059,.056,.049,.040][i], .033-.022*i,.016)
        const extend = motionAxis(motionVec(0,1,0), (1.296-.075*i)*open)
        const fan = humanoidPitch((-.213+.139*i)*open)
        set(2+i, turn(knuckles, joint, motionCompose(fan, extend)))
    }
}
