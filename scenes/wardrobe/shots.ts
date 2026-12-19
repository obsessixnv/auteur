// Review cameras for a dressed or undressed combat study. The lens reads
// committed poses and writes only the view, so states and contacts are
// those of the upstream drill.
const wardrobeShot: string = "WARDROBE_SHOT"
const wardrobeHold: boolean = WARDROBE_HOLD

/** Both actors keep their opening stance for turnarounds. */
function wardrobeIdle(self: CombatView, all: readonly CombatView[]): CombatIntent {
    const other = all[self.actor.id === all[0].actor.id ? 1 : 0]
    return {aim: other.position, action: 0, guard: false, move: motionVec()}
}
function wardrobeView(w: World, actors: readonly CombatView[]) {
    const [kind, who, option] = wardrobeShot.split(":")
    if (kind === "duel") return WARDROBE_WIDE(actors)
    const i = who === "200" ? 1 : 0, a = actors[i], b = actors[1-i]
    const size = a.actor.height / humanoidBlock.height
    const pivot = (slot: number) => w.body(a.actor.id + slot)!.position
    const facing = motionYaw(a.yaw)
    const local = (x: number, y: number, z: number) => motionRotate(facing, motionVec(x*size, y*size, z*size))
    if (kind === "portrait") {
        // Head and shoulders, three quarters from the sword side or the off side.
        const side = option === "off" ? -1 : 1
        const head = pivot(humanoidSlots.head)
        const target = motionAdd(head, motionVec(0, -.085*size))
        return {eye: motionAdd(target, local(.62*side, .07, -1.34)), target, fov: 27}
    }
    if (kind === "profile") {
        const head = pivot(humanoidSlots.head)
        const target = motionAdd(head, motionVec(0, -.1*size))
        return {eye: motionAdd(target, local(option === "off" ? -1.5 : 1.5, .03, -.12)), target, fov: 27}
    }
    if (kind === "shoulder") {
        // The follow camera of a third-person fight, looking past the near
        // shoulder to the opponent.
        const chest = pivot(humanoidSlots.chest)
        const target = motionAdd(motionBlend(chest, b.position, .62), motionVec(0, .62*size))
        return {eye: motionAdd(chest, local(.63, .34, 1.72)), target, fov: 44}
    }
    if (kind === "hands") {
        const hand = pivot(humanoidSlots.rightHand)
        return {eye: motionAdd(hand, local(.5, .22, -.74)), target: hand, fov: 30}
    }
    if (kind === "boots") {
        const foot = motionBlend(pivot(humanoidSlots.leftFoot), pivot(humanoidSlots.rightFoot), .5)
        const target = motionAdd(foot, motionVec(0, .3*size))
        return {eye: motionAdd(target, local(.86, .25, -1.5)), target, fov: 30}
    }
    if (kind === "torso") {
        const chest = pivot(humanoidSlots.chest)
        const target = motionAdd(chest, motionVec(0, -.12*size))
        const turn = Number(option ?? 0) * Math.PI / 180
        const d = motionRotate(motionYaw(a.yaw + turn), motionVec(0, .12*size, -2.05*size))
        return {eye: motionAdd(target, d), target, fov: 30}
    }
    // A slow full-figure orbit. The optional number is the starting bearing
    // in degrees, clockwise from the actor's front.
    const start = Number(option ?? 0) * Math.PI / 180
    const angle = a.yaw + start + (kind === "orbit" ? w.tick * Math.PI / 120 : 0)
    const centre = motionAdd(a.position, motionVec(0, .93*size))
    const d = motionRotate(motionYaw(angle), motionVec(0, .5*size, -3.9*size))
    return {eye: motionAdd(centre, d), target: centre, fov: 30}
}
