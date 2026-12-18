// A one-minute moving inspection of the district. Pair with navigation.ts
// in a fresh rules folder. All travel comes from the same measured paths.
function districtStations() {
    const {procession, ossuary, choir} = architecturePaths
    const branch = ossuary.findIndex(p => p.x === choir[0].x && p.y === choir[0].y && p.z === choir[0].z)
    if (branch < 0) throw Error("The upper gallery is detached from the passage")
    const points = [...procession, ...procession.slice(0,-1).reverse(), ...ossuary.slice(1),
                    ...ossuary.slice(branch,-1).reverse(), ...choir.slice(1)]
    let dist = 0
    return points.slice(1).map((b, i) => {
        const a = points[i], dx = b.x-a.x, dz = b.z-a.z
        const start = dist, length = Math.sqrt(dx*dx+dz*dz)
        if (length < .01) throw Error("Two waypoints coincide")
        dist += length
        return {a, b, start, end:dist, yaw:Math.atan2(dx,-dz), grade:(b.y-a.y)/length}
    })
}

rule("district", w => {
    const legs = districtStations()
    const d = Math.min(1, (w.tick+1)/3600)*legs[legs.length-1].end
    const leg = legs.find(l => l.end >= d)!
    const f = (d-leg.start)/(leg.end-leg.start)
    const foot = {x: leg.a.x+(leg.b.x-leg.a.x)*f, y: leg.a.y+(leg.b.y-leg.a.y)*f,
                  z: leg.a.z+(leg.b.z-leg.a.z)*f}
    const floor = architectureSlope(foot), actual = architectureGround(foot)
    if (!floor || !actual) throw Error("Outside the district at " + w.tick)
    const p = actual.point
    const hit = w.raycast({...p, y:p.y+.1}, {...p, y:p.y-.1})
    if (!hit || Math.abs(hit.point.y-p.y) > .01)
        throw Error("Drawing and native support disagree at " + w.tick)

    // Blend the pitch and yaw across corners, including the two half-turns.
    let yaw = legs[0].yaw, pitch = legs[0].grade
    for (let i=1; i<legs.length; i++) {
        const a = legs[i-1], b = legs[i]
        const angle = b.yaw-a.yaw
        const delta = Math.atan2(Math.sin(angle),Math.cos(angle))
        const t = Math.min(1, Math.max(0, .5+(d-b.start+.22)/3.45))
        const weight = t*t*(3-2*t)
        yaw += delta*weight
        pitch += (b.grade-a.grade)*weight
    }
    const eye = {...foot, y:floor.point.y+1.67}
    // On the gallery, revisit the landmark between the two matching
    // authored views and then settle on the home stair.
    const arrival = w.view(16)!, departure = w.view(22)!
    if (Math.abs(eye.x-arrival.position.x)<1 && Math.abs(eye.y-arrival.position.y)<.2) {
        const ease = (x:number) => {
            const t = Math.max(0, Math.min(1, x))
            return t*t*(3-2*t)
        }
        const weight = ease(1+(eye.z-arrival.position.z)/5.5) *
                       ease(1+(departure.position.z-eye.z)/5.5)
        const x = departure.target.x-eye.x, z = departure.target.z-eye.z
        const turn = Math.atan2(x,-z) - yaw
        yaw += Math.atan2(Math.sin(turn),Math.cos(turn))*weight
        const lift = (departure.target.y-eye.y) / Math.sqrt(x*x+z*z)
        pitch += (lift-.066-pitch*.78)*weight/.78
    }
    w.view(1)!.look(eye, {x: eye.x+Math.sin(yaw), y: eye.y+.066+pitch*.78,
                          z: eye.z-Math.cos(yaw)}, 58)
})
