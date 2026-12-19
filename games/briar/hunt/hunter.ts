// Positions and clearances in metres from the same boxes as the duel.
// The first two coordinates of each row are x,z on the fighting floor.
interface BriarArcade {
    ids: number[]
    west: number
    east: number
    north: number
    south: number
    walls: [number,number,number,number][]
    points: [number,number][]
    costs: number[][]
}

interface BriarTrail {
    phase: number
    seen: number
    x: number
    z: number
    node: number
    until: number
    gaze: number
}

// The eyes may have a clear line around a corner long before there is
// room for the shoulders. Sweep a disc between two supported positions.
function briarPassage(ax: number,az: number,bx: number,bz: number,radius: number): boolean {
    const dx = bx-ax, dz = bz-az, width = radius*Math.sqrt(dx*dx+dz*dz)
    const minX = Math.min(ax,bx)-radius, minZ = Math.min(az,bz)-radius
    const maxX = Math.max(ax,bx)+radius, maxZ = Math.max(az,bz)+radius
    for (const [x,z,rx,rz] of briarArcade.walls) {
        if (minX>=x+rx || maxX<=x-rx || minZ>=z+rz || maxZ<=z-rz) continue
        if (Math.abs(dx*(z-az)-dz*(x-ax)) >= Math.abs(dx)*rz+Math.abs(dz)*rx+width) continue
        // At a pier a shoulder may already touch the stone. A path
        // heading out from that face must still be free to leave it.
        const nx = ax-motionClamp(ax,x-rx,x+rx), nz = az-motionClamp(az,z-rz,z+rz)
        if (nx*dx+nz*dz >= 0) continue
        const ex = bx-motionClamp(bx,x-rx,x+rx), ez = bz-motionClamp(bz,z-rz,z+rz)
        if (ex*dx+ez*dz <= 0) continue
        return false
    }
    return true
}

function briarCorner(w: World,f: CombatView,goal: Vec3,m: BriarTrail): Vec3 {
    const {points,costs} = briarArcade
    const a = f.position, b = goal
    const radius = f.actor.radius
    const prev = m.node-1
    const point = (index: number) => motionVec(points[index][0],a.y,points[index][1])
    if (prev>=0 && w.tick<m.until && motionLength(motionSub(point(prev),a))>.246)
        return point(prev)
    const open: number[] = [], exits: number[] = []
    const starts: number[] = [], tails: number[] = []
    for (let i=0;i<points.length;++i) {
        const [x,z] = points[i]
        if (briarPassage(a.x,a.z,x,z,radius)) {
            const length = Math.hypot(a.x-x,a.z-z)
            if (length>.187) {
                open.push(i)
                starts[i] = length-(i===prev ? .118 : 0)
            }
        }
        if (briarPassage(b.x,b.z,x,z,radius)) {
            exits.push(i)
            tails[i] = Math.hypot(b.x-x,b.z-z)
        }
    }
    let choice = -1, best = Infinity
    for (const i of open) for (const j of exits) {
        const length = starts[i]+costs[i][j]+tails[j]
        if (length < best) {
            best = length
            choice = i
        }
    }
    m.node = choice+1
    m.until = w.tick+13
    return choice>=0 ? point(choice) : goal
}

// Keep a circling step tangent to a jamb or pillar. The committed
// displacement of a swing or dodge still belongs to combatStep.
function briarSidestep(f: CombatView,intent: CombatIntent): CombatIntent {
    if (intent.action || !intent.move) return intent
    const a = f.position
    let move = intent.move
    for (const [x,z,rx,rz] of briarArcade.walls) {
        if (Math.abs(a.x-x)>rx+1.3 || Math.abs(a.z-z)>rz+1.3) continue
        const dx = a.x-motionClamp(a.x,x-rx,x+rx), dz = a.z-motionClamp(a.z,z-rz,z+rz)
        const distance = Math.sqrt(dx*dx+dz*dz)
        if (distance<.001) continue
        const inward = -(move.x*dx+move.z*dz)/distance
        const budget = Math.max(0,distance-f.actor.radius-.134)/.79
        if (inward>budget) move = motionAlong(move,motionVec(dx,0,dz),(inward-budget)/distance)
    }
    return {...intent,move}
}

function briarPursuit(w: World,f: CombatView,all: readonly CombatView[],kind: BriarKind,
                      m: BriarTrail): CombatIntent {
    const p = all[0], a = f.position, b = p.position, home = f.actor.spawn
    const reach = motionLength(motionSub(a,b))
    const local = motionLength(motionSub(b,home))
    const tracking = m.phase===1 || m.phase===2
    const radius = f.actor.radius
    const bounds = briarArcade
    const near = reach <= (tracking ? 7.92 : 6.36) && Math.abs(b.y-home.y)<.64 &&
        b.x >= bounds.west && b.x <= bounds.east && b.z>=bounds.north && b.z<=bounds.south &&
        (local < (tracking ? 12.31 : 11.46) || reach < 2.43)
    const head = motionVec(0,1.31)
    if (near && !w.raycast(motionAdd(a,head),motionAdd(b,head))) {
        m.phase = 1
        m.seen = w.tick+1
        m.x = b.x
        m.z = b.z
    } else if (tracking) m.phase = 2
    else if (!m.phase) return {}

    // Stay on the last line of aim during an occluded windup. Only
    // fresh sight can authorize another attack.
    const age = w.tick+1-m.seen
    const seen = motionVec(m.x,home.y,m.z)
    // Let a shoulder finish rounding the turn. Otherwise a single tick
    // of open space can hand control to an ally's sidestep into the pier.
    const release = m.node ? .188 : 0
    const clear = m.phase===1 && briarPassage(a.x,a.z,b.x,b.z,radius+release)
    // A turn adjusts footwork. Keep the fighter's tactical clock and
    // claim alive while he can still see the Grafter across a jamb.
    const decision = m.phase===1 && reach<=6.36 ? briarEnemy(w,f,kind,p,all) : undefined
    if (decision && (clear || decision.action || f.move || f.stagger || f.freeze)) {
        m.node = 0
        return briarSidestep(f,decision)
    }
    if (f.move || f.stagger || f.freeze) return {aim:seen}

    if (m.phase===2 && (age>174 || motionLength(motionSub(a,seen))<.32)) {
        m.phase = 3
        m.until = w.tick+57
        m.node = 0
        m.gaze = f.yaw
    }
    if (m.phase===3) {
        if (w.tick<m.until) {
            const t = 57-(m.until-w.tick)
            const yaw = m.gaze+.82*motionSmooth(t,0,17)-1.51*motionSmooth(t,22,49)
            return {aim:motionAdd(a,motionVec(Math.sin(yaw),0,-Math.cos(yaw)))}
        }
        m.phase = 4
    }

    const returning = m.phase===4
    const goal = returning ? home : seen
    const distance = motionLength(motionSub(a,goal))
    if (returning && distance<.105) {
        m.node = 0
        const yaw = f.actor.yaw
        if (Math.cos(f.yaw-yaw)>.999) m.phase = 0
        return {aim:motionAdd(a,motionVec(Math.sin(yaw),0,-Math.cos(yaw)))}
    }
    const straight = m.phase===1 ? clear : briarPassage(a.x,a.z,goal.x,goal.z,radius+release)
    if (straight) m.node = 0
    const next = straight ? goal : briarCorner(w,f,goal,m)
    const step = motionSub(next,a)
    const length = motionLength(step)
    const pace = returning ? .57 : m.phase===2 ? .91-.38*motionSmooth(age,19,88) : .955
    const stride = m.node ? .555+.445*motionSmooth(length,.21,1.14) : distance*1.14
    const aim = returning || age>13 ? next : seen
    return {aim,move:motionMul(motionUnit(step),Math.min(pace,stride))}
}

// Keep a returning guard in the roster until he settles at his post.
function briarSearching(w: World,id: number): boolean {
    return briarArcade.ids.includes(id) && w.value("hunt"+id+"_phase")!==0
}

function briarHunt(w: World,f: CombatView,all: readonly CombatView[],kind: BriarKind): CombatIntent | undefined {
    if (!briarArcade.ids.includes(f.actor.id)) return
    const base = "hunt"+f.actor.id+"_"
    const before: BriarTrail = {
        phase:w.value(base+"phase"), seen:w.value(base+"seen"), x:w.value(base+"x"),
        z:w.value(base+"z"), node:w.value(base+"node"), until:w.value(base+"until"),
        gaze:w.value(base+"gaze")
    }
    const m = f.fresh || f.clock<=1 && before.seen!==w.tick ?
        {phase:0, seen:0, x:0, z:0, node:0, until:0, gaze:0} : {...before}
    const intent = briarPursuit(w,f,all,kind,m)
    for (const k of Object.keys(m) as (keyof BriarTrail)[])
        if (m[k]!==before[k]) w.set(base+k,m[k])
    return intent
}
