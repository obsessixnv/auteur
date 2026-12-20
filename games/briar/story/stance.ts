// The camera's axes, the body's aim and the travel of an evade are independent.
function orchardInput(p: Player): FollowInput {
    return {
        toggle:p.pressed("focus"), recenter:p.pressed("centre"),
        cycle:Number(p.pressed("next"))-Number(p.pressed("previous")),
        orbit:p.value("orbit_right")-p.value("orbit_left")+p.value("view_x")*.001,
        pitch:p.value("look_down")-p.value("look_up")+p.value("view_y")*.001,
        yawDelta:p.value("turn")*.00232, pitchDelta:p.value("look")*.00195
    }
}

function orchardFloor(p: Vec3): MotionSurface | undefined {
    let best: OrchardTerrace | undefined
    for (const f of orchardGround) {
        if (p.x < f.w || p.x > f.e || p.z < f.n || p.z > f.s) continue
        if (!best || Math.abs(f.y-p.y)<Math.abs(best.y-p.y)) best=f
    }
    return best && {point:motionVec(p.x,best.y,p.z),normal:motionVec(0,1,0)}
}

// The whole castle is present. Distant sleepers keep their last committed
// pose. Enter an encounter from either end without reinitialising anyone.
function orchardFeet(w: World, c: OrchardPerson): Vec3 {
    const name = combatPrefix(c.base)
    return w.value(name+"ready") ? motionVec(w.value(name+"x"),w.value(name+"y"),w.value(name+"z")) :
        motionVec(...c.at)
}

function orchardRoster(w: World) {
    const hero = orchardFeet(w,orchardCast[0])
    return orchardCast.filter(c=>{
        if (c.kind==="regent") {
            if (w.value("victory") && w.value("victory")>=135) return false
            return !!(w.value("duel") || w.value("victory") || w.value("scene")===4 ||
                      w.value("order")===4)
        }
        if (c.base<=200 || w.value("dead")) return true
        const part = combatPrefix(c.base)
        if (w.value(part+"fallen")>85) return false
        return motionLength(motionSub(orchardFeet(w,c),hero)) < 14.45 || briarSearching(w,c.base)
    }).map(c=>briarActor(c.kind,c.base,motionVec(...c.at),c.yaw,c.base===100 ? w.value("reach") : 0))
}

function orchardSolids(w: World, cast: readonly CombatActor[], press: CombatObstacle): CombatObstacle[] {
    const feet = cast.map(a => {
        const name = combatPrefix(a.id)
        return w.value(name+"ready") ? {x:w.value(name+"x"),z:w.value(name+"z")} : a.spawn
    })
    // A projectile can outlive its owner and travel beyond the engagement.
    for (const dart of orchardMarks.quiver.darts)
        if (w.value("dart"+dart.owner)) feet.push(w.body(dart.body)!.position)
    // Crop only very distant walls. Keep a full scythe swing in the query.
    const near: CombatObstacle[] = orchardWalls.filter(s => s.body!==press.body && feet.some(p =>
        Math.abs(p.x-s.x) < s.rx+6.6 && Math.abs(p.z-s.z) < s.rz+6.6))
    orchardBolt(w,near)
    near.push(press)
    return near
}

function orchardAction(p: Player, f: CombatView): number {
    if (p.pressed("evade")) return 5
    if (p.pressed("parry") || p.pressed("counter")) return 6
    if (p.pressed("cleave") || p.pressed("force")) return 3
    if (p.pressed("thrust")) return 4
    if (p.pressed("cut")) return f.move?.id===1 ? 2 : 1
    return 0
}

function orchardFight(w: World, p: Player, f: CombatView, all: readonly CombatView[], plan: FollowPlan): CombatIntent {
    if (f.move?.id===8) return {}
    const x = p.value("right")-p.value("left")+p.value("move_x")*.001
    const z = p.value("forward")-p.value("reverse")-p.value("move_y")*.001
    const stick = followMove(plan,x,z)
    const foe = all.find(a => a.actor.id===plan.target)
    const drink = p.pressed("mend") && w.value("charges")>0 && f.health<f.actor.health && f.move?.id!==7
    const action = drink ? 7 : orchardAction(p,f)
    const guard = p.held("guard")
    const aim = foe?.position ?? (guard || action && action!==5 ?
        motionAdd(f.position,plan.forward) : undefined)
    return {aim, move:motionMul(stick,p.held("run") ? 1 : .674), action, guard}
}

// The Warden holds the upper landing until someone crosses the last third
// of the flight. Engaging from the court side is possible after a retreat.
function orchardDefend(w: World,f: CombatView,all: readonly CombatView[]): CombatIntent {
    if (f.health<=0 || all[0].health<=0) return {}
    const d = motionLength(motionSub(all[0].position, f.position))
    const kind = orchardCast.find(c => c.base===f.actor.id)!.kind
    if (kind==="regent") return w.value("duel") ? briarEnemy(w,f,kind,all[0],all) : {}
    const inquiry = briarHunt(w,f,all,kind)
    if (inquiry) return inquiry
    const armed = kind==="sealer" && f.move?.id===briarThornSpec.move
    if (!armed && d>(kind==="sealer" ? 10.96 : 6.36)) return {}
    if (!armed && f.actor.id>200 && w.raycast(motionAdd(f.position,motionVec(0,1.31)),
        motionAdd(all[0].position,motionVec(0,1.31)))) return {}
    return briarEnemy(w,f,kind,all[0],all)
}
