// The impact travels through the left bough first. The heart sags in
// its cup while the wood keeps opening. At investiture it rises instead.
function briarCord(w: World, act: "cut" | "crown" | null, age: number) {
    if (!act && !w.value("cord_active")) return
    w.set("cord_active", act ? 1 : 0)
    const cut = act === "cut" ? age : 0
    const crown = act === "crown" ? age : 0
    function ease(t: number, start: number, end: number) {
        const u = Math.min(1, Math.max(0, (t-start)/(end-start)))
        return u*u*(3-2*u)
    }
    const marks = orchardMarks
    for (const part of [marks.cord_west, marks.cord_east]) {
        const delay = part === marks.cord_west ? 0 : 6
        const swing = (clock: number) => part.cut*ease(Math.min(cut,clock)-delay, 113, 158) +
            part.crown*ease(Math.min(crown,clock)-delay, 67, 151)
        const angle = swing(age)
        w.body(part.body)!.turn(0, 0, Math.sin(angle/2), Math.cos(angle/2))

        for (const leaf of part.leaves) {
            const release = cut ? leaf.cut : crown ? leaf.crown : 0
            const a = release ? swing(release) : angle
            const dx = leaf.at[0]-part.at[0], dy = leaf.at[1]-part.at[1]
            const x = part.at[0]+dx*Math.cos(a)-dy*Math.sin(a)
            const y = part.at[1]+dx*Math.sin(a)+dy*Math.cos(a)
            const z = leaf.at[2]
            const body = w.body(leaf.body)!
            if (!release || age<=release) {
                const c = Math.cos((leaf.angle+a)/2), s = Math.sin((leaf.angle+a)/2)
                const u = Math.cos(leaf.roll/2), v = Math.sin(leaf.roll/2)
                body.place(x,y,z)
                body.turn(c*v,s*v,s*u,c*u)
                continue
            }

            // Pull free in the wind, then tip over and land flat on the paving.
            // Each arc starts in the bough's pose at the instant of release.
            const t = Math.min(1,(age-release)/(leaf.land-release))
            const beat = t*(1-t), phase = leaf.body*1.729
            const gust = Math.sin(phase+t*10.4), kick = Math.cos(phase+t*16.71)
            const side = part === marks.cord_west ? -1 : 1
            body.place(
                x+(leaf.end[0]-x)*t+beat*(side*1.42+.713*gust),
                y+(leaf.end[1]-y)*t*t+beat*(1.02+.506*kick),
                z+(leaf.end[2]-z)*(1-(1-t)**3)+beat*.316*gust)

            // Rotation about Y steers the leaf. The two other turns return
            // to a whole revolution, leaving the raised rib uppermost.
            const run = t*(1.44-.44*t)
            const twist = (1-run)*leaf.roll+run*side*Math.PI*4+beat*2.7*gust
            const tilt = (1-run)*(leaf.angle+a)-run*side*Math.PI*2+beat*kick
            const yaw = run*4*Math.sin(phase)+beat*3.1*gust
            const c = Math.cos(tilt/2), s = Math.sin(tilt/2)
            const u = Math.cos(twist/2), v = Math.sin(twist/2)
            const h = Math.cos(yaw/2), k = Math.sin(yaw/2)
            body.turn(h*c*v+k*s*u,h*s*v+k*c*u,h*s*u-k*c*v,h*c*u-k*s*v)
        }
    }
    for (const part of [marks.cord_heart, marks.cord_lamp]) {
        const y = part.at[1]+ease(cut, 111, 137)*part.cut+ease(crown, 75, 141)*part.crown
        w.body(part.body)!.place(part.at[0], y, part.at[2])
    }
    w.set("cord_song", .54+.46*(ease(cut, 106, 110)+ease(crown, 75, 126))-ease(cut, 110, 133))
}
