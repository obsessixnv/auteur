// A pressure wave crosses the forecourt. The same gust that turns the
// Grafter's hem catches the three dry blades closest to the gate.
function briarGust(w: World, p: Vec3): void {
    const t = w.tick
    const wind = Math.sin(.042*t) + .38*Math.sin(.091*t + .23)
    const lane = p.x > briarWest && p.x < 3.76 && p.z > 3.1
    const release = (id: number, when: boolean) => {
        const name = "gust_" + id
        const seen = w.value(name)
        if (seen) return seen
        if (!lane || !when) return -1
        // Every leaf has one resting place. A reversal can never rewind it.
        w.set(name, t+1)
        return t+1
    }
    const start = [4, release(1,p.z<16.381),
                   release(2,p.z<14.683 && wind<-.087 || p.z<12.977),
                   release(3,p.z<11.439),
                   release(4,p.z<8.564 && wind>-.152 || p.z<7.824)]
    for (const leaf of briarFlights) {
        const stamp = start[leaf.release]
        const i = 7*(t+1-stamp-leaf.delay)
        const q = leaf.pose
        if (stamp<0 || i<0 || i>=q.length) continue
        const body = w.body(leaf.id)!
        body.place(q[i],q[i+1],q[i+2])
        body.turn(q[i+3],q[i+4],q[i+5],q[i+6])
    }
}
