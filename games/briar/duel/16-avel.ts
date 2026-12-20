// Avel catches the long blade as her knee gives way. A last attempt
// to return the opening salute fails. The point takes the weight while
// her crown descends across the wound.
const briarLastSalute: Pick<BriarActing,"gaze" | "marks"> = {
    gaze: [[9,11,-8,-11],[17,14,-23,-9],[28,4,-3,3],[42,-14,31,11],
           [49,-9,34,8],[57,-4,12,4],[67,3,-4,-1],[73,6,-6,-2],
           [83,9,8,2],[92,13,23,9],[104,17,48,13],[119,13,54,10]],
    marks: [
        [9,[.051,.863,.025,11,26,3,-7,-9,.29],[.517,1.121,-.357,98,19,161]],
        [17,[.04,.838,.067,17,41,-12,-6,-15,.39],[.578,1.192,-.264,104,17,147]],
        [25,[-.052,.811,.012,21,32,1,1,-1,.29],[.519,1.037,-.248,117,6,137]],
        [34,[-.086,.679,-.066,13,12,23,7,18,.24],[.381,.851,-.449,101,5,121]],
        [42,[-.044,.533,-.042,7,-4,36,9,34,.21],[.209,.665,-.681,76,4,99]],
        [49,[-.032,.533,-.021,5,-11,32,8,32,.24],[.181,.689,-.664,69,3,95]],
        [56,[-.049,.528,-.009,3,-17,27,6,11,.34],[.118,.757,-.641,61,11,119]],
        [67,[-.044,.535,.004,-3,-9,8,-2,-2,.54],[.165,1.057,-.526,49,39,131]],
        [74,[-.018,.536,.035,-6,9,1,-5,-5,.56],[.325,1.089,-.467,65,41,134]],
        [83,[.016,.539,.019,-2,21,16,-2,8,.35],[.433,.862,-.418,92,16,115]],
        [91,[.002,.538,-.008,4,16,27,2,23,.22],[.36,.64663,-.526,97,0,90]],
        [98,[-.011,.529,.003,7,14,25,7,37,.19],[.36,.64663,-.526,97,0,90]],
        [110,[-.029,.529,-.022,8,14,38,10,52,.13],[.36,.64663,-.526,97,0,90]],
        [119,[-.032,.529,-.028,8,14,42,11,55,.12],[.36,.64663,-.526,97,0,90]]
    ]
}

// Carry the interrupted step into the last brace, even if an advancing
// stroke or the reaping turn was interrupted between plants.
function briarFinalBrace(w: World,f: CombatView,parts: MotionPart[],ground: MotionGround,
                         side: number,hips: number): void {
    const t = f.fallen
    const slot = side < 0 ? 12 : 15
    const foot = parts[slot], old = w.body(foot.id)!
    const s = f.actor.height/humanoidBlock.height
    const rear = side > 0
    const mark: BriarStep = rear ? [1,19,42,.164,.526,12] : [-1,1,22,-.221,-.358,-22]
    const [,,land,x,z,yaw] = mark
    const u = motionSmooth(t,mark[1],land)
    const v = motionSmooth(t-1,mark[1],land)
    const ease = u >= 1 ? 1 : (u-v)/(1-v)
    const point = motionAdd(f.position,motionRotate(motionYaw(f.yaw),motionVec(x*s,0,z*s)))
    const surface = ground(point)
    const target = surface?.point ?? point
    const q = motionYaw(f.yaw+briarRadians(yaw))
    const fold = rear ? 1.224*motionSmooth(t,28,42) : 0
    const floor = motionAlign(surface?.normal ?? motionVec(0,1),motionRotate(q,motionVec(1)))
    const turn = motionCompose(floor,humanoidPitch(-fold))
    foot.rotation = motionSlerp(old.rotation,turn,ease)
    const toe = motionVec(0,0,-.151*s)
    const offset = motionSub(motionRotate(floor,toe),motionRotate(turn,toe))
    const goal = motionAdd(target,offset)
    const lift = .163*Math.sin(Math.PI*u)
    const y = Math.max(goal.y+lift,motionMix(old.position.y,goal.y,ease))
    const p = motionBlend(old.position,goal,ease)
    foot.position = motionVec(p.x,y,p.z)
    for (const [x,height,depth] of [[0,0,-.106],[0,.016,-.163],[0,.028,-.181],[0,.04,-.194],
                                    [-.009,.051,-.202],[.009,.051,-.202],[0,0,.126]]) {
        const tip = motionLocal(foot,motionVec(x*s,height*s,depth*s))
        const here = ground(tip)
        if (here && here.point.y > tip.y) foot.position = motionAdd(foot.position,motionVec(0,here.point.y-tip.y))
    }
    const axis = motionRotate(motionYaw(f.yaw+side*.18+briarRadians(hips)*.21),motionVec(1))
    briarBentLeg(parts,slot,s,axis)
}

// A lethal hit can catch either end of a two-handed sweep. Turn the
// shoulders through the interrupted bearing before gathering the shaft.
function briarCatch(w: World,f: CombatView,layer: HumanoidLayer,t: number): void {
    if (t > 56 || f.fresh) return
    const facing = motionInverse(motionYaw(f.yaw))
    const old = (slot: number) => w.body(f.actor.id+slot)!
    const turn = (slot: number,q: Quat,limit: number) => {
        const prev = motionCompose(facing,old(slot).rotation)
        const angle = motionLength(motionSpin(prev,q))
        return angle <= limit ? q : motionSlerp(prev,q,limit/angle)
    }
    const carry = (slot: number,p: Vec3,limit: number) => {
        const prior = motionAlong(old(slot).position,f.velocity,1/60)
        return humanoidLimitReach(motionRotate(facing,motionSub(prior,f.position)),p,limit,false)
    }
    layer.chest = turn(2,layer.chest!,.13)
    layer.head = turn(3,layer.head!,.118)
    const hip = layer.pelvis!, blade = layer.weapon!
    hip.rotation = turn(0,hip.rotation,.128)
    hip.position = carry(0,hip.position,.057)
    blade.rotation = turn(16,blade.rotation,.164)
    blade.position = carry(16,blade.position,.1)
    // Let a low return rise before crossing to the other shoulder.
    const shaft = motionVec(0,1)
    const height = motionRotate(old(16).rotation,shaft).y
    const limit = Math.min(-.236,height+.098)
    blade.rotation = humanoidClearBlade(motionVec(),blade.rotation,shaft,limit)
    // The short ferrule blow can finish tight against the ribs.
    const grip = motionBlend(old(6).position,old(9).position,.5)
    const chest = old(2)
    const gap = -motionRotate(motionInverse(chest.rotation),motionSub(grip,chest.position)).z
    layer.gripClearance = Math.min(layer.gripClearance!,Math.max(.391,gap+.041))
}

function briarAvelKneel(w: World,f: CombatView,ground: MotionGround): MotionPart[] {
    const t = f.fallen
    if (t > 119) return briarPose(w,f,"regent",ground)
    const rest = briarStance(w,f,"regent")
    const pose = briarSampleClip(t,120,briarLastSalute.marks,rest)
    const previous = w.value(humanoidPrefix(f.actor.id)+"yaw")
    const yaw = previous + motionClamp(humanoidTurn(previous,f.yaw),-.137,.137)
    const driver: CombatView = {...f,yaw,stagger:0,fallen:0,phase:0,move:undefined}
    const layer = briarLayer(driver,pose)
    layer.head = briarEyes(t,120,briarLastSalute.gaze,rest)
    layer.gripClearance = .69-.48*motionSmooth(t,74,89)
    briarCatch(w,driver,layer,t)
    const command: HumanoidDrive = {...driver,age:t-1,
        move:{id:-27,kind:"scene",windup:0,active:119,recovery:0}}
    const grip = briarSecondGrip("regent")
    const parts = humanoidPose(w,command,{ground,layer,plants:[],secondGrip:grip,
        tip:t < 83 ? motionVec(.748,1.372) : undefined})
    for (const side of [-1,1]) briarFinalBrace(w,{...f,yaw},parts,ground,side,pose.body[3])
    if (t < 83) briarClearEdge(w,parts,f,"regent",ground,grip,layer.lift ?? 0)
    return parts
}
