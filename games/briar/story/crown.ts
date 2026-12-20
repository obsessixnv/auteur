// Calling Avel shuts the old grille behind the Grafter. The two
// moving combs sink into the sill, opening the way onto the bronze dial.
function orchardCrownOffer(w: World,p: Vec3) {
    const m = orchardMarks
    if (w.value("duel") || w.value("garden")<171) return 0
    if (w.value("victory")>=135 && orchardNear(p,m.knot.foot,1.391) &&
        p.z>m.knot.at[2]+.411) return 25
    if (!w.value("victory") && orchardNear(p,m.pledge.at,1.683)) return 24
    return 0
}

function orchardThreshold(w: World,t: OrchardTake,reset: boolean) {
    const m = orchardMarks
    const retreat = reset && w.value("duel")
    const victory = w.value("victory")
    if (t.id!==4 && !retreat && (!victory || victory>123)) return
    const beat = t.id===4 ? (t.skip ? t.length : t.age) : 0
    const close = victory ? 1-motionSmooth(victory,43,123) : motionSmooth(beat,6,63)
    const comb = victory ? 1 : motionSmooth(beat,28,92)
    if (retreat) {
        w.set("duel",0)
        w.set("unmasked",0)
    }
    const gate = m.garden_gate
    const [x,y,z] = gate.at
    orchardPlace(w,gate.body,x,y+gate.travel*(1-close),z)
    for (const rack of [m.comb_east,m.comb_west]) {
        const [u,v,h] = rack.at
        orchardPlace(w,rack.body,u,v-rack.travel*comb,h)
    }
    if (t.id!==4) return
    const sway = Math.sin(.131*beat)*motionSmooth(beat,0,9)*motionSmooth(beat,170,39)
    for (const [bell,a] of [[m.judgement,.366],[m.tongue,-.451]] as const) {
        const q = motionAxis(motionVec(1),a*sway)
        w.body(bell.body)!.turn(q.x,q.y,q.z,q.w)
    }
    if (beat===12 || t.skip && t.age<=12) orchardCue(w,"bell",motionVec(...m.judgement.at))
    if (beat===30 || beat===83) orchardCue(w,"gate",motionVec(...m.pledge.at),.813)
    if (beat===59 || t.skip && t.age<=59) orchardCue(w,"regent")
}

function orchardCrown(w: World,battle: CombatResult,t: OrchardTake,reset: boolean) {
    const m = orchardMarks
    const hero = battle.actors[0]
    const foe = battle.actors.find(f=>f.actor.id===orchardCast[orchardRegent].base)
    const old = w.value("victory")
    if (!reset && hero.health>0 && w.value("duel") && foe) {
        if (foe.health<=0) {
            w.set("victory",1)
            w.set("duel",0)
            orchardCue(w,"fall",foe.position)
        } else if (foe.move?.id===9 && !w.value("unmasked")) {
            w.set("unmasked",1)
            orchardCue(w,"break",foe.position)
        }
    }
    if (old && old<135) {
        if (old===62) orchardCue(w,"gate",motionVec(...m.garden_gate.at),.843)
        if (old===113) {
            orchardCue(w,"mother",motionVec(...m.knot.eyes))
            orchardCaption(w,31)
        }
        w.set("victory",old+1)
    }
    const act = t.act==="cut" || t.act==="crown" ? t.act : null
    if (!act && w.tick>1) return
    const age = t.age
    const seed = briarKnot(w,act,age)
    briarCord(w,act,age)
    const bud = seed ?? w.body(m.knot.bud)!.position
    const dull = act==="cut" && age>134
    orchardPlace(w,m.budlight.body,bud.x,dull ? -83 : bud.y+.053,bud.z+.118)
    if (!act || w.value("answer")) return
    const cue = act==="cut" ? briarStage.cut.strike : briarStage.crown.palm
    if (age===cue || t.skip && w.value("cue")<=cue)
        orchardCue(w,act==="cut" ? "cut" : "keep")
    if (act==="crown" && age===cue+1) {
        // Both readers see the same committed picture, before this tick’s writes.
        const palm = motionLocal(w.body(hero.actor.id+6)!,briarPalmSeat)
        const fruit = w.body(m.knot.bud)!.position
        w.set("pear_samples",1)
        w.set("pear_mm",1000*motionLength(motionSub(palm,fruit)))
    }
}
