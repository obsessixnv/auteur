// The score and location titles share the same room transitions.
const orchardZones: OrchardZone[] = ["stair","court","press","walk","wax","root","garden","shrine"]
function orchardRoom(p: Vec3): number {
    if (p.x>31.16 || p.x>15.34 && p.y>11.26) return 4
    if (p.x>10.918) return 3
    return p.z < -7.426 ? 2 : 1
}

function orchardListen(w: World, battle: CombatResult, take: OrchardTake, reset: boolean) {
    const hero = battle.actors[0]
    const p = hero.position
    const place = orchardRoom(p)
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
    const phase: OrchardPhase = dead ? "silent" : foes.length ? "fight" : "quiet"
    if (dead && !w.value("dead")) orchardCue(w,"death")
    if (reset) orchardCue(w,"rise")
    if (take.act==="arrival" && take.age===1) orchardCue(w,"arrival")
    if (chapter && place!==chapter && place===2) orchardCue(w,"bell",motionVec(...orchardMarks.bench.at))
    const warning = foes.some(f => f.move?.kind==="strike" && f.move.windup>f.age
        && f.move.windup-f.age<12)
    orchardAudio(w,{zone,phase,warning,mother:motionVec(12.64,8.231,-23),
        cage:place===2 ? motionVec(-2.107,6.451,-20.264) : motionVec(-3.13,3.686,16.911),
        branch:motionVec(4.052,1.974,13.43)})
}
