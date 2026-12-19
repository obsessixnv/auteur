// Sample the driven leaf and the centre of its physical box after both
// commands have committed. Inspect both door edges as well as the centre.
function orchardDoorCheck(w: World) {
    const age = w.value("bolt")
    if (!age) return
    if (w.value("ink_line")===1) w.set("retold",1)
    if (age<52 || age>166 || w.value("door_samples")>=115) return
    let gap = 0
    for (const leaf of orchardMarks.bolt.leaves) {
        const hinge = w.body(leaf.hinge)!
        const solid = w.body(leaf.box)!
        const v = motionVec(...leaf.offset)
        for (const dz of [-v.z,0,v.z]) {
            const tip = motionVec(0,0,dz)
            const a = motionLocal(hinge,motionAdd(v,tip))
            const b = motionLocal(solid,tip)
            gap = Math.max(gap,1000*motionLength(motionSub(a,b)))
        }
    }
    w.set("door_mm",gap)
    w.set("door_samples",w.value("door_samples")+1)
}
