// The axis of the helm passes between the ears. Turning on that line
// lets Avel watch her point strike the paving, then find the Grafter
// before her body rises. Both ends of the helm's hit volume stay put.
function briarWatch(parts: MotionPart[],f: CombatView,turn: number): void {
    if (!turn) return
    const head = parts[3]
    const axis = motionVec(0,0,-.028*f.actor.height/humanoidBlock.height)
    const pivot = motionLocal(head,axis)
    head.rotation = motionCompose(head.rotation,motionYaw(turn))
    head.position = motionSub(pivot,motionRotate(head.rotation,axis))
}

function briarLoss(w: World,f: CombatView,ground: MotionGround): MotionPart[] {
    const parts = briarPose(w,f,"regent",ground)
    const down = humanoidPulse(f.age,7,18,23,34)
    const up = humanoidPulse(f.age,25,35,41,56)
    briarWatch(parts,f,-.49*down+.188*up)
    return parts
}

// Avel turns the crescent in her hands so its whole outline shows
// during the offer. Her left hand guides the pommel clear of the ribs
// as it crosses back over the breastplate.
function briarOffer(w: World,f: CombatView,ground: MotionGround,t: number): MotionPart[] {
    const scene = briarChallenge
    const end = briarStage.regent.end
    const rest = briarStance(w,f,"regent")
    const pose = briarSampleClip(t,end,scene.marks,rest)
    const open = humanoidPulse(t,63,90,109,137)
    const cross = humanoidPulse(t,95,105,109,122)
    pose.hilt[3] += 10*cross
    pose.hilt[5] -= 66*open
    const layer = briarLayer(f,pose)
    layer.head = briarEyes(t,end,scene.gaze,rest)
    const grip = briarSecondGrip("regent")
    const plants = briarFeet(f,scene.steps,false)
    const command: HumanoidDrive = {...f,age:t-1,
        move:{id:-4-Object.keys(briarStage).indexOf("regent"),kind:"scene",windup:0,active:end,recovery:0}}
    const parts = humanoidPose(w,command,{ground,layer,plants,secondGrip:grip,tip:briarEdge("regent")})
    briarBoot(w,f,parts,12,ground)
    briarBoot(w,f,parts,15,ground)
    briarClearEdge(w,parts,f,"regent",ground,grip,layer.lift ?? 0)
    briarWatch(parts,f,.139*open)
    return parts
}

function briarExchange(w: World,f: CombatView,kind: BriarKind,ground: MotionGround,t: number): MotionPart[] {
    if (kind === "regent") return briarOffer(w,f,ground,t)
    const parts = briarPerform(w,f,kind,ground,"regent",t)
    // The empty hand answers first. The same palm can later receive
    // the fruit at the Knot.
    briarCup(parts,.82*humanoidPulse(t,72,98,110,139),f.yaw)
    briarWatch(parts,f,.157*humanoidPulse(t,51,74,87,104))
    return parts
}
