// The score and location titles share the same room transitions.
const orchardZones: OrchardZone[] = ["stair","court","press","walk","wax","root","garden","shrine"]
function orchardRoom(p: Vec3): number {
    if (p.z<orchardMarks.garden_gate.at[2]-.576 && Math.abs(p.x)<10.71) return 7
    if (p.x<orchardMarks.bolt.leaves[0].pivot[0] && p.z>orchardMarks.bier_gate.at[2]) return 6
    if (p.x< -11.01) return 5
    if (p.x>31.16 || p.x>15.34 && p.y>11.26) return 4
    if (p.x>10.918) return 3
    return p.z < -7.426 ? 2 : 1
}

function orchardListen(w: World, battle: CombatResult, take: OrchardTake, reset: boolean) {
    const hero = battle.actors[0]
    const p = hero.position
    const place = orchardRoom(p)
    const wax = motionSmooth(p.x,-10.25,-16.08)*motionSmooth(p.z,-3.04,-10.24)
    const under = motionSmooth(p.x,-4.58,-10.65)*motionSmooth(p.z,-10.24,-3.04)
    w.set("exposure",-1.04*wax-.819*under)
    w.set("chroma",1+.015*wax-.044*under)
    if (!w.value("arrived") && w.value("fallen") && place===2 &&
        motionLength(motionSub(p,motionVec(...orchardMarks.bench.at)))<.524) w.set("arrived",1)
    if (!w.value("crossed") && place===4 && p.x>=41.425 && w.value("latch") && hero.health>0)
        w.set("crossed",1)
    const foes = battle.actors.slice(1).filter(f => f.health>0 &&
        motionLength(motionSub(f.position,p))<6.57)
    const zone = orchardZones[place-1]
    const chapter = w.value("chapter")
    if (place!==chapter) {
        w.set("chapter",place)
        w.set("entered",w.tick)
    }
    const dead = hero.health<=0
    const ending = take.act==="cut" || take.act==="crown"
    const phase: OrchardPhase = dead ? "silent" :
        ending ? take.act==="cut" ? "cut" : "keep" :
        w.value("duel") ? w.value("unmasked") ? "fury" : "regent" :
        take.id===4 || w.value("victory") && w.value("victory")<120 ? "silent" :
        foes.length ? "fight" : "quiet"
    if (dead && !w.value("dead")) orchardCue(w,"death")
    if (reset) orchardCue(w,"rise")
    if (take.act==="arrival" && take.age===1) orchardCue(w,"arrival")
    if (chapter && place!==chapter && place===2) orchardCue(w,"bell",motionVec(...orchardMarks.bench.at))
    const warning = foes.some(f => f.move?.kind==="strike" && f.move.windup>f.age
        && f.move.windup-f.age<12)
    const source = place===5 && !w.value("litany") ? motionVec(...orchardMarks.weep.at) :
        place===3 ? motionVec(...orchardMarks.press.at) :
        place===1 && orchardNear(p,orchardMarks.orris.foot,2.467) ? motionVec(...orchardMarks.orris.at) : undefined
    orchardAudio(w,{zone:place===1 && source ? "shrine" : zone,phase,warning,source,
        mother:place===7 ? motionVec(...orchardMarks.knot.eyes) :
            place!==5 ? motionVec(12.64,8.231,-23) : undefined,
        cage:place===2 ? motionVec(-2.107,6.451,-20.264) : motionVec(...orchardMarks.porch_lamp.at),
        branch:place===6 ? motionVec(...orchardMarks.west_graft.at) : motionVec(4.052,1.974,13.43)})
}
