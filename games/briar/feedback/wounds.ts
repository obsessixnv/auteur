// A cut wets both sides of the thin Grafter edge. Start on its bevel,
// inside the swept capsule. The back has a little less of the stroke.
function briarStainBevel(back: boolean): NonNullable<TransferOptions["bind"]> {
    return (w,id,point,_normal,incoming,pose) => {
        const held = pose(id)!
        const inverse = motionInverse(held.rotation)
        const local = motionRotate(inverse,motionSub(point,held.position))
        const velocity = motionRotate(inverse,incoming)
        // The socket onward lives on the graft. The two poses coincide
        // until its own carrier takes the iron and its marks offstage.
        const reach = w.value("reach")
        if (reach && local.y>=1.08)
            id = (reach===1 ? orchardMarks.reach_1 : orchardMarks.reach_2).body
        const side = local.z<0 ? -1 : 1
        const bevel = motionVec(motionClamp(local.x,-.012,.013),local.y,(back ? -side : side)*.009)
        const stroke = back ? motionMul(motionVec(velocity.x,velocity.y,-velocity.z),.66) : velocity
        w.stain(id,bevel,stroke)
        return true
    }
}

// Use the sub-tick contact pose. A parry, broken guard or a blow with
// the pommel leaves the blade clean, even if it cost health.
function briarCuts(w: World,result: CombatResult,remaining: number,intensity: number): void {
    // On a wide swing, mark every body before spending a spare slot
    // on either face of a blade.
    for (const surface of ["body","blade","back"]) for (const hit of result.contacts) {
        if (remaining<=0) return
        if (hit.kind!=="hit" || hit.damage<=0 || hit.speed<=3 || !hit.edgeName.startsWith("edge"))
            continue
        const weapon = surface!=="body"
        const owner = result.actors.find(f => f.actor.id===(weapon ? hit.attacker : hit.target))
        const hero = weapon && owner===result.actors[0]
        if (!owner || surface==="back" && !hero) continue
        const speed = motionClamp(hit.speed*intensity,.35,18)
        const bevel = hero ? briarStainBevel(surface==="back") : undefined
        if (transferContact(w,owner,hit,weapon,speed,bevel)) --remaining
    }
}
