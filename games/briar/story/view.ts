// View 2 keeps its bearings while the main lens moves independently through a cut.
function orchardPlan(w: World, hero: CombatView, cast: readonly CombatView[], controls: FollowInput) {
    // The press reaches the Grafter's waist. A low boom following every
    // motion of the arm dives through the mantle as it comes around.
    // Keep the focus on the fighter and let the view rise above the track.
    const wheel = orchardMarks.press
    const radius = motionLength(motionSub(hero.position,motionVec(...wheel.at)))
    const rise = motionSmooth(radius,8.75,5.49)
    // Anticipate a sidestep on the upper stair. The coping would
    // otherwise hide the blade through the release of a heavy blow.
    const ahead = hero.position.x+motionClamp(.19*hero.velocity.x,0,1.52)
    const coping = motionSmooth(ahead,1.94,2.37)*motionSmooth(hero.position.z,2.25,4)*
                   motionSmooth(hero.position.z,8.35,6.12)
    let shoulder = .157
    for (const foe of cast.slice(1)) {
        if (Math.abs(foe.position.y-hero.position.y)>1.77 || !foe.health || !orchardMarks.quiver.darts.some(q=>q.owner===foe.actor.id)) continue
        const d = motionLength(motionSub(hero.position,foe.position))
        shoulder = Math.min(shoulder,.157-.478*motionSmooth(d,12.65,7.83))
    }
    const fight = w.value("duel") || w.value("scene")===4
    return followPlan(w,2,followSubject(hero),cast.slice(1).map(followSubject),
                      controls,{distance:fight ? 4.75 : 4.19,fov:fight ? 58 : orchardFrame.lens,initialPitch:.109+.286*rise,
                                lockPitch:fight ? .059 : .178+.222*rise+.237*coping,
                                range:fight ? 26 : 19.2,grace:24,framing:"shoulder",
                                shoulderAngle:shoulder,ignore:[wheel.body]})
}

// The shoulder can see both helmets across a low wall and still lose the feet.
// Project the top of each coping stone to the arm and keep the near boot visible.
function orchardElevation(w: World, cast: CombatFrame[], shot: FollowShot, reset: boolean) {
    const eye = shot.eye
    let need = 0
    const clear = (p: Vec3) => {
        if (eye.x<=p.x || p.z<0 || p.z>orchardFrame.south+1) return
        for (const c of orchardCrests) {
            if (eye.x<c.x-.65 || p.x>=c.x) continue
            const t = (c.x-p.x)/(eye.x-p.x)
            const z = p.z + t*(eye.z-p.z)
            const cover = motionSmooth(eye.x-c.x,-.65,.21) *
                          motionSmooth(Math.min(c.s-z,z-c.n),-.31,.14)
            const top = c.y+c.rise*motionClamp((c.s-z)/(c.s-c.n),0,1)
            const lift = (top+.226-p.y)/Math.max(t,.31)+p.y-eye.y
            need = Math.max(need,Math.min(lift,1.824)*cover)
        }
    }
    for (const f of cast) {
        if (f!==cast[0] && f.actor.id!==shot.lock) continue
        // At full stride one foot can be much closer to the rail than
        // the hips. Lead the soles slightly to allow the arm time to rise.
        const lead = motionMul(f.velocity,.037)
        for (const i of [12,15]) {
            const foot = f.parts[i]?.position ?? f.position
            clear(motionAdd(foot,lead))
        }
    }
    const before = reset ? 0 : w.value("boom")
    const gain = need>before ? .255 : .118
    let offset = before + motionClamp((need-before)*gain,-.081,.108)
    if (offset>.002 && !reset) {
        const roof = w.raycast(eye,motionAdd(eye,motionVec(0,offset+.184)))
        if (roof) offset = Math.max(0,roof.distance-.184)
    } else offset = 0
    if (offset!==w.value("boom")) w.set("boom",offset)
    return offset
}

function orchardCamera(w: World, plan: FollowPlan, result: CombatResult, reset: boolean, taking: boolean) {
    const [hero,...company] = result.actors
    const shot = followCamera(w,plan,followSubject(hero),company.map(followSubject))
    const {lens, eye} = orchardFrame
    const old = reset ? 0 : w.value("leave")
    const keys = w.player(1)
    const active = motionLength(hero.velocity)>.01 || plan.target || hero.move ||
        keys.actions.some(a=>a!=="blood" && a!=="accept")
    const tick = reset ? (w.value("rested") ? 42 : 0) : taking ? old : active || old ? Math.min(42,old+1) : 0
    if (tick!==w.value("leave")) w.set("leave",tick)
    const blend = motionSmooth(tick,0,42)
    const start = motionAdd(hero.position,motionVec(...eye))
    const delta = motionUnit(motionSub(shot.target,shot.eye))
    const axis = motionUnit(motionVec(...orchardFrame.axis))
    const lift = orchardElevation(w,result.actors,shot,reset)
    const raised = motionAdd(shot.eye,motionVec(0,lift))
    const point = motionAlong(start,motionSub(raised,start),blend)
    const arm = Math.max(1.45,motionLength(motionSub(shot.eye,hero.position)))
    const aim = motionUnit(motionAdd(delta,motionVec(0,-lift/arm)))
    const direction = motionAlong(axis,motionSub(aim,axis),blend)
    const kick = briarImpulse(w,direction,reset)
    w.view(1)!.look(point,motionAlong(point,motionAdd(direction,kick),6),lens+(shot.fov-lens)*blend)
    return shot
}

function orchardVitals(w: World, result: CombatResult, shot: FollowShot, take: OrchardTake) {
    const hero = result.actors[0]
    const foe = result.actors.find(f => f.actor.id===shot.lock && f.health>0)
    const life = hero.health/hero.actor.health
    const enemy = foe && orchardCast.find(c=>c.base===foe.actor.id)
    const name = enemy?.wardrobe || enemy?.kind
    const display = foe || hero.move || hero.guard || life<1 || hero.stamina<hero.actor.stamina
    w.set("life",life)
    w.set("breath",hero.stamina/hero.actor.stamina)
    w.set("watch",Number(hero.guard))
    w.set("locked",name==="miller" ? 5 : name==="cantor" ? 6 : name==="reeve" ? 7 :
        name==="warden" ? 1 : name==="cutter" ? 2 : name==="regent" ? 3 : name==="sealer" ? 4 : 0)
    w.set("threat",foe ? foe.health/foe.actor.health : 0)
    w.set("display",take.id || hero.health<=0 ? 0 :
        motionClamp(w.value("display")+(display || w.value("choose") ? .109 : -.018),0,1))
}
