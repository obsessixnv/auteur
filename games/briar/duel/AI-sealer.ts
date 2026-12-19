// The gardener reads the root and shoulder line, never the player's
// controls. Once she sets the shaft to her cheek the target is fixed.
function briarThornMark(f: CombatView,p: CombatView,m: BriarMind): Vec3 {
    const delta = motionSub(p.position,f.position)
    const flat = motionVec(delta.x,0,delta.z)
    const range = motionClamp(motionLength(flat),3.12,10.8)
    const angle = humanoidTurn(f.yaw,Math.atan2(flat.x,-flat.z))
    const yaw = f.yaw + motionClamp(angle,-.48,.48)
    m.aimx = f.position.x + Math.sin(yaw)*range
    m.aimz = f.position.z - Math.cos(yaw)*range
    m.aimy = f.position.y + motionClamp(delta.y+p.actor.height*.56,1.24-range*.39,1.24+range*.39)
    return motionVec(m.aimx,m.aimy,m.aimz)
}

function briarGardener(w: World,f: CombatView,p: CombatView,company: readonly CombatView[],
                       m: BriarMind,pack: BriarCompany): CombatIntent {
    if (f.move?.id===briarThornSpec.move) {
        if (m.armed && f.age<briarThornSpec.lock-1) briarThornMark(f,p,m)
        return {aim:m.armed ? motionVec(m.aimx,m.aimy,m.aimz) : p.position}
    }
    m.armed = 0
    if (f.move) return {aim:p.position}
    if (m.wait) --m.wait
    if (m.press) --m.press
    const to = motionSub(p.position,f.position)
    const flat = motionVec(to.x,0,to.z)
    const range = motionLength(flat)
    const forward = motionUnit(flat)
    const across = motionVec(-forward.z,0,forward.x)
    const speed = motionDot(f.velocity,forward)
    const gap = range-speed*Math.abs(speed)/36+motionClamp(motionDot(p.velocity,forward)*.116,-.37,.37)
    const closing = motionDot(p.velocity,forward)<-1.42
    const facing = motionDot(forward,motionVec(Math.sin(f.yaw),0,-Math.cos(f.yaw)))
    // Work out from behind a pavise to find a clear lane. Prefer the
    // side already taken. A forward guard keeps its place in line.
    let clear = true, flank = 0
    for (const other of company) {
        if (other.actor.id===f.actor.id || other.actor.team!==f.actor.team || !other.health) continue
        const d = motionSub(other.position,f.position)
        const along = motionDot(d,forward)
        const side = motionDot(d,across)
        if (along<0 || along>range+.15 || Math.abs(side)>other.actor.radius+.41) continue
        clear = false
        flank = Math.abs(side)<.16 ? m.side : -Math.sign(side)
    }
    const ranged = gap>=(closing ? 5.26 : 3.64)
    const shoot = ranged && !m.press && gap>=4.04 && gap<=8.86 && clear
    const melee = Math.abs(to.y)<.8 && gap<3.02
    // At arm's length turn the cutting end away and shove with the
    // ring. A defender who gives her space can make this check miss.
    const check = melee && (gap<1.17 || closing && gap<1.78)
    const swing = melee && (gap<2.04 || !closing && m.turns%2===0 || !clear)
    const id = shoot ? 3 : check ? 4 : swing ? 1 : 2
    const able = f.stamina>=combatMove(f.actor,id)!.cost
    const threat = shoot || check || melee && (swing ? gap>=1.68 && gap<=2.23 : gap<=2.82)
    if (!m.wait && able && facing>.954 && threat && !pack.occupied) {
        if (m.claim && pack.open) {
            const target = shoot ? briarThornMark(f,p,m) : p.position
            const intent = briarCommit("sealer",m,id,target)
            if (shoot) {
                m.armed = f.clock+1
                m.wait = 47+m.turns%3*4
                m.press = 55
            }
            return intent
        }
        if (!m.claim) m.claim = w.tick+1
    } else m.claim = 0
    const wait = pack.occupied || m.wait>12 || !able
    const near = gap<1.78
    const goal = ranged ? 6.14 : near ? 2.26 : swing ? 2.08 : 2.56
    const room = wait && !ranged ? swing ? .16 : .51 : 0
    let drive = motionClamp((gap-goal-room)*1.17,-.94,.85)
    if (Math.abs(drive)<.1 || shoot && m.claim) drive = 0
    let arc = flank ? .87*flank : m.side*(near ? .42 : wait ? .37 : .086)
    if (!clear && gap<4.2) drive = Math.min(drive,.16)
    if (m.shaken && m.wait) drive = Math.min(drive,-.58)
    else m.shaken = 0
    if (Math.abs(drive)>.48 && motionLength(f.velocity)<.17) ++m.jam
    else m.jam = Math.max(0,m.jam-1)
    if (m.jam>14) {
        arc = m.side*.97
        drive *= .24
        if (m.jam>34) {m.side=-m.side;m.jam=4}
    }
    const velocity = motionAdd(motionAlong(motionMul(forward,drive),across,arc),pack.separate)
    return {aim:p.position,move:motionMul(velocity,1/Math.max(1,motionLength(velocity)))}
}
