// A block takes effect on the press. On first input the guard should
// still rise out of the worn pose. Seed the normal six-picture blend
// from that frame, leaving the guard test and the gait in charge.
function briarBrace(w: World,f: CombatView,layer: HumanoidLayer): boolean {
    const id = f.actor.id
    const hip = w.body(id)
    if (!hip || w.value(combatPrefix(id)+"ready") ||
        motionLength(motionSub(hip.position,f.position))>1.08) return false
    const facing = motionInverse(motionYaw(f.yaw))
    const rise = motionSmooth(1,0,6)
    const rotate = (slot: number,q: Quat) =>
        motionSlerp(motionCompose(facing,w.body(id+slot)!.rotation),q,rise)
    const frame = (part: MotionFrame,point: number,axis: number) => {
        const last = motionAlong(w.body(id+point)!.position,f.velocity,1/60)
        const local = motionRotate(facing,motionSub(last,f.position))
        part.position = motionBlend(local,part.position,rise)
        part.rotation = rotate(axis,part.rotation)
    }
    frame(layer.pelvis!,0,0)
    frame(layer.weapon!,9,16)
    frame(layer.guard!,6,17)
    layer.chest = rotate(2,layer.chest!)
    layer.head = rotate(3,layer.head!)
    return true
}
