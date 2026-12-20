// The same marks that positioned the props drive alignment, cameras,
// input prompts and collision. No wall disables contact for a scene.
function orchardPlace(w: World, id: number, x: number, y: number, z: number) {
    const body = w.body(id)!
    const at = body.position
    if (Math.abs(x-at.x)+Math.abs(y-at.y)+Math.abs(z-at.z)>.00001) body.place(x,y,z)
}

function orchardNear(p: Vec3, at: number[], radius: number) {
    return Math.hypot(p.x-at[0],p.y-at[1],p.z-at[2])<radius
}

function orchardOffer(w: World, battle: CombatResult): number {
    const [hero] = battle.actors
    const warden = battle.actors.find(f=>f.actor.id===200)
    const p = hero.position, marks = orchardMarks
    if (hero.health<=0 || hero.move || hero.freeze || hero.stagger || hero.guard) return 0
    const grove = orchardCrownOffer(w,p)
    if (grove) return grove
    const bolt = orchardRootOffer(w,p)
    if (bolt) return bolt
    const board = orchardBoard(w,p)
    if (board) return board
    if (!w.value("latch")) {
        if (orchardNear(p,marks.catch_bar.foot,1.392)) return 9
        const [x,,z] = marks.catchgate.at
        if (orchardNear(p,[x,marks.press.at[1],z],1.953)) return 10
    }
    const danger = battle.actors.slice(1).some(f=> f.health>0 &&
        motionLength(motionSub(f.position,p))<7.68)
    if (!(w.value("bloom")&2) && w.value("tithe")>96 &&
        orchardNear(p,marks.west_graft.foot,1.421) && p.z>marks.west_graft.at[2]+.16) return 23
    if (danger || marks.quiver.darts.some(q=>w.value("dart"+q.owner))) return 0
    const wall = orchardWaxOffer(w,p)
    if (wall) return wall
    if (!(w.value("bloom")&1) && orchardNear(p,marks.east_graft.foot,1.421) &&
        p.z>marks.east_graft.at[2]+.16) return 11
    if (orchardNear(p,marks.bench.at,1.323)) return orchardCount(w.value("bloom"))>w.value("ink") ? 7 : 4
    if (orchardNear(p,marks.orris.foot,1.727)) return 1
    if (orchardNear(p,[-2.296,0,23.338],2.377)) return 2
    if (warden && warden.health<=0 && warden.fallen>80 &&
        motionLength(motionSub(p,warden.position))<1.835) return 3
    const gate = marks.garden_gate.at
    if (orchardNear(p,[gate[0],marks.bench.at[1],gate[2]],2.764) && w.value("bloom")!==3) return 6
    if (orchardNear(p,[0,marks.bench.at[1],-20.264],2.827)) return 8
    return 0
}

function orchardMark(order: number) {
    if (order===4) return {at:motionVec(...orchardMarks.pledge.at),yaw:0}
    if (order===5 || order===6) return {at:motionVec(...orchardMarks.knot.foot),yaw:0}
    if (order===12 || order===13) {
        const m = orchardMarks.lift
        return {at:motionVec(m.at[0],order===12 ? m.at[1] : m.low,m.at[2]),
            yaw:order===12 ? -Math.PI/2 : Math.PI/2}
    }
    if (order===3 || order===23) return {at:motionVec(...orchardFruit(order===23 ? 2 : 1).foot),yaw:0}
    if (order===9) return {at:motionVec(...orchardMarks.catch_bar.foot),yaw:0}
    return {at:motionVec(...orchardMarks.bench.at),yaw:0}
}

function orchardWalkTo(f: CombatView, order: number): CombatIntent {
    const {at,yaw} = orchardMark(order)
    const v = motionSub(at,f.position)
    const d = Math.hypot(v.x,v.z)
    if (order===9 && orchardReached(f,order)) return {action:8}
    const rate = Math.min(d*15,Math.sqrt(Math.max(0,d-(order===9 || order===3 || order===23 || order===5 || order===6 ? .0003 : .003))*31),2.147)
    const move = motionMul(motionUnit(motionVec(v.x,0,v.z)),rate/f.actor.speed)
    return {move,aim:motionAdd(f.position,motionVec(Math.sin(yaw),0,-Math.cos(yaw)))}
}

function orchardReached(f: CombatView, order: number) {
    const {at,yaw} = orchardMark(order)
    return motionLength(motionSub(f.position,at))<(order===9 || order===3 || order===23 || order===5 || order===6 ? .002 : .021) &&
        motionLength(f.velocity)<.123 && Math.cos(f.yaw-yaw)>.9997 &&
        !f.stagger && !f.freeze && !f.move
}

function orchardInteract(w: World, battle: CombatResult, take: OrchardTake, reset: boolean) {
    const p = w.player(1)
    const order = w.value("order")
    const selecting = w.value("choose")
    const hero = battle.actors[0]
    if (reset || hero.health<=0 || hero.stagger) {
        if (order) w.set("order",0)
        if (selecting) w.set("choose",0)
        return 0
    }
    if (take.id || w.value("lift_rider")) return 0
    if (selecting) {
        const reach = p.pressed("orbit_left") || p.pressed("previous") || p.pressed("left")
        const heal = p.pressed("orbit_right") || p.pressed("next") || p.pressed("right")
        if (reach || heal || p.pressed("evade") || p.pressed("use")) {
            w.set("choose",0)
            if (reach!==heal) {
                if (selecting===2) w.set("order",reach ? 5 : 6)
                else {
                    w.set("order",2)
                    w.set("bind",reach ? 1 : 2)
                }
                w.set("process",0)
            }
        }
        return 0
    }
    if (order) {
        if (order===9 && hero.move?.id===8) {
            w.set("order",0)
            return 0
        }
        const age = w.value("process")
        const blocked = order===23 && !orchardCupClear(w,battle)
        if (p.pressed("evade") || age>=97 || blocked) {
            if (blocked) orchardCaption(w,29)
            w.set("order",0)
        } else if (order!==9 && orchardReached(hero,order)) {
            w.set("order",0)
            if (order===12 || order===13) {
                w.set("lift_rider",1)
                w.set("lift_move",order===13 ? 1 : -1)
                w.set("lift_time",0)
            } else {
                w.set("scene",order===23 ? 3 : order)
                w.set("cue",0)
            }
        } else w.set("process",age+1)
        return 0
    }
    const offer = orchardOffer(w,battle)
    if (!offer || !p.pressed("use"))
        return w.value("caption") && w.tick-w.value("said")<196 ? 0 : offer
    if (offer===24) {
        w.set("order",4)
        w.set("process",0)
    } else if (offer===25) w.set("choose",2)
    else if (offer===23 && !orchardCupClear(w,battle)) orchardCaption(w,29)
    else if (offer===21) orchardUnbar(w)
    else if (offer===22) orchardCaption(w,26)
    else if (offer>=17 && offer<=20) orchardListenWax(w,offer)
    else if (offer>=12 && offer<=16) orchardLiftOrder(w,offer)
    else if (offer===4) {
        w.set("order",2)
        w.set("bind",0)
        w.set("process",0)
    } else if (offer===11 || offer===23) {
        w.set("order",offer===11 ? 3 : 23)
        w.set("branch",offer===11 ? 1 : 2)
        w.set("process",0)
    } else if (offer===7) w.set("choose",1)
    else if (offer===9) {
        w.set("order",9)
        w.set("process",0)
    } else {
        const voice = [0,2,3,4,0,7,5,0,6,0,14][offer]
        orchardCaption(w,voice)
        orchardCue(w,offer===1 ? "shrine" : offer===5 ? "creak" : "branch",hero.position,.86)
    }
    return 0
}

function orchardRestore(w: World, battle: CombatResult, take: OrchardTake, reset: boolean) {
    const f = battle.actors[0]
    if (reset) {
        w.set("charges",3+w.value("ink")-w.value("reach"))
        w.set("caption",0)
    }
    if (take.id!==2 || !(take.skip ? take.age<=briarStage.bench.bind : take.age===briarStage.bench.bind))
        return
    const count = orchardCount(w.value("bloom"))
    const kind = w.value("bind")
    const bud = kind && count>w.value("ink")
    const ink = w.value("ink")+Number(!!bud)
    const reach = w.value("reach")+Number(!!bud && kind===1)
    w.set("ink",ink)
    w.set("reach",reach)
    w.set("rested",1)
    w.set("charges",3+ink-reach)
    w.set(combatPrefix(f.actor.id)+"health",f.actor.health)
    w.set(combatPrefix(f.actor.id)+"stamina",f.actor.stamina)
    orchardCue(w,"bind",f.position)
}

function orchardScales(w: World) {
    const m = orchardMarks
    const mask = w.value("bloom")
    for (const [gem,light,bit,name] of [
        [m.press_scale,m.press_light,1,"east_bud"],
        [m.wax_scale,m.wax_light,2,"west_bud"]
    ] as const) {
        if (!(mask&bit)) continue
        const rise = w.value(name)
        if (rise>=117) continue
        const [x,y,z] = gem.at
        const at = y + .458*motionSmooth(rise,117,0)
        orchardPlace(w,gem.body,x,at,z)
        orchardPlace(w,light.body,x,at+.213,z+.048)
        w.set(name,rise+1)
    }
    const opening = w.value("garden")
    if (mask!==3 || opening>=171) return
    const gate = m.garden_gate
    if (!opening) orchardCue(w,"unlock",motionVec(...gate.at))
    const [x,y,z] = gate.at
    orchardPlace(w,gate.body,x,y+gate.travel*motionSmooth(opening+1,19,171),z)
    w.set("garden",opening+1)
}
