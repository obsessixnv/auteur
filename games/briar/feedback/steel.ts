// The steel is measured twice per tick, from the last published pose
// and from the pose that just went through combat. A narrow reflection
// traces the outside of that arc for the current picture and the next.
function briarShine(w: World, slot: number, strength: number, frame?: MotionFrame): void {
    const id = briarFxBase + slot, key = "gleam"+id
    const light = strength > .001 ? motionClamp(strength) : 0
    const old = w.value(key)
    if (light !== old) w.set(key,light)
    if (!light && !old) return
    const b = w.body(id)!
    if (!light) {
        b.place(0,-256,0)
    } else if (frame) {
        const {position:p,rotation:q} = frame
        b.place(p.x,p.y,p.z)
        b.turn(q.x,q.y,q.z,q.w)
    }
}

// On a fast cut the actor can stop well past the surface. Recover the
// point on the moving blade at the instant combat resolved the impact.
function briarTracePoint(hit: CombatContact,old: MotionFrame,now: MotionFrame): Vec3 {
    const q = motionSlerp(old.rotation,now.rotation,hit.time)
    const p = motionBlend(old.position,now.position,hit.time)
    const contact = motionAlong(hit.point,hit.normal,.012)
    return motionRotate(motionInverse(q),motionSub(contact,p))
}

function briarSteel(w: World,slot: number,f?: CombatFrame,touch?: CombatContact): void {
    const move = f?.move
    const strike = move?.kind==="strike" ? move : undefined
    const edge = strike?.edges[strike.edges.length-1]
    const current = edge && f?.parts.find(p => p.id===edge.body)
    const previous = current && w.body(current.id)
    let pieces = 0, gleam = 0
    let shine: MotionFrame | undefined
    const pommel = edge?.name==="pommel"
    const hold = f?.freeze && !f.parts.length && w.tick-w.value("forge_stamp")<3
    if (previous && current && f && !f.fresh && strike && edge && (edge.b.y>.3 || pommel) &&
        edge.body===f.actor.id+humanoidSlots.weapon) {
        const t = f.age+1-strike.windup
        // The finishing cut follows through. Let its very tip catch
        // the light as it emerges beyond the falling opponent.
        const hit = touch?.weapon===current.id && !touch.lethal ? touch : undefined
        const start = hit?.time ?? 0
        const outside = hit ? briarTracePoint(hit,previous,current) : motionBlend(edge.a,edge.b,.961)
        const sample = (u: number) => motionAdd(motionBlend(previous.position,current.position,u),
            motionRotate(motionSlerp(previous.rotation,current.rotation,u),outside))
        const first = hit ? motionAlong(hit.point,hit.normal,.012) : motionLocal(previous,outside)
        const last = motionLocal(current,outside)
        const dist = motionLength(motionSub(last,first))
        const window = motionSmooth(t,-3,2)*motionSmooth(t,strike.active+1,strike.active-2)
        const strength = hit ? motionSmooth(dist,.019,.106) : pommel ? 0 : window*motionSmooth(dist,.093,.31)
        if (strength > .001) {
            pieces = Math.min(5,Math.max(1,Math.round(dist/.127)))
            const axis = motionRotate(current.rotation,motionSub(edge.b,edge.a))
            let a = first
            for (let i=0;i<pieces;++i) {
                const b = i+1===pieces ? last : sample(motionMix(start,1,(i+1)/pieces))
                const point = motionBlend(a,b,.5)
                const q = motionAlign(motionSub(b,a),axis)
                const light = hit ? .98-.21*i/pieces : .22+.48*(i+1)/pieces
                briarShine(w,slot+i,strength*light,motionFrame(point,q))
                a = b
            }
        }
        // Avel leads the short ferrule blow with the gilt rose.
        // Carry the light from the collar to the face of the knob.
        const rise = motionSmooth(t,pommel ? -15 : slot ? -10 : -5,pommel ? -6 : -.4)
        const axis = motionRotate(current.rotation,motionUnit(motionSub(edge.b,edge.a)))
        gleam = hit ? 1 : rise*motionSmooth(t,strike.active*.6,1)
        if (pommel) {
            const centre = motionLocal(current,motionVec(0,motionMix(-.511,-.625,rise)))
            const eye = motionUnit(motionSub(w.view(1)!.position,centre))
            const top = motionUnit(motionAdd(eye,motionVec(0,.63)))
            const tip = motionAlong(centre,top,edge.radius*(.51+.54*rise))
            shine = motionFrame(tip,motionAlign(axis,top))
        } else if (hit && strike.edges.length===1 && hit.kind==="hit") {
            // Carry the reflection on the exposed steel just inside
            // the cut, including on seams where no sparks are thrown.
            const point = motionVec(.021,motionClamp(outside.y-.18,edge.a.y+.1,edge.b.y-.07))
            shine = motionFrame(motionLocal(current,point),current.rotation)
        } else if (hit) {
            const q = motionAlign(motionUnit(motionSub(last,first),axis),axis)
            shine = motionFrame(motionBlend(first,last,.53),q)
        } else {
            const point = motionBlend(edge.a,edge.b,motionMix(.39,.82,rise))
            const bevel = strike.edges.length===1 ? motionVec(.024-.004*rise,point.y) : point
            const q = motionCompose(current.rotation,motionAlign(motionSub(edge.b,edge.a),motionVec(1)))
            shine = motionFrame(motionLocal(current,bevel),q)
        }
    }
    const after = hold ? .69 : 0
    if (hold) gleam = after*w.value("gleam"+(briarFxBase+slot+10))
    briarShine(w,slot+10,gleam,shine)
    for (let i=0;i<5;++i) {
        const id = briarFxBase+slot+i
        const prior = w.value("gleam"+id)
        const strength = f?.fresh ? 0 : .29*prior
        briarShine(w,slot+5+i,strength,strength>.001 ? w.body(id) : undefined)
        if (i>=pieces) briarShine(w,slot+i,after*prior)
    }
}

// Short streaks of soft steel spring away from an interrupted edge.
// Reserve a heavier shower in the direction of a broken guard.
function briarClash(w: World,hit?: ImpactContact & {broken?: boolean, time?: number}): void {
    if (!hit) {
        for (let i=0;i<3;++i) {
            const id = briarFxBase+22+i
            const glow = w.value("gleam"+id)
            if (glow<=.063) {
                if (glow) briarShine(w,22+i,0)
                continue
            }
            const prior = w.body(id)!
            const line = motionRotate(prior.rotation,motionVec(0,1))
            const step = motionAlong(prior.position,line,.019+.054*glow)
            briarShine(w,22+i,glow*.604,motionFrame(step,prior.rotation))
        }
        return
    }
    const n = motionUnit(hit.normal)
    const eye = motionUnit(motionSub(w.view(1)!.position,hit.point))
    const tangent = motionUnit(motionCross(hit.direction,n),motionVec(0,1))
    const across = motionUnit(motionCross(n,tangent))
    const face = motionUnit(motionAlong(eye,n,-motionDot(n,eye)),across)
    const spin = motionUnit(motionCross(face,n),tangent)
    const stop = hit.kind==="parry" || hit.broken
    const strength = stop ? 1 : hit.kind==="block" ? .75 : .46
    const base = motionAlong(hit.point,n,.011)
    // Only the fragments that catch the light facing the viewer flare.
    // Advance them for the fraction of this picture following contact.
    const time = motionClamp(1-(hit.time ?? .5),.09,1)
    const speed = motionSmooth(hit.speed,2,12)
    const flight = (.054+.149*speed)*time + (stop ? .031 : .018)
    for (let i=0;i<3;++i) {
        const angle = 1.062*(i-1)+.224
        const arc = motionAlong(motionMul(face,Math.cos(angle)),spin,Math.sin(angle))
        const flow = motionAlong(arc,across,hit.broken ? .63 : .22)
        const direction = motionUnit(motionAlong(flow,n,.48+i*.09),n)
        const point = motionAlong(base,direction,flight*(i===0 ? 1.16 : i===1 ? .61 : .93))
        const flash = motionFrame(point,motionAlign(direction,n))
        briarShine(w,22+i,strength*(i===0 ? .8 : i===1 ? 1 : .65),flash)
    }
}
