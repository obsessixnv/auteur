// The same pear moves from the wax into the left hand. A skip commits
// the same branch exactly once and leaves both the cup and hand empty.
function orchardFruit(bit: number) {
    const m = orchardMarks
    return bit===2 ? m.west_graft : m.east_graft
}

function orchardGather(w: World,hero: CombatFrame,take: OrchardTake) {
    if (take.id!==3) return
    const bit = w.value("branch")
    const pear = orchardFruit(bit)
    const light = bit===2 ? orchardMarks.west_graft_glow : orchardMarks.east_graft_glow
    const gap = briarStage.graft
    const old = w.value("bloom")
    if (take.skip || take.age>=gap.catch) {
        if (!(old&bit)) {
            w.set("bloom",old|bit)
            orchardCue(w,"graft",hero.position)
        }
        if (take.skip || take.age>gap.rise || !hero.parts.length) {
            orchardPlace(w,pear.body,0,-83,0)
            orchardPlace(w,light.body,0,-83,0)
        } else {
            const hand = briarGrasp(hero.parts)
            orchardPlace(w,pear.body,hand.x,hand.y,hand.z)
            orchardPlace(w,light.body,hand.x,hand.y+.101,hand.z-.057)
        }
    }
}

function orchardGraftLens(w: World,take: OrchardTake,hero: CombatFrame) {
    const age = take.age, k = briarStage.graft
    const at = hero.position
    if (age<k.reach) {
        const a = motionSmooth(age,0,k.reach)
        const eye = motionAdd(at, motionVec(-1.466-.316*a,1.236-.192*a,.944-.65*a))
        const look = motionAdd(at,motionVec(-.122,.966,-.239))
        w.view(1)!.look(eye,look,43)
        return
    }
    const a = motionSmooth(age,k.catch,k.rise)
    const eye = motionAdd(at,motionVec(-.898-.211*a,1.079+.42*a,-1.045-.382*a))
    const cup = motionVec(...orchardFruit(w.value("branch")).at)
    const look = motionBlend(motionAdd(cup,motionVec(.06,.029,.091)),
                             motionAdd(at,motionVec(-.184,1.481,-.142)),a)
    w.view(1)!.look(eye,look,33+12*a)
}
