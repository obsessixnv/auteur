// The wheel turns in the Grafter's facing plane. The grip projects
// along the axle toward the thumb. All ages are zero based.
const briarCrank = {
    "catch":12, "release":38, "end":58, "start":64, "finish":147,
    "pivot":{"x":0,"y":1.238,"z":-0.78}, "radius":0.519, "gripZ":-0.547
}

function briarCrankAngle(age: number): number {
    const k = briarCrank
    return briarRadians(motionMix(k.start,k.finish,motionSmooth(age,k.catch,k.release)))
}

function briarCrankGrip(age: number): Vec3 {
    const k = briarCrank, a = briarCrankAngle(age)
    return motionVec(k.pivot.x-k.radius*Math.sin(a),k.pivot.y+k.radius*Math.cos(a),k.gripZ)
}

const briarWheelGaze: BriarGaze[] = [
    [5,-17,9,-4],[11,-31,12,-5],[18,-34,16,-6],[27,-32,29,1],[35,-24,38,7],
    [40,-14,31,5],[46,-6,17,2],[52,-1,6,0]
]

// The elbow swings outward as the hand descends past the shoulder.
// The brass handle seats diagonally under the thumb. Keep both plates
// of the forearm clear of the finial throughout that turn.
type BriarLeverMark = [age: number, roll: number, x: number, y: number, z: number]
const briarLever: BriarLeverMark[] = [
    [12,90,-.78,-.28,-.56],[17,84,-.76,-.31,-.57],[21,75,-.8,-.45,-.4],
    [24,62,-.82,-.51,-.25],[27,44,-.89,-.41,-.21],[33,22,-.83,-.34,-.45],
    [38,20,-.76,-.4,-.51]
]
interface BriarPull { pole: Vec3, glove: Quat, weight: number }

function briarPull(f: CombatView,layer: HumanoidLayer,rest: BriarPerformance): BriarPull {
    const k = briarCrank, age = f.age
    layer.head = briarEyes(age+1,k.end,briarWheelGaze,rest)
    const marks = briarLever
    let i = 0
    while (i+2<marks.length && marks[i+1][0]<age) ++i
    const b = marks[i], c = marks[i+1], a = marks[i-1] ?? b, d = marks[i+2] ?? c
    const [,tilt,x,y,z] = briarSample(age,[a[0],b[0],c[0],d[0]],a,b,c,d)
    const hand = layer.guard!
    const roll = motionCompose(humanoidBank(briarRadians(tilt)),humanoidPitch(1.204))
    const grip = motionSub(briarCrankGrip(age),motionRotate(roll,briarPalmSeat))
    hand.position = motionBlend(hand.position,grip,humanoidPulse(age,8,k.catch,k.release,43))
    hand.rotation = motionSlerp(hand.rotation,roll,humanoidPulse(age,2,10,39,49))
    const yaw = motionYaw(f.yaw)
    return {pole:motionRotate(yaw,motionVec(x,y,z)),glove:motionCompose(yaw,roll),
            weight:humanoidPulse(age,4,11,39,50)}
}

function briarCrankPalm(parts: MotionPart[],pull: BriarPull): void {
    if (!pull.weight) return
    const shoulder = parts[4], elbow = parts[5], wrist = parts[6]
    const guide = motionUnit(motionSub(elbow.position,shoulder.position))
    const pole = motionBlend(guide,pull.pole,pull.weight)
    const arm = motionHinge(shoulder.position,wrist.position,pole,
                            humanoidBlock.upper,humanoidBlock.forearm,.126)
    const axis = motionCross(pole,motionSub(wrist.position,shoulder.position))
    shoulder.rotation = motionAlign(motionSub(shoulder.position,arm.joint),axis)
    elbow.rotation = motionAlign(motionSub(arm.joint,arm.end),axis)
    elbow.position = arm.joint
    wrist.rotation = motionSlerp(wrist.rotation,pull.glove,pull.weight)
}
