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
    if (reset && w.value("duel"))
        roster[0].spawn = motionAdd(motionVec(...orchardMarks.pledge.at),motionVec(0,0,.889))
    const take = orchardTake(w)
    const order = w.value("order")
    const lift = orchardLift(w)
    const ground: MotionGround = p => orchardDeck(p) ?
        {point:motionVec(p.x,lift.y,p.z),normal:motionVec(0,1)} : orchardFloor(p)
    const watching = take.id!==0 && (!take.skip || take.id>=4 && take.id<=6)
    const wait = watching || order || w.value("choose") || lift.rider
    // The rack moves after ray queries commit. If the salute was skipped
    // while it was up, acquire Avel on the first clear frame as well.
    const handoff = w.value("sworn")
    if (handoff) w.set("sworn",0)
    const input = reset ? {reset:true} : lift.rider ? {recenter:true} :
        take.id===4 || handoff && !w.value("locked") ?
            {lock:orchardCast[orchardRegent].base} : wait ? {} : orchardInput(player)
    orchardThreshold(w,take,reset)
    const press = orchardWheel(w)
    const impact = orchardImpactBudget(w)
    let plan!: FollowPlan
    let repose = 0
    const battle = combatStep(w, roster, (f,all)=>{
        if (f.actor.id===roster[0].id) {
            plan = orchardPlan(w,f,all,input)
            // Anticipate a fight before anyone is in striking range. On
            // losing a lock or the last foe, let the shoulders settle.
            let distance = 10
            for (const foe of all) if (foe!==f && foe.health>0)
                distance = Math.min(distance,motionLength(motionSub(foe.position,f.position)))
            const ready = plan.target || w.value("duel") ||
                orchardMarks.quiver.darts.some(q=>w.value("dart"+q.owner))
            const old = w.value("repose")
            const pace = motionSmooth(motionLength(f.velocity),4.52,3.28)
            const target = ready ? 0 : motionClamp((distance-6.5)/3,0,pace)
            const quiet = take.act || f.move || f.fallen || f.stagger || reset ? 0 :
                f.guard ? Math.max(0,old-.09) :
                motionClamp(target,old-.064,old+.036)
            if (old!==quiet) w.set("repose",quiet)
            repose = motionSmooth(quiet)
            if (wait && !reset) return order ? orchardWalkTo(f,order) : {}
            return reset ? {reset:true} : orchardFight(w,player,f,all,plan)
        }
        if (watching) return {}
        if (reset && rest && f.actor.id===200 && !f.health) return {}
        return reset ? {reset:true} : orchardDefend(w,f,all)
    }, f=>{
        const kind = orchardCast.find(c => c.base===f.actor.id)!.kind
        // A skip cuts both performers to idle at once. The movement and
        // contact state keeps its tick, including the previous attack.
        const hardCut = take.skip && take.id===4 && (kind==="grafter" || kind==="regent")
        const parts = briarFinale(w,f,kind,ground,take.act,take.age) ??
            (take.act ? briarPerform(w,f,kind,ground,take.act,take.age) :
            briarPose(w,hardCut ? {...f,fresh:true} : f,kind,ground,undefined,
                      lift.shift && orchardDeck(f.position) ? motionVec(0,lift.shift) : undefined,repose))
        briarCloth(w,kind,f.actor.id,parts,take.act==="regent" ? take.age : -1)
        return parts
    }, {ground,step:.257,buffer:12,obstacles:orchardSolids(w,roster,press),
         environment:(frames,pushes,cast)=>[
             ...orchardHazards(w,frames,pushes), ...orchardThorns(w,frames,cast,reset,impact)
         ]})
    orchardCrown(w,battle,take,reset)
    orchardIron(w,battle)
    orchardThreads(w,battle)
    orchardImpacts(w,battle,impact)
    briarGust(w,battle.actors[0].position)
    orchardShears(w,battle.actors[0],take)
    orchardGather(w,battle.actors[0],take)
    const lens = orchardCamera(w,plan,battle,reset,watching)
    orchardLens(w,take,battle.actors[0],lens)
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
