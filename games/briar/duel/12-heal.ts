// The left hand finds the belt pouch by touch. Keep watching the
// opponent until the fruit passes the cheek.
const briarDrinkGaze: BriarGaze[] = [
    [6,-4,4,0],[14,-14,8,-2],[21,-16,9,-3],[31,-13,15,-3],[38,-8,8,2],
    [43,-6,-3,3],[48,-4,-17,4],[51,-3,-18,3],[57,1,1,-1],[62,0,9,-2],[69,0,1,0]
]

// Meet the visor in head space. A sloping stair or an impact can lower
// the whole body during the move. Keep the fruit seated in the palm and
// let both elbow and thumb follow that change.
function briarSip(w: World,f: CombatView,parts: MotionPart[],lift: number): void {
    const age = f.age
    const turn = humanoidPulse(age,2,12,53,66)
    if (!turn) return
    const pick = humanoidPulse(age,10,briarHealing.draw,15,20)
    const taste = humanoidPulse(age,33,40,briarHealing.consume,53)
    const head = parts[3], belt = parts[0]
    const facing = motionYaw(f.yaw)
    const normal = motionRotate(facing,motionVec(.52,.84,.16))
    const roll = motionRotate(belt.rotation,motionVec(.52,.71,-.47))
    const offer = motionRotate(head.rotation,motionVec(.18,.09,.98))
    const palm = motionUnit(motionBlend(motionBlend(roll,normal,motionSmooth(age,15,25)),
                               offer,motionSmooth(age,26,40)*motionSmooth(age,59,48)))
    const contact = pick ? motionLocal(belt,motionVec(-.093,.031,.199)) :
                           motionLocal(head,motionVec(-.023,-.05,-.164))
    const wrist = parts[6]
    const arm = (hand: MotionFrame, elbow: MotionFrame) => {
        const axis = motionUnit(motionSub(hand.position,elbow.position))
        const thumb = motionUnit(motionCross(palm,axis))
        // Keep the fruit forward of the cuff as the forearm swings
        // down and back up. Limit the final bend at the wrist too.
        const bend = motionClamp(motionDot(axis,palm),.414,.68)
        const straight = motionMul(axis,Math.sqrt(1-bend*bend))
        return motionAlign(thumb,motionAlong(straight,motionCross(thumb,axis),bend))
    }
    const base = wrist.position, free = wrist.rotation
    let twist = arm(wrist,parts[5])
    if (pick || taste) {
        const shoulder = parts[4]
        const old = w.body(shoulder.id)!.rotation
        for (let i=0;i<3;i++) {
            const touch = motionSub(contact,motionRotate(twist,briarPalmSeat))
            const target = motionBlend(base,touch,pick+taste)
            const limb = humanoidArm(shoulder.position,target,facing,-1,1,lift,!!pick,old)
            shoulder.rotation = limb[0].rotation
            parts[5].position = limb[1].position
            parts[5].rotation = limb[1].rotation
            wrist.position = parts[17].position = limb[2].position
            twist = arm(wrist,parts[5])
        }
    }
    wrist.rotation = motionSlerp(free,twist,turn)
}
