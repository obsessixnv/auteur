// The Sable Orchard. All distances on the weapons are in actual metres.
// The suits share 18 humanoid sockets. Each has its own reach.
type BriarKind = "grafter" | "warden" | "cutter" | "sealer" | "regent"

// Zero-based action ages, for the visible fruit and the health update.
const briarHealing = {draw:14, consume:46, end:76}

interface BriarStrike {
    // At 60 Hz. The first active interval begins at the release pose.
    id: number
    timing: [windup: number, active: number, recovery: number]
    cost: number
    track: number
    travel: number | [picture: number, metres: number][]
    // Attackers aim from this range. Only the moving edge can hurt anyone.
    reach: number
    hit?: [health: number, poise: number, guard: number, impulse: number,
           stagger: number, hold: number, mass: number]
    cancel?: {after: number, into: number[]}
    parry?: number
    action?: boolean
    ram?: boolean
    pommel?: boolean
}
interface BriarRole {
    height: number
    radius: number
    mass: number
    health: number
    stamina: number
    poise: number
    speed: number
    turn: number
    acceleration: number
    braking: number
    staminaRegen: number
    staminaDelay: number
    poiseRegen: number
    poiseDelay: number
    blade: [x: number, y: number][]
    steel: number
    moves: BriarStrike[]
}

const briarCast: Record<BriarKind,BriarRole> = {
    grafter: {
        height: 1.84, radius: .349, mass: 87, health: 100, stamina: 100, poise: 43,
        speed: 4.8, turn: 8.6, acceleration: 25, braking: 41,
        staminaRegen: 32, staminaDelay: 14, poiseRegen: 31, poiseDelay: 58,
        blade: [[.025,.17], [0,1.14]], steel: .018,
        moves: [
            {id: 1, timing: [11,11,19], cost: 13, track: .65, travel: .22, reach: 1.8,
             hit: [24,22,22,88,18,3,.84], cancel: {after: 3, into: [2,3,4,5,6]}},
            {id: 2, timing: [10,12,20], cost: 15, track: .64, travel: .19, reach: 1.8,
             hit: [27,25,26,100,21,3,.91], cancel: {after: 4, into: [1,3,4,5,6]}},
            {id: 3, timing: [27,15,29], cost: 31, track: .39, travel: .56, reach: 2.2,
             hit: [47,58,66,182,32,6,1.6], cancel: {after: 18, into: [1,5,6]}},
            {id: 4, timing: [16,12,22], cost: 20, track: .54, travel: [[0,0],[12,-.06],[25,.65]], reach: 2.45,
             hit: [32,29,30,125,24,4,1.1], cancel: {after: 10, into: [1,2,5,6]}},
            {id: 5, timing: [3,13,16], cost: 19, track: 0, travel: 1.62, reach: 0,
             cancel: {after: 5, into: [1,3,4,6]}},
            {id: 6, timing: [3,11,18], cost: 10, track: .84, travel: .07, reach: 0,
             parry: 52, cancel: {after: 1, into: [1,3,4,5]}},
            {id: 7, timing: [40,12,24], cost: 0, track: 0, travel: 0, reach: 0,
             action: true},
            {id: 8, timing: [12,27,19], cost: 0, track: 0, travel: 0, reach: 0,
             action: true}
        ]
    },
    warden: {
        height: 1.92, radius: .516, mass: 118, health: 108, stamina: 88, poise: 56,
        speed: 2.45, turn: 4.45, acceleration: 14, braking: 24,
        staminaRegen: 27, staminaDelay: 22, poiseRegen: 30, poiseDelay: 66,
        blade: [[.025,.16], [0,.87]], steel: .022,
        moves: [
            {id: 1, timing: [32,14,28], cost: 16, track: .55, travel: .37, reach: 1.7,
             hit: [23,26,30,102,24,4,1.2]},
            {id: 2, timing: [20,11,25], cost: 15, track: .42, travel: [[0,0],[17,-.04],[29,.32]], reach: 1.2, ram: true,
             hit: [15,44,45,208,24,4,4.6], cancel: {after: 11, into: [1,3]}},
            {id: 3, timing: [36,14,32], cost: 24, track: .49, travel: [[0,0],[32,-.06],[47,.66]], reach: 2.2,
             hit: [29,29,34,143,27,5,1.44]}
        ]
    },
    cutter: {
        height: 1.77, radius: .319, mass: 68, health: 70, stamina: 90, poise: 32,
        speed: 3.8, turn: 6.42, acceleration: 23, braking: 34,
        staminaRegen: 32, staminaDelay: 16, poiseRegen: 24, poiseDelay: 54,
        blade: [[.15,.45], [.22,.61], [.18,.76], [0,.79]], steel: .03,
        moves: [
            {id: 1, timing: [22,12,23], cost: 16, track: .49, travel: .49, reach: 1.95,
             hit: [16,19,18,81,18,3,1.1], cancel: {after: 4, into: [2,5]}},
            {id: 2, timing: [14,12,25], cost: 17, track: .56, travel: .29, reach: 1.5,
             hit: [17,25,22,88,22,3,1.12], cancel: {after: 14, into: [5]}},
            {id: 3, timing: [32,15,32], cost: 26, track: .31, reach: 2.3,
             travel: [[0,0],[14,-.12],[41,1.02]],
             hit: [24,38,34,122,26,5,1.42]},
            {id: 4, timing: [19,13,28], cost: 13, track: .56, reach: 1.08,
             travel: [[0,0],[17,-.066],[31,.104]], hit: [14,27,19,97,19,3,1.14]},
            {id: 5, timing: [4,12,18], cost: 16, track: 0, travel: 1.25, reach: 0,
             cancel: {after: 9, into: [1,3]}}
        ]
    },
    sealer: {
        height: 1.72, radius: .325, mass: 67, health: 74, stamina: 91, poise: 34,
        speed: 2.98, turn: 4.18, acceleration: 14.5, braking: 18,
        staminaRegen: 26, staminaDelay: 18, poiseRegen: 27, poiseDelay: 57,
        blade: [[-.136,1.505],[-.098,1.326],[.06,1.313],[.195,1.227],
                [.186,1.426],[.129,1.559],[0,1.72]], steel: .025,
        moves: [
            {id: 1, timing: [37,18,33], cost: 22, track: .41, travel: .31, reach: 2.32,
             hit: [21,25,26,118,22,4,1.49]},
            {id: 2, timing: [30,14,34], cost: 17, track: .55, reach: 2.74,
             travel: [[0,0],[22,-.13],[39,.62]], hit: [19,26,21,111,19,4,1.23]},
            {id: 3, timing: [66,1,44], cost: 18, track: .72, travel: 0, reach: 8.86,
             action: true},
            {id: 4, timing: [18,13,31], cost: 14, track: .37, reach: .96, pommel: true,
             travel: [[0,0],[16,-.06],[26,.18],[56,-.27]], hit: [11,21,26,171,17,3,1.58]}
        ]
    },
    regent: {
        height: 2.45, radius: .475, mass: 171, health: 345, stamina: 145, poise: 97,
        speed: 2.6, turn: 3.96, acceleration: 16, braking: 27,
        staminaRegen: 39, staminaDelay: 12, poiseRegen: 36, poiseDelay: 82,
        blade: [[.07,.84], [.16,1.17], [.42,1.34], [.71,1.26], [.86,1.07]], steel: .041,
        moves: [
            {id: 1, timing: [40,19,35], cost: 24, track: .46, travel: .46, reach: 2.5,
             hit: [26,35,38,176,27,5,2.52], cancel: {after: 10, into: [3]}},
            {id: 2, timing: [56,19,47], cost: 33, track: .41, travel: .568, reach: 2.9,
             hit: [38,54,67,228,32,7,3.8]},
            {id: 3, timing: [24,17,31], cost: 17, track: .48, travel: .31, reach: 2.35,
             hit: [21,26,29,154,22,4,2.1]},
            {id: 4, timing: [70,22,49], cost: 41, track: .2, reach: 3.2,
             travel: [[0,0],[22,-.62],[50,-.62],[82,.673],[105,.59]],
             hit: [41,58,72,254,36,7,3.45]},
            {id: 5, timing: [7,14,23], cost: 19, track: 0, travel: 1.43, reach: 0},
            {id: 6, timing: [23,13,34], cost: 18, track: .53, reach: 1.41, pommel: true,
             travel: [[0,0],[18,-.045],[36,.33]], hit: [19,46,41,284,28,5,4.2]},
            {id: 7, timing: [28,18,36], cost: 18, track: .36, reach: 1.42,
             travel: [[0,0],[22,-.064],[38,.116],[66,-1.37]], hit: [22,24,28,133,21,4,1.51]},
            {id: 8, timing: [75,18,40], cost: 26, track: .35, reach: 2.98,
             travel: [[0,0],[21,-.087],[39,-.087],[54,.062],[63,-.098],[88,.99]],
             hit: [29,35,38,151,23,4,1.77]},
            {id: 9, timing: [23,14,24], cost: 0, track: .24, reach: 0, action: true,
             travel: [[0,0],[11,-.347],[33,-.77],[57,-1.24]]}
        ]
    }
}

function briarReach(kind: BriarKind, id: number): number {
    return briarCast[kind].moves.find(m => m.id === id)?.reach ?? 0
}

function briarSecondGrip(kind: BriarKind): number {
    return kind === "regent" ? -.38 : kind === "sealer" ? .41 : 0
}

// The same local contour supplies the moving hit volumes, grip clearance
// and the resting steel. A graft belongs to this particular actor.
type BriarLoadout = CombatActor & {blade?: BriarRole["blade"]}

function briarBlade(kind: BriarKind, actor?: BriarLoadout) {
    return actor?.blade ?? briarCast[kind].blade
}

function briarEdge(kind: BriarKind, actor?: BriarLoadout): Vec3 {
    const arc = briarBlade(kind,actor)
    const [x,y] = arc[arc.length-1]
    return motionVec(x,y)
}

function briarEnraged(f: CombatView): boolean {
    return f.actor.height === briarCast.regent.height && f.health * 2 <= f.actor.health
}

function briarTravel(take: BriarStrike, length: number): MotionTravel {
    const path = take.travel
    if (typeof path === "number") return {advance: path}
    const travel: number[] = []
    let j = 0
    for (let t = 0; t <= length; ++t) {
        while (j+2 < path.length && t > path[j+1][0]) ++j
        const a = path[j], b = path[j+1]
        travel.push(motionMix(a[1],b[1],motionSmooth(t,a[0],b[0])))
    }
    return {travel}
}

function briarPavise(base: number): CombatZone[] {
    const result: CombatZone[] = []
    for (let i = -3; i <= 3; ++i) {
        const x = i * .099, z = -.094 + .004*i*i
        result.push({body: base + humanoidSlots.guard, name: "pavise", material: "metal",
                     a: motionVec(x,-.51 + Math.abs(x)*.63,z),
                     b: motionVec(x,.52 - Math.abs(x)*.19,z), radius: .06})
    }
    return result
}

function briarMove(kind: BriarKind, base: number, take: BriarStrike, blade: BriarRole["blade"]): CombatMove {
    const [windup,active,recovery] = take.timing
    const timing: CombatTiming = {id: take.id, windup, active, recovery, cost: take.cost,
        tracking: take.track, cancel: take.cancel, ...briarTravel(take,windup+active+recovery)}
    if (take.parry) return {...timing, kind: "parry", stagger: take.parry}
    if (take.action) return {...timing, kind: "action"}
    if (!take.hit) return {...timing, kind: "evade"}
    const [damage,poise,guardCost,impulse,stagger,stop,effectiveMass] = take.hit
    const steel = briarCast[kind].steel
    const edges: CombatVolume[] = take.ram ? briarPavise(base) : []
    if (take.pommel && kind === "sealer") {
        // The socket ring is open in the middle. Follow the outer bow.
        const arc = [[-.07,-.165],[-.052,-.224],[0,-.25],[.052,-.224],[.07,-.165]]
        for (let i=1;i<arc.length;++i) edges.push({
            body:base + humanoidSlots.weapon,name:"ring",radius:.016,
            a:motionVec(...arc[i-1]),b:motionVec(...arc[i])})
    } else if (take.pommel) edges.push({body:base + humanoidSlots.weapon,name:"pommel",radius:.069,
                                       a:motionVec(0,-.619),b:motionVec(0,-.631)})
    if (!take.ram && !take.pommel) for (let i = 1; i < blade.length; ++i) {
        edges.push({body: base + humanoidSlots.weapon, name: "edge" + i, radius: steel,
                    a: motionVec(...blade[i-1]), b: motionVec(...blade[i])})
    }
    return {...timing, kind: "strike", damage, poise, guardCost, impulse,
            stagger, stop, effectiveMass, edges}
}

function briarTargets(kind: BriarKind, base: number): CombatZone[] {
    const s = briarCast[kind].height / humanoidBlock.height
    const result: CombatZone[] = []
    function add(slot: number, name: string, a: Vec3, b: Vec3, radius: number,
                 material: string, damageScale = 1) {
        result.push({body: base + slot, name, a: motionMul(a,s), b: motionMul(b,s),
                     radius: radius*s, material, damageScale})
    }
    const shell = kind === "cutter" || kind === "sealer" ? "leather" : "metal"
    add(3,"helm",motionVec(0,-.035,-.028),motionVec(0,.061,-.028),.132,shell,1.15)
    add(2,"breast",motionVec(-.092,.024),motionVec(.092,.024),.16,shell)
    add(1,"waist",motionVec(0,-.092),motionVec(0,.133),.164,"leather")
    for (const left of [true,false]) {
        const side = left ? "left " : "right "
        add(left ? 4 : 7,side+"pauldron",motionVec(),motionVec(0,-.236),.092,shell)
        add(left ? 5 : 8,side+"vambrace",motionVec(0,.011),motionVec(0,-.316),.077,shell)
        add(left ? 10 : 13,side+"thigh",motionVec(0,-.015),motionVec(0,-.377),.104,"leather")
        add(left ? 11 : 14,side+"shin",motionVec(),motionVec(0,-.341),.078,shell)
    }
    return result
}

function briarActor(kind: BriarKind, id: number, spawn: Vec3, yaw: number, reach = 0): BriarLoadout {
    const body = briarCast[kind]
    const rank = kind === "grafter" ? motionClamp(Math.round(reach),0,2) : 0
    const [x,y] = body.blade[body.blade.length-1]
    const blade: BriarRole["blade"] = rank ?
        [...body.blade.slice(0,-1),[x,y+.158*rank]] : body.blade
    const guard = kind === "warden"
        ? {angle: 2.91, material: "metal", chip: 0, surfaces: briarPavise(id)}
        : kind === "grafter" ? {angle: 2.62, material: "metal", chip: .08} : undefined
    return {...body, blade, id, spawn, yaw, team: kind === "grafter" ? 1 : 2,
            hurt: briarTargets(kind,id), guard, moves: body.moves.map(m => briarMove(kind,id,m,blade))}
}
