function orchardCaption(w: World, line: number) {
    w.set("caption",line)
    w.set("said",w.tick)
}

function orchardCount(mask: number) {
    return (mask&1)+(mask>>1&1)
}

function orchardController(w: World) {
    const p = w.player(1)
    const old = w.value("pad")
    let next = old
    if (p.held("controller") || ["move_x","move_y","view_x","view_y"].some(a=>Math.abs(p.value(a))>155))
        next = 1
    if (p.held("keyboard")) next = 0
    if (old!==next) w.set("pad",next)
    return next!==0
}

function orchardLabels(w: World, battle: CombatResult, take: OrchardTake, prompt: number, reset: boolean) {
    const p = w.player(1)
    const hero = battle.actors[0]
    const age = w.tick-w.value("entered")
    const old = w.value("dead")
    const dead = hero.health<=0
    const pad = orchardController(w)
    const chapter = w.value("chapter")
    const grafts = orchardCount(w.value("bloom"))
    const stats = {grafts,ink:w.value("ink"),charges:w.value("charges"),reach:w.value("reach"),pad}
    const fade = (t: number, span: number) => motionSmooth(t,0,18)*motionSmooth(t,span,span-28)
    if (w.value("answer")) {
        const tail = w.value("curtain")
        briarFront(w,{...stats,title:w.value("severed") ? 9 : 10,
            titleAlpha:motionSmooth(tail,38,116),veil:.236*motionSmooth(tail,9,147)})
        return
    }
    if (take.id && !take.skip) {
        const first = take.act==="arrival"
        briarFront(w,{...stats,title:first ? 12 : 0,titleAlpha:fade(take.age-51,94),
            veil:first ? .36*motionSmooth(take.age,28,0) : .064,action:4})
        return
    }
    if (dead) {
        briarFront(w,{...stats,title:11,titleAlpha:motionSmooth(old,27,73),
            veil:.84*motionSmooth(old,28,215),action:old>29 ? 5 : 0})
        return
    }
    const since = w.tick-w.value("said")
    const speaking = w.value("caption") && since<258 && !reset
    const near = battle.actors.slice(1).some(f=> f.health>0 &&
        motionLength(motionSub(f.position,hero.position))<6.371)
    const threatened = near || !!hero.move || hero.guard
    const first = chapter===1 && !w.value("entered") && !w.value("returns")
    const title = !threatened && age < 173 && !first && !reset ? chapter : 0
    const caption = speaking ? w.value("caption") :
        first && age>139 && age<439 && !threatened && !prompt ? 1 : 0
    const alpha = caption===1 ? fade(age-139,300) : fade(since,258)
    const selecting = !!w.value("choose")
    let action = selecting ? 7+w.value("choose") : prompt ? 1 : 0
    if (!action && !hero.move && hero.health<.465*hero.actor.health && stats.charges>0) action=3
    briarFront(w,{...stats,title,titleAlpha:fade(age,173),
        caption:selecting || near && caption!==29 ? 0 : caption,captionAlpha:alpha,prompt,action})
}
