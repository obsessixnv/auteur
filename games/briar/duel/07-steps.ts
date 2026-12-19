// The root travels on the exact steps. A landing needs room for a boot
// in front of the ankle as well. Find a nearby riser in the walkable
// surface and move the mark away from the edge before solving the knee.
function briarTread(ground: MotionGround, size: number, level: number, found: () => void): MotionGround {
    const radius = Math.min(.207,.166*size)
    return at => {
        const surface = ground(at)
        if (!surface || surface.normal.y < .999) return surface
        // The planner asks for landing marks in the root plane. Let the
        // returning ankle follow the arc between them. The toe and heel
        // below test the actual terrain along that arc.
        if (Math.abs(at.y-level) > .000001) return {point:at,normal:surface.normal}
        let point = surface.point
        for (const axis of [motionVec(0,0,1),motionVec(1)]) {
            for (const sign of [-1,1]) {
                const end = ground(motionAlong(point,axis,sign*radius))
                if (!end || Math.abs(end.point.y-point.y) < .045) continue
                let lo = 0, hi = radius
                for (let i=0; i<6; ++i) {
                    const mid = (lo+hi)*.5
                    const top = ground(motionAlong(point,axis,sign*mid))
                    if (top && Math.abs(top.point.y-point.y) < .045) lo = mid
                    else hi = mid
                }
                found()
                const higher = end.point.y > point.y && lo < radius*.56
                const mark = motionAlong(point,axis,sign*(higher ? hi+radius : lo-radius))
                point = motionVec(mark.x,higher ? end.point.y : point.y,mark.z)
                break
            }
        }
        return {point,normal:surface.normal}
    }
}

// The weight transfers across a tread rather than jumping the instant
// the controller crosses a riser. Keep all other movement in world metres.
function briarCarriage(w: World,f: CombatView,ground: MotionGround,pose: BriarPerformance): CombatView {
    const root = f.position
    let rise = 0, slope = motionVec()
    for (const axis of [motionVec(0,0,1),motionVec(1)]) {
        const low = ground(motionAlong(root,axis,-.253))
        const high = ground(motionAlong(root,axis,.253))
        if (!low || !high || Math.abs(low.point.y-high.point.y)<.045) continue
        let y = 0
        for (let i=-5; i<=5; ++i) {
            const step = ground(motionAlong(root,axis,.044*i))
            if (step) y += motionClamp(step.point.y-root.y,-.224,.224)
        }
        rise += y/11
        slope = motionAlong(slope,axis,high.point.y-low.point.y)
    }
    if (!f.move && !f.stagger && !f.fallen) {
        const up = motionClamp(motionDot(slope,f.velocity)/.56,-1,1)
        pose.body[5] += up*7
        pose.body[2] += .044*up
        if (!f.fresh) {
            const pelvis = w.body(f.actor.id)!.position
            const hip = pose.body[1]*f.actor.height/humanoidBlock.height
            const lag = pelvis.y-root.y-hip
            rise = motionClamp(rise,lag-.065,lag+.071)
        }
    }
    if (!rise) return f
    return {...f,position:motionVec(root.x,root.y+rise,root.z)}
}

// The planner's rest marks lie in the root plane. On a stair one
// foot may be a full rise away from that plane even after it has landed
// exactly where we asked. Hold the stance when both projected marks fit.
function briarStand(w: World,f: CombatView,style: HumanoidStyle): HumanoidDrive {
    if (f.move || f.fallen || f.stagger || f.fresh) return f
    const size = f.actor.height/humanoidBlock.height
    if (motionLength(f.velocity) > .14*size) return f
    const prefix = humanoidPrefix(f.actor.id)
    if (w.value(prefix+"lage") > 0 || w.value(prefix+"rage") > 0 ||
        Math.abs(humanoidTurn(w.value(prefix+"yaw"),f.yaw)) > .026) return f
    const root = motionFrame(f.position,motionYaw(f.yaw))
    for (const side of [-1,1]) {
        const key = prefix+(side < 0 ? "l" : "r")
        const angle = humanoidTurn(w.value(key+"yaw"),f.yaw + .17*side)
        if (Math.abs(angle) > .22) return f
        const local = motionVec(side*(f.guard ? .223 : .168),0,side*.107-.043)
        const point = motionLocal(root,motionMul(local,size))
        const end = style.ground!(point)?.point ?? point
        const mark = motionVec(w.value(key+"x"),w.value(key+"y"),w.value(key+"z"))
        if (motionLength(motionSub(end,mark)) > .058*size) return f
    }
    style.plants = []
    return {...f,move:{id:f.guard ? -1 : 0,kind:"stance",windup:0,active:1,recovery:0}}
}

// Keep steering against the corrected mark in the second half of a step.
// Otherwise the uncorrected prediction can cross the edge of a stair on
// the last picture and send the heel back to the neighbouring tread.
function briarFinishStep(w: World,f: CombatView,style: HumanoidStyle): void {
    if (f.fresh || f.fallen) return
    const m = humanoidMemoryAt(w,f.actor.id)
    if (m.mode !== (f.stagger ? -2 : f.move?.id ?? (f.guard ? -1 : 0))) m.lstep = m.rstep = 0
    humanoidStep(f,m,style)
    for (const side of [-1,1]) {
        const foot = humanoidFootState(m,side)
        if (foot.age <= 0 || foot.age < foot.span*.57) continue
        const goal = motionVec(foot.goal.x,f.position.y,foot.goal.z)
        const mark = style.ground!(goal)?.point
        if (!mark) continue
        const key = humanoidPrefix(f.actor.id)+(side<0?"lg":"rg")
        if (mark.x !== goal.x) w.set(key+"x",mark.x)
        if (mark.z !== goal.z) w.set(key+"z",mark.z)
    }
}

// A swinging sabaton has to clear the next riser before the ankle
// passes over it. Limit steering in flight, then solve the links again
// around the constrained ankle. Contact poses keep the original anchor.
function briarBoot(w: World,f: CombatView,parts: MotionPart[],slot: number,ground: MotionGround,align = false) {
    if (f.fresh || f.fallen) return
    const mem = humanoidPrefix(f.actor.id)+(slot === 12 ? "l" : "r")
    const age = w.value(mem+"age")
    const span = w.value(mem+"span")
    const foot = parts[slot], old = w.body(foot.id)!
    const size = f.actor.height/humanoidBlock.height
    const swing = age > 0 && age+1 < span
    const b = humanoidBlock
    let pos = foot.position, q = foot.rotation
    if (swing) {
        pos = humanoidLimitReach(old.position,pos,.195*size,false)
        const angle = motionLength(motionSpin(old.rotation,q))
        if (angle > .52) q = motionSlerp(old.rotation,q,.52/angle)
    }
    const next = motionFrame(pos,q)
    const velocity = motionSub(pos,old.position)
    let lift = 0
    for (const z of [-b.toe,b.rear]) for (const side of [-1,1]) {
        const p = motionLocal(next,motionVec(.042*size*side,0,z*size))
        const here = ground(p)
        if (!here) continue
        lift = Math.max(lift,here.point.y-p.y)
        if (swing && age < span*.76) {
            const there = ground(motionAdd(p,velocity))
            if (there && there.point.y > here.point.y+.05) lift = Math.max(lift,there.point.y-p.y-.073)
        }
    }
    if (!align && lift < .00001 && pos === foot.position && q === foot.rotation) return
    const ankle = motionAdd(motionLocal(next,motionVec(0,b.ankle*size,b.heel*size)),motionVec(0,lift))
    const thigh = parts[slot-2], knee = parts[slot-1]
    const axis = motionRotate(thigh.rotation,motionVec(1))
    const pole = motionCross(axis,motionSub(ankle,thigh.position))
    const leg = motionHinge(thigh.position,ankle,pole,b.thigh*size,b.shin*size)
    thigh.rotation = motionAlign(motionSub(thigh.position,leg.joint),axis)
    knee.position = leg.joint
    knee.rotation = motionAlign(motionSub(leg.joint,leg.end),axis)
    foot.position = motionAdd(motionAdd(pos,motionVec(0,lift)),motionSub(leg.end,ankle))
    foot.rotation = q
}

// The Grafter loads the rear toe while the lead heel travels. A flat
// rear boot on a lower tread would drag the pelvis down into a split.
// Both knees need solving again after this change in support.
function briarHeave(w: World,f: CombatView,parts: MotionPart[],raise: number,ground: MotionGround): boolean {
    const t = f.age+1
    const load = humanoidPulse(t,17,29,33,42)
    if (!load || f.fresh || f.fallen || f.stagger) return false
    const b = humanoidBlock
    const foot = parts[15], v = motionVec(0,0,-b.toe)
    const toe = motionLocal(foot,v)

    // Sample ahead of the planted mark. The boot in flight crosses the
    // riser before landing and would give a different answer halfway up.
    const key = humanoidPrefix(f.actor.id)+"r"
    const mark = motionVec(w.value(key+"x"),w.value(key+"y"),w.value(key+"z"))
    const facing = motionYaw(w.value(key+"yaw"))
    const front = ground(motionAdd(mark,motionRotate(facing,motionVec(0,0,-.279))))
    const step = front ? motionSmooth(front.point.y-mark.y,.038,.145) : 0

    // Keep the face of the steel toe against the riser as the heel
    // comes up. Its lower lip projects 14 mm past the leather sole.
    const face = motionVec(0,.064,-.014)
    const old = motionRotate(foot.rotation,face)
    foot.rotation = motionCompose(foot.rotation,humanoidPitch(-1.145*load))
    const roll = motionSub(old,motionRotate(foot.rotation,face))
    const cap = motionRotate(foot.rotation,motionVec(0,.018,-.014))
    const arch = .136*step*humanoidPulse(t,28,30.5,31,39)
    const shift = motionVec(roll.x*step,arch-Math.min(0,cap.y),roll.z*step)
    foot.position = motionAdd(motionSub(toe,motionRotate(foot.rotation,v)),shift)

    // Ease into support as the weight comes forward. Leave enough bend
    // in both knees and the elbow for the moving sword to keep its arc.
    const rise = f.position.y+.684-parts[0].position.y, ease = .083
    if (rise <= -ease) return true
    let lift = (rise >= ease ? rise : (rise+ease)**2/(4*ease))*motionSmooth(t,42,37)
    const leg = b.thigh+b.shin-.004
    for (const slot of [12,15]) {
        const ankle = motionLocal(parts[slot],motionVec(0,b.ankle,b.heel))
        const hip = motionSub(parts[slot-2].position,ankle)
        lift = Math.min(lift,Math.sqrt(Math.max(0,leg*leg-hip.x*hip.x-hip.z*hip.z))-hip.y)
    }
    const upper = parts[7], fore = parts[8], hand = parts[9]
    const arm = b.upper+b.forearm-.0025
    const d = motionSub(upper.position,hand.position)
    const across = d.x*d.x+d.z*d.z
    lift = Math.min(lift,Math.sqrt(Math.max(0,arm*arm-across))-d.y)
    if (across < .148**2 && d.y < 0) lift = Math.min(lift,-d.y-Math.sqrt(.148**2-across))
    if (lift <= 0) return true
    const up = motionVec(0,lift)
    for (const slot of [0,1,2,3,4,5,6,7,10,13,17])
        parts[slot].position = motionAdd(parts[slot].position,up)
    const follow = humanoidArm(upper.position,hand.position,motionYaw(f.yaw),1,1,raise,false,w.body(upper.id)!.rotation)
    upper.rotation = follow[0].rotation
    fore.position = follow[1].position
    fore.rotation = follow[1].rotation
    humanoidGrip([upper,fore,hand],parts[16].rotation,w.body(hand.id)!.rotation)
    return true
}

// Open the Warden's knee as he coils behind the pavise. The ankle
// follows its mark while both links turn around the hip-to-ankle line.
function briarRamStep(w: World,f: CombatView,parts: MotionPart[]) {
    const ram = f.move?.id === 2 && !f.stagger && !f.fallen
    let angle = ram ? -.84*humanoidPulse(f.age+1,9,19,21,31) : 0
    if (f.fresh || f.fallen >= 12 || !angle && !f.stagger && !f.fallen) return
    const b = humanoidBlock, size = f.actor.height/b.height
    const thigh = parts[10], shin = parts[11]
    const ankle = motionLocal(parts[12],motionVec(0,b.ankle*size,b.heel*size))
    const axis = motionUnit(motionSub(ankle,thigh.position))
    if (!ram) {
        // Unwind over several pictures when a hit interrupts the ram.
        const lateral = (q: Quat) => {
            const x = motionRotate(q,motionVec(1))
            return motionUnit(motionAlong(x,axis,-motionDot(x,axis)))
        }
        const now = lateral(thigh.rotation), last = lateral(w.body(thigh.id)!.rotation)
        const turn = Math.atan2(motionDot(axis,motionCross(now,last)),motionDot(now,last))
        angle = motionClamp(turn+.196,-.84,0)
        if (!angle) return
    }
    const fold = motionAxis(axis,angle)
    thigh.rotation = motionCompose(fold,thigh.rotation)
    shin.rotation = motionCompose(fold,shin.rotation)
    shin.position = motionAdd(thigh.position,motionRotate(fold,motionSub(shin.position,thigh.position)))
}
