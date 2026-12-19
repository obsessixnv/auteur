// No external movie or second set. An action continues to run the same
// skeleton and solves for both feet against the floor on this picture.
const orchardScenes: BriarAct[] = ["arrival","bench","graft","regent","cut","crown"]

interface OrchardTake {
    id: number
    act?: BriarAct
    age: number
    length: number
    skip: boolean
}

function orchardTake(w: World): OrchardTake {
    const id = w.value("scene")
    const act = orchardScenes[id-1]
    const age = w.value("cue")
    const length = act ? briarActLength(act) : id===7 ? 159 : 0
    const skip = length>0 && w.player(1).pressed("accept")
    return {id,act:skip ? undefined : act,age,length,skip}
}

function orchardAdvance(w: World, take: OrchardTake) {
    if (!take.id) return
    if (take.skip || take.age+1>=take.length) {
        if (take.id===2) {
            const bind = w.value("bind")
            orchardCaption(w,w.value("garden")===171 ? 30 : bind===1 ? 12 : bind===2 ? 13 : w.value("bloom") ? 9 : 5)
        }
        if (take.id===3) orchardCaption(w,w.value("branch")===2 ? 28 : 17)
        w.set("scene",0)
        if (take.age) w.set("cue",0)
    } else w.set("cue",take.age+1)
}

function orchardLens(w: World, take: OrchardTake, hero: CombatFrame) {
    if (take.act==="bench") {
        const age = take.age
        const at = motionVec(...orchardMarks.bench.at)
        const shift = motionSmooth(age,1,132)
        const eye = motionAdd(at, motionVec(1.586-.376*shift,1.468+.105*shift,.161-.24*shift))
        const hand = motionAdd(at, motionVec(-.068,1.402-.448*motionSmooth(age,14,47)*
                              motionSmooth(age,112,74),-.395))
        w.view(1)!.look(eye,hand,51)
        return
    }
    if (take.act==="graft") {
        orchardGraftLens(w,take,hero)
        return
    }
    if (take.act!=="arrival") return
    const i = take.age
    const {eye,rise,lens} = orchardFrame
    const base = motionAdd(hero.position,motionVec(...eye))
    const aim = motionAlong(base,motionUnit(motionVec(0,rise,-1)),6)
    let at: Vec3, look: Vec3, fov: number
    if (i<53) {
        // The cage creaks. Look down over the shears to the votive flame.
        const s = i/53
        at = motionVec(2.789-s*.253,1.008+s*.572,17.119-s*.416)
        look = motionVec(.119,1.284+s*.212,19.039)
        fov = 34
    } else {
        const s = motionSmooth(i,53,140)
        at = motionBlend(motionVec(-.741,.699,20.78),base,s)
        look = motionBlend(motionVec(.086,1.358,19.031),aim,s)
        fov = 42+(lens-42)*s
    }
    w.view(1)!.look(at,look,fov)
}
