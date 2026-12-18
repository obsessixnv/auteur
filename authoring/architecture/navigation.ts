// The generated file prepends a typed table of immutable construction data.
// Each rule reads the nearest supported level at its own position.
function architectureSupport(near: Vec3, smooth: boolean): {point: Vec3, normal: Vec3} | undefined {
    let best = Infinity
    let result: {point: Vec3, normal: Vec3} | undefined
    for (const deck of architectureSurfaces) {
        const x = near.x - deck.x, z = near.z - deck.z
        const along = x * deck.dx + z * deck.dz
        if (along < -1e-6 || along > deck.length + 1e-6 ||
            Math.abs(z * deck.dx - x * deck.dz) > deck.half + 1e-6) continue
        let y = deck.y + deck.slope * along
        let slope = deck.slope
        if (deck.steps.length && !smooth) {
            const n = deck.steps.length
            const i = Math.max(0, Math.min(n - 1, Math.floor(along * n / deck.length)))
            y = deck.steps[i]
            slope = 0
        }
        const distance = Math.abs(near.y - y)
        if (distance > architectureStep + 1e-6 || distance >= best) continue
        const k = 1 / Math.sqrt(1 + slope * slope)
        best = distance
        result = {point: {x: near.x, y, z: near.z},
                  normal: {x: -slope * deck.dx * k, y: k, z: -slope * deck.dz * k}}
    }
    return result
}

function architectureGround(near: Vec3): {point: Vec3, normal: Vec3} | undefined {
    return architectureSupport(near, false)
}

function architectureSlope(near: Vec3): {point: Vec3, normal: Vec3} | undefined {
    return architectureSupport(near, true)
}

// Keep all fixed surfaces in reach of any participant. The list excludes
// every support, including rear decks and the individual steps of a flight.
function architectureNearby(positions: readonly Vec3[], reach = 4): {body: number, material: string}[] {
    if (!(reach >= 0)) throw Error("Invalid obstacle reach")
    return architectureBoxes.filter(box => positions.some(p => {
        if (p.y + architectureHeight < box.low || p.y > box.high) return false
        const x = p.x - box.x, z = p.z - box.z
        const u = Math.max(0, Math.abs(x * box.rx + z * box.rz) - box.halfX)
        const v = Math.max(0, Math.abs(z * box.rx - x * box.rz) - box.halfZ)
        return u*u + v*v <= reach * reach
    })).map(box => ({body: box.body, material: box.material}))
}
