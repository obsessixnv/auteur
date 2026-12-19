// The capstan advances one sixth of a turn on each toothed shoe. An
// accelerating push, coasting stretch and diminishing click lead the pause.
function orchardWheelAngle(tick: number) {
    const stride = 68
    const age = tick % stride
    const distance = Math.min(1,Math.max(0,(age-10)/58))
    const push = .68*distance+.32*motionSmooth(distance)
    return (Math.floor(tick/stride)+push)*Math.PI/3
}

function orchardWheel(w: World): CombatObstacle {
    const m = orchardMarks, arm = m.press
    const before = w.value("ratchet")
    const tick = (before+1)%1224
    const angle = orchardWheelAngle(tick)
    const rotation = motionYaw(-angle)
    const pivot = motionVec(...arm.at)
    const offset = motionVec(...arm.offset)
    const to = motionFrame(motionAdd(pivot,motionRotate(rotation,offset)),rotation)
    for (const gear of [m.press_shaft,m.press_crown]) {
        const a = angle*gear.ratio
        w.body(gear.body)!.turn(0,Math.sin(a/2),0,Math.cos(a/2))
    }
    const lamp = m.press_lamp
    const p = motionAdd(pivot,motionRotate(rotation,motionSub(motionVec(...lamp.at),pivot)))
    orchardPlace(w,lamp.body,p.x,p.y,p.z)
    w.set("ratchet",tick)
    if (tick%68===1 && w.value("chapter")===3) orchardCue(w,"press",p,.718)
    return {body:arm.body,material:"wood",to,offset}
}

function orchardHazards(w: World, frames: readonly CombatFrame[], pushes: readonly CombatPush[]) {
    const hits: CombatHazard[] = []
    for (const p of pushes) {
        if (p.body!==orchardMarks.press.body) continue
        const who = frames.find(f=>f.actor.id===p.target)
        if (!who || who.fresh || !who.health || who.move?.kind==="evade" && who.active) continue
        const clock = "arm"+p.target
        const speed = motionDot(p.velocity,p.normal)
        if (speed<.967 || w.value(clock)>w.tick) continue
        const braced = who.guard && motionDot(p.normal,followAxis(who.yaw))<-.381
        const force = motionClamp(speed*.156,.36,1)
        const loss = Math.ceil(force*(braced ? 3 : 21))
        hits.push({target:p.target,point:p.point,damage:loss,stamina:braced ? 21 : 0,
            poise:braced ? 0 : 56,stagger:19,impulse:motionMul(p.normal,force*(braced ? 101 : 216))})
        w.set(clock,w.tick+119)
        w.set("press_hit",1)
        orchardCue(w,"break",p.point,.64)
    }
    return hits
}

function orchardIron(w: World, battle: CombatResult) {
    if (battle.contacts.some(c=>c.kind==="wall" && c.zone===orchardMarks.press.body))
        w.set("press_deflect",1)
    const gate = orchardMarks.catchgate
    if (!w.value("latch")) {
        const f = battle.actors[0]
        const inReach = orchardNear(f.position,orchardMarks.catch_bar.foot,.047)
        const busy = f.move?.id===8 && f.health>0 && !f.stagger && inReach
        const age = w.value("crank_age")
        const progress = busy ? Math.min(f.age,briarCrank.release) : Math.max(0,age-2)
        if (age!==progress) {
            const half = .5*(briarCrankAngle(progress)-briarCrankAngle(0))
            w.body(orchardMarks.catch_bar.body)!.turn(0,0,Math.sin(half),Math.cos(half))
            w.set("crank_age",progress)
        }
        if (busy && progress===briarCrank.catch && age<progress)
            orchardCue(w,"creak",f.position,.87)
        if (busy && progress===briarCrank.release) {
            w.set("latch",1)
            orchardCaption(w,15)
            orchardCue(w,"unlock",f.position)
        }
        if (!busy && age>briarCrank.catch && !w.value("crank_lost")) w.set("crank_lost",1)
        return
    }
    const ticks = w.value("lift_catch")
    if (ticks>=112) return
    if (ticks===11) orchardCue(w,"gate")
    const [x,y,z] = gate.at
    orchardPlace(w,gate.body,x,y+gate.travel*motionSmooth(ticks+1,3,112),z)
    w.set("lift_catch",ticks+1)
}
