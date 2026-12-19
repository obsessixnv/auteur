// Three non-colliding points carry the back of the mantle, its free end and
// the longer surcoat below it. The exporter reads these same rest positions.
function briarTailBind(): Vec3[] {
    return [motionVec(-.183, .987, .264), motionVec(-.421, .604, .425), motionVec(-.148, .484, .277)]
}

function briarDrape(parts: readonly MotionPart[], tick: number, travel: Vec3): MotionFrame[] {
    const hip = parts[0], chest = parts[2], root = humanoidBind()[0]
    const axis = motionRotate(hip.rotation, motionVec(0, 1))
    const fallen = motionSmooth(axis.y, .94, .29)
    const foot = Math.min(parts[12].position.y, parts[15].position.y)
    const floor = motionMix(foot, hip.position.y - .175, fallen)
    const local = motionRotate(motionInverse(hip.rotation), travel)
    const speed = motionClamp(-local.z * 12)
    const side = motionClamp(local.x * 11, -1, 1)
    const dip = motionSmooth(hip.position.y - floor, .74, .41)
    const air = (1 - fallen)
    return briarTailBind().map((p, index) => {
        const near = index === 0, coat = index === 2
        const reach = near ? .22 : coat ? .59 : 1
        const yaw = motionSlerp(hip.rotation, chest.rotation, near ? .38 : coat ? 0 : .12)
        const pulse = Math.sin(.042*tick - index*.893) + .43*Math.sin(.091*tick + index*1.63)
        const wave = Math.sin(.061*tick - index*.52)
        const drift = motionVec(.047*pulse - .082*side + .038*speed,
                                .033*wave + .124*speed + .129*dip,
                                .047*wave + .134*speed + .043*dip)
        const localPoint = motionAlong(motionSub(p, root), drift, reach * air)
        const goal = motionLocal(motionFrame(hip.position, yaw), localPoint)
        // Let the two free ends land over the calves on a fall.
        const level = Math.max(floor + (near ? .25 : .19),
            motionMix(goal.y, floor + (near ? .34 : coat ? .214 : .177), fallen))
        const lift = motionVec(goal.x, level, goal.z)
        const turn = motionYaw(reach*(.186*wave - .117*side)*air)
        const roll = humanoidBank(reach*(.143*pulse + .074*speed)*air)
        return motionFrame(lift, motionCompose(yaw, motionCompose(turn, roll)))
    })
}

function briarCloth(w: World, kind: BriarKind, base: number, parts: readonly MotionPart[]): void {
    if (kind !== "grafter") return
    const hip = parts[0], before = w.body(base)
    if (!before) return
    const drift = motionSub(hip.position, before.position)
    const jump = motionLength(drift) > .25
    const goal = briarDrape(parts, w.tick, jump ? motionVec() : drift)
    for (let k = 0; k < goal.length; k++) {
        const id = base + 70 + k, pivot = w.body(id), target = goal[k]
        if (!pivot) continue
        const key = "pleat_" + id + "_"
        const old = motionVec(w.value(key + "x"), w.value(key + "y"), w.value(key + "z"))
        const delta = motionSub(target.position, pivot.position)
        const reset = jump || motionLength(delta) > .63
        const v = reset ? motionVec() : motionAlong(motionMul(old, k ? .726 : .58),
                                                    delta, k ? .071 : .127)
        const q = reset ? target.rotation : motionSlerp(pivot.rotation, target.rotation, k ? .22 : .39)
        // Bound the lag in local space so a quick turn cannot pull the
        // cloth through the belt. The velocity is displacement per tick.
        const local = motionRotate(motionInverse(hip.rotation), motionSub(v, delta))
        const limit = k === 0 ? .045 : k === 1 ? .165 : .119
        const lag = motionVec(motionClamp(local.x, -limit, limit),
                              motionClamp(local.y, -.056, k ? .105 : .04),
                              motionClamp(local.z, k ? -.075 : -.019, limit))
        const p = reset ? target.position : motionAdd(target.position, motionRotate(hip.rotation, lag))
        pivot.place(p.x, p.y, p.z)
        pivot.turn(q.x, q.y, q.z, q.w)
        w.set(key + "x", v.x)
        w.set(key + "y", v.y)
        w.set(key + "z", v.z)
    }
}
