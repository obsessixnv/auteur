// The suit's rigid plates are mounted on a deforming rig. The mark
// rides on the closest contact joint, without adding a collider.
type BriarContactMark = Pick<ImpactContact,"point"|"direction"|"normal"> & {zone?: number,time?: number}

function briarFollowMark(w: World,slot: number,result: CombatResult,hit?: BriarContactMark): void {
    const id = briarFxBase+slot
    const key = "gleam"+id
    const stone = slot===29
    const stamp = w.value(key+"_at")
    if (!stamp && !hit) return
    const age = hit ? 0 : w.tick+1-stamp
    const part = hit ? hit.zone ?? 0 : w.value(key+"_part")
    const owner = stone ? undefined : result.actors.find(f => part>=f.actor.id && part<f.actor.id+18)
    const fade = stone ? motionSmooth(age,488,250) : motionSmooth(age,213,94)
    if (!fade || !stone && (!owner || owner.fresh)) {
        w.set(key+"_at",0)
        briarShine(w,slot,0)
        return
    }
    let frame: MotionFrame = w.body(id)!
    if (hit) {
        w.set(key+"_at",w.tick+1)
        w.set(key+"_part",part)
        let outward = hit.normal
        if (stone && Math.abs(outward.y)<.2) {
            // A slim pier uses a box around its widest moulding. Print
            // towards the shaft, so a corner strike catches the stone
            // behind the contact instead of painting the passing blade.
            const wall = w.body(part)
            const size = wall?.shape.kind==="box" && wall.shape.size
            if (wall && size && size.y>1.8 && Math.max(size.x,size.z)<1.5)
                outward = motionUnit(motionVec(hit.point.x-wall.position.x,0,
                                                hit.point.z-wall.position.z),outward)
        }
        const centre = stone ? motionAlong(hit.point,outward,-.122) : hit.point
        const tangent = motionUnit(motionAlong(hit.direction,outward,-motionDot(hit.direction,outward)))
        frame = motionFrame(centre,motionAlign(outward,tangent))
    }
    const now = owner?.parts.find(p => p.id===part)
    const old = now && w.body(part)
    if (now && old) {
        const fraction = hit?.time ?? 0
        const centre = motionBlend(old.position,now.position,fraction)
        const prior = motionSlerp(old.rotation,now.rotation,fraction)
        const turn = motionCompose(now.rotation,motionInverse(prior))
        frame = motionFrame(motionAdd(now.position,motionRotate(turn,motionSub(frame.position,centre))),
                            motionCompose(turn,frame.rotation))
    }
    // Let the chipped stone show through as the blade rebounds.
    const reveal = stone ? .09+.91*motionSmooth(age,2,7) : 1
    briarShine(w,slot,fade*reveal,frame)
}

function briarScars(w: World,result: CombatResult,paving?: ImpactContact): void {
    let next = w.value("forge_scar")
    const fresh: (CombatContact|undefined)[] = []
    let stone: CombatContact | undefined
    for (const hit of result.contacts) {
        if (hit.speed<3.8) continue
        if (hit.kind==="wall") {
            if (hit.material==="stone" || hit.material==="wood") stone = hit
        } else if (hit.material==="metal" && (hit.kind==="hit" ||
                   hit.kind==="block" && hit.zoneName==="pavise")) {
            fresh[next] = hit
            next = (next+1)%4
        }
    }
    if (next!==w.value("forge_scar")) w.set("forge_scar",next)
    for (let i=0;i<4;++i) briarFollowMark(w,25+i,result,fresh[i])
    briarFollowMark(w,29,result,stone ?? paving)
}
