// A thorn can hit before the melee contacts on the same tick. Read
// the blood setting once and share the launch slots between them.
function orchardImpactBudget(w: World) {
    const quiet = w.player(1).pressed("blood") ? 1-w.value("clean") : w.value("clean")
    if (w.value("clean")!==quiet) w.set("clean",quiet)
    const audio = impactSounds()
    return {quiet:quiet!==0,audio,left:Math.min(8,Math.floor(audio.limit ?? 8))}
}

type OrchardImpacts = ReturnType<typeof orchardImpactBudget>

function orchardImpacts(w: World, result: CombatResult, impact: OrchardImpacts) {
    briarFeedback(w,result,impact.quiet,{...impact.audio,limit:impact.left})
    for (const f of result.actors) {
        if (f.health<=0 || f.fresh || f.freeze) continue
        const base = humanoidPrefix(f.actor.id)
        const step = (key: string) => {
            const span = w.value(base+key+"span")
            return span>0 && w.value(base+key+"age")===span-1
        }
        const foot = (name:string,side:number) => step(name) ?
            f.parts.find(a => a.id===f.actor.id+side)?.position : undefined
        const cut = f.move?.kind==="strike" && f.age===f.move.windup-4
        impactSteps(w,foot("l",humanoidSlots.leftFoot),foot("r",humanoidSlots.rightFoot),
                    cut ? f.position : undefined)
    }
}
