// The generated file prepends belfryStock, measured from the mould.
// Both angles are absolute pitch in radians about the bearing axis.
function belfryStep(w: World, toll = w.value("belfry_toll") !== 0, audible = false) {
    const m = belfryStock
    let a = w.value("belfry_angle"), u = w.value("belfry_speed")
    let b = w.value("belfry_hammer"), v = w.value("belfry_rate")
    let pull = w.value("belfry_pull")
    const rising = toll && !w.value("belfry_latch")
    if (!rising && !a && !b && !u && !v && !pull && !w.value("belfry_latch"))
        return {angle:0, strike:0}

    // A pull unwinds the near side of the striking wheel. Interpolate
    // the applied effort over a stroke, never the pose of either pendulum.
    const duration = 22, n = 8, dt = 1/(60*n)
    if (rising && !pull) pull = duration
    let strike = 0, hitAngle = 0, hitZ = 0
    for (let i=0; i<n; i++) {
        const drive = pull ? 6.91 * Math.sin(Math.PI*(pull-(i+.5)/n)/duration) : 0
        const c = m.coupling*Math.cos(a-b), s = m.coupling*Math.sin(a-b)
        const det = m.axle*m.hammer-c*c
        // Coupled Lagrange equations. The clapper pin itself travels with
        // the shell, so both inertial and centrifugal terms are retained.
        const friction = .73*m.hammer*(v-u)
        const tau = m.axle*(drive-.56*u) - 9.81*m.moment*Math.sin(a) - s*v*v + friction
        const tug = -9.81*m.arm*Math.sin(b) + s*u*u - friction
        u += (tau*m.hammer - tug*c)*dt/det
        v += (tug*m.axle - tau*c)*dt/det
        a += u*dt
        b += v*dt
        if (Math.abs(a) > .54) {
            // A padded check below the headstock limits a repeated pull.
            const du = -1.1*u
            if (a*u > 0) {
                u += du
                v -= c*du/m.hammer
            }
            a = Math.sign(a)*.54
        }
        const angle = b-a
        if (Math.abs(angle) >= m.stop) {
            b = a + Math.sign(angle)*m.stop
            const speed = v-u
            if (angle*speed > 0) {
                // Inelastic impulse on the relative angular coordinate.
                // Equal and opposite reaction also slows the heavier shell.
                const impulse = -1.32*speed/(m.axle + m.hammer + 2*c)
                u -= impulse*(m.hammer+c)
                v += impulse*(m.axle+c)
                if (Math.abs(speed) > strike) {
                    strike = Math.abs(speed)
                    hitAngle = a
                    hitZ = -Math.sign(angle)*m.contactRadius
                }
            }
        }
    }

    if (pull) pull--
    if (!pull && Math.abs(a)+Math.abs(b)+Math.abs(u)+Math.abs(v) < .001) a = b = u = v = 0
    w.set("belfry_angle", a)
    w.set("belfry_speed", u)
    w.set("belfry_hammer", b)
    w.set("belfry_rate", v)
    w.set("belfry_pull", pull)
    w.set("belfry_latch", toll ? 1 : 0)
    w.set("belfry_y", m.pin*(1-Math.cos(a)))
    w.set("belfry_z", -m.pin*Math.sin(a))
    w.set("belfry_drop", m.wheel*a)

    // Resting contact can persist for several substeps. Only energetic
    // impacts drive the acoustic response and the caller's event.
    if (strike < .24) strike = 0
    if (strike && audible) {
        const o = w.body(m.anchor)!.position
        const c = Math.cos(hitAngle), s = Math.sin(hitAngle)
        w.soundAt("belfry_toll", {x:o.x, y:o.y + m.contactY*c - hitZ*s,
                                  z:o.z + m.contactY*s + hitZ*c}, Math.min(1, strike*.51))
    }
    return {angle:a, strike}
}
