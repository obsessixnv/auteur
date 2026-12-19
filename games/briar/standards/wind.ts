// A pair of weighted chains spans each hanging cloth. The bar pins the top
// edge. A travelling wave reaches the two tips at slightly different times.
// Positions are evaluated from tick, so a replay needs no extra stored state.
interface IlexStandard {
    id: number
    x: number
    y: number
    z: number
    s: number
    c: number
    halfS: number
    halfC: number
    phase: number
    curl: number
    gust: number
}

const ilexStandards: readonly IlexStandard[] = /* ARRAY */[]
const ilexCrossbar = 3.22
const ilexReach = .94
const ilexEdges = [.22, 1.74]

function briarStandards(w: World): void {
    const t = w.tick
    for (const f of ilexStandards) {
        if (f.gust === 0) continue
        const surge = f.gust * (.73 + .17*Math.sin(t*.0137 - f.phase)
                                    + .10*Math.sin(t*.0271 - 1.4*f.phase))
        for (let side = 0; side < 2; side++) {
            // Fixed mounts face either bank. Both fabrics catch the same wind.
            let prevX = 0, prevZ = 0, level = ilexCrossbar
            for (let joint = 1; joint <= 3; joint++) {
                const tip = joint / 3
                const phase = f.phase + joint*.927 + side*.38
                const fold = Math.sin(t*.0421 - phase)
                const snap = Math.sin(t*.0982 - 1.493*joint + f.curl + side*1.41)
                const billow = Math.sin(t*.0653 - .76*joint - f.phase*.511)
                const z = tip*surge * (.104 + .183*fold + .077*snap + .083*billow)
                const x = tip*(.041*Math.abs(surge) + surge*(.068*fold + .031*snap + .013*billow))

                // Preserve segment length as the wind raises a free hem.
                const dx = x - prevX, dz = z - prevZ
                const flat = Math.sqrt(ilexReach*ilexReach - dz*dz)
                const drop = Math.sqrt(flat*flat - dx*dx)
                level -= drop
                prevX = x
                prevZ = z
                const b = w.body(f.id + joint*2 + side - 1)
                if (!b) continue
                const across = ilexEdges[side] + x
                b.place(f.x + f.c*across + f.s*z, f.y + level, f.z + f.c*z - f.s*across)

                // The local -Y axis follows the chain. Rotate the resulting
                // frame with the fixed staff so its normals catch the light.
                const cx = Math.sqrt(.5 + .5*flat / ilexReach)
                const sx = -.5*dz / (ilexReach*cx)
                const cz = Math.sqrt(.5 + .5*drop / flat)
                const sz = .5*dx / (flat*cz)
                const a = sx*cz, d = cx*cz, e = sx*sz, g = cx*sz
                b.turn(f.halfC*a + f.halfS*g, f.halfC*e + f.halfS*d,
                       f.halfC*g - f.halfS*a, f.halfC*d - f.halfS*e)
            }
        }
    }
}
