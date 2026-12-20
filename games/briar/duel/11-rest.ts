// A fall needs the rise of the stair under the whole body. Let the
// breastplate bridge the nosings. Treat elbows, knees and steel as
// independent contacts so they can rest on neighbouring treads.
function briarSlope(f: CombatView, ground: MotionGround, size: number): Quat {
    const centre = motionLocal(motionFrame(f.position,motionYaw(f.yaw)),motionVec(0,0,-.384*size))
    const sample = (p: Vec3) => ground(p)?.point.y ?? f.position.y
    const radius = .843*size
    const grade = (axis: Vec3) => {
        const height = (d: number) => sample(motionAlong(centre,axis,radius*d))
        const rise = 2*(height(1)-height(-1)) + height(.5)-height(-.5)
        return motionClamp(rise/(5*radius),-.52,.52)
    }
    const x = grade(motionVec(1)), z = grade(motionVec(0,0,1))
    const axis = motionVec(-z,0,x)
    return motionAxis(axis,Math.atan(motionLength(axis))*motionSmooth(f.fallen,17,45))
}

function briarGroundJoint(start: Vec3, goal: Vec3, joint: Vec3, side: Vec3,
                          upper: number, lower: number, radius: number, ground: MotionGround, back?: Vec3) {
    // All possible bends lie on a circle normal to the line from shoulder
    // to hand (or hip to ankle). Open the bend outwards on contact.
    const delta = motionSub(goal,start), axis = motionUnit(delta)
    const chain = motionHinge(start,goal,motionSub(joint,start),upper,lower)
    const centre = motionAlong(start,axis,motionDot(motionSub(chain.joint,start),axis))
    const span = motionLength(motionSub(chain.joint,centre))
    const up = motionAlong(motionVec(0,1),axis,-axis.y)
    const unit = motionUnit(up)
    let tangent = motionCross(axis,unit)
    const choose = motionDot(tangent,motionSub(chain.joint,centre))
    if ((back || Math.abs(choose)<.031 ? motionDot(tangent,side) : choose) < 0) tangent = motionMul(tangent,-1)
    if (span*unit.y < .0001) return chain
    for (let i=0; i<12; ++i) {
        const floor = ground(chain.joint)
        if (!floor) break
        let level = floor.point.y
        // A joint has breadth. Start turning as its outer edge reaches a
        // riser so the centre does not jump by one full tread in a tick.
        if (chain.joint.y < level + radius + .185) {
            for (const dir of [motionVec(0,0,1),motionVec(1)]) for (const sign of [-1,1]) {
                const at = (u: number) => motionAlong(chain.joint,dir,radius*sign*u)
                const high = ground(at(1))
                if (!high || high.point.y < level+.025) continue
                let lo = 0, hi = 1
                for (let j=0;j<5;++j) {
                    const mid = (lo+hi)*.5
                    if ((ground(at(mid))?.point.y ?? level) < high.point.y-.025) lo = mid
                    else hi = mid
                }
                level = motionMix(high.point.y,level,motionSmooth(lo))
            }
        }
        // A shield on the ground supports the elbow. Measure its back
        // from the reached palm, including the tilt of the stair below.
        if (back && back.y > .52) {
            const depth = motionDot(back,motionSub(chain.joint,chain.end))
            level = Math.max(level,chain.joint.y + (.043-depth)/back.y - radius)
        }
        if (chain.joint.y >= level + radius - .0001) break
        const rise = motionClamp((level+radius-centre.y)/(span*unit.y),-1,1)
        const pole = motionAlong(motionMul(unit,rise),tangent,Math.sqrt(Math.max(0,1-rise*rise)))
        chain.joint = motionAlong(centre,pole,span)
    }
    return chain
}

function briarLimb(w: World,f: CombatView,parts: MotionPart[],slot: number,
                   ground: MotionGround, lift: number, grip: number, back?: Vec3) {
    const size = f.actor.height/humanoidBlock.height
    const a = parts[slot], b = parts[slot+1], c = parts[slot+2]
    const arm = slot < 10, left = slot === 4 || slot === 10
    const facing = motionYaw(f.yaw)
    const outward = motionRotate(facing,arm ? motionVec(left ? -.24 : .24,0,1) :
                                motionVec(left ? -1 : 1,0,-.27))
    const bind = humanoidBlock
    const upper = (arm ? bind.upper : bind.thigh)*size
    const lower = (arm ? bind.forearm : bind.shin)*size
    const ankle = arm ? c.position : motionLocal(c,motionVec(0,bind.ankle*size,bind.heel*size))
    const target = motionAdd(ankle,motionVec(0,lift))
    const previous = motionSub(w.body(b.id)!.position,w.body(a.id)!.position)
    const carry = motionAdd(a.position,previous)
    let bend = motionBlend(b.position,carry,(arm ? .77 : .38)*motionSmooth(f.fallen,24,44))
    if (back) {
        // Fold the elbow out along the panel before it takes weight.
        const rest = motionUnit(motionCross(back,motionSub(target,a.position)),outward)
        bend = motionBlend(bend,motionAlong(a.position,rest,upper),motionSmooth(f.fallen,26,41))
    }
    const chain = briarGroundJoint(a.position,target,bend,outward,upper,lower,
                                  (arm ? .084 : .101)*size,ground,back)
    const aim = (p: MotionPart, d: Vec3) => motionAlign(d,motionRotate(p.rotation,motionVec(1)))
    a.rotation = aim(a,motionSub(a.position,chain.joint))
    b.position = chain.joint
    b.rotation = aim(b,motionSub(chain.joint,chain.end))
    c.position = motionAdd(c.position,motionSub(chain.end,ankle))
    if (arm) {
        const attached = parts[left ? 17 : 16]
        attached.position = c.position
        const turn = grip ? parts[16].rotation : attached.rotation
        humanoidGrip([a,b,c],turn,w.body(c.id)?.rotation)
    }
}

// Roll the raised centre and the two bindings onto the stair. A nosing
// often splits one of these spans and touches neither sample directly.
function briarLayShield(guard: MotionFrame, ground: MotionGround, level: number, ridge: number) {
    type Touch = {p: Vec3, h: number}
    let lift = -.141
    const probe = (x: number,y: number,z: number) => {
        const p = motionLocal(guard,motionVec(x,y,-z))
        const h = ground(p)?.point.y ?? level
        lift = Math.max(lift,h-p.y)
        return {p,h}
    }
    const edge = (a: Touch, b: Touch) => {
        if (Math.abs(a.h-b.h)<.025) return
        const rise = a.h>b.h ? a : b
        let hi = rise.p, lo = a === rise ? b.p : a.p
        if (rise.h-lo.y<=lift) return
        for (let i=0;i<6;++i) {
            const mid = motionBlend(lo,hi,.5)
            if ((ground(mid)?.point.y ?? level)>=rise.h-.025) hi = mid
            else lo = mid
        }
        lift = Math.max(lift,rise.h-lo.y)
    }
    let previous: Touch[] = []
    for (const [y,width,depth] of [
        [-.594,.011,.149],[-.584,.03,.1495],[-.428,.127,.146],[-.215,.225,.132],
        [.113,.328,.118],[.318,.354,.105],[.544,.351,.114],
        [.565,.146,.15],[.577,.139,.1503],[.594,.019,.150]
    ]) {
        const row: Touch[] = []
        for (const u of [-1,-.31,0,.31,1]) {
            const x = width*u
            const point = probe(x,y,ridge+(depth-ridge)*u*u)
            if (previous.length) edge(previous[row.length],point)
            if (row.length) edge(row[row.length-1],point)
            row.push(point)
        }
        previous = row
    }
    return lift
}

function briarLay(w: World,f: CombatView,kind: BriarKind,parts: MotionPart[],ground: MotionGround) {
    const t = f.fallen
    if (t < 18) return
    const size = f.actor.height/humanoidBlock.height
    const contour = briarBlade(kind,f.actor)
    const steel = briarCast[kind].steel
    const settle = motionSmooth(t,39,54)
    const slope = briarSlope(f,ground,size)
    for (const p of parts) {
        p.position = motionAdd(f.position,motionRotate(slope,motionSub(p.position,f.position)))
        p.rotation = motionCompose(slope,p.rotation)
    }
    const under = (p: Vec3, h: number) => (ground(p)?.point.y ?? f.position.y) + h - p.y
    const support = (p: Vec3, r: number) => {
        const reach = r*.69
        return Math.max(under(p,r),
            under(motionAdd(p,motionVec(0,0,reach)),r*.723),
            under(motionAdd(p,motionVec(0,0,-reach)),r*.723),
            under(motionAdd(p,motionVec(reach)),r*.723),
            under(motionAdd(p,motionVec(-reach)),r*.723))
    }
    const helmet = motionLocal(parts[3],motionMul(motionVec(0,.026,-.036),size))
    const lift = Math.max(-.057*settle,
        support(parts[0].position,.137*size),support(parts[1].position,.151*size),
        support(parts[2].position,.167*size),support(helmet,.146*size),
        support(parts[4].position,.128*size),support(parts[7].position,.128*size))
    const prior = w.body(parts[0].id)!.position.y
    const correction = motionClamp(lift,prior-parts[0].position.y-.079,prior-parts[0].position.y+.075)
    for (const p of parts) p.position = motionAdd(p.position,motionVec(0,correction))
    for (const slot of [10,13]) {
        const foot = parts[slot+2]
        const toe = motionVec(0,0,-humanoidBlock.toe*size)
        const height = under(motionLocal(foot,toe),.004)
        briarLimb(w,f,parts,slot,ground,Math.max(-.139*settle,height),0)
        // A straightening leg can pull a toe back over the last nosing.
        const caught = under(motionLocal(foot,toe),.004)
        if (caught > .001) briarLimb(w,f,parts,slot,ground,caught,0)
    }
    const guard = parts[17], blade = parts[16]
    const both = briarSecondGrip(kind)
    let left = Math.max(-.141*settle,under(guard.position,.064*size))
    if (kind === "warden") {
        // The Gate's pears sit lower than the other three house crests.
        const ridge = f.actor.id === 200 ? .150 : .162
        left = Math.max(left,briarLayShield(guard,ground,f.position.y,ridge))
    }
    let right = Math.max(-.124*settle,under(blade.position,.081*size))
    if (kind === "regent") right = Math.max(left,right,under(motionLocal(blade,motionVec(0,-.625)),.071))
    if (kind === "sealer") {
        right = Math.max(left,right)
        for (const [x,y] of [[0,-.266],[-.086,-.165],[.086,-.165]])
            right = Math.max(right,under(motionLocal(blade,motionVec(x,y)),.021))
    }
    for (let i=1;i<contour.length;++i) {
        const from = motionLocal(blade,motionVec(...contour[i-1]))
        const to = motionLocal(blade,motionVec(...contour[i]))
        const samples = Math.ceil(32*motionLength(motionSub(from,to)))
        for (let j=0;j<=samples;++j)
            right = Math.max(right,under(motionBlend(from,to,j/samples),steel+.024))
    }
    if (both) for (const slot of [4,7]) {
        const v = motionSub(parts[slot+2].position,parts[slot].position)
        const reach = (humanoidBlock.upper+humanoidBlock.forearm-.0001)*size
        const height = Math.sqrt(Math.max(0,reach*reach-v.x*v.x-v.z*v.z))
        right = motionClamp(right,-height-v.y,height-v.y)
    }
    const back = kind === "warden" ? motionRotate(guard.rotation,motionVec(0,0,1)) : undefined
    briarLimb(w,f,parts,4,ground,both ? right : left,both,back)
    briarLimb(w,f,parts,7,ground,right,both)
}
