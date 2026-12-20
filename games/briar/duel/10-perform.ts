function briarDirection(kind: BriarKind, act: BriarAct): BriarActing | undefined {
    if (kind === "regent" && act === "regent") return briarChallenge
    if (kind !== "grafter") return
    switch (act) {
        case "arrival": return briarArrival
        case "graft": return briarGraft
        case "bench": return briarBench
        case "regent": return briarAnswer
        case "cut": return briarSever
        case "crown": return briarCoronation
    }
}

// Eye lines lead or lag the chest independently of the weapon. In the
// last few pictures the regular breathing cycle takes over again.
function briarEyes(age: number, end: number, marks: BriarGaze[], resting: BriarPerformance): Quat {
    const body = resting.body
    const reset: BriarGaze = [0,.145*body[4],body[7],.33*body[6]]
    let i = 0
    while (i < marks.length && marks[i][0] < age) ++i
    const finish: BriarGaze = [end,reset[1],reset[2],reset[3]]
    const a = marks[i-2] ?? reset, b = marks[i-1] ?? reset
    const c = marks[i] ?? finish, d = marks[i+1] ?? finish
    const head = briarSample(age,[a[0],b[0],c[0],d[0]],a,b,c,d)
    return humanoidRotation(briarRadians(head[1]),briarRadians(head[2]),briarRadians(head[3]))
}

// A kneeling boot rolls onto its toe. Keep that point fixed while the
// heel lifts, and take the changed ankle location back through the knee.
function briarKneel(parts: MotionPart[], amount: number, press: number, ground: MotionGround): void {
    if (amount <= 0) return
    const b = humanoidBlock
    const thigh = parts[13], knee = parts[14], foot = parts[15]
    const toe = motionVec(0,0,-b.toe)
    let pivot = motionLocal(foot,toe)
    if (press) {
        const surface = ground(pivot)
        if (surface) {
            const flat = motionAlign(surface.normal,motionRotate(foot.rotation,motionVec(1)))
            const heel = motionLocal(foot,motionVec(0,0,b.rear))
            const front = motionAdd(heel,motionRotate(flat,motionVec(0,0,-b.toe-b.rear)))
            pivot = motionBlend(pivot,motionVec(front.x,surface.point.y,front.z),press)
            foot.rotation = motionSlerp(foot.rotation,flat,press)
        }
    }
    foot.rotation = motionCompose(foot.rotation,humanoidPitch(-1.237*amount))
    foot.position = motionSub(pivot,motionRotate(foot.rotation,toe))
    const ankle = motionLocal(foot,motionVec(0,b.ankle,b.heel))
    const axis = motionRotate(thigh.rotation,motionVec(1))
    const pole = motionCross(axis,motionSub(ankle,thigh.position))
    const leg = motionHinge(thigh.position,ankle,pole,b.thigh,b.shin)
    thigh.rotation = motionAlign(motionSub(thigh.position,leg.joint),axis)
    knee.position = leg.joint
    knee.rotation = motionAlign(motionSub(leg.joint,leg.end),axis)
    foot.position = motionAdd(foot.position,motionSub(leg.end,ankle))
}

function briarCup(parts: MotionPart[], amount: number, face: number): void {
    if (amount <= 0) return
    const hand = parts[6]
    const across = motionRotate(motionYaw(face),motionVec(0,0,-1))
    const forearm = motionUnit(motionSub(hand.position,parts[5].position),across)
    const fingers = motionUnit(motionBlend(forearm,across,.36),across)
    const palm = motionVec(0,1)
    const thumb = motionUnit(motionCross(palm,fingers),motionVec(-1))
    hand.rotation = motionSlerp(hand.rotation,motionAlign(thumb,fingers),amount)
}

// Stage directions move the performer inside an actor's frame. The story
// moves the root, owns the camera and decides when to pass back control.
function briarPerform(w: World,f: CombatView,kind: BriarKind,ground: MotionGround,
                      act: BriarAct,age: number): MotionPart[] {
    const scene = briarDirection(kind,act)
    const end = briarActLength(act)
    if (!scene || age <= 0 || age >= end || f.fallen || f.stagger || f.move)
        return briarPose(w,f,kind,ground)
    const grip = briarSecondGrip(kind)
    const rest = briarStance(w,f,kind)
    const pose = briarSampleClip(age,end,scene.marks,rest)
    const start = kind === "grafter" ? briarBearing(w,f) : undefined
    if (start) briarPosture(f,pose,start.load*motionSmooth(age,14,0))
    const driver = briarCarriage(w,f,ground,pose)
    const layer = briarLayer(driver,pose)
    layer.head = briarEyes(age,end,scene.gaze,rest)
    const feet = briarFeet(f,scene.steps,false)
    const soles = briarTread(ground,f.actor.height/humanoidBlock.height,driver.position.y,()=>{})
    const style: HumanoidStyle = {ground:soles,layer,plants:feet,secondGrip:grip,tip:briarEdge(kind,f.actor)}
    const command: HumanoidDrive = {...driver,age:age-1,
        move:{id:-4-Object.keys(briarStage).indexOf(act),kind:"scene",windup:0,active:end,recovery:0}}
    const parts = humanoidPose(w,command,style)
    if (scene.knee) {
        const land = feet[1].land, rise = feet[2].lift
        const press = humanoidPulse(age,land-6,land,rise,rise+5)
        briarKneel(parts,humanoidPulse(age,...scene.knee),press,ground)
    }
    briarBoot(w,driver,parts,12,ground,false,0,false,false,start?.left)
    briarBoot(w,driver,parts,15,ground,false,0,false,false,start?.right)
    if (!grip) {
        briarGatherArm(w,driver,parts,4)
        briarGatherArm(w,driver,parts,7)
        if (scene.palm) briarCup(parts,humanoidPulse(age,...scene.palm),f.yaw)
    }
    briarClearEdge(w,parts,f,kind,ground,grip,layer.lift ?? 0)
    return parts
}
