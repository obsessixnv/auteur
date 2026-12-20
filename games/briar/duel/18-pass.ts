// Avel's half step into the short hook can start while the other heel
// is still circling her mark. Keep room for the brass toes on that
// passing stride. The feet return to their scored marks on the next lift.
function briarPass(w: World,f: CombatView,parts: MotionPart[]) {
    if (f.fresh || f.fallen) return
    const base = humanoidPrefix(f.actor.id)
    const b = humanoidBlock, size = f.actor.height/b.height
    const stride = motionDot(f.velocity,motionRotate(motionYaw(f.yaw),motionVec(1)))
    for (const slot of [12,15]) {
        const side = slot===12 ? -1 : 1
        const key = base+(side<0 ? "l" : "r")
        const boot = parts[slot], old = w.body(boot.id)!
        const out = motionRotate(boot.rotation,motionVec(side))
        const before = motionRotate(old.rotation,motionVec(side))
        const age = w.value(key+"age"), span = w.value(key+"span")
        const plant = motionVec(w.value(key+"x"),0,w.value(key+"z"))

        // A roll from heel to toe does not change the transverse offset.
        // Recover it from the previous boot so a planted foot stays put.
        let width = motionDot(motionSub(old.position,plant),before)
        if (age>0 && age<span) {
            const goal = motionVec(w.value(key+"gx"),0,w.value(key+"gz"))
            const u = motionSmooth(age/span), v = motionSmooth((age+1)/span)
            const mark = motionBlend(plant,goal,u)
            width = motionDot(motionSub(old.position,mark),before)
            const walk = !f.move && w.value(key+"step")===1 &&
                         w.value(base+(side>0 ? "lage" : "rage"))<=0
            const hook = f.move?.id===7 && f.age<=9 && w.value(key+"step")<5
            // Only steer a passing step early in its flight. Give way
            // to a blow before taking a new, wider landing.
            let aim = 0
            if ((walk || hook) && (width>.002 || age<span*.46 && Math.abs(stride)>.34)) {
                const other = parts[slot===12 ? 15 : 12]
                const distance = motionSub(goal,other.position)
                const gap = motionDot(distance,out)
                const depth = Math.abs(distance.x*out.z-distance.z*out.x)
                const free = motionSmooth(motionLength(f.reaction),.004,.0005)
                aim = motionClamp(.322-gap,0,.468)*motionSmooth(gap,.31,.149)*free*motionSmooth(depth,.886,.507)
            }
            width = motionMix(width,aim,(v-u)/(1-u))
        }
        if (width<.0005) continue

        // Stay inside the available length of this leg. The hips,
        // shoulders and weapon retain their original paths.
        const thigh = parts[slot-2]
        const ankle = motionLocal(boot,motionVec(0,b.ankle*size,b.heel*size))
        const d = motionSub(ankle,thigh.position), along = motionDot(d,out)
        const reach = (b.thigh+b.shin-.0025)*size
        const limit = Math.sqrt(Math.max(0,reach*reach-motionDot(d,d)+along*along))-along
        width = Math.min(width,limit,.468)
        if (width<.0005) continue
        boot.position = motionAlong(boot.position,out,width)
        briarBentLeg(parts,slot,size,motionRotate(thigh.rotation,motionVec(1)))
    }
}
