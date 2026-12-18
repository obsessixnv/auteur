// Optional demonstration. Neither solver depends on impact events or sound.
function sparringEffects(w: World, result: CombatResult): void {
    emitImpacts(w, result.contacts, impactSounds())
    for (const f of result.actors) {
        // A held frame publishes no new pose. Read the previous committed
        // foot timers to detect the first landing, including a lunge.
        if (!f.parts.length || f.fallen || f.fresh) continue
        const m = humanoidMemoryAt(w, f.actor.id)
        const left = m.lspan && m.lage === m.lspan-1
        const right = m.rspan && m.rage === m.rspan-1
        const strike = f.move?.kind === "strike" && f.age === f.move.windup
        if (!left && !right && !strike) continue
        const slot = humanoidSlots
        impactSteps(w, left ? f.parts[slot.leftFoot].position : undefined,
                       right ? f.parts[slot.rightFoot].position : undefined,
                       strike ? f.parts[slot.weapon].position : undefined)
    }
}
