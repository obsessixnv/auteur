function briarFootPitch(q: Quat): number {
    return Math.asin(motionClamp(motionRotate(q,motionVec(0,0,1)).y,-1,1))
}

// The ground solver rolls around the tip of a rectangular sole. Follow
// the rounded welt through its last centimetre of support in a walk.
function briarSettleToe(parts: MotionPart[],slot: number,ground: MotionGround,floor: number,walk: number) {
    const foot = parts[slot]
    const pitch = briarFootPitch(foot.rotation)
    if (pitch<.03 || pitch>.814) return
    const edge = motionLocal(foot,briarRim(slot===12,pitch))
    const gap = edge.y-floor
    if (gap<=0 || gap>.014 || ground(edge)?.point.y!==floor) return
    const dy = gap*walk*motionSmooth(gap,.014,.010)
    foot.position = motionAdd(foot.position,motionVec(0,-dy))
    briarBentLeg(parts,slot,1,motionRotate(parts[slot-2].rotation,motionVec(1)))
}

// Leave room for the raised toe plate as the heel comes up. Carry the
// actual contact forward until release, even if the player stops early.
function briarShoeRoom(w: World,mem: string,foot: MotionFrame,old: MotionFrame,ground: MotionGround,
                       rim: Vec3,age: number,phase: number,level: number,power: number) {
    const arriving = phase>.64
    const key = arriving ? mem+"g" : mem
    const back = motionRotate(motionYaw(w.value(key+(arriving ? "turn" : "yaw"))),motionVec(0,0,1))
    const mark = phase===1 ? foot.position : motionVec(w.value(key+"x"),level,w.value(key+"z"))
    const here = ground(mark), next = ground(motionAlong(mark,back,-.218))
    if (!here || !next || next.point.y-here.point.y<=.046) return
    if ((!phase || phase===1) && motionLocal(foot,rim).y-here.point.y>=.104) return
    if (age>0) {
        const shift = arriving ? motionSmooth(phase,.64,.92) : motionSmooth(phase,.285,.025)
        foot.position = motionAlong(foot.position,back,.042*power*shift)
        return
    }
    const neutral = (frame: MotionFrame) => {
        const edge = motionRotate(frame.rotation,motionVec(0,0,1))
        const b = humanoidBlock
        return motionAlong(frame.position,motionSub(edge,back),edge.y>0 ? -b.toe : b.rear)
    }
    const d = motionSub(neutral(old),neutral(foot))
    if (Math.hypot(d.x,d.z)<.061)
        foot.position = motionAdd(foot.position,motionVec(d.x,0,d.z))
}

// Roll about the same point until the knee releases. As the calf rises,
// test the crest of the cap too. It projects beyond the leather toe.
function briarCalf(foot: MotionFrame,ground: MotionGround,left: boolean,delta: number,pitch: number,
                   clear: number,gap: number) {
    const toe = motionVec(0,0,-humanoidBlock.toe)
    const mark = motionLocal(foot,toe)
    foot.rotation = motionCompose(foot.rotation,humanoidPitch(-delta))
    const p = motionSub(mark,motionRotate(foot.rotation,toe))
    const edge = motionAdd(p,motionRotate(foot.rotation,briarRim(left,pitch)))
    const floor = ground(edge)
    const dy = floor ? floor.point.y+clear-edge.y : 0
    const base = motionAdd(p,motionVec(0,dy < -gap ? 0 : dy))
    const shoe = briarWelt(base,foot.rotation,ground)
    foot.position = briarStrikeCap(shoe,foot.rotation,ground,left,false)
    for (const sign of [-1,1]) {
        const point = motionLocal(foot,motionVec((left ? .009 : -.009)+.012*sign,.056,-.165))
        const stone = ground(point)
        if (!stone || stone.point.y<=point.y) continue
        const axis = motionRotate(foot.rotation,motionVec(0,0,1))
        const back = motionUnit(motionVec(axis.x,0,axis.z))
        const room = ground(motionAlong(point,back,.012))
        if (room && room.point.y<=point.y) foot.position = motionAlong(foot.position,back,.0036)
    }
}

// In a walk, lift up the face of the riser before swinging over it.
// Clearing the whole rise in a single frame snaps the knee shut.
function briarLiftToe(foot: MotionFrame,old: MotionFrame,ground: MotionGround) {
    const dy = foot.position.y-old.position.y
    if (dy<=.064) return
    const mark = motionBlend(old.position,foot.position,.064/dy)
    for (const sign of [-1,1]) {
        const base = motionRotate(foot.rotation,motionVec(.033*sign,.016,-.168))
        const lip = motionRotate(foot.rotation,motionVec(.023*sign,.059,-.167))
        const step = ground(motionAdd(mark,lip))
        if (step && step.point.y>mark.y+base.y) {
            foot.position = motionVec(old.position.x,mark.y,old.position.z)
            foot.rotation = old.rotation
            return
        }
    }
    foot.position = mark
}

// Keep the stride clock and landing order. As the body climbs the next
// tread the trailing ankle has to extend, or a straight leg can pull
// the waist down the stair. Finish the rise even when braking at the top.
function briarAscent(w: World,f: CombatView,parts: MotionPart[],ground: MotionGround,height: number) {
    const speed = motionLength(f.velocity)
    const forward = motionRotate(motionYaw(f.yaw),motionVec(0,0,-1))
    const direction = motionDot(f.velocity,forward)/Math.max(1,speed)
    const power = motionSmooth(speed,1.52,3.184)*motionSmooth(direction,.745,.94)
    const prefix = humanoidPrefix(f.actor.id)
    const hipY = parts[0].position.y
    const settle = w.body(f.actor.id)!.position.y-.046-hipY
    if (!power && settle<=0 && w.value(prefix+"run")<.002) return
    const front = ground(motionAlong(f.position,forward,.515))
    const rear = ground(motionAlong(f.position,forward,-.849))
    if (!front || !rear) return
    if (front.point.y-rear.point.y<.048) {
        const walk = motionSmooth(speed,4.021,3.31)
        if (front.point.y===rear.point.y && walk && power)
            for (const slot of [12,15]) briarSettleToe(parts,slot,ground,rear.point.y,walk)
        return
    }
    const b = humanoidBlock
    const link = b.thigh+b.shin-.003
    const ankle = motionVec(0,b.ankle,b.heel)
    const run = motionSmooth(speed,3.33,4.32)
    const reach = (leg: Vec3,length: number) => Math.sqrt(Math.max(.04,length*length-leg.x*leg.x-leg.z*leg.z))
    let lift = Math.max(0,f.position.y+height-hipY)*power
    const lengths: number[] = []
    for (const slot of [12,15]) {
        const left = slot===12
        const mem = prefix+(left ? "l" : "r")
        const foot = parts[slot], old = w.body(foot.id)!
        const hip = parts[slot-2].position
        const age = w.value(mem+"age"), span = w.value(mem+"span")
        const phase = age>0 ? (age+1)/span : 0
        const swing = phase>0 && phase<1
        const pitch = briarFootPitch(foot.rotation)
        briarShoeRoom(w,mem,foot,old,ground,briarRim(left,pitch),age,phase,f.position.y,power)
        const leg = () => motionSub(hip,motionLocal(foot,ankle))
        const trail = motionDot(leg(),forward)
        const prior = briarFootPitch(old.rotation)
        const goal = motionSmooth(trail,.05,.444)*(1.174-.159*run)*power
        const delta = motionClamp(goal,prior-.18,prior+.23)-pitch
        if (trail>-.06 && delta>0 && age<span*.42) {
            const clear = swing ? (.018+.020*run)*motionSmooth(phase,.05,.255) : 0
            briarCalf(foot,ground,left,delta,pitch+delta,clear,age<-.57*span ? .011 : .034)
        }
        if (trail>.188 && !run && phase<.356) briarLiftToe(foot,old,ground)
        const d = leg()
        if (!swing) {
            const takeoff = (.28+.72*run)*motionSmooth(trail,.193,.374)
            const limit = Math.max(0,reach(d,link)-d.y)
            lift = motionMix(Math.min(lift,limit),lift,takeoff)
        }
        // Keep a soft knee and draw the calf under the thigh in flight.
        const push = motionSmooth(motionDot(d,forward),.215,.36)
        const length = link-.012*power*(.35+.65*run)*push-.117*power*humanoidPulse(phase,.02,.395,.5,.844)
        lengths.push(reach(d,length)-d.y)
    }
    lift = Math.max(0,motionClamp(lift,settle,settle+.095))
    const up = motionVec(0,lift)
    for (const slot of [0,1,2,3,4,5,6,7,8,9,10,13,16,17])
        parts[slot].position = motionAdd(parts[slot].position,up)
    for (const slot of [12,15]) {
        const rise = lift-lengths[slot===12 ? 0 : 1]
        if (rise>0) parts[slot].position = motionAdd(parts[slot].position,motionVec(0,rise))
        briarBentLeg(parts,slot,1,motionRotate(parts[slot-2].rotation,motionVec(1)))
    }
}
