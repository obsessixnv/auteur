// A repeatable movement study. The input source, suits and two move lists
// belong here. The extensions contain no choreography or player controls.
const sparringRig = [
    {id: 100, height: 1.914, edge: .244, tip: 1.162, radius: .036, effectiveMass: 1.18, grip: -.143, mass: 89},
    {id: 200, height: 1.791, edge: .167, tip: .862, radius: .036, effectiveMass: .81, grip: 0, mass: 73}
]
function sparringActor(i: number): CombatActor {
    const suit = sparringRig[i], id = suit.id, size = suit.height / humanoidBlock.height
    const slot = humanoidSlots, b = humanoidBlock
    const hurt: CombatZone[] = []
    function zone(owner: number, name: string, a: Vec3, b: Vec3, r: number, material: string) {
        hurt.push({body: id + owner, name, a: motionMul(a,size), b: motionMul(b,size), radius:r*size, material})
    }
    zone(slot.head, "visor", motionVec(0,-.071),motionVec(0,.067),.136,"plate")
    zone(slot.chest, "ribs", motionVec(0,-.096),motionVec(0,.089),.19,i ? "leather" : "plate")
    zone(slot.waist, "flank", motionVec(0,-.068), motionVec(0,.164),.161,"leather")
    for (const k of [slot.leftArm,slot.rightArm]) {
        zone(k,"sleeve",motionVec(),motionVec(0,-b.upper),.091,i ? "leather" : "plate")
        zone(k+1,"bracer",motionVec(),motionVec(0,-b.forearm),.071,"plate")
    }
    for (const k of [slot.leftThigh,slot.rightThigh]) {
        zone(k,"thigh",motionVec(),motionVec(0,-b.thigh),.102,"leather")
        zone(k+1,"greave",motionVec(),motionVec(0,-b.shin),.079,"plate")
    }
    const surfaces: CombatZone[] = []
    // Three narrow standing capsules cover the convex face of a shield.
    for (const side of [-1,0,1]) {
        const half = side ? .205 : .339, x = side*.201, z = side ? -.067 : -.109
        surfaces.push({body:id+slot.guard,name:"shield",a:motionVec(x,-half,z),
                       b:motionVec(x,half,z),radius:.114,material:"plate"})
    }
    const edge = {body:id+slot.weapon, a:motionVec(0,suit.edge), b:motionVec(0,suit.tip),
                  radius:suit.radius,name:"edge"}
    const cut: CombatStrike = {id:1,kind:"strike",windup:24,active:14,recovery:28,cost:22,
        edges:[edge],effectiveMass:suit.effectiveMass,damage:29,poise:26,impulse:72,stagger:26,stop:3,
        advance:.49,cancel:{after:11,into:[2]}}
    const back: CombatStrike = {...cut,id:2,windup:19,recovery:32,cost:25,advance:.582,
                               cancel:undefined}
    const high: CombatStrike = {...cut,id:3,windup:41,active:18,recovery:42,damage:47,poise:56,
                               cost:36,impulse:121,stagger:38,stop:6,advance:.684,cancel:undefined}
    const point: CombatStrike = {...cut,id:4,windup:29,active:14,recovery:31,damage:34,
                                impulse:84,advance:.729,cancel:undefined}
    const parry: CombatParry = {id:5,kind:"parry",windup:8,active:10,recovery:31,cost:16,stagger:36}
    const step: CombatEvade = {id:6,kind:"evade",windup:6,active:16,recovery:16,cost:19,advance:1.482}
    return {id,height:suit.height,mass:suit.mass,radius:.341*size,spawn:motionVec(0,0,i ? -2.13 : 2.13),
            yaw:i ? Math.PI : 0,speed:i ? 4.77 : 5.21,turn:5.11,stamina:i ? 100 : 130,health:i ? 104 : 118,poise:43,
            hurt,guard:{angle:2.386,material:"plate",surfaces:i ? surfaces :
                [{...edge,name:"forte",a:motionVec(0,.086),radius:.061,material:"plate"}]},
            moves:[cut,back,high,point,parry,step]}
}
function sparringWish(t: number, self: CombatView, all: readonly CombatView[]): CombatIntent {
    const first = self.actor.id === sparringRig[0].id
    const other = all[first ? 1 : 0], aim = other.position
    const to = motionSub(aim,self.position), range = motionLength(to)
    let advance = 0, cross = 0, action = 0
    if (t >= 14 && t < 63) advance = range > 2.57 ? .414 : 0
    if (t >= 111 && t < 144) advance = (range - 2.4) * .75
    if (t >= 211 && t < 240) advance = (range - 2.27) * .91
    if (t >= 349 && t < 386) advance = (range - 2.28) * .96
    if (t >= 421 && t < 471) advance = (range - 2.2) * 1.15
    if (first) {
        if (t === 67) action = 1
        if (t === 166) action = 5
        if (t === 243) action = 3
        if (t === 393) { action = 6; cross = .81; advance = -.35 }
        if (t === 477) action = 1
        if (t === 527) action = 2
        if (t >= 586 && t < 613) advance = -.381
    } else {
        if (t === 148) action = 4
        if (t === 373) action = 1
    }
    const d = motionUnit(to)
    return {aim,action,guard:!first && t>=54 && t<110,
        move:motionVec(advance*d.x - cross*d.z,0,advance*d.z + cross*d.x)}
}
function sparringPose(w: World, f: CombatView, all: readonly CombatView[],
                      ground: MotionGround): MotionPart[] {
    const i = f.actor.id === sparringRig[0].id ? 0 : 1
    const tip = motionVec(0,sparringRig[i].tip)
    const strokes: HumanoidStroke[] = ["cut","return","chop","thrust"]
    return humanoidPose(w,f,{ground,tip,stroke:strokes[(f.move?.id ?? 1)-1],
        secondGrip:sparringRig[i].grip,
        look:motionAdd(all[1-i].position,motionVec(0,1.314))})
}
function sparring(w: World, control?: CombatControl, options?: CombatOptions): CombatResult {
    const fighters = [sparringActor(0),sparringActor(1)]
    const ground: MotionGround = options?.ground ?? (p => motionFloor(w,p,.36))
    let previous: readonly CombatView[] = []
    return combatStep(w,fighters,(self,all) => {
        previous = all
        return control ? control(self,all) : sparringWish(w.tick,self,all)
    }, f => sparringPose(w,f,previous,ground),{...options,ground})
}

// Keep both boot contacts and the blade tips in the 16:9 review frame.
// Ease back through the lift, then settle lower as the second body falls.
function sparringView(actors: readonly CombatView[]) {
    const [a,b] = actors
    const center = motionBlend(a.position,b.position,.5)
    const gap = motionLength(motionSub(a.position,b.position))
    const high = a.move?.id === 3 ? humanoidPulse(a.phase,0,.58,1.51,2.4) : 0
    const low = motionSmooth(b.fallen,7,47)
    const target = motionAdd(center,motionVec(0,.989+.426*high-.207*low))
    const far = motionSmooth(gap,2.1,4.31), distance = 1.114+.421*high+.18*low
    const eye = motionAdd(target,motionVec((-3.59-1.42*far)*distance,.625,(2.282+.734*far)*distance))
    return {eye,target,fov:34}
}
