// In a left bound the leading knee can run into its tassets while the
// trailing boot is finishing a previous step. Carry the weight towards
// that ankle on the way out and let it go as the right foot catches up.
function briarBound(w: World,f: CombatView,parts: MotionPart[],raise: number) {
    const move = f.move!, t = f.age+1
    const land = move.windup + move.active + 4  // trailing heel in briarEvade
    if (f.fresh || t <= move.windup+1 || t > land) return
    const dodge = w.value(combatPrefix(f.actor.id)+"dodge")
    const left = motionSmooth(Math.sin(dodge-f.yaw),-.91,-.981)
    if (!left) return

    const facing = motionYaw(f.yaw)
    const side = motionRotate(facing,motionVec(1))
    const b = humanoidBlock
    const hip = parts[0].position
    const delta = motionSub(parts[15].position,hip)
    const flat = motionVec(delta.x,0,delta.z)
    const line = motionUnit(flat,side)
    const lag = motionSmooth(motionLength(flat),.35,1.02)*motionSmooth(motionDot(side,delta),.245,.527)
    const trail = humanoidPrefix(f.actor.id)+"r"
    const catchup = w.value(trail+"step")>0 ? Math.min(7,w.value(trail+"span")) : 0
    const phase = humanoidPulse(t,move.windup+.8,move.windup+2.75,land-catchup,land+.5)
    // Carry a little momentum through a late change of foot. Settle
    // before a strike can interrupt the recovery.
    const last = motionAlong(w.body(parts[0].id)!.position,f.velocity,1/60)
    const carry = motionDot(line,motionSub(last,hip))
    let shift = Math.min(.273,.083*(land+1-t),Math.max(.273*lag*phase*left,carry-.069))
    if (shift <= 0) return

    // Resolve the sideways reach first. Each limb gives a sphere centred
    // on a wrist or ankle. Only move as far as all four chains allow.
    const chains = [12,15,6,9].map(slot => {
        const foot = slot>=12
        const reach = foot ? b.thigh+b.shin-.001 : b.upper+b.forearm-.0025
        const tip = foot ? motionLocal(parts[slot],motionVec(0,b.ankle,b.heel)) : parts[slot].position
        const d = motionSub(parts[slot-2].position,tip)
        const along = motionDot(line,d)
        const across2 = Math.max(0,d.x*d.x+d.z*d.z-along*along)
        return {along,y:d.y,across2,reach,foot}
    })
    for (const {along,y,across2,reach} of chains)
        shift = Math.min(shift,Math.sqrt(Math.max(0,reach*reach-y*y-across2))-along)
    if (shift <= 0) return

    // Now lower into the landing. A hip-to-ankle span of .622 m keeps a
    // little space between the knee cops and the individual skirt plates.
    const low = f.position.y+.699+.096*motionSmooth(t,15,5.5)
    let up = low-hip.y, high = 1
    for (const {along,y,across2,reach,foot} of chains) {
        const horizontal2 = (along+shift)**2+across2
        high = Math.min(high,Math.sqrt(Math.max(0,reach*reach-horizontal2))-y)
        if (foot) up = Math.max(up,Math.sqrt(Math.max(0,.622**2-horizontal2))-y)
    }
    const lift = Math.max(0,Math.min(up,high))*motionSmooth(shift,0,.033)
    const offset = motionAdd(motionMul(line,shift),motionVec(0,lift))
    for (const slot of [0,1,2,3,4,7,10,13])
        parts[slot].position = motionAdd(parts[slot].position,offset)

    // Preserve the actual shoe marks, both grip points and the blade.
    const axis = motionRotate(motionInverse(facing),motionRotate(parts[0].rotation,motionVec(0,0,-1)))
    const turn = Math.atan2(axis.x,-axis.z)
    for (const slot of [10,13]) {
        const thigh = parts[slot], knee = parts[slot+1], toe = parts[slot+2]
        const ankle = motionLocal(toe,motionVec(0,b.ankle,b.heel))
        const cross = motionRotate(motionYaw(f.yaw+(slot===10 ? -.18 : .18)+.21*turn),motionVec(1))
        const pole = motionCross(cross,motionSub(ankle,thigh.position))
        const chain = motionHinge(thigh.position,ankle,pole,b.thigh,b.shin)
        thigh.rotation = motionAlign(motionSub(thigh.position,chain.joint),cross)
        knee.position = chain.joint
        knee.rotation = motionAlign(motionSub(chain.joint,ankle),cross)
    }
    for (const slot of [4,7]) {
        const upper = parts[slot], fore = parts[slot+1], hand = parts[slot+2]
        const chain = humanoidArm(upper.position,hand.position,facing,slot===4 ? -1 : 1,
                                  1,raise,false,w.body(upper.id)!.rotation)
        upper.rotation = chain[0].rotation
        fore.position = chain[1].position
        fore.rotation = chain[1].rotation
        humanoidGrip([upper,fore,hand],parts[slot===4 ? 17 : 16].rotation,w.body(hand.id)!.rotation)
    }
}
