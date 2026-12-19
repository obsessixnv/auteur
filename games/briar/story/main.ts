// A single rule owns the tick. The public input log can reproduce every decision.
rule("orchard",w=>{
    const roster = orchardCast.map(c => briarActor(c.kind,c.base,motionVec(...c.at),c.yaw))
    const player = w.player(1)
    const down = w.value("dead")
    const reset = down>29 && (player.pressed("accept") || player.pressed("use")) || down>221
    const input = reset ? {reset:true} : orchardInput(player)
    let plan!: FollowPlan
    const battle = combatStep(w, roster, (f,all)=>{
        if (f.actor.id===roster[0].id) {
            plan = orchardPlan(w,f,all,input)
            return reset ? {reset:true} : orchardFight(player,f,all,plan)
        }
        return reset ? {reset:true} : orchardDefend(w,f,all)
    }, f=>{
        const kind = orchardCast.find(c => c.base===f.actor.id)!.kind
        const parts = briarPose(w,f,kind,orchardFloor)
        briarCloth(w,kind,f.actor.id,parts)
        return parts
    }, {ground:orchardFloor,step:.257,buffer:12,obstacles:orchardSolids(w,roster)})
    orchardImpacts(w,battle)
    const lens = orchardCamera(w,plan,battle,reset)
    orchardVitals(w,battle,lens)
    w.set("dead",battle.actors[0].health>0 ? 0 : down+1)
    w.set("fallen",Number(battle.actors[1].health<=0))
    if (reset) w.set("returns",w.value("returns")+1)
})
