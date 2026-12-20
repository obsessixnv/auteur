// The march starts from a long right support. The left heel is already
// unloaded, bringing the shoulder on that side forward to balance it.
// Keep each boot at its own mark until the planner actually lifts it.
interface BriarBearing { left: number, right: number, load: number }

function briarBearing(w: World,f: CombatView): BriarBearing | undefined {
    const key = "bearing"+f.actor.id
    const saved = w.value(key)
    // A cut or a respawn can request a fresh pose on an existing
    // actor far from its first stance. Leave those marks to the scene.
    if (f.fresh && w.value(combatPrefix(f.actor.id)+"ready")) {
        if (saved) w.set(key,0)
        return
    }
    if (!saved && !f.fresh) return
    const prefix = humanoidPrefix(f.actor.id)
    // Each of the two three-bit counters keeps a foot down at one.
    // Two through six gather the stance into guard, even on a tap.
    // A landing clears that foot for the rest of the march.
    const guarding = w.value(prefix+"mode")===-1
    let held = 0
    const step = (side: string, bit: number) => {
        let hold = f.fresh ? 1 : (saved >> bit) & 7
        if (!hold || f.fallen) return 0
        const base = prefix+side
        const age = f.fresh ? -1 : w.value(base+"age")
        const span = w.value(base+"span")
        if (age>0 && age+1>=span) return 0
        const passing = age<=0 && (guarding || f.guard) &&
            w.value(prefix+(side==="l" ? "rage" : "lage"))>0
        if (!f.fresh && (hold>1 || passing || f.guard && !guarding && age>0)) ++hold
        if (hold>6) return 0
        held |= hold << bit
        const weight = motionSmooth(hold,7,1)
        return age>0 ? weight*motionSmooth((age+1)/span,1,0) : weight
    }
    const left = step("l",0), right = step("r",3)
    if (saved !== held) w.set(key,held)
    if (held) return {left,right,load:Math.min(left,right)}
}

function briarPosture(f: CombatView,p: BriarPerformance,load: number) {
    if (!load || f.guard || f.stagger || f.fallen) return 0
    const breath = f.clock*.041+f.actor.id*1.37
    const air = Math.sin(breath)+.16*Math.sin(2*breath+.6)
    const sway = Math.sin(breath*.53+.46), drag = Math.sin(breath-.69)
    const mix = (before: number[],after: number[]) => {
        for (let i=0;i<before.length;++i) before[i] = motionMix(before[i],after[i],load)
    }
    mix(p.body,[.045+.006*sway,.911+.006*air,-.044,-13,15+1.6*sway,
                4-.8*air,-4.5,-8+.77*drag,.059])
    if (!f.move) mix(p.hilt,[.424,.767+.008*air,.109+.009*drag,125+1.4*sway,-34+.7*drag,97])
    mix(p.free,[-.302,.816+.006*air,-.246-.021*drag,-18])
    p.gaze = (p.gaze ?? 0)+.03*load
    return 5.2*load
}

function briarRim(left: boolean,pitch: number) {
    const s = left ? 1 : -1
    return pitch<.115 ? motionVec(.005*s,0,-.106) :
           pitch<.381 ? motionVec(.009*s,.003,-.132) :
           pitch<.487 ? motionVec(.010*s,.009,-.147) : motionVec(.009*s,.018,-.164)
}

// As the body passes the supporting knee, follow the rounded sole
// over the straight welt, the rising lip, then the end of the plate.
function briarLaunch(foot: MotionFrame,hip: Vec3,ground: MotionGround,left: boolean): void {
    const b = humanoidBlock
    const ankle = motionLocal(foot,motionVec(0,b.ankle,b.heel))
    const leg = motionSub(ankle,hip)
    const axis = motionRotate(foot.rotation,motionVec(0,0,1))
    const pitch = Math.asin(motionClamp(axis.y,-1,1))
    const trail = motionDot(leg,motionVec(axis.x,0,axis.z))
    const drive = .342*motionSmooth(trail,.162,.425)
    const extension = motionLength(leg)-.843
    const up = motionClamp(Math.max(drive-pitch,6.6*extension),0,Math.min(.176,.91-pitch))
    if (up<=0) return
    const before = briarRim(left,pitch), after = briarRim(left,pitch+up)
    const point = motionLocal(foot,before)
    const q = motionCompose(foot.rotation,humanoidPitch(-up))
    const p = motionSub(point,motionRotate(q,before))
    const edge = motionAdd(p,motionRotate(q,after))
    const soil = ground(edge)
    if (!soil || Math.abs(soil.point.y-edge.y)>.03) return
    foot.position = motionAdd(p,motionVec(0,soil.point.y-edge.y))
    foot.rotation = q
}

function briarFirstLift(w: World,f: CombatView,parts: MotionPart[],slot: number,
                        amount: number,ground: MotionGround): boolean {
    const foot = parts[slot]
    const left = slot===12, side = left ? -1 : 1
    const base = motionVec(left ? -.014 : .112,0,left ? .317 : -.148)
    const yaw = left ? -.302 : .063
    // The corner of the welt stays down when turning on the unloaded toe.
    const tip = left ? motionVec(.010,.009,-.147) : motionVec(0,0,.113)
    const pitch = left ? -.421 : 0
    if (amount === 1) {
        if (f.fresh) {
            const root = motionFrame(f.actor.spawn,motionYaw(f.actor.yaw))
            const place = motionLocal(root,base)
            foot.rotation = motionCompose(motionYaw(f.actor.yaw+yaw),humanoidPitch(pitch))
            const mark = motionAdd(place,motionRotate(foot.rotation,tip))
            foot.position = motionAdd(place,motionVec(0,(ground(mark)?.point.y ?? place.y)-mark.y))
        } else {
            const old = w.body(foot.id)!
            const axis = motionRotate(old.rotation,motionVec(0,0,-1))
            const heading = Math.atan2(axis.x,-axis.z)
            const pivot = humanoidTurn(heading,f.yaw+yaw)
            const turn = motionClamp(pivot,-.174,.174)*motionSmooth(Math.abs(pivot),.049,.14)
            foot.rotation = turn ? motionCompose(motionYaw(turn),old.rotation) : old.rotation
            const contact = turn && axis.y<-.001 ? briarRim(left,Math.asin(motionClamp(-axis.y,0,1))) : tip
            foot.position = motionSub(motionLocal(old,contact),motionRotate(foot.rotation,contact))
        }
        const leg = parts[slot-2]
        if (!f.fresh && !f.guard && !f.move && motionLength(f.velocity)>.14)
            briarLaunch(foot,leg.position,ground,left)
        const across = -side*motionDot(motionSub(foot.position,leg.position),motionRotate(motionYaw(f.yaw),motionVec(1)))
        const splay = .41*side*motionSmooth(across,.036,.282)
        briarBentLeg(parts,slot,1,motionRotate(motionCompose(motionYaw(splay),leg.rotation),motionVec(1)))
        return true
    }
    // Carry the offset from the ordinary heel mark through takeoff.
    const origin = humanoidPrefix(f.actor.id)+(left ? "l" : "r")
    const facing = w.value(origin+"yaw")-.17*side
    const angle = motionYaw(facing)
    const d = motionSub(base,motionVec(side*.168,0,side*.107-.043))
    const turn = humanoidTurn(facing,f.yaw)
    foot.position = motionAlong(foot.position,motionRotate(angle,d),amount)
    const gather = w.value(origin+"age")<=0
    if (gather) foot.position = motionAdd(foot.position,motionVec(0,.098*4*amount*(1-amount)))
    if (f.guard || gather) {
        const shift = humanoidPulse(amount,0,.107,.82,1)
        const aside = motionSmooth(Math.abs(turn),.09,.61)
        foot.position = motionAlong(foot.position,motionRotate(angle,motionVec(side)),shift*aside*(gather ? .228 : .151))
    }
    if (f.move?.kind==="evade") {
        const axis = motionRotate(motionYaw(f.yaw),motionVec(side))
        const along = motionDot(motionUnit(f.velocity),motionRotate(motionYaw(f.yaw),motionVec(0,0,side)))
        const inward = motionSmooth(motionDot(axis,f.velocity),.27,-1.15)*motionSmooth(along,.67,.91)
        const widen = humanoidPulse(amount,.024,.314,.908,.999)
        foot.position = motionAlong(foot.position,axis,inward*widen*.147)
    }
    // When turning back around the supporting toe, lead with the knee.
    const wrap = !f.move ? motionSmooth(-side*turn,.51,1.22)*humanoidPulse(amount,0,.068,.43,.84) : 0
    if (wrap)
        foot.position = motionAlong(foot.position,motionRotate(motionYaw(f.yaw),motionVec(0,0,-1)),.263*wrap)
    foot.rotation = motionCompose(motionYaw((yaw-side*.17+turn)*amount),foot.rotation)
    if (left) {
        const mark = motionLocal(foot,tip)
        const roll = pitch*amount*amount
        foot.rotation = motionCompose(foot.rotation,humanoidPitch(roll))
        foot.position = motionSub(mark,motionRotate(foot.rotation,tip))
    }
    return false
}

// A late turn into guard can put a toe across the path of the other
// heel. Separate the moving shoes at the ball of the foot before their
// edges meet. A sole carrying weight can stay on its mark.
function briarPassBoots(f: CombatView,parts: MotionPart[]) {
    const l = parts[12], r = parts[15]
    if (motionLength(motionSub(l.position,r.position))>.619) return
    const shoe = (boot: MotionFrame) => ({
        a:motionLocal(boot,motionVec(0,.048,-.109)),
        b:motionLocal(boot,motionVec(0,.089,.082))
    })
    const left = shoe(l), right = shoe(r)
    const shin = (k: number) => ({
        a:parts[k-1].position,b:motionLocal(parts[k],motionVec(0,humanoidBlock.ankle,humanoidBlock.heel))
    })
    const between = (a: MotionSegment,b: MotionSegment) => {
        const pair = motionClosest(a,b)
        return motionSub(pair.b,pair.a)
    }
    let delta = between(left,right)
    for (const d of [between(left,shin(15)),between(shin(12),right)])
        if (motionLength(d)<motionLength(delta)) delta = d
    const margin = .196-motionLength(delta)
    if (margin<=0) return
    const axis = motionRotate(motionYaw(f.yaw),motionVec(1))
    const d = motionUnit(motionVec(delta.x,0,delta.z),axis)
    const n = motionUnit(motionBlend(d,axis,.31),axis)
    const a = motionSmooth(Math.min(left.a.y-.048,left.b.y-.089)-f.position.y,.004,.058)
    const b = motionSmooth(Math.min(right.a.y-.048,right.b.y-.089)-f.position.y,.004,.058)
    const push = (slot: number,share: number) => {
        if (!share) return
        const part = parts[slot]
        part.position = motionAlong(part.position,n,share*margin/Math.max(.58,a+b))
        briarBentLeg(parts,slot,1,motionRotate(parts[slot-2].rotation,motionVec(1)))
    }
    push(12,-a)
    push(15,b)
}
