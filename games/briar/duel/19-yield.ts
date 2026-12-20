// Only a parry leaves a Warden off balance for more than 32 ticks.
// A second hit can extend a shorter stagger. During the return, follow
// the existing lift of the shield by measuring the slope of its top edge.
function briarDeflection(w: World,f: CombatView,p: BriarPerformance): number {
    if (f.fallen || f.stagger<=21) return 0
    if (f.stagger>32) return 1
    const key = humanoidPrefix(f.actor.id)
    if (w.value(key+"mode")!==-2 || w.value(key+"blend")<11) return 0
    const shield = w.body(f.actor.id+17)!
    // The wrist settles through about sixteen degrees on the way down.
    const raised = motionRotate(shield.rotation,motionVec(1)).y
    const lift = raised - Math.sin(briarRadians(p.body[6]*.34))
    return motionClamp((lift-.008)/(.28*motionSmooth(f.stagger,21,32)))
}

// The heavy shield follows a beat behind the deflected blade. The guard
// falls away as the sword drops into a low outside catch. Keep each hand
// planted on its grip and carry both arcs through the normal pose solver.
function briarYield(remaining: number,p: BriarPerformance,layer: HumanoidLayer,weight: number): void {
    const catchSteel = weight*motionSmooth(remaining,27,42)
    const drop = weight*motionSmooth(remaining,21,29)*motionSmooth(remaining,42,29)
    const twist = weight*motionSmooth(remaining,52,37)*motionSmooth(remaining,22,34)
    const haul = weight*motionSmooth(remaining,21,27)*motionSmooth(remaining,36,26)
    const rad = briarRadians
    const yaw = p.hilt[3] - 61*catchSteel + 2*drop
    const up = p.hilt[4] + 21*catchSteel - 8*drop
    const edge = p.hilt[5] + 11*catchSteel - 9*drop
    layer.weapon!.rotation = humanoidWeapon(rad(yaw),rad(up),rad(edge))
    const turn = p.free[3] + 10*catchSteel - 11*drop
    const pitch = .024 + rad(-11*catchSteel - 3*haul)
    const bank = p.body[6]*.34 + 7*catchSteel + 16*twist + 4*drop
    layer.guard!.rotation = humanoidRotation(rad(turn),pitch,rad(bank))
}

// His eyes follow the deflected point and return to the attacker
// before his shield rises. Turn about the crown-to-chin axis so both
// endpoints of the collision capsule stay where the solver put them.
function briarGlance(f: CombatView,head: MotionPart,weight: number): void {
    if (f.stagger>=42) return
    const follow = weight*motionSmooth(f.stagger,42,33)*motionSmooth(f.stagger,22,32)
    const helm = f.actor.hurt.find(h=>h.name==="helm")!
    const centre = motionLocal(head,helm.a)
    const turn = motionAxis(motionSub(helm.a,helm.b),.225*follow)
    head.rotation = motionCompose(head.rotation,turn)
    head.position = motionSub(centre,motionRotate(head.rotation,helm.a))
}
