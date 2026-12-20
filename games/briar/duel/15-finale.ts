// The two choices keep their contact pictures. The last gestures are held
// for the final shot, including a cut directly to it from the choice.
const briarWake: Pick<BriarActing,"gaze" | "marks"> = {
    gaze: [[142,-9,42,11],[162,-10,42,12],[176,-18,22,9],[185,-23,-4,4],
           [192,-22,3,5],[204,-18,17,9]],
    marks: [
        [142,[-.042,.52,-.035,-4,-9,36,6,42,.14],[.24,.511,-.428,17,-24,121],[-.315,.621,-.396,-39]],
        [162,[-.049,.522,-.036,-4,-11,37,8,42,.14],[.23,.507,-.424,18,-24,121],[-.302,.615,-.392,-37]],
        [174,[-.058,.531,-.046,-3,-9,30,9,24,.24],[.31,.514,-.384,28,-27,126],[-.389,.721,-.409,-41]],
        [185,[-.063,.554,-.051,-1,-8,17,4,-1,.37],[.421,.533,-.256,58,-26,138],[-.419,1.016,-.459,-32]],
        [192,[-.054,.548,-.046,1,-11,18,4,0,.33],[.426,.511,-.189,64,-27,142],[-.336,1.053,-.446,-36]],
        [204,[-.041,.52,-.034,4,-17,27,5,14,.22],[.429,.46,-.156,69,-28,148],[-.15,.968,-.446,-45]]
    ]
}

const briarVow: Pick<BriarActing,"gaze" | "marks"> = {
    gaze: [[162,-12,-24,5],[175,-15,-31,3],[185,-19,-22,-1],[193,-22,-15,-5],[204,-19,-17,-5]],
    marks: [
        [162,[-.041,.919,-.02,9,1,-9,5,-23,.9],[.465,1.124,-.348,14,86,108],[-.572,1.979,-.42,-46]],
        [174,[-.054,.901,-.028,8,-2,-3,3,-29,.8],[.48,1.074,-.312,26,79,113],[-.498,1.806,-.537,-43]],
        [184,[-.043,.885,-.014,6,-6,4,-1,-23,.65],[.483,.979,-.279,37,68,124],[-.414,1.729,-.629,-34]],
        [193,[.009,.899,.029,1,-12,1,-5,-16,.76],[.484,1.093,-.378,22,81,116],[-.367,1.715,-.622,-29]],
        [204,[.027,.926,.044,-3,-18,-9,-6,-17,.87],[.476,1.213,-.41,12,89,101],[-.33,1.845,-.604,-31]]
    ]
}

function briarBentLeg(parts: MotionPart[],slot: number,size: number,axis?: Vec3): void {
    const b = humanoidBlock
    const thigh = parts[slot-2], knee = parts[slot-1], foot = parts[slot]
    const ankle = motionLocal(foot,motionVec(0,b.ankle*size,b.heel*size))
    const pole = axis ? motionCross(axis,motionSub(ankle,thigh.position)) :
        motionSub(knee.position,thigh.position)
    const leg = motionHinge(thigh.position,ankle,pole,b.thigh*size,b.shin*size)
    thigh.rotation = motionAlign(motionSub(thigh.position,leg.joint),axis ?? motionRotate(thigh.rotation,motionVec(1)))
    knee.position = leg.joint
    knee.rotation = motionAlign(motionSub(leg.joint,leg.end),axis ?? motionRotate(knee.rotation,motionVec(1)))
    foot.position = motionAdd(foot.position,motionSub(leg.end,ankle))
}

// Reconstruct the two planted feet from their last marks. This gives
// exactly the same hold when skipping past either of the preceding steps.
function briarFinalFoot(parts: MotionPart[],f: CombatView,ground: MotionGround,
                        plant: BriarStep,hips: number): void {
    const [side,,,x,z,yaw] = plant
    const slot = side < 0 ? 12 : 15
    const size = f.actor.height/humanoidBlock.height
    const foot = parts[slot]
    const point = motionAdd(f.position,motionRotate(motionYaw(f.yaw),motionVec(x*size,0,z*size)))
    const surface = ground(point)
    foot.position = surface?.point ?? point
    const facing = motionYaw(f.yaw+briarRadians(yaw))
    foot.rotation = surface ? motionAlign(surface.normal,motionRotate(facing,motionVec(1))) : facing
    const axis = motionRotate(motionYaw(f.yaw+side*.18+briarRadians(hips)*.21),motionVec(1))
    briarBentLeg(parts,slot,size,axis)
}

// The downturned metal toe projects a little past the leather sole.
function briarKnotBoot(parts: MotionPart[],ground: MotionGround): void {
    const foot = parts[15]
    const tip = motionLocal(foot,motionVec(-.009,.018,-.164))
    const floor = ground(tip)
    if (!floor || floor.point.y <= tip.y) return
    foot.position = motionAdd(foot.position,motionVec(0,floor.point.y-tip.y))
    briarBentLeg(parts,15,1)
}

function briarLastChoice(w: World,f: CombatView,ground: MotionGround,cut: boolean,time: number): MotionPart[] {
    const scene = cut ? briarWake : briarVow
    const age = Math.min(time,briarStage.cut.end)
    const rest = briarStance(w,f,"grafter")
    const pose = briarSampleClip(age,205,scene.marks,rest)
    const layer = briarLayer(f,pose)
    layer.head = briarEyes(age,205,scene.gaze,rest)
    const driver: CombatView = {...f,fresh:true}
    const parts = humanoidPose(w,driver,{ground,layer,tip:briarEdge("grafter",f.actor)})
    const marks = cut ? briarSever.steps : briarCoronation.steps
    for (let i=0; i<2; ++i) briarFinalFoot(parts,f,ground,marks[i+(cut ? 0 : 2)],pose.body[3])
    if (cut) briarKneel(parts,1,1,ground)
    briarCup(parts,cut ? motionSmooth(age,162,183) : 1,f.yaw)
    briarClearEdge(w,parts,driver,"grafter",ground,0,layer.lift ?? 0)
    return parts
}

// Called ahead of the usual movement and performance branches. Only an
// active direction can take a living, unoccupied actor out of play.
function briarFinale(w: World,f: CombatView,kind: BriarKind,ground: MotionGround,
                     act?: BriarAct,age = 0): MotionPart[] | undefined {
    if (kind === "regent" && f.fallen) return briarAvelKneel(w,f,ground)
    if (kind === "regent" && f.move?.id === 9 && !f.stagger)
        return briarLoss(w,f,ground)
    if (!act || age <= 0 || f.fallen || f.stagger || f.move) return
    if (act === "regent" && age < briarStage.regent.end && (kind === "regent" || kind === "grafter"))
        return briarExchange(w,f,kind,ground,age)
    if (kind === "grafter" && (act === "cut" || act === "crown")) {
        const cut = act === "cut"
        const parts = age > (cut ? briarStage.cut.hold : 164) ?
            briarLastChoice(w,f,ground,cut,age) : briarPerform(w,f,kind,ground,act,age)
        briarKnotBoot(parts,ground)
        return parts
    }
}
