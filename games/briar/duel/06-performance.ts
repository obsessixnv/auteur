function briarClip(kind: BriarKind, id: number): BriarClip {
    switch (kind) {
        case "grafter": return briarGrafter[id]
        case "warden": return briarWarden[id]
        case "cutter": return briarCutter[id]
        case "sealer": return briarSealer[id]
        case "regent": return briarRegent[id]
    }
}

function briarTurn(t: number): number {
    return -2*Math.PI*motionSmooth(t,29,77)
}

// The solver predicts forward travel in its own frame. During a pivot or
// a sidestep the direction of travel and the facing frame are different.
// Put the heel's mark into the present frame before it starts to swing.
function briarFeet(f: CombatView, steps: BriarStep[], spin: boolean, direction?: Vec3): HumanoidPlant[] {
    const s = f.actor.height/humanoidBlock.height
    const t = f.age + 1
    return steps.map(([side,lift,land,x,z,yaw]) => {
        let p = motionVec(x*s,0,z*s)
        let angle = briarRadians(yaw)
        if (spin || direction) {
            const travel = motionTravelDelta(f.move!,t,land)
            const rotation = spin ? briarTurn(land) - briarTurn(t) : 0
            angle += rotation
            p = motionRotate(motionYaw(rotation),p)
            const step = direction ?? motionRotate(motionYaw(-briarTurn(t)),motionVec(0,0,-1))
            p = motionAlong(p,motionAdd(step,motionVec(0,0,1)),travel)
        }
        return {side,lift,land,x:p.x,z:p.z,yaw:angle}
    })
}

function briarEvade(w: World,f: CombatView,kind: BriarKind,pose: BriarPerformance): HumanoidPlant[] {
    const move = f.move!, t = f.age+1
    // On the launch tick the stored direction is still from the prior move.
    const facing = f.age ? w.value(combatPrefix(f.actor.id)+"dodge") :
                   motionLength(f.velocity) > .05 ? Math.atan2(f.velocity.x,-f.velocity.z) : f.yaw
    const d = motionRotate(motionYaw(facing-f.yaw),motionVec(0,0,-1))
    const lead = Math.abs(d.x) > .41 ? Math.sign(d.x) : d.z > 0 ? 1 : -1
    const land = move.windup + move.active
    const spring = humanoidPulse(t,move.windup-1,land*.58,land*.66,land+.5)
    const low = humanoidPulse(t,0,move.windup+2,land+1,land+move.recovery)
    const load = low*(1-.63*spring)
    const body = pose.body, hilt = pose.hilt, free = pose.free
    body[0] += .084*d.x*low
    body[1] += .073*spring-.214*load
    body[2] += .095*d.z*low
    body[3] += 16*d.x*low
    body[4] += (19*d.x - 12*d.z)*low
    body[5] += (21-13*d.z)*low
    body[6] -= 18*d.x*low
    body[7] += 11*load
    hilt[1] += .061*spring-.105*load
    hilt[2] += .074*d.z*low
    if (kind === "regent") {
        hilt[4] = motionMix(hilt[4],21,low)
        hilt[5] = motionMix(hilt[5],164,low)
    } else {
        hilt[0] += .087*low
        hilt[3] = motionMix(hilt[3],141 - 29*d.z,low)
        hilt[4] = motionMix(hilt[4],-16,low)
        free[1] += .155*low
        free[2] -= .201*low
    }
    const foot: -1 | 1 = lead > 0 ? 1 : -1
    return briarFeet(f,[
        [foot,0,land-1,.194*lead+.16*d.x,-.039+.208*d.z,21*lead],
        [foot === 1 ? -1 : 1,move.windup,land+4,-.203*lead-.058*d.x,-.038-.118*d.z,-19*lead]
    ],false,d)
}

function briarRecoil(f: CombatView,kind: BriarKind,p: BriarPerformance): void {
    // The impact's angular impulse comes through the ribcage in humanoidPose.
    // Yield at the knees, spread the arms, then collect the weapon last.
    const shock = motionSmooth(f.stagger,0,16)
    const weight = motionSmooth(f.stagger,0,11)
    const side = motionClamp(f.reaction.y*4,-1,1)
    const {body,hilt,free} = p
    body[0] += .066*side*weight
    body[1] -= .163*shock
    body[2] += .09*shock
    body[3] -= 14*weight
    body[4] -= (26+15*side)*shock
    body[5] += 18*weight
    body[6] += (7+13*side)*shock
    body[7] += 24*weight
    free[0] -= .218*shock
    free[1] -= .157*shock
    free[2] += .294*shock
    free[3] -= 44*shock
    hilt[1] = motionMix(hilt[1],.767,shock)
    if (kind === "sealer") {
        hilt[0] += .069*shock
        hilt[2] -= .063*shock
        hilt[3] = motionMix(hilt[3],-76,shock)
        hilt[4] = motionMix(hilt[4],19,shock)
    } else if (kind !== "regent") {
        hilt[0] += .157*shock
        hilt[2] += .194*shock
        hilt[3] = motionMix(hilt[3],129,shock)
        hilt[4] = motionMix(hilt[4],-13,shock)
    } else {
        hilt[3] = motionMix(hilt[3],34,shock)
        hilt[4] = motionMix(hilt[4],13,shock)
    }
}

// Pass low in front of the belt on a change of side. A shortest-arc
// interpolation between two trailing guards would pass through the hips.
function briarCross(w: World,f: CombatView,pose: BriarPerformance) {
    if (f.fresh || f.fallen) return
    const prev = w.body(f.actor.id+16)!
    const facing = motionInverse(motionYaw(f.yaw))
    const hilt = pose.hilt
    const old = motionRotate(facing,motionSub(prev.position,f.position))
    const axis = motionRotate(facing,motionRotate(prev.rotation,motionVec(0,1)))
    if (old.x*hilt[0] < -.025 && axis.z > -.83) {
        hilt[0] = old.x*.36
        hilt[1] = Math.max(.853,hilt[1])
        hilt[2] = Math.min(-.537,hilt[2])
        hilt[3] = 0
        hilt[4] = -18
    }
}

// On an interruption the elbow can be near the shoulder-hand axis.
// Carry the actual bend forward by rotating the two links, rebuilding
// their endpoints from the bind lengths. The weapon follows that palm.
function briarGatherArm(w: World,f: CombatView,parts: MotionPart[],slot: number) {
    if (f.fresh) return
    const upper = parts[slot], fore = parts[slot+1], hand = parts[slot+2]
    const old = w.body(upper.id)!, mid = w.body(fore.id)!, last = w.body(hand.id)!
    const s = f.actor.height/humanoidBlock.height
    const turn = Math.max(motionLength(motionSpin(old.rotation,upper.rotation)),
                          motionLength(motionSpin(mid.rotation,fore.rotation)))
    const travel = motionLength(motionSub(hand.position,motionAlong(last.position,f.velocity,1/60)))
    const pace = Math.max(turn/.635,travel/(.192*s))
    if (pace <= 1) return
    upper.rotation = motionSlerp(old.rotation,upper.rotation,1/pace)
    fore.position = motionLocal(upper,motionVec(0,-humanoidBlock.upper*s))
    fore.rotation = motionSlerp(mid.rotation,fore.rotation,1/pace)
    hand.position = motionLocal(fore,motionVec(0,-humanoidBlock.forearm*s))
    const attachment = parts[slot===4 ? 17 : 16]
    attachment.position = hand.position
    humanoidGrip([upper,fore,hand],attachment.rotation,last.rotation)
}

// The extended shear can reach past a nosing onto the lower tread.
// In that case the extra length between hand and point needs clearance
// over the higher stone as well. A flat floor needs no extra samples.
function briarClearGraft(origin: Vec3,q: Quat,arc: BriarRole["blade"],
                         ground: MotionGround,level: number,margin: number): Quat {
    const root = motionVec(...arc[0]), point = motionVec(...arc[1])
    const a = motionAdd(origin,motionRotate(q,root))
    const b = motionAdd(origin,motionRotate(q,point))
    if (Math.min(a.y,b.y) > level+1.25) return q
    const floor = (p: Vec3) => ground(p)?.point.y ?? level
    const high = floor(a)
    if (floor(b)===high && floor(motionBlend(a,b,.5))===high) return q
    let lifted = q
    for (let i=1;i<40;++i) {
        const p = motionBlend(a,b,i/40)
        const step = floor(p)
        if (p.y < step+margin)
            lifted = humanoidClearBlade(origin,lifted,motionBlend(root,point,i/40),step+margin+.006)
    }
    return lifted
}

// Ground clearance uses the actual working edge, including the bent ends
// of the axe and sickle. Lifting a two-handed shaft also moves both arms.
function briarClearEdge(w: World, parts: MotionPart[], f: CombatView, kind: BriarKind,
                        ground: MotionGround, grip: number, raise: number, sight?: Vec3, repose = 0) {
    const blade = parts[16]
    const contour = briarBlade(kind,f.actor)
    const steel = briarCast[kind].steel
    const extended = kind === "grafter" && contour[1][1] > briarCast.grafter.blade[1][1]
    let q = blade.rotation
    if (sight) {
        const axis = motionSub(sight,blade.position)
        const aim = motionAlign(axis,motionRotate(q,motionVec(1)))
        q = motionSlerp(q,aim,humanoidPulse(f.age,34,42,66,74))
    }
    // Reserve room in the edge's speed budget for translation of the
    // hand. This matters when an evade or a parry interrupts a return.
    if (!f.fresh) {
        const old = w.body(blade.id)!
        // A block raised abruptly from the long carry comes round the
        // elbow before turning across the body. The speed bound below
        // spreads this change through the first few frames of the block.
        if (repose && f.guard) {
            const facing = motionYaw(f.yaw)
            const axis = motionRotate(motionInverse(facing),motionRotate(old.rotation,motionVec(0,1)))
            if (axis.z>0 && axis.x>0)
                q = motionCompose(facing,humanoidWeapon(.63,.33,2.09))
        }
        const linear = motionLength(motionSub(old.position,blade.position))
        const radius = motionLength(briarEdge(kind,f.actor))
        const limit = motionClamp((.633-linear)/radius,.079,.505)
        const angle = motionLength(motionSpin(old.rotation,q))
        if (angle > limit) q = motionSlerp(old.rotation,q,limit/angle)
    }
    for (let pass = 0; pass < 3; ++pass) {
        const before = q
        for (const [x,y] of contour) {
            const local = motionVec(x,y)
            const point = motionAdd(blade.position,motionRotate(q,local))
            if (point.y > f.position.y+1.25) continue
            const floor = ground(point)?.point.y ?? f.position.y
            q = humanoidClearBlade(blade.position,q,local,floor+.022+steel)
        }
        // The visible point ends 10 mm beyond the centre of its round
        // contact volume. On the descent it trails over a higher step.
        if (repose && !f.guard) {
            const tip = motionVec(0,contour[1][1]+.01)
            const groundAtTip = ground(motionAdd(blade.position,motionRotate(q,tip)))
            if (groundAtTip) q = humanoidClearBlade(blade.position,q,tip,groundAtTip.point.y+.025)
        }
        if (extended) q = briarClearGraft(blade.position,q,contour,ground,f.position.y,.035+steel)
        if (q === before) break
    }
    if (kind === "regent") q = briarSeatCrescent(f,blade.position,q,ground)
    if (q === blade.rotation) return
    blade.rotation = q
    const right = parts.slice(7,10)
    const previous = (slot: number) => f.fresh ? undefined : w.body(f.actor.id+slot)!.rotation
    if (!grip) {
        humanoidGrip(right,q,previous(9))
        return
    }
    const size = f.actor.height/humanoidBlock.height
    const length = (humanoidBlock.upper+humanoidBlock.forearm-.0025)*size
    const left = parts.slice(4,7)
    const offset = motionRotate(q,motionVec(0,grip))
    let point = blade.position
    for (let i=0; i<6; ++i) {
        point = humanoidLimitReach(right[0].position,point,length,false)
        point = humanoidLimitReach(motionSub(left[0].position,offset),point,length,false)
    }
    for (const slot of [4,7]) {
        const original = parts[slot]
        const hand = slot === 4 ? motionAdd(point,offset) : point
        const arm = humanoidArm(original.position,hand,parts[2].rotation,slot === 4 ? -1 : 1,
                                size,raise,true,original.rotation)
        humanoidGrip(arm,q,previous(slot+2))
        for (let i=0; i<3; ++i) parts[slot+i] = {...arm[i],id:original.id+i}
    }
    blade.position = parts[9].position
    parts[17].position = parts[6].position
}

function briarFallen(f: CombatView,kind: BriarKind): HumanoidLayer {
    const s = f.actor.height/humanoidBlock.height
    const t = f.fallen, knee = motionSmooth(t,8,31), load = motionSmooth(t,24,52)
    const centre = motionVec(.016*s,(.829-.271*knee-.432*load)*s,(.072*knee-.541*load)*s)
    const layer: HumanoidLayer = {
        weight:motionSmooth(t,8,34),
        pelvis:motionFrame(centre,humanoidRotation(-.087*knee,.167+1.238*load,.043*load))
    }
    if (kind === "regent") {
        layer.gripClearance = 0
        layer.weapon = motionFrame(motionVec(.153*s,.11*s,-1.471*s),humanoidWeapon(1.571,0,3.141))
    } else if (kind === "sealer") {
        layer.gripClearance = 0
        layer.weapon = motionFrame(motionVec(.21,.112,-1.38*s),humanoidWeapon(-1.571,0,0))
    } else if (kind === "warden") {
        // Roll the lower point out past the folding knee. The shield
        // settles across the forearm with the painted side down.
        layer.guard = motionFrame(motionVec(-.833,.156,-1.032),humanoidRotation(.533,1.571,0))
    }
    return layer
}

// Carry the weight over the planted boot. The unsupported side of the
// pelvis drops while the shoulders counter it. The sword hand follows
// the turn a little later and travels less than the unladen hand.
function briarMarch(w: World,f: CombatView,pose: BriarPerformance,weight: number): number {
    const key = humanoidPrefix(f.actor.id)
    const get = (s: string) => f.fresh ? 0 : w.value(key+s)
    const walk = get("speed")
    const swing = (side: string) => {
        const age = get(side+"age")
        return age>0 ? Math.sin(Math.PI*age/get(side+"span")) : 0
    }
    const balance = (swing("l")-swing("r"))*walk
    const facing = motionInverse(motionYaw(f.yaw))
    const v = motionRotate(facing,f.velocity)
    const reach = motionClamp(-v.z/1.26,-1,1)
    const step = get("beat")*walk*reach
    const trailing = .96*step + .26*balance*reach
    const turn = f.fresh ? 0 : humanoidTurn(get("yaw"),f.yaw)
    const tilt = motionClamp(-turn*32-v.x*1.6,-10,10)
    const breath = f.clock*.041+f.actor.id*1.37
    const air = Math.sin(breath)+.16*Math.sin(2*breath+.6)
    const sway = Math.sin(breath*.53+.46), drag = Math.sin(breath-.69)
    const up = .038*(balance*balance-.62*walk)+.006*air
    let shift = 0
    // A heel already in flight can land well ahead of a sudden stop.
    // Follow it with the hips, then straighten as that foot comes back.
    if (!f.fresh) {
        const joint = (i: number) => w.body(f.actor.id+i)!.position
        const centre = motionBlend(joint(12),joint(15),.5)
        const z = motionRotate(facing,motionSub(centre,f.position)).z+.043
        const wide = motionSmooth(Math.abs(z),.098,.298)
        shift = motionClamp(.54*z,-.124,.124)*(1-walk*(1-wide))
    }
    const mix = (before: number[],after: number[]) => {
        for (let i=0;i<before.length;++i) before[i] = motionMix(before[i],after[i],weight)
    }
    mix(pose.body,[.027*balance+.007*sway-.031*(1-walk),.923+up,shift-.016-.017*walk,
                   5-11*step,4+10*step+1.4*sway,2.4+2.7*walk-.76*air,
                   -1.6-2.7*balance+tilt,2.6+.7*drag,.027*walk])
    mix(pose.hilt,[.371+.012*balance+.008*walk,.813+up+.026*walk-.016*trailing,
                   shift+.081+.133*trailing+.009*drag,140+8*walk+2*trailing+1.4*sway,
                   -31+9*walk+2.6*trailing+.8*drag,55+4*trailing])
    mix(pose.free,[-.344+.017*balance,.782+up+.042*walk+.057*step,
                   shift-.108-.208*step-.015*drag,-24+7*step])
    return weight*(4.4*balance-1.6*(1-walk))
}

function briarPose(w: World, f: CombatView, kind: BriarKind, ground: MotionGround,
                   look?: Vec3, supportDelta?: Vec3, repose = 0): MotionPart[] {
    if (f.fallen > 84) {
        const rest: MotionPart[] = []
        for (let i=0; i<18; ++i) {
            const {id,position,rotation} = w.body(f.actor.id+i)!
            rest.push({id,position,rotation})
        }
        return rest
    }
    const grip = briarSecondGrip(kind)
    const move = f.move
    const turn = kind === "regent" && move?.id === 4
    const rest = briarStance(w,f,kind)
    let driver = f, pose = rest
    let plants: HumanoidPlant[] | undefined
    if (f.stagger) briarRecoil(f,kind,pose)
    else if (move?.kind === "evade") plants = briarEvade(w,f,kind,pose)
    else if (move) {
        const clip = briarClip(kind,move.id)
        plants = briarFeet(f,clip.steps,turn)
        const end = move.windup + move.active + move.recovery
        pose = briarSampleClip(f.age+1,end,clip.marks,pose)
        if (turn) {
            driver = {...f,yaw:f.yaw + briarTurn(f.age+1)}
            if (f.age > 28 && f.age < 77) look = undefined
        }
    }
    const sight = kind === "sealer" && move?.kind === "action" ? briarThornTarget(w,f) ?? look : undefined
    if (sight) {
        briarSight(f,pose,sight)
        look = undefined
    }
    const free = kind==="grafter" && !move && !f.stagger && !f.fallen
    const carry = free ? repose : 0
    const walk = f.guard ? 0 : carry
    const roll = walk ? briarMarch(w,f,pose,walk) : 0
    if (kind === "grafter" || kind === "cutter") briarCross(w,driver,pose)
    if (kind === "warden" && f.fallen) {
        // Yield from the killing blow, then fold over the shield side.
        // Keep the standing attack and the combat root untouched.
        const reel = motionSmooth(f.fallen,1,24)
        const back = motionRotate(motionYaw(f.yaw),motionVec(-.04,0,.216))
        driver = {...f,position:motionAlong(f.position,back,reel),yaw:f.yaw-.394*reel}
    }
    driver = briarCarriage(w,driver,ground,pose,walk,supportDelta)
    let stair = false
    const soles = briarTread(ground,f.actor.height/humanoidBlock.height,driver.position.y,()=>{stair=true})
    const layer = f.fallen ? briarFallen(f,kind) : briarLayer(driver,pose,look)
    if (roll && layer.pelvis)
        layer.pelvis.rotation = motionCompose(layer.pelvis.rotation,humanoidBank(briarRadians(roll)))
    const acting = kind === "grafter" && move?.kind === "action" && !f.stagger && !f.fallen
    const healing = acting && move.id === 7
    if (healing) layer.head = briarEyes(f.age+1,briarHealing.end,briarDrinkGaze,rest)
    const pulling = acting && move.id === 8 && briarPull(driver,layer,rest)
    const style: HumanoidStyle = {ground:soles,layer,plants,supportDelta,secondGrip:grip,
                                  tip:briarEdge(kind,f.actor),
                                  stroke: move?.id === 2 ? "return" : "cut"}
    const stride = briarStand(w,driver,style)
    const parts = humanoidPose(w,stride,style)
    if (stair && stride === driver) briarFinishStep(w,driver,style)
    if (healing) briarSip(w,driver,parts,layer.lift ?? 0)
    const heave = kind === "grafter" && move?.id === 3 && briarHeave(w,driver,parts,layer.lift ?? 0,ground)
    const sabaton = !f.guard && kind === "grafter" && !f.stagger && !f.fallen &&
                    (!move || move.kind === "strike")
    const balance = heave || (walk>0 && briarTransfer(w,driver,parts,walk,supportDelta))
    briarBoot(w,driver,parts,12,ground,balance,walk,sabaton)
    briarBoot(w,driver,parts,15,ground,balance,walk,sabaton)
    if (kind === "warden") briarRamStep(w,driver,parts)
    if (!grip && f.fallen < 18) {
        briarGatherArm(w,driver,parts,4)
        briarGatherArm(w,driver,parts,7)
        if (pulling) briarCrankPalm(parts,pulling)
    }
    if (f.fallen) briarLay(w,driver,kind,parts,ground)
    briarClearEdge(w,parts,f,kind,ground,grip,layer?.lift ?? 0,sight,carry)
    if (kind === "sealer" && move && !f.stagger && !f.fallen) briarRing(w,f,parts)
    return parts
}
