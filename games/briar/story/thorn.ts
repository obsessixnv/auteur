// The crown of the pole lights up as its two tines align. At release
// the shaft keeps that line through a sidestep or a step back into cover.
type OrchardDart = typeof orchardMarks.quiver.darts[number]

function orchardStow(w: World,dart: OrchardDart) {
    for (const id of [dart.body,dart.lamp,dart.star])
        orchardPlace(w,id,...orchardMarks.quiver.at as [number,number,number])
}

function orchardGleam(w: World,dart: OrchardDart,at: Vec3,axis: Quat) {
    orchardAttach(w,dart.body,at,axis)
    orchardPlace(w,dart.lamp,at.x,at.y,at.z)
}

function orchardShoot(w: World, dart: OrchardDart, caster: CombatFrame|undefined) {
    const k = briarThornSpec, name = "dart"+dart.owner
    const shot = caster && briarThorn(w,caster)
    if (!shot || shot.age<28 || shot.age>k.fire) {
        orchardStow(w,dart)
        return
    }
    const p = shot.tip
    const axis = motionAlign(shot.direction,motionVec(1))
    orchardGleam(w,dart,p,axis)
    if (shot.age>=k.lock && shot.age<k.fire) {
        const angle = motionAxis(motionVec(0,1),shot.age*.236)
        orchardAttach(w,dart.star,motionAlong(p,shot.direction,.065),motionCompose(axis,angle))
        if (shot.age===k.lock) orchardCue(w,"shrine",p,.61)
    } else orchardPlace(w,dart.star,...orchardMarks.quiver.at as [number,number,number])
    if (!shot.fire) return
    w.set(name,k.life)
    w.set("fired",1)
    w.soundAt("impact_swing_c",p,.96)
}

function orchardThorns(w: World, fighters: readonly CombatFrame[], cast: CombatCast, reset: boolean,
                       impact: OrchardImpacts) {
    const hits: CombatHazard[] = []
    const k = briarThornSpec
    for (const dart of orchardMarks.quiver.darts) {
        const name = "dart"+dart.owner
        const age = w.value(name)
        const owner = fighters.find(f=>f.actor.id===dart.owner)
        if (reset) {
            orchardStow(w,dart)
            if (age) w.set(name,0)
            continue
        }
        if (!age) {
            orchardShoot(w,dart,owner)
            continue
        }
        const body = w.body(dart.body)!
        const axis = body.rotation
        const direction = motionRotate(axis,motionVec(0,1))
        const next = motionAlong(body.position,direction,k.speed/60)
        const path = motionSweep({a:motionVec(0,-.041),b:motionVec(0,.026),radius:k.radius},
                                 body,motionFrame(next,axis))
        const returning = age<0
        const hit = cast(path,[returning ? 100 : dart.owner])
        if (!hit && Math.abs(age)>1) {
            w.set(name,age-Math.sign(age))
            orchardGleam(w,dart,next,axis)
            continue
        }
        const retired = () => {
            orchardStow(w,dart)
            w.set(name,0)
        }
        if (!hit || hit.kind==="evade") {
            retired()
            w.set("thorn_miss",1)
            continue
        }
        const f = fighters.find(f=>f.actor.id===hit.target)
        const guard = hit.kind==="block"
        const damage = Math.ceil(k.damage*(guard ? .08 : hit.multiplier))
        const blood = hit.material==="leather" || hit.material==="flesh"
        const material = blood && impact.quiet ? "metal" : hit.material
        if (impact.left>0 && emitImpact(w,{...hit,material,damage,tick:w.tick+1},impact.audio))
            --impact.left
        if (hit.kind==="parry" && !returning) {
            // Strike the barb back down its incoming line. A moving Sealer
            // can still get out of the way, and a Warden can intercept it.
            w.set("thorn_return",1)
            w.set(name,-k.life)
            orchardGleam(w,dart,motionAlong(hit.point,direction,-.139),
                          motionAlign(motionMul(direction,-1),motionVec(1)))
            continue
        }
        retired()
        if (!f) {
            w.set("thorn_wall",1)
            continue
        }
        if (hit.kind!=="hit" && !guard) continue
        w.set(guard ? "thorn_guard" : f.actor.id===100 ? "thorn_hit" : "thorn_ally",1)
        hits.push({target:hit.target,point:hit.point,damage,stamina:guard ? k.guardCost : 0,
            poise:guard ? 0 : k.poise,stagger:19,impulse:motionMul(direction,guard ? 56 : 98)})
    }
    return hits
}
