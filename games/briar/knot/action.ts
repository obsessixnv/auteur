// Poses at the Knot. Points are local millimetres until the final placement.
type OrchardPoint = [number, number, number]
type OrchardTurn = [number, number, number, number]
interface OrchardJoint {
    p: OrchardPoint
    q: OrchardTurn
}
const orchardAt: OrchardPoint = /* AT */[0, 0, 0]
const orchardRest: readonly OrchardPoint[] = /* JOINTS */[]
const orchardFlowers: readonly [number, number, number, number, number][] = /* FLOWERS */[]
const orchardStill: OrchardTurn = [0, 0, 0, 1]

function orchardMix(a: OrchardPoint, b: OrchardPoint, t: number): OrchardPoint {
    return [a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, a[2]+(b[2]-a[2])*t]
}
function orchardDiff(a: OrchardPoint, b: OrchardPoint): OrchardPoint {
    return [a[0]-b[0], a[1]-b[1], a[2]-b[2]]
}
function orchardEase(t: number, a: number, b: number): number {
    const u = Math.max(0, Math.min(1, (t-a)/(b-a)))
    return u*u*(3 - 2*u)
}
function orchardTwist(a: OrchardTurn, b: OrchardTurn): OrchardTurn {
    return [
        a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],
        a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],
        a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],
        a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]
    ]
}
function orchardArc(a: OrchardPoint, b: OrchardPoint): OrchardTurn {
    const x = a[1]*b[2] - a[2]*b[1], y = a[2]*b[0] - a[0]*b[2], z = a[0]*b[1] - a[1]*b[0]
    const dot = a[0]*b[0] + a[1]*b[1] + a[2]*b[2], norm = x*x+y*y+z*z
    const w = Math.sqrt(dot*dot + norm) + dot
    const length = Math.sqrt(norm + w*w)
    return length < 1e-8 ? orchardStill : [x/length, y/length, z/length, w/length]
}

// At each picture from 48 to 164, the centre of the cupped
// hand follows the same track at every reach. The branch aims into it.
const orchardPalm: readonly OrchardPoint[] = [
    [-350.6, 624.4, 645.6], [-349.5, 620.6, 645.9], [-349.1, 619.3, 646.2],
    [-349.3, 620.4, 646.7], [-349.5, 623.5, 647.3], [-349.9, 628.5, 648],
    [-350.4, 635, 648.7], [-351, 642.7, 649.6], [-351.6, 651.5, 650.5],
    [-352.3, 661, 651.4], [-353.1, 671.1, 652.3], [-353.8, 681.4, 653.3],
    [-354.6, 691.6, 654.3], [-355.4, 701.6, 655.2], [-356.2, 711.1, 656.2],
    [-356.9, 719.7, 657.2], [-357.7, 727.3, 658.2], [-358.4, 733.6, 659.2],
    [-359.3, 738.9, 660.6], [-360.5, 743.8, 662.6], [-362, 748.3, 665.2],
    [-363.7, 752.6, 668.1], [-365.4, 756.7, 671.1], [-367.1, 760.7, 674],
    [-368.7, 764.6, 676.8], [-370.1, 768.5, 679.2], [-371.2, 772.6, 681],
    [-372, 776.9, 682.1], [-372.3, 781.4, 682.4], [-372.3, 786.2, 681.7],
    [-372.2, 791.5, 680.1], [-372, 797.2, 677.9], [-371.7, 803.5, 675.1],
    [-371.5, 810.4, 671.8], [-371.3, 817.9, 668.2], [-371.3, 826, 664.5],
    [-371.5, 834.9, 660.7], [-372, 844.5, 657.1], [-372.8, 854.8, 653.4],
    [-373.9, 865.6, 649.2], [-375.4, 876.8, 644.6], [-377.1, 888.4, 639.6],
    [-379.2, 900.2, 634.4], [-381.6, 912.3, 629], [-384.3, 924.6, 623.4],
    [-387.3, 936.9, 617.7], [-390.4, 949.4, 612], [-393.6, 961.8, 606.3],
    [-396.9, 974.3, 600.7], [-400.2, 986.8, 595.1], [-403.5, 999.4, 589.8],
    [-406.6, 1011.9, 584.6], [-409.5, 1024.6, 579.8], [-413.5, 1037.7, 575.2],
    [-419.6, 1051.6, 571], [-427.5, 1066.3, 566.9], [-436.6, 1081.7, 563.1],
    [-446.6, 1097.8, 559.3], [-457.1, 1114.5, 555.5], [-467.9, 1131.8, 551.7],
    [-479, 1149.6, 547.8], [-489.9, 1167.9, 543.7], [-500.3, 1186.5, 539.4],
    [-509.9, 1205.5, 534.8], [-518.3, 1224.8, 529.8], [-526, 1245.3, 523.7],
    [-533.6, 1267.5, 516.1], [-541.2, 1291.2, 507.7], [-548.5, 1316, 498.9],
    [-555.5, 1341.5, 490.3], [-562.2, 1367.3, 482.3], [-568.6, 1393, 475.5],
    [-574.4, 1418.2, 470.4], [-579.7, 1442.5, 467.7], [-584.6, 1466.5, 466.1],
    [-589.2, 1491.1, 464.1], [-593.6, 1516, 461.9], [-597.7, 1541.1, 459.5],
    [-601.6, 1566.3, 456.9], [-605.4, 1591.4, 454.1], [-608.8, 1616.3, 451.4],
    [-612, 1640.9, 448.6], [-614.7, 1665.1, 445.8], [-617, 1688.7, 443],
    [-618.7, 1712, 439.9], [-617.2, 1732.5, 444.4], [-614.1, 1751.4, 457.6],
    [-611.8, 1771.8, 473.2], [-610.2, 1793.1, 490.9], [-608.9, 1815, 510.4],
    [-608, 1837, 531.4], [-607.1, 1858.5, 553.4], [-606.3, 1879.1, 576],
    [-605.4, 1898.5, 598.9], [-604.5, 1916.2, 621.3], [-603.6, 1932.1, 642.8],
    [-602.7, 1945.8, 662.7], [-601.9, 1957.2, 680.5], [-601.2, 1966.1, 695.5],
    [-600.7, 1972.4, 707.3], [-600.5, 1976, 715], [-600.5, 1976.6, 718.3],
    [-600.7, 1975.6, 719.1], [-600.9, 1974.3, 719.6], [-601, 1972.9, 719.9],
    [-601.2, 1971.4, 720], [-601.4, 1969.7, 719.8], [-601.5, 1967.9, 719.4],
    [-601.6, 1966.1, 718.8], [-601.8, 1964.1, 717.9], [-601.9, 1962.2, 716.8],
    [-602.1, 1960.2, 715.4], [-602.2, 1958.3, 713.8], [-602.4, 1956.4, 711.9],
    [-602.6, 1954.6, 709.8], [-603.3, 1951.3, 704.8], [-604.9, 1945.1, 694.7]
]
// Approach on the thumb side so the growing shoot passes above the cuff.
// Tangents in the moving palm plane, every four pictures from 48 to 136.
const orchardThumb: readonly OrchardPoint[] = [
    [199, 186, 56], [198, 186, 58], [197, 185, 62], [197, 184, 66],
    [198, 183, 65], [200, 183, 61], [203, 182, 54], [204, 182, 47],
    [191, 197, 40], [150, 232, 31], [82, 264, 25], [-3, 277, 24],
    [-85, 263, 27], [-148, 233, 32], [-184, 204, 45], [-192, 189, 68],
    [-193, 175, 95], [-188, 165, 120], [-178, 160, 141], [-166, 163, 152],
    [-147, 179, 152], [-139, 198, 136], [-137, 197, 141]
]

// Centreline of the tapering sprig, modelled on the open curve.
// Withdrawal uncurls its elbow without sweeping across the wrist.
function orchardTwig(end: OrchardPoint, rise: number, open: number, age = 0): OrchardPoint[] {
    const a: OrchardPoint = [-738,1222,-179]
    const b: OrchardPoint = [-991-73*rise,889+165*rise,53+48*open]
    const u = Math.max(0, Math.min(22, (age-48)*.25)), i = Math.min(21, Math.floor(u))
    const turn = orchardMix(orchardThumb[i], orchardThumb[i+1], u-i)
    const curl = open*(1-orchardEase(age, 124, 141))
    const c = orchardMix([end[0]-221+102*rise,end[1]+54-147*rise,end[2]-150],
                         [end[0]+turn[0],end[1]+turn[1],end[2]+turn[2]],curl)
    const arc: OrchardPoint[] = []
    for (let i=0; i<=8; i++) {
        const t = i*.125
        const base = orchardMix(b, c, t)
        const left = orchardMix(orchardMix(a, b, t), base, t)
        const right = orchardMix(base, orchardMix(c, end, t), t)
        arc.push(orchardMix(left, right, t))
    }
    return arc
}

function briarKnot(w: World, act: 'cut' | 'crown' | null, age: number) {
    // All poses are absolute. Skipping and seeking have the same endpoints.
    if (!act && !w.value('briar_knot_active')) return
    w.set('briar_knot_active', act ? 1 : 0)
    const cut = act === 'cut' ? Math.min(204, age) : 0
    const bloom = act === 'crown' ? Math.min(204, age) : 0
    const spread = orchardEase(cut, 109, 124)
    const settle = spread * (1 - orchardEase(cut, 122, 147))
    const snap = 1 - Math.pow(1 - orchardEase(cut, 108.85, 114), 3)
    const open = orchardEase(bloom, 25, 52)
    const lift = orchardEase(bloom, 90, 130)
    const bud = orchardEase(bloom, 121, 160)
    const joints: OrchardJoint[] = []
    function place(k: number, p: OrchardPoint, q: OrchardTurn): void {
        joints[k] = {p, q}
        const b = w.body(35500 + k)
        if (!b) return
        b.place(orchardAt[0]+p[0]*.001, orchardAt[1]+p[1]*.001, orchardAt[2]+p[2]*.001)
        b.turn(q[0], q[1], q[2], q[3])
    }
    function follow(k: number, at: OrchardPoint): OrchardPoint {
        const a = joints[k], q = a.q
        const p = orchardDiff(at, orchardRest[k])
        const tx = 2*(q[1]*p[2]-q[2]*p[1])
        const ty = 2*(q[2]*p[0]-q[0]*p[2])
        const tz = 2*(q[0]*p[1]-q[1]*p[0])
        return [
            a.p[0]+p[0]+q[3]*tx+q[1]*tz-q[2]*ty,
            a.p[1]+p[1]+q[3]*ty+q[2]*tx-q[0]*tz,
            a.p[2]+p[2]+q[3]*tz+q[0]*ty-q[1]*tx
        ]
    }
    for (let side=0; side<2; side++) {
        const sign = 2*side-1, pivot = side+1, arm = side+3, end = side+5
        const a = -sign*(.056*spread + .016*settle - .009*bud)
        place(pivot, orchardRest[pivot], [0, 0, Math.sin(a), Math.cos(a)])

        // The metal jaws are bound to living wood. Their inner ends spring
        // apart at the stroke. Fibres nearer the roots yield more slowly.
        const b = -sign*(.136*snap-.061*spread-.011*bud+.019*settle)
        const c = sign*(.065*snap+.012*settle)
        const p = follow(pivot, orchardRest[arm])
        const q = orchardTwist([0, Math.sin(c), 0, Math.cos(c)], [0, 0, Math.sin(b), Math.cos(b)])
        place(arm, [p[0]+sign*(108*snap+45*settle),p[1]-26*spread,p[2]-48*spread], q)
        const r = follow(arm, orchardRest[end])
        const d = sign*(.57*orchardEase(cut, 111, 130) + .17*settle)
        place(end, r, orchardTwist(q,[0,0,Math.sin(d),Math.cos(d)]))
    }
    const grasp = orchardPalm[Math.max(0, Math.min(116, Math.round(bloom)-48))]
    const prise = orchardEase(bloom, 121, 143)
    const loose = orchardEase(bloom, 159, 192)
    const offer = orchardMix(orchardRest[16],grasp,open)
    const over = Math.sin(open*Math.PI)
    offer[0] += 147*over
    offer[1] += 142*over
    const tip = orchardMix(offer, [-761,1516,157], prise)
    tip[0] -= 118*Math.sin(prise*Math.PI)
    tip[1] += 102*Math.sin(prise*Math.PI)
    tip[2] += 74*Math.sin(prise*Math.PI)
    const stem = orchardTwig(tip, lift, open, bloom)
    for (let k=0; k<=8; k++) {
        const i = Math.max(0, k-1), j = Math.min(8, k+1)
        const p = orchardMix(follow(1, stem[k]), stem[k], open)
        const align = orchardArc(orchardDiff(orchardRest[j+7], orchardRest[i+7]),
                                 orchardDiff(stem[j], stem[i]))
        place(k+7, p, orchardTwist(open ? orchardStill : joints[1].q, align))
    }
    const held = open ? offer : follow(1, orchardRest[16])
    // The amber eye of the brow ornament receives the open flower.
    // Its position and normal follow Lien's side of the tree.
    const eye = follow(1, [-380.4,1989.4,108.1])
    const front = follow(1, [-350.2,1984.6,203.3])
    const seed = orchardMix(held, eye, loose)
    seed[1] += 205*Math.sin(loose*Math.PI)
    const upright: OrchardPoint = [11,77.9,61.8]
    const normal = orchardMix(upright, orchardDiff(front, eye), loose)
    place(16, seed, orchardArc(upright,normal))

    for (let i=0; i<orchardFlowers.length; i++) {
        const f = orchardFlowers[i], k = i+17
        const t = orchardEase(bloom, f[1], f[1]+27)
        const a = (.574+.071*Math.sin(i*17.37))*t + .072*Math.sin(t*Math.PI)
        const s = Math.sin(a)
        const q: OrchardTurn = [f[2]*s, f[3]*s, f[4]*s, Math.cos(a)]
        place(k, follow(f[0], orchardRest[k]), orchardTwist(joints[f[0]].q, q))
    }
    // Let the lamp move in the picture that places the bud. A body
    // lookup would still read the last committed picture.
    return {x:orchardAt[0]+seed[0]*.001,y:orchardAt[1]+seed[1]*.001,z:orchardAt[2]+seed[2]*.001}
}
