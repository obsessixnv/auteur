// The last quarter of the harvest winds her ribs past the catch of
// the right pauldron. Let the gaze yield to that turn. Express the
// three limits at the collar so the skull and its target move together.
function briarRecoverCrown(parts: MotionPart[],height: number) {
    const chest = parts[2], head = parts[3]
    const q = motionCompose(motionInverse(chest.rotation),head.rotation)
    const front = motionRotate(q,motionVec(0,0,-1))
    const across = motionRotate(q,motionVec(1)), up = motionRotate(q,motionVec(0,1))
    const yaw = Math.atan2(front.x,-front.z), pitch = Math.asin(motionClamp(-front.y,-1,1))
    const bank = Math.atan2(across.y,up.y)
    // Ease continuously into the end of the neck's travel.
    const give = (x: number,begin: number,end: number) => {
        const d = x-begin
        return d<=0 ? x : begin+d/Math.sqrt(1+(d/(end-begin))**2)
    }
    const turn = give(yaw,briarRadians(61),briarRadians(72))
    const nod = give(pitch,briarRadians(18),briarRadians(24))
    const roll = -give(-bank,briarRadians(19),briarRadians(28))
    if (turn===yaw && pitch===nod && bank===roll) return
    const orient = motionCompose(motionYaw(turn),humanoidPitch(-nod))
    const next = motionCompose(chest.rotation,motionCompose(orient,humanoidBank(roll)))
    // Work on the solved pose so that a blow can still rock the body.
    // Carry the entire head and its helm volume about the collar joint.
    const collar = motionLocal(chest,motionVec(0,humanoidBlock.collar*height/humanoidBlock.height))
    const bend = motionCompose(next,motionInverse(head.rotation))
    head.position = motionAdd(collar,motionRotate(bend,motionSub(head.position,collar)))
    head.rotation = next
}
