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

function briarSteel(w: World, slot: number, f?: CombatFrame): void {
    const move = f?.move
    const strike = move?.kind === "strike" ? move : undefined
    const edge = strike?.edges[strike.edges.length-1]
    const current = edge && f?.parts.find(p => p.id===edge.body)
    const previous = current && w.body(current.id)
    let pieces = 0
    if (previous && current && f && !f.fresh && strike && edge && edge.b.y>.3 &&
        edge.body === f.actor.id + humanoidSlots.weapon) {
        const t = f.age+1-strike.windup
        const window = motionSmooth(t,-3,2) * motionSmooth(t,strike.active+1,strike.active-2)
        const outside = motionBlend(edge.a,edge.b,.961)
        const sample = (u: number) => motionAdd(motionBlend(previous.position,current.position,u),
            motionRotate(motionSlerp(previous.rotation,current.rotation,u),outside))
        const dist = motionLength(motionSub(sample(1),sample(0)))
        const strength = window * motionSmooth(dist,.093,.31)
        if (strength > .001) {
            pieces = Math.min(5,Math.max(1,Math.round(dist/.127)))
            const axis = motionRotate(current.rotation,motionSub(edge.b,edge.a))
            let a = sample(0)
            for (let i=0;i<pieces;++i) {
                const b = sample((i+1)/pieces)
                const point = motionBlend(a,b,.5)
                const q = motionAlign(motionSub(b,a),axis)
                briarShine(w,slot+i,strength*(.22+.48*(i+1)/pieces),motionFrame(point,q))
                a = b
            }
        }
        // The glint slides out to the point just before release. It can
        // still read on a thrust, whose silhouette hardly sweeps at all.
        const rise = motionSmooth(t,-5,-.4)
        const pass = motionSmooth(t,strike.active*.6,1)
        const point = motionBlend(edge.a,edge.b,motionMix(.39,.82,rise))
        // On the two straight blades the swept volume runs down the
        // fuller. Lift the reflection to the sharpened bevel instead.
        const bevel = strike.edges.length===1 ? motionVec(.024-.004*rise,point.y) : point
        const q = motionCompose(current.rotation,motionAlign(motionSub(edge.b,edge.a),motionVec(1)))
        briarShine(w,slot+10,rise*pass,motionFrame(motionLocal(current,bevel),q))
    } else briarShine(w,slot+10,0)
    for (let i=0;i<5;++i) {
        const id = briarFxBase+slot+i
        const strength = f?.fresh ? 0 : .29*w.value("gleam"+id)
        briarShine(w,slot+5+i,strength,strength>.001 ? w.body(id) : undefined)
        if (i>=pieces) briarShine(w,slot+i,0)
    }
}

// One spark catches on the edge at impact. These short directions are
// resolved in the tangent plane of the actual contact.
function briarClash(w: World, hit?: CombatContact): void {
    if (!hit) {
        for (let i=0;i<3;++i) {
            const glow = w.value("gleam"+(briarFxBase+22+i))
            briarShine(w,22+i,glow>.058 ? glow*.46 : 0)
        }
        return
    }
    const n = motionUnit(hit.normal)
    const tangent = motionUnit(motionCross(hit.direction,n),motionVec(0,1))
    const across = motionUnit(motionCross(tangent,n))
    const parry = hit.kind === "parry"
    const strength = parry ? 1 : hit.kind === "block" ? .68 : .44
    for (let i=0;i<3;++i) {
        const angle = 1.0472*i + .29
        const direction = motionAlong(motionMul(tangent,Math.cos(angle)),across,Math.sin(angle))
        const flash = motionFrame(motionAlong(hit.point,n,.011),motionAlign(direction,n))
        briarShine(w,22+i,strength*(1-.18*i),flash)
    }
}
