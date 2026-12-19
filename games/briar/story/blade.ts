// Additional steel is driven by the very pose used for the combat sweep.
// Hold a pose through hit stop. The frozen frame deliberately has no parts.
function orchardAttach(w: World, id: number, position: Vec3, rotation: Quat) {
    const b = w.body(id)!
    b.place(position.x,position.y,position.z)
    b.turn(rotation.x,rotation.y,rotation.z,rotation.w)
}

function orchardShears(w: World, f: CombatFrame, take: OrchardTake) {
    if (!f.parts.length) return
    const m = orchardMarks, blade = f.parts[16]
    const reach = w.value("reach")
    const fruit = w.value("ink")-reach
    for (const [part,show] of [
        [m.reach_1,reach===1],[m.reach_2,reach===2],
        [m.bud_1,fruit>=1],[m.bud_2,fruit>=2]
    ] as const) {
        if (show) orchardAttach(w,part.body,blade.position,blade.rotation)
        else orchardPlace(w,part.body,0,-83,0)
    }
    const turn = f.move?.id===7
    const phase = briarHealing
    const hold = turn && f.age>=phase.draw && f.age<phase.consume && f.health>0 && !f.stagger
    const mark = m.medicine.body
    if (hold) orchardAttach(w,mark,briarGrasp(f.parts),motionQuat())
    else orchardPlace(w,mark,0,-83,0)
    const supply = w.value("charges")
    if (turn && f.age===phase.consume && f.health>0 && !f.stagger && supply>0) {
        w.set("charges",supply-1)
        w.set("fruit_used",1)
        w.set(combatPrefix(f.actor.id)+"health",Math.min(f.actor.health,f.health+43))
        orchardCue(w,"heal",f.position)
    }
    const bud = take.act==="bench" && w.value("bind") && take.age>50 && take.age<105
    if (bud) orchardAttach(w,m.seed.body,briarGrasp(f.parts),motionQuat())
    else orchardPlace(w,m.seed.body,0,-83,0)
}
