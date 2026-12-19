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

function orchardSolids(w: World, cast: readonly CombatActor[]) {
    const feet = cast.map(a => {
        const name = combatPrefix(a.id)
        return w.value(name+"ready") ? {x:w.value(name+"x"),z:w.value(name+"z")} : a.spawn
    })
    // Crop only very distant walls. Keep a full scythe swing in the query.
    return orchardWalls.filter(s => feet.some(p =>
        Math.abs(p.x-s.x) < s.rx+6.6 && Math.abs(p.z-s.z) < s.rz+6.6))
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
    if (d>6.36) return {}
    const kind = orchardCast.find(c => c.base===f.actor.id)!.kind
    return briarEnemy(w,f,kind,all[0],all)
}
