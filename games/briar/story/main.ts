// A single rule owns the tick. The public input log can reproduce every decision.
rule("orchard",w=>{
    briarStandards(w)
    orchardDoorCheck(w)
    orchardRideCheck(w)
    orchardGrip(w)
    orchardMeasureFruit(w)
    const roster = orchardRoster(w)
    const player = w.player(1)
    const down = w.value("dead")
    const reset = down>29 && (player.pressed("accept") || player.pressed("use")) || down>221
    const rest = w.value("rested")
    if (reset && rest) roster[0].spawn = motionAdd(motionVec(...orchardMarks.bench.at),motionVec(0,0,.881))
    const take = orchardTake(w)
    const order = w.value("order")
    const lift = orchardLift(w)
    const ground: MotionGround = p => orchardDeck(p) ?
        {point:motionVec(p.x,lift.y,p.z),normal:motionVec(0,1)} : orchardFloor(p)
    const watching = take.id!==0 && !take.skip
    const wait = watching || order || w.value("choose") || lift.rider
    const input = reset ? {reset:true} : lift.rider ? {recenter:true} : wait ? {} : orchardInput(player)
    const press = orchardWheel(w)
    let plan!: FollowPlan
    const battle = combatStep(w, roster, (f,all)=>{
        if (f.actor.id===roster[0].id) {
            plan = orchardPlan(w,f,all,input)
            if (wait && !reset) return order ? orchardWalkTo(f,order) : {}
            return reset ? {reset:true} : orchardFight(w,player,f,all,plan)
        }
        if (watching) return {}
        if (reset && rest && f.actor.id===200 && !f.health) return {}
        return reset ? {reset:true} : orchardDefend(w,f,all)
    }, f=>{
        const kind = orchardCast.find(c => c.base===f.actor.id)!.kind
        const parts = take.act ? briarPerform(w,f,kind,ground,take.act,take.age) :
            briarPose(w,f,kind,ground,undefined,
                      lift.shift && orchardDeck(f.position) ? motionVec(0,lift.shift) : undefined)
        briarCloth(w,kind,f.actor.id,parts)
        return parts
    }, {ground,step:.257,buffer:12,obstacles:orchardSolids(w,roster,press),
         environment:(frames,pushes,cast)=>[
             ...orchardHazards(w,frames,pushes), ...orchardThorns(w,frames,cast,reset)
         ]})
    orchardIron(w,battle)
    orchardThreads(w,battle)
    orchardImpacts(w,battle)
    orchardShears(w,battle.actors[0],take)
    orchardGather(w,battle.actors[0],take)
    const lens = orchardCamera(w,plan,battle,reset,watching)
    orchardLens(w,take,battle.actors[0])
    if (lift.rider) orchardRideView(w,lift)
    orchardListen(w,battle,take,reset)
    orchardVitals(w,battle,lens,take)
    const prompt = orchardInteract(w,battle,take,reset)
    orchardLabels(w,battle,take,prompt,reset)
    orchardRestore(w,battle,take,reset)
    orchardScales(w)
    orchardMourning(w,take,battle.actors[0].position)
    orchardAdvance(w,take)
    w.set("dead",battle.actors[0].health>0 ? 0 : down+1)
    const guard = battle.actors.find(f=>f.actor.id===200)
    if (guard) w.set("fallen",Number(guard.health<=0))
    if (reset) w.set("returns",w.value("returns")+1)
})
