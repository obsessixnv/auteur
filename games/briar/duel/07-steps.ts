// The root travels on the exact steps. A landing needs room for a boot
// in front of the ankle as well. Find a nearby riser in the walkable
// surface and move the mark away from the edge before solving the knee.
function briarTread(ground: MotionGround, size: number, level: number, found: () => void): MotionGround {
    const radius = Math.min(.207,.166*size)
    return at => {
        const surface = ground(at)
        if (!surface || surface.normal.y < .999) return surface
        // The planner asks for landing marks in the root plane. Let the
        // returning ankle follow the arc between them. The toe and heel
        // below test the actual terrain along that arc.
        if (Math.abs(at.y-level) > .000001) return {point:at,normal:surface.normal}
        let point = surface.point
        for (const axis of [motionVec(0,0,1),motionVec(1)]) {
            for (const sign of [-1,1]) {
                const end = ground(motionAlong(point,axis,sign*radius))
                if (!end || Math.abs(end.point.y-point.y) < .045) continue
                let lo = 0, hi = radius
                for (let i=0; i<6; ++i) {
                    const mid = (lo+hi)*.5
                    const top = ground(motionAlong(point,axis,sign*mid))
                    if (top && Math.abs(top.point.y-point.y) < .045) lo = mid
                    else hi = mid
                }
                found()
                const higher = end.point.y > point.y && lo < radius*.56
                const mark = motionAlong(point,axis,sign*(higher ? hi+radius : lo-radius))
                point = motionVec(mark.x,higher ? end.point.y : point.y,mark.z)
                break
            }
        }
        return {point,normal:surface.normal}
    }
}

// The weight transfers across a tread rather than jumping the instant
// the controller crosses a riser. Keep all other movement in world metres.
function briarCarriage(w: World,f: CombatView,ground: MotionGround,pose: BriarPerformance,
                       walk = 0,supportDelta?: Vec3,travel = 0): CombatView {
    const root = f.position
    let rise = 0, slope = motionVec()
    for (const axis of [motionVec(0,0,1),motionVec(1)]) {
        const low = ground(motionAlong(root,axis,-.253))
        const high = ground(motionAlong(root,axis,.253))
        if (!low || !high || Math.abs(low.point.y-high.point.y)<.045) continue
        let y = 0
        for (let i=-5; i<=5; ++i) {
            const step = ground(motionAlong(root,axis,.044*i))
            if (step) y += motionClamp(step.point.y-root.y,-.224,.224)
        }
        rise += y/11
        slope = motionAlong(slope,axis,high.point.y-low.point.y)
    }
    if (!f.move && !f.stagger && !f.fallen) {
        const up = motionClamp(motionDot(slope,f.velocity)/.56,-1,1)
        pose.body[5] += up*(7-2*travel)
        pose.body[2] += .044*up
        if (!f.fresh) {
            if (travel) {
                const spine = w.body(f.actor.id+2)!.rotation
                const front = motionRotate(spine,motionVec(0,0,-1))
                const previous = -Math.asin(motionClamp(front.y,-1,1))*180/Math.PI
                pose.body[5] += .66*travel*motionClamp(previous-pose.body[5],-8,8)
            }
            const pelvis = w.body(f.actor.id)!.position
            const hip = pose.body[1]*f.actor.height/humanoidBlock.height
            // Apply the tread limits in the support's frame. On the lift,
            // the entire rider moves faster than a relaxed heel can rise.
            const lag = pelvis.y+(supportDelta?.y ?? 0)-root.y-hip
            // Even after lowering the blade for an encounter, keep
            // the waist on the running slope of the stair.
            const climbing = up>0 ? travel*motionSmooth(motionLength(f.velocity),4.56,3.32) : 0
            rise = motionClamp(rise,lag-.065,lag+.071-Math.max(.038*walk,.037*climbing))
        }
    }
    if (!rise) return f
    return {...f,position:motionVec(root.x,root.y+rise,root.z)}
}

// The planner's rest marks lie in the root plane. On a stair one
// foot may be a full rise away from that plane even after it has landed
// exactly where we asked. Hold the stance when both projected marks fit.
function briarStand(w: World,f: CombatView,style: HumanoidStyle): HumanoidDrive {
    if (f.move || f.fallen || f.stagger || f.fresh) return f
    const size = f.actor.height/humanoidBlock.height
    if (motionLength(f.velocity) > .14*size) return f
    const prefix = humanoidPrefix(f.actor.id)
    if (w.value(prefix+"lage") > 0 || w.value(prefix+"rage") > 0 ||
        Math.abs(humanoidTurn(w.value(prefix+"yaw"),f.yaw)) > .026) return f
    const root = motionFrame(f.position,motionYaw(f.yaw))
    for (const side of [-1,1]) {
        const key = prefix+(side < 0 ? "l" : "r")
        const angle = humanoidTurn(w.value(key+"yaw"),f.yaw + .17*side)
        if (Math.abs(angle) > .22) return f
        const local = motionVec(side*(f.guard ? .223 : .168),0,side*.107-.043)
        const point = motionLocal(root,motionMul(local,size))
        const end = style.ground!(point)?.point ?? point
        const mark = motionVec(w.value(key+"x"),w.value(key+"y"),w.value(key+"z"))
        if (motionLength(motionSub(end,mark)) > .058*size) return f
    }
    style.plants = []
    return {...f,move:{id:f.guard ? -1 : 0,kind:"stance",windup:0,active:1,recovery:0}}
}

// Keep steering against the corrected mark in the second half of a step.
// Otherwise the uncorrected prediction can cross the edge of a stair on
// the last picture and send the heel back to the neighbouring tread.
function briarFinishStep(w: World,f: CombatView,style: HumanoidStyle): void {
    if (f.fresh || f.fallen) return
    const m = humanoidMemoryAt(w,f.actor.id)
    if (m.mode !== (f.stagger ? -2 : f.move?.id ?? (f.guard ? -1 : 0))) m.lstep = m.rstep = 0
    humanoidStep(f,m,style)
    for (const side of [-1,1]) {
        const foot = humanoidFootState(m,side)
        if (foot.age <= 0 || foot.age < foot.span*.57) continue
        const goal = motionVec(foot.goal.x,f.position.y,foot.goal.z)
        const mark = style.ground!(goal)?.point
        if (!mark) continue
        const key = humanoidPrefix(f.actor.id)+(side<0?"lg":"rg")
        if (mark.x !== goal.x) w.set(key+"x",mark.x)
        if (mark.z !== goal.z) w.set(key+"z",mark.z)
    }
}

// A mark in mid-air can switch treads as the player comes to a stop.
// Take the drop with the free knee first. Respect the remaining reach
// of every leg in support, keeping its toe or heel in place.
function briarTransfer(w: World,f: CombatView,parts: MotionPart[],walk: number,supportDelta?: Vec3): boolean {
    if (f.fresh) return false
    const previous = w.body(f.actor.id)!.position.y+(supportDelta?.y ?? 0)
    const excess = previous - parts[0].position.y - .065
    if (excess<=0) return false
    const b = humanoidBlock
    const reach = b.thigh+b.shin-.003
    const swing = (slot: number) => {
        const mem = humanoidPrefix(f.actor.id)+(slot===12 ? "l" : "r")
        const age = w.value(mem+"age")
        return age>0 && age+1<w.value(mem+"span")
    }
    let lift = excess*walk
    for (const slot of [12,15]) if (!swing(slot)) {
        const ankle = motionLocal(parts[slot],motionVec(0,b.ankle,b.heel))
        const hip = motionSub(parts[slot-2].position,ankle)
        lift = Math.min(lift,Math.sqrt(Math.max(0,reach*reach-hip.x*hip.x-hip.z*hip.z))-hip.y)
    }
    if (lift<=0) return false
    const up = motionVec(0,lift)
    for (const slot of [0,1,2,3,4,5,6,7,8,9,10,13,16,17])
        parts[slot].position = motionAdd(parts[slot].position,up)
    for (const slot of [12,15]) if (swing(slot))
        parts[slot].position = motionAdd(parts[slot].position,up)
    return true
}

// The steel lip extends past the leather. On a toe roll its crown
// can reach the riser first. Keep the cap just behind the face until
// the ankle is high enough to pass over the stone.
function briarWelt(p: Vec3,q: Quat,ground: MotionGround) {
    const back = motionRotate(q,motionVec(0,0,1))
    const axis = motionUnit(motionVec(back.x,0,back.z))
    const crown = motionRotate(q,motionVec(0,back.y>0 ? .04 : 0))
    for (const x of [-.035,.035]) {
        const lip = motionAdd(p,motionRotate(q,motionVec(x,.017,-.166)))
        const toe = motionVec(lip.x+crown.x,lip.y,lip.z+crown.z)
        const step = ground(toe)
        if (!step || step.point.y<=toe.y) continue
        let hi = .062, lo = 0
        const behind = ground(motionAlong(toe,axis,hi))
        if (!behind || behind.point.y>toe.y) continue
        for (let i=0;i<6;++i) {
            const m = .5*(lo+hi)
            const f = ground(motionAlong(toe,axis,m))
            if (f && f.point.y>toe.y) lo = m
            else hi = m
        }
        p = motionAlong(p,axis,hi)
    }
    return p
}

// The armoured toe can catch the nosing while the sole is still clear.
// Keep a loaded heel down. In flight, spend only as much motion as needed
// to let the lip go either above or just behind the edge.
function briarStrikeCap(p: Vec3,q: Quat,ground: MotionGround,left: boolean,swing: boolean) {
    const back = motionRotate(q,motionVec(0,0,1))
    const axis = motionUnit(motionVec(back.x,0,back.z))
    // The points are offset towards the big toe on each sabaton.
    const inset = left ? .009 : -.009
    let rise = 0, depth = 0, retreat = 0, advance = 0
    const test = (x: number,y: number,z: number,thickness: number) => {
        const base = motionAdd(p,motionRotate(q,motionVec(x+inset,y,z)))
        const top = motionAdd(base,motionRotate(q,motionVec(0,thickness)))
        const step = ground(top)
        if (!step || step.point.y<=base.y+rise) return
        const height = step.point.y-base.y
        depth = Math.max(depth,height)
        // Clip the slanted face to the height of this tread. The top
        // of the plate can project safely beyond the edge of the stone.
        const toe = top.y>step.point.y ? motionBlend(base,top,height/(top.y-base.y)) : top
        const direction = z<0 ? axis : motionMul(axis,-1)
        let hi = swing ? Math.min(height,.048) : .034, lo = 0
        const behind = ground(motionAlong(toe,direction,hi))
        if (behind && behind.point.y<=base.y) {
            for (let i=0;i<6;++i) {
                const mid = (lo+hi)*.5
                const line = ground(motionAlong(toe,direction,mid))
                if (line && line.point.y>base.y) lo = mid
                else hi = mid
            }
            if (swing) {
                // Project the shortest correction onto the normal of
                // the steel face when that costs less than sliding back.
                const pitch = Math.abs(back.y)
                const run = Math.sqrt(Math.max(0,1-pitch*pitch))
                const clear = hi*run + pitch*Math.max(0,step.point.y-top.y)
                if (clear<hi) {
                    rise = Math.max(rise,clear*pitch)
                    hi = clear*run
                }
            }
            if (z<0) retreat = Math.max(retreat,hi)
            else advance = Math.max(advance,hi)
        } else if (swing && height<.05) rise = Math.max(rise,height)
    }
    for (const sign of [-1,1]) {
        test(.014*sign,.016,-.165,back.y>0 ? .042 : 0)
        test(.029*sign,.016,-.159,back.y>0 ? .031 : 0)
        if (back.y>.4) {
            // The heel rises nearly upright on a committed cleave,
            // bringing the overlapping instep plates into play.
            test(.021*sign,.045,-.153,.016)
            test(.030*sign,.044,-.136,.022)
            test(.046*sign,.031,-.121,.022)
            test(.030*sign,.061,-.118,.018)
        } else if (back.y<0) test(.024*sign-inset,.025,.124,.043)
    }
    if (rise && depth<=Math.hypot(rise,retreat-advance)) return motionAdd(p,motionVec(0,depth))
    if (!swing && Math.max(retreat,advance)<.0017) return p
    return retreat || rise || advance ? motionAdd(motionAlong(p,axis,retreat-advance),motionVec(0,rise)) : p
}

// A reversal can put the next heel on the wrong side of both knees.
// Open the swing into the turn, then keep the new contact through
// support. Only the displayed boot changes. The step clock stays put.
function briarOpen(w: World,f: CombatView,slot: number,age: number,span: number,
                   old: MotionFrame,boot: MotionFrame,ground: MotionGround) {
    const sign = slot===12 ? -1 : 1
    const base = humanoidPrefix(f.actor.id)
    const key = base+(sign<0 ? "l" : "r"), other = base+(sign<0 ? "r" : "l")
    const turn = humanoidTurn(w.value(base+"yaw"),f.yaw)
    const b = humanoidBlock
    if (age>0) {
        const turnInStep = Math.abs(humanoidTurn(w.value(key+"yaw"),f.yaw))
        const open = Math.max(motionSmooth(Math.abs(turn),.04,.127),
                              motionSmooth(turnInStep,.225,.519))
        if (!open || w.value(key+"step")!==1) return
        const speed = motionLength(f.velocity)
        if (speed<.47) return
        const aim = Math.atan2(f.velocity.x,-f.velocity.z)
        const lead = motionClamp(humanoidTurn(f.yaw,aim),-.64,.64)
        const side = motionRotate(motionYaw(f.yaw+lead),motionVec(sign))
        const next = motionAlong(f.position,f.velocity,.016)
        const lateral = motionDot(side,motionSub(boot.position,next))
        const origin = motionVec(w.value(key+"x"),0,w.value(key+"z"))
        const ahead = motionDot(side,motionSub(origin,next))
        const carry = motionSmooth(ahead,.04,-.037)
        const ease = Math.max(carry,motionSmooth((age+1)/span,.035,.61))
        const shift = open*ease*motionSmooth(lateral,.125,.027)*motionClamp(.182-lateral,0,.49)
        if (age+1===span && shift<.071) return
        let p = motionAlong(boot.position,side,shift)
        const held = w.value(other+"age")
        const drop = w.value(key+"y")-w.value(other+"y")
        // When the inside foot comes off the higher tread, open
        // along its old heading until the lower leg has passed.
        if (sign*turn>.061 && age<held && drop>.045) {
            const axis = motionRotate(motionYaw(w.value(key+"yaw")),motionVec(sign))
            const scale = motionSmooth((age+1)/span,.05,.42)*motionSmooth((age+1)/span,.85,.58)
            p = motionAlong(p,axis,.18*scale)
        }
        const outside = motionSmooth(-sign*turn,.033,.116)
        if (outside && held<=0) {
            const support = motionVec(w.value(other+"x"),0,w.value(other+"z"))
            // The outside foot has to go around the newly landed
            // heel before leading the next step on level ground.
            if (held>=-7 && Math.abs(drop)<.045) {
                const amount = motionSmooth(motionDot(side,motionSub(support,next)),-.24,-.105)
                const phase = motionSmooth((age+1)/span,.25,.58)*motionSmooth((age+1)/span,.96,.63)
                p = motionAlong(p,side,phase*outside*amount*.228)
            }
            if (held<=-4) {
                const axis = motionRotate(motionYaw(f.yaw),motionVec(sign))
                const across = motionDot(axis,motionSub(support,f.position))
                const pass = motionSmooth((age+1)/span,.37,.69)*motionSmooth(span-age-1,0,4)
                const space = outside*motionSmooth(across,-.01,.219)*pass
                const away = motionRotate(motionYaw(f.yaw),motionVec(.13*sign,0,.008))
                p = motionAlong(p,away,space)
            }
        }
        // Preserve the tread selected by the step planner.
        const y = ground(boot.position)?.point.y
        if (ground(p)?.point.y === y) boot.position = p
        else {
            const x = motionVec(p.x,p.y,boot.position.z),z = motionVec(boot.position.x,p.y,p.z)
            if (ground(x)?.point.y===y) boot.position = x
            else if (ground(z)?.point.y===y) boot.position = z
        }
        return
    }
    // If the planted foot blocks the retreat, peel it away on the
    // inside of the pivot. Respect the travel limit during release.
    const before = motionRotate(old.rotation,motionVec(0,0,1))
    const prior = Math.atan2(-before.x,before.z)
    const up = motionRotate(boot.rotation,motionVec(0,0,1))
    const heading = Math.atan2(-up.x,up.z)
    const slope = before.y>0 ? -b.toe : b.rear
    const point = motionLocal(old,motionVec(0,0,slope))
    const centre = motionAlong(point,motionRotate(motionYaw(prior),motionVec(0,0,1)),-slope)
    const d = motionVec(centre.x-w.value(key+"x"),0,centre.z-w.value(key+"z"))
    const axis = motionRotate(motionYaw(f.yaw),motionVec(sign))
    const across = -motionDot(axis,motionSub(boot.position,f.position))
    const release = motionSmooth(turn*sign,.045,.134)*motionSmooth(across,.098,.309)
    if (release && age<=-6 && motionLength(f.velocity)>.47) {
        const over = motionRotate(motionYaw(f.yaw),motionVec(sign*.317,.087,.303))
        boot.position = humanoidLimitReach(old.position,motionAlong(boot.position,over,release),.16,false)
        return
    }
    // Reconstruct the changed mark from the actual heel or toe.
    // Small differences are ordinary toe rolls against a riser.
    if (motionLength(d)<.064) return
    const fixed = motionCompose(motionYaw(prior-heading),boot.rotation)
    const pivot = motionVec(0,0,up.y>0 ? -b.toe : b.rear)
    const joint = motionAdd(centre,motionRotate(motionYaw(prior),pivot))
    boot.rotation = fixed
    boot.position = motionSub(joint,motionRotate(fixed,pivot))
}

// If both steps begin to fly at once, finish rolling over the rear
// toe first. Never pin a sprint, a pivoting release or a landing.
function briarSupport(w: World,f: CombatView,parts: MotionPart[],slot: number,
                      age: number,span: number,swing: boolean,ground: MotionGround): boolean {
    if (motionLength(f.velocity)>=3.62 || (age>0 && !swing)) return false
    const other = humanoidPrefix(f.actor.id)+(slot===12 ? "r" : "l")
    const lead = w.value(other+"age")
    if (lead<=0 || lead+1>=w.value(other+"span") || age>=lead) return false
    const b = humanoidBlock
    const foot = parts[slot], old = w.body(foot.id)!
    if (age<=-6 && motionLength(motionSub(foot.position,old.position))>.07) return false
    if (age>0) {
        const sign = slot===12 ? -1 : 1
        const turn = humanoidTurn(w.value(humanoidPrefix(f.actor.id)+"yaw"),f.yaw)
        const side = motionRotate(motionYaw(f.yaw),motionVec(sign))
        if (sign*turn>.061 && motionDot(side,motionSub(old.position,f.position))<.021) return false
    }
    const q = foot.rotation
    const marker = motionVec(0,0,motionRotate(q,motionVec(0,0,1)).y>0 ? -b.toe : b.rear)
    const mark = motionLocal(old,marker), support = ground(mark)?.point
    if (!support || Math.abs(support.y-mark.y)>=.003) return false
    const at = (turn: Quat) => motionSub(support,motionRotate(turn,marker))
    const ankle = motionVec(0,b.ankle,b.heel)
    const distance = (turn: Quat) => motionLength(motionSub(
        motionAdd(at(turn),motionRotate(turn,ankle)),parts[slot-2].position))
    const reach = b.thigh+b.shin-.001
    const upper = ground(parts[slot===12 ? 15 : 12].position)?.point
    const climb = upper && upper.y>support.y+.05
    const loss = distance(q)-reach
    const push = marker.z<0 ? motionClamp((climb ? 7.8 : 6.6)*loss,0,climb ? .275 : .259) : 0
    const roll = motionCompose(q,humanoidPitch(-push))
    const end = at(roll)
    const room = age<=0 ? .112 : Math.min(.38,.132*(span-age-1))
    const stretch = distance(roll)-reach
    if (motionLength(motionSub(foot.position,end))>=room || stretch>(climb ? .016 : 0)) return false
    foot.position = motionAdd(end,motionVec(0,Math.max(0,stretch*1.35)))
    foot.rotation = roll
    return true
}

// A swinging sabaton has to clear the next riser before the ankle
// passes over it. Limit steering in flight, then solve the links again
// around the constrained ankle. Contact poses keep the original anchor.
function briarBoot(w: World,f: CombatView,parts: MotionPart[],slot: number,ground: MotionGround,
                   align = false,walk = 0,sabaton = false,travel = false,initial = 0) {
    if (initial && briarFirstLift(w,f,parts,slot,initial,ground)) return
    if (f.fresh || f.fallen) return
    const mem = humanoidPrefix(f.actor.id)+(slot === 12 ? "l" : "r")
    const age = w.value(mem+"age")
    const span = w.value(mem+"span")
    const foot = parts[slot], old = w.body(foot.id)!
    const size = f.actor.height/humanoidBlock.height
    let swing = age > 0 && age+1 < span
    const b = humanoidBlock
    if (travel) briarOpen(w,f,slot,age,span,old,foot,ground)
    if (!initial && travel && briarSupport(w,f,parts,slot,age,span,swing,ground)) swing = false
    let pos = foot.position, q = foot.rotation
    if (swing) {
        // Lower just the swinging boot on a level crossing. Keep the
        // full flight over a step including the next tread on descent.
        if (walk && w.value(mem+"step")===1) {
            const y = w.value(mem+"y")
            const end = ground(motionVec(w.value(mem+"gx"),y,w.value(mem+"gz")))
            if (end && Math.abs(y-end.point.y)<.04) {
                const lower = walk*.102*Math.sin(Math.PI*(age+1)/span)
                pos = motionAdd(pos,motionVec(0,-lower))
            }
        }
        pos = humanoidLimitReach(old.position,pos,.195*size,false)
        const angle = motionLength(motionSpin(old.rotation,q))
        if (angle > .52) q = motionSlerp(old.rotation,q,.52/angle)
    }
    // When the two flights would overlap, let the rear toe continue
    // to bear the weight until the leading heel meets the ground.
    if (walk && age<0) {
        const other = humanoidPrefix(f.actor.id)+(slot === 12 ? "r" : "l")
        const lead = w.value(other+"age")
        if (lead>0 && lead+2===w.value(other+"span") &&
            Math.abs(w.value(mem+"y")-w.value(other+"y"))<.04) {
            const toe = motionVec(0,0,-b.toe)
            const mark = motionLocal(old,toe)
            const delta = motionSub(mark,motionAdd(pos,motionRotate(q,toe)))
            if (delta.y<0 && motionLength(delta)<.076)
                pos = motionAlong(pos,delta,motionSmooth(walk,0,.32))
        }
    }
    // Roll a long trailing leg up onto the toe, keeping a soft knee.
    // The projected steel must have room before the next riser.
    if (travel && age<span*.5) {
        const heel = motionAdd(pos,motionRotate(q,motionVec(0,b.ankle,b.heel)))
        const axis = motionSub(heel,parts[slot-2].position)
        const extra = motionLength(axis)-.819
        if (extra>0) {
            const back = motionDot(axis,motionRotate(motionYaw(f.yaw),motionVec(0,0,1)))
            const pitch = Math.asin(motionClamp(motionRotate(q,motionVec(0,0,1)).y,-1,1))
            const rim = motionAdd(pos,motionRotate(motionYaw(f.yaw),motionVec(0,0,-.208)))
            const surface = ground(rim)
            const room = motionSmooth(motionLength(motionSub(pos,old.position)),.195,.176)
            const load = surface && surface.point.y>pos.y+.018 ? 0 : room*motionSmooth(back,.18,.322)
            const a = load*motionClamp(6.9*extra,0,motionClamp(.929-pitch,0,.263))
            const toe = motionVec(0,0,-b.toe)
            const r = motionCompose(q,humanoidPitch(-a))
            pos = motionAdd(pos,motionSub(motionRotate(q,toe),motionRotate(r,toe)))
            q = r
        }
    }
    const next = motionFrame(pos,q)
    const velocity = motionSub(pos,old.position)
    let lift = 0
    const flight = swing && sabaton && !f.move
    const pivot = flight ? Math.abs(humanoidTurn(w.value(humanoidPrefix(f.actor.id)+"yaw"),f.yaw)) : 0
    const arc = flight ? (age+1)/span : 0
    const liftOff = motionSmooth(pivot,.034,.125)*motionSmooth(arc,.94,.68)
    const clearance = flight ? (.018+.046*liftOff)*Math.sin(Math.PI*arc) : 0
    for (const z of [-b.toe,b.rear]) for (const side of [-1,1]) {
        const p = motionLocal(next,motionVec(.042*size*side,0,z*size))
        const here = ground(p)
        if (!here) continue
        lift = Math.max(lift,here.point.y+clearance-p.y)
        if (swing && age < span*.76) {
            const there = ground(motionAdd(p,velocity))
            if (there && there.point.y > here.point.y+.05) {
                if (f.move && sabaton) {
                    // A loaded toe can rock along a riser without crossing.
                    // Anticipate a climb only for a higher landing mark.
                    const goal = ground(motionVec(w.value(mem+"gx"),p.y,w.value(mem+"gz")))
                    if (goal && goal.point.y<=here.point.y) continue
                }
                lift = Math.max(lift,there.point.y-p.y-.073)
            }
        }
    }
    if (sabaton && swing) {
        // On descent, the heel and tip can be clear while the middle
        // of a tilted sole still passes through the corner of a step.
        const reach = f.move ? .132 : b.toe
        for (const side of [-.058,.058]) {
            const toe = motionLocal(next,motionVec(side,0,-reach))
            const heel = motionLocal(next,motionVec(side,0,b.rear))
            const front = ground(toe), rear = ground(heel)
            if (!front || !rear) continue
            if (Math.abs(front.point.y-rear.point.y)<.045) {
                if (f.move) {
                    // In a side-on lunge the entire lip can overhang the
                    // same tread while the four inner contact points miss it.
                    const edge = front.point.y-Math.min(heel.y,toe.y)
                    if (edge-lift<.048) lift = Math.max(lift,edge)
                }
                continue
            }
            const top = Math.max(front.point.y,rear.point.y)
            let hi = front.point.y===top ? toe : heel
            let lo = hi===toe ? heel : toe
            if (lo.y+lift>=top) continue
            for (let i=0;i<6;++i) {
                const mid = motionBlend(lo,hi,.5)
                const support = ground(mid)
                if (support && support.point.y===top) hi = mid
                else lo = mid
            }
            if (!f.move || top-lo.y-lift<.048) lift = Math.max(lift,top-lo.y)
        }
    }
    // Spend the free ankle's remaining travel on clearing a riser.
    if (walk && swing && lift>0 && velocity.y+lift>0) {
        const h = Math.sqrt(Math.max(0,.195**2-(velocity.y+lift)**2))
        const horizontal = Math.hypot(velocity.x,velocity.z)
        if (horizontal>h) {
            const step = motionBlend(old.position,pos,motionMix(1,h/horizontal,walk))
            pos = motionVec(step.x,pos.y,step.z)
            next.position = pos
        }
    }
    if (sabaton) {
        const heel = motionAdd(pos,motionVec(0,lift))
        const corrected = f.move ? briarStrikeCap(heel,q,ground,slot===12,swing) :
                                  briarWelt(heel,q,ground)
        if (corrected !== heel) {
            if (f.move) lift += corrected.y-heel.y
            pos = motionVec(corrected.x,pos.y,corrected.z)
            next.position = pos
            const ankle = motionLocal(next,motionVec(0,b.ankle,b.heel))
            const hip = motionSub(parts[slot-2].position,ankle)
            const limit = b.thigh+b.shin-.001
            lift = Math.max(lift,hip.y-Math.sqrt(Math.max(.04,limit*limit-hip.x*hip.x-hip.z*hip.z)))
        }
    }
    if (!initial && !align && !travel && lift < .00001 && pos === foot.position && q === foot.rotation) return
    const ankle = motionAdd(motionLocal(next,motionVec(0,b.ankle*size,b.heel*size)),motionVec(0,lift))
    const thigh = parts[slot-2], knee = parts[slot-1]
    const axis = motionRotate(thigh.rotation,motionVec(1))
    let pole = motionCross(axis,motionSub(ankle,thigh.position))
    if (travel || initial && f.guard) {
        // Lead the turn with the knee to keep the shins clear.
        const outward = motionRotate(motionYaw(f.yaw),motionVec(slot===12 ? -1 : 1))
        const gap = motionDot(outward,motionSub(ankle,thigh.position))
        const other = parts[slot===12 ? 15 : 12]
        const crossing = motionDot(outward,motionSub(other.position,parts[0].position))
        pole = motionAlong(pole,outward,.72*motionSmooth(gap,-.015,-.24)+
                               .58*motionSmooth(crossing,.085,.275))
    }
    const leg = motionHinge(thigh.position,ankle,pole,b.thigh*size,b.shin*size)
    thigh.rotation = motionAlign(motionSub(thigh.position,leg.joint),axis)
    knee.position = leg.joint
    knee.rotation = motionAlign(motionSub(leg.joint,leg.end),axis)
    foot.position = motionAdd(motionAdd(pos,motionVec(0,lift)),motionSub(leg.end,ankle))
    foot.rotation = q
}

// A short recovery after the first cut can bring the returning heel
// alongside the flared back of the planted shoe. Straighten the shoe
// slightly about its ankle without moving either shin or the landing.
function briarHeelTurn(left: MotionPart,right: MotionPart,ground: MotionGround) {
    const frame = motionInverse(right.rotation)
    const heel = motionLocal(left,motionVec(0,.026,.105))
    const d = motionRotate(frame,motionSub(heel,right.position))
    if (d.x<=-.139 || d.x>=-.03) return
    const front = motionRotate(frame,motionRotate(left.rotation,motionVec(0,0,-1)))
    const spread = motionSmooth(d.x,-.139,-.086)*motionSmooth(d.x,-.03,-.061)
    const close = motionSmooth(Math.abs(d.z-.064),.223,.022)*motionSmooth(Math.abs(d.y-.027),.245,.124)
    const turn = .215*spread*close*motionSmooth(front.x,-.36,-.57)
    if (!turn) return
    const b = humanoidBlock
    const pivot = motionVec(0,b.ankle,b.heel)
    const q = motionCompose(motionYaw(turn),left.rotation)
    const foot = motionFrame(motionSub(motionLocal(left,pivot),motionRotate(q,pivot)),q)
    // Keep the original shoe on a narrow tread if turning would put
    // either edge over the next riser.
    for (const x of [-.055,.055]) for (const z of [-.17,.127]) {
        const point = motionLocal(foot,motionVec(x,0,z))
        const step = ground(point)
        if (!step || step.point.y>point.y+.001) return
    }
    left.position = foot.position
    left.rotation = q
}

// The Grafter loads the rear toe while the lead heel travels. A flat
// rear boot on a lower tread would drag the pelvis down into a split.
// Both knees need solving again after this change in support.
function briarHeave(w: World,f: CombatView,parts: MotionPart[],raise: number,ground: MotionGround): boolean {
    const t = f.age+1
    const load = humanoidPulse(t,17,29,33,42)
    if (!load || f.fresh || f.fallen || f.stagger) return false
    const b = humanoidBlock
    const foot = parts[15], v = motionVec(0,0,-b.toe)
    const toe = motionLocal(foot,v)

    // Sample ahead of the planted mark. The boot in flight crosses the
    // riser before landing and would give a different answer halfway up.
    const key = humanoidPrefix(f.actor.id)+"r"
    const mark = motionVec(w.value(key+"x"),w.value(key+"y"),w.value(key+"z"))
    const facing = motionYaw(w.value(key+"yaw"))
    const front = ground(motionAdd(mark,motionRotate(facing,motionVec(0,0,-.279))))
    const step = front ? motionSmooth(front.point.y-mark.y,.038,.145) : 0

    // Keep the face of the steel toe against the riser as the heel
    // comes up. Its lower lip projects 14 mm past the leather sole.
    const face = motionVec(0,.064,-.014)
    const old = motionRotate(foot.rotation,face)
    foot.rotation = motionCompose(foot.rotation,humanoidPitch(-1.145*load))
    const roll = motionSub(old,motionRotate(foot.rotation,face))
    const cap = motionRotate(foot.rotation,motionVec(0,.018,-.014))
    const arch = .136*step*humanoidPulse(t,28,30.5,31,39)
    const shift = motionVec(roll.x*step,arch-Math.min(0,cap.y),roll.z*step)
    foot.position = motionAdd(motionSub(toe,motionRotate(foot.rotation,v)),shift)

    // Ease into support as the weight comes forward. Leave enough bend
    // in both knees and the elbow for the moving sword to keep its arc.
    const rise = f.position.y+.684-parts[0].position.y, ease = .083
    if (rise <= -ease) return true
    let lift = (rise >= ease ? rise : (rise+ease)**2/(4*ease))*motionSmooth(t,42,37)
    const leg = b.thigh+b.shin-.004
    for (const slot of [12,15]) {
        const ankle = motionLocal(parts[slot],motionVec(0,b.ankle,b.heel))
        const hip = motionSub(parts[slot-2].position,ankle)
        lift = Math.min(lift,Math.sqrt(Math.max(0,leg*leg-hip.x*hip.x-hip.z*hip.z))-hip.y)
    }
    const upper = parts[7], fore = parts[8], hand = parts[9]
    const arm = b.upper+b.forearm-.0025
    const d = motionSub(upper.position,hand.position)
    const across = d.x*d.x+d.z*d.z
    lift = Math.min(lift,Math.sqrt(Math.max(0,arm*arm-across))-d.y)
    if (across < .148**2 && d.y < 0) lift = Math.min(lift,-d.y-Math.sqrt(.148**2-across))
    if (lift <= 0) return true
    const up = motionVec(0,lift)
    for (const slot of [0,1,2,3,4,5,6,7,10,13,17])
        parts[slot].position = motionAdd(parts[slot].position,up)
    const follow = humanoidArm(upper.position,hand.position,motionYaw(f.yaw),1,1,raise,false,w.body(upper.id)!.rotation)
    upper.rotation = follow[0].rotation
    fore.position = follow[1].position
    fore.rotation = follow[1].rotation
    humanoidGrip([upper,fore,hand],parts[16].rotation,w.body(hand.id)!.rotation)
    return true
}

// Open the Warden's knee as he coils behind the pavise. The ankle
// follows its mark while both links turn around the hip-to-ankle line.
function briarRamStep(w: World,f: CombatView,parts: MotionPart[]) {
    const ram = f.move?.id === 2 && !f.stagger && !f.fallen
    let angle = ram ? -.84*humanoidPulse(f.age+1,9,19,21,31) : 0
    if (f.fresh || f.fallen >= 12 || !angle && !f.stagger && !f.fallen) return
    const b = humanoidBlock, size = f.actor.height/b.height
    const thigh = parts[10], shin = parts[11]
    const ankle = motionLocal(parts[12],motionVec(0,b.ankle*size,b.heel*size))
    const axis = motionUnit(motionSub(ankle,thigh.position))
    if (!ram) {
        // Unwind over several pictures when a hit interrupts the ram.
        const lateral = (q: Quat) => {
            const x = motionRotate(q,motionVec(1))
            return motionUnit(motionAlong(x,axis,-motionDot(x,axis)))
        }
        const now = lateral(thigh.rotation), last = lateral(w.body(thigh.id)!.rotation)
        const turn = Math.atan2(motionDot(axis,motionCross(now,last)),motionDot(now,last))
        angle = motionClamp(turn+.196,-.84,0)
        if (!angle) return
    }
    const fold = motionAxis(axis,angle)
    thigh.rotation = motionCompose(fold,thigh.rotation)
    shin.rotation = motionCompose(fold,shin.rotation)
    shin.position = motionAdd(thigh.position,motionRotate(fold,motionSub(shin.position,thigh.position)))
}
