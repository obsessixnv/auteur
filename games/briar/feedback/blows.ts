// The camera reacts to the same contact as the steel. Queue the pulse
// for the next picture so the exact contact itself stays readable.
function briarPulse(w: World, player: CombatFrame, contacts: readonly CombatContact[]): void {
    let force = 0, push = motionVec()
    const id = player.actor.id
    for (const hit of contacts) {
        if (hit.kind==="evade" || hit.attacker!==id && hit.target!==id) continue
        const base = hit.kind==="parry" ? .85 : hit.kind==="block" ? .46 :
                     hit.kind==="wall" ? .41 : hit.target===id ? .98 : .64
        const strength = base*(.48+.52*motionSmooth(hit.energy,5,183))
        if (strength<=force) continue
        force = strength
        const weight = hit.target===id ? 1 : -.74
        push = motionUnit(motionAlong(motionMul(hit.direction,weight),hit.normal,-.27))
    }
    if (force>0) {
        w.set("forge_stamp",w.tick+1)
        w.set("forge_force",force)
        w.set("forge_x",push.x)
        w.set("forge_y",push.y)
        w.set("forge_z",push.z)
    }
}

function briarImpulse(w: World,direction: Vec3,reset: boolean): Vec3 {
    const stamp = w.value("forge_stamp")
    const age = w.tick-stamp
    if (reset || !stamp || age<0 || age>=12) return motionVec()
    const push = motionVec(w.value("forge_x"),w.value("forge_y"),w.value("forge_z"))
    const right = motionUnit(motionCross(direction,motionVec(0,1)))
    const up = motionUnit(motionCross(right,direction))
    const local = motionAlong(motionMul(right,motionDot(right,push)),up,.55+.48*motionDot(up,push))
    const pulse = Math.cos((age-1)*.753)*Math.exp(-age*.194)*motionSmooth(age,12,7)
    return motionMul(motionUnit(local),.00638*pulse*w.value("forge_force"))
}

// Avel can strike the paving as well as a target. Compare the actual
// bevel across two pictures so an interruption or a hit stop stays quiet.
function briarPaving(w: World,result: CombatResult): ImpactContact | undefined {
    for (const f of result.actors) {
        if (!f.parts.length || f.fresh || !briarStoneBeat(f)) continue
        const blade = f.parts[humanoidSlots.weapon]
        const tip = briarCrownTip(blade)
        const level = f.position.y
        if (Math.abs(tip.y-level) > .003) continue
        const prior = w.body(blade.id)!
        if (briarCrownTip(prior).y < level+.013) continue
        const point = motionRotate(motionInverse(blade.rotation),motionSub(tip,blade.position))
        const path = motionSub(tip,motionLocal(prior,point))
        return {kind:"wall",material:"stone",point:motionVec(tip.x,level,tip.z),
                direction:motionUnit(path),normal:motionVec(0,1),speed:motionLength(path)*60}
    }
}

function briarFeedback(w: World,result: CombatResult,quiet: boolean,audio: ImpactOptions): void {
    const hero = result.actors[0]
    if (hero.fresh) {
        // A new attempt starts with unmarked steel. Never carry even
        // one picture of an old reflection across a respawn.
        for (let i=0;i<30;++i) {
            briarShine(w,i,0)
            const stamp = "gleam"+(briarFxBase+i)+"_at"
            if (i>=25 && w.value(stamp)) w.set(stamp,0)
        }
        if (w.value("forge_stamp")) w.set("forge_stamp",0)
        if (w.value("forge_scar")) w.set("forge_scar",0)
        return
    }
    // Two reflections are available. Reserve the second for the
    // opponent making contact, ahead of any upcoming swing.
    let foe: CombatFrame | undefined, lead = 16
    let dealt: CombatContact | undefined, received: CombatContact | undefined
    for (const hit of result.contacts) {
        if (hit.kind==="evade") continue
        if (hit.attacker===hero.actor.id) dealt ??= hit
        else received ??= hit
    }
    for (const f of result.actors) {
        const move = f.move
        if (f.actor.team===hero.actor.team || move?.kind!=="strike") continue
        const wait = move.windup-f.age
        if (received?.attacker===f.actor.id) {
            foe = f
            break
        }
        if (wait<lead && wait>=-move.active-1) {
            lead = wait
            foe = f
        }
    }
    briarSteel(w,0,hero,dealt)
    briarSteel(w,11,foe,received)
    const stone = briarPaving(w,result)
    briarScars(w,result,stone)
    briarPulse(w,hero,result.contacts)
    // Keep an ordinary response and its positional sound for every
    // impact before spending any of the eight shared launch slots.
    const limit = Math.min(8,Math.floor(audio.limit ?? 8))
    let used = emitImpacts(w,result.contacts,quiet ?
        {...audio,materials:{...audio.materials,leather:"chips",flesh:"chips"}} : audio)
    let flash: CombatContact | undefined
    for (const hit of result.contacts) {
        if (hit.kind==="evade" || hit.speed<.5) continue
        const metal = hit.material==="metal" || hit.kind==="block" || hit.kind==="parry"
        if (metal && (!flash || hit.kind==="parry" || flash.kind!=="parry" && hit.energy>flash.energy))
            flash = hit
        if (used>=limit || (audio.intensity ?? 1)<=0) continue
        const point = motionAlong(hit.point,hit.normal,.012)
        if (hit.kind==="parry") {
            const reflection = motionAlong(hit.direction,hit.normal,-2*motionDot(hit.direction,hit.normal))
            w.effect("sparks",point,motionUnit(motionAlong(reflection,hit.normal,.45)))
            ++used
        } else if (hit.kind==="hit" && metal && hit.damage>0 && !quiet &&
                   hit.edgeName.startsWith("edge") && hit.speed>3) {
            // A cutting wound through the seams. A pommel or a shield
            // against plate still makes just a dry metal impact.
            const path = motionUnit(motionAlong(hit.direction,hit.normal,.25))
            w.effect("pigment",point,motionMul(path,motionClamp(hit.speed*.256,1.08,4.6)))
            ++used
        }
    }
    if (stone && used < limit && emitImpact(w,stone,audio)) {
        ++used
        const bounce = motionAlong(stone.direction,stone.normal,-1.69*stone.direction.y)
        const start = motionAlong(stone.point,stone.normal,.021)
        if (used < limit) {
            w.effect("hotmetal",start,motionMul(bounce,Math.min(9,stone.speed*1.35)))
            ++used
        }
        if (used < limit) {
            w.effect("sparks",start,motionUnit(bounce))
            ++used
        }
    }
    if (!quiet && used<limit && result.contacts.length && (audio.intensity ?? 1)>0)
        briarCuts(w,result,limit-used,audio.intensity ?? 1)
    briarClash(w,flash ?? stone)
}
