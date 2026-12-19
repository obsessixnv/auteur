// Following camera · version 1 for Auteur API 2. +Y up, forward along -Z.
// Call followPlan before movement, then followCamera after the poses change.
interface FollowSubject {
    id: number
    /** Centre of the stance on the floor, in world metres. */
    position: Vec3
    height: number
    yaw?: number
    velocity?: Vec3
    alive?: boolean
}
interface FollowInput {
    /** Press once to acquire or release. Cycle left (-1) or right (+1). */
    toggle?: boolean
    cycle?: number
    /** Stick fractions or keys in [-1,1]. Positive turns right or looks down. */
    orbit?: number
    pitch?: number
    /** Additional relative mouse travel in radians, applied once. */
    yawDelta?: number
    pitchDelta?: number
    /** Press to ease back behind the subject. Reset cuts on a new spawn. */
    recenter?: boolean
    reset?: boolean
    /** A direct selection by ID. Zero releases. */
    lock?: number
}
interface FollowOptions {
    /** Preferred distance to the subject and vertical field of view. */
    distance?: number
    fov?: number
    aspect?: number
    /** Preferred free pitch at spawn and recenter, in radians. Positive looks down. */
    initialPitch?: number
    /** Preferred pitch under lock. Clearance and keeping both subjects in frame take priority. */
    lockPitch?: number
    /** In tight quarters let a deliberate turn bring the lens to the shoulder.
     * The default favours a full-length view with room for the player's feet. */
    framing?: "full" | "shoulder"
    /** Lateral angle in radians between the subject and free aim at full boom. */
    shoulderAngle?: number
    /** Acquisition range in metres and occlusion grace in ticks. */
    range?: number
    grace?: number
    /** Acquire another visible subject on loss of the current one. */
    autoSwitch?: boolean
    /** Actor bodies or explicitly transparent colliders to exclude from probes. */
    ignore?: readonly number[]
    /** Extra sight obstacles for the lens. Physical support stays independent. */
    occluder?: (a: Vec3, b: Vec3)=>{distance:number,normal:Vec3}|undefined
}
interface FollowPlan {
    view: number
    target: number
    visible: boolean
    /** Ground basis for this tick. */
    forward: Vec3
    right: Vec3
    yaw: number
    options: FollowOptions
    previous: FollowMemory
    state: FollowMemory
    fresh: boolean
}
interface FollowShot {
    eye: Vec3
    target: Vec3
    fov: number
    /** Stable target ID or zero. Visible means in frame and unobstructed. */
    lock: number
    visible: boolean
    /** The requested boom encountered a solid surface. */
    blocked: boolean
}

/** Structural adapter. The camera has no actor-controller dependency. */
function followSubject(f: {actor:{id:number; height:number}; position:Vec3;
                           velocity?:Vec3; yaw?:number; health?:number}): FollowSubject {
    return {id:f.actor.id, position:f.position, height:f.actor.height,
            velocity:f.velocity, yaw:f.yaw, alive:f.health === undefined || f.health > 0}
}

const followMemory = {
    player:0, lock:0, hidden:0, yaw:0, turn:0, pitch:0, tilt:0, recenter:0, heading:0,
    arm:0, azimuth:0, altitude:0, spin:0, swing:0, side:0, grade:0, level:0,
    floorx:0, floory:0, floorz:0, hold:0, blend:0
}
type FollowMemory = typeof followMemory
type FollowKey = keyof FollowMemory
function followPrefix(view: number): string { return "fc" + view + "_" }
function followDeclarations(views: readonly number[]): string {
    const lines: string[] = []
    for (const view of views) for (const key of Object.keys(followMemory))
        lines.push("value." + followPrefix(view) + key + " 0")
    return lines.join("\n") + "\n"
}
function followLoad(w: World, view: number): FollowMemory {
    const prefix = followPrefix(view), state = {...followMemory}
    for (const key of Object.keys(state) as FollowKey[]) state[key] = w.value(prefix + key)
    return state
}
function followSave(w: World, plan: FollowPlan, next: FollowMemory): void {
    const prefix = followPrefix(plan.view)
    for (const key of Object.keys(next) as FollowKey[])
        if (next[key] !== plan.previous[key]) w.set(prefix + key,next[key])
}
function followVec(x=0,y=0,z=0): Vec3 { return {x,y,z} }
function followSub(a: Vec3, b: Vec3): Vec3 { return followVec(a.x-b.x,a.y-b.y,a.z-b.z) }
function followOffset(a: Vec3, b: Vec3, k: number): Vec3 {
    return followVec(a.x+b.x*k,a.y+b.y*k,a.z+b.z*k)
}
function followDot(a: Vec3, b: Vec3): number { return a.x*b.x+a.y*b.y+a.z*b.z }
function followSize(v: Vec3): number { return Math.sqrt(followDot(v,v)) }
function followUnit(v: Vec3): Vec3 {
    const n = followSize(v)
    return n > 1e-8 ? followVec(v.x/n,v.y/n,v.z/n) : followVec(0,0,-1)
}
function followClamp(v: number, lo=0, hi=1): number {
    return v < lo ? lo : v > hi ? hi : v
}
function followMix(a: number, b: number, t: number): number { return a + (b-a)*t }
function followAngle(a: number): number { return Math.atan2(Math.sin(a),Math.cos(a)) }
function followAxis(yaw: number, pitch=0): Vec3 {
    const c = Math.cos(pitch)
    return followVec(Math.sin(yaw)*c,-Math.sin(pitch),-Math.cos(yaw)*c)
}
function followRight(yaw: number): Vec3 { return followVec(Math.cos(yaw),0,Math.sin(yaw)) }
function followYaw(a: Vec3, b: Vec3, fallback=0): number {
    const x = b.x-a.x, z = a.z-b.z
    return x*x+z*z > 1e-8 ? Math.atan2(x,z) : fallback
}
function followAt(s: FollowSubject, fraction: number): Vec3 {
    const p = s.position
    return followVec(p.x,p.y+fraction*s.height,p.z)
}
function followDistance(hero: FollowSubject, opt: FollowOptions): number {
    return opt.distance ?? followClamp(3.47*Math.sqrt(hero.height/1.82),2.6,5.2)
}
const followPivot=.62
const followMinPitch=-.31
const followMaxPitch=1.046
const followWideFov=76
function followFreePitch(hero: FollowSubject, opt: FollowOptions): number {
    if (opt.initialPitch===undefined) return .267
    // At spawn there are no rays yet. Leave a tenth of the standing height
    // below the eye even with a long arm and an upward request.
    const floor=(.1-followPivot)*hero.height/followDistance(hero,opt)
    return Math.max(opt.initialPitch,Math.asin(Math.max(-1,floor)))
}
function followValidPitch(angle: number | undefined): boolean {
    return angle===undefined || Number.isFinite(angle) && angle>=followMinPitch && angle<=followMaxPitch
}
function followValidate(hero: FollowSubject, others: readonly FollowSubject[], opt: FollowOptions): void {
    const seen = new Set<number>()
    for (const s of [hero,...others]) {
        if (seen.has(s.id) || !Number.isSafeInteger(s.id) || s.id<=0 ||
            !Number.isFinite(s.height) || s.height<=0 || !Number.isFinite(followSize(s.position)) ||
            !Number.isFinite(s.yaw ?? 0) || s.velocity && !Number.isFinite(followSize(s.velocity)))
            throw Error("Invalid or repeated camera subject " + s.id)
        seen.add(s.id)
    }
    const distance = followDistance(hero,opt), fov = opt.fov ?? 45
    if (!(distance>0 && Number.isFinite(distance) && fov>=20 && fov<=85 &&
          (opt.aspect ?? 1)>0 && Number.isFinite(opt.aspect ?? 1) &&
          (opt.range ?? 1)>0 && Number.isFinite(opt.range ?? 1) &&
          Number.isFinite(opt.shoulderAngle ?? 0) && (opt.shoulderAngle ?? 0)>=-.42 &&
          (opt.shoulderAngle ?? 0)<=.42 && followValidPitch(opt.initialPitch) && followValidPitch(opt.lockPitch) &&
          Number.isSafeInteger(opt.grace ?? 0) && (opt.grace ?? 0)>=0 &&
          (opt.framing===undefined || opt.framing==="full" || opt.framing==="shoulder")))
        throw Error("Invalid camera options")
}
function followCast(w: World, a: Vec3, b: Vec3, opt: FollowOptions) {
    const d = followSub(a,b)
    if (followDot(d,d)<=1e-8) return undefined
    const body = w.raycast(a,b,opt.ignore)
    const art = opt.occluder?.(a,b)
    return art && (!body || art.distance<body.distance) ? art : body
}
function followClear(w: World, a: Vec3, s: FollowSubject, opt: FollowOptions): boolean {
    return !followCast(w,a,followAt(s,.64),opt) || !followCast(w,a,followAt(s,.91),opt)
}

/** The roster can arrive in any order. Keep a selected subject through
 * brief interruptions. Never acquire a new one through a solid wall. */
function followPlan(w: World, view: number, hero: FollowSubject, others: readonly FollowSubject[],
                    input: FollowInput = {}, options: FollowOptions = {}): FollowPlan {
    followValidate(hero,others,options)
    const camera = w.view(view)
    if (!camera) throw Error("Missing view " + view)
    const before = followLoad(w,view)
    const prior = followVec(before.floorx,before.floory,before.floorz)
    const fresh = !!input.reset || before.player !== hero.id || followSize(followSub(hero.position,prior)) > 6
    const facing = hero.yaw ?? followYaw(camera.position,camera.target)
    const m = fresh ? {...followMemory,player:hero.id,yaw:facing,side:1} : {...before}
    const was = m.lock
    const range = options.range ?? 12
    const eye = followAt(hero,.71)
    const look = fresh ? facing : followYaw(camera.position,camera.target,facing)
    const candidates = others.filter(s=>s.alive !== false).map(s => ({
        id:s.id, subject:s, distance:followSize(followSub(s.position,hero.position)),
        yaw:followYaw(hero.position,s.position,look)
    }))
    const active = candidates.find(c => c.id===was && c.distance <= range*1.22)
    const seen = !!active && followClear(w,eye,active.subject,options)
    m.hidden = active && !seen ? m.hidden+1 : 0
    const lost = !!was && (!active || m.hidden > (options.grace ?? 18))
    if (lost) m.lock = 0

    const cycle = Math.sign(input.cycle ?? 0)
    const release = input.lock===0 || input.toggle && !!was && input.lock===undefined
    const select = !!input.lock || !!cycle || input.toggle && !was || lost && options.autoSwitch !== false
    if (release) m.lock=0
    else if (select) {
        const choices = candidates.filter(c => {
            if (c.distance>range || input.lock && input.lock!==c.id) return false
            if (cycle && c.id===was) return false
            const cone = Math.abs(followAngle(c.yaw-look))
            if (!input.lock && !cycle && cone>(c.distance<2.1 ? 1.88 : 1.27)) return false
            return followClear(w,eye,c.subject,options)
        })
        function score(c: typeof candidates[number]): number {
            if (cycle && active) {
                const d = cycle*followAngle(c.yaw-active.yaw)
                return (d<-.001 ? d+Math.PI*2 : d)+.002*c.distance
            }
            return Math.abs(followAngle(c.yaw-look)) + .61*c.distance/range
        }
        choices.sort((a,b)=>score(a)-score(b) || a.id-b.id)
        if (choices.length) m.lock=choices[0].id
    }
    if (was!==m.lock) {
        m.hidden=0
        m.turn=0
        m.recenter=0
        if (!m.lock) m.yaw=look
    }
    const target = candidates.find(c=>c.id===m.lock)
    if (target) {
        if (!was) {
            const delta = followAngle(target.yaw-look)
            if (Math.abs(delta)>.24) m.side = delta>0 ? 1 : -1
        }
        if (!m.hidden) m.yaw=target.yaw
        m.pitch*=.86
        m.tilt=m.turn=0
    } else {
        const turn = followClamp(input.orbit ?? 0,-1,1)
        const tilt = followClamp(input.pitch ?? 0,-1,1)
        const relative = input.yawDelta ?? 0
        if (input.recenter || input.toggle && !was && !m.lock) {
            m.recenter=1
            m.heading=facing
            m.turn=m.tilt=0
        }
        if (turn || tilt || relative || input.pitchDelta) m.recenter=0
        if (m.recenter) {
            const delta = followAngle(m.heading-m.yaw)
            m.yaw += followClamp(delta*.22,-.088,.088)
            m.pitch *= .8
            if (Math.abs(delta)<.002 && Math.abs(m.pitch)<.002) {
                m.yaw=m.heading
                m.pitch=m.recenter=0
            }
        } else {
            m.turn = followMix(m.turn,turn*.049,turn ? .34 : .48)
            m.tilt = followMix(m.tilt,tilt*.027,tilt ? .34 : .48)
            if (Math.abs(m.turn)<.00001) m.turn=0
            if (Math.abs(m.tilt)<.00001) m.tilt=0
            // A held stick must not keep accumulating turns behind a wall.
            // Bound queued travel while keeping small mouse corrections exact.
            if (turn && !fresh) m.yaw=look+followClamp(followAngle(m.yaw-look),-.47,.47)
            m.yaw += m.turn + relative
            m.pitch = followClamp(m.pitch + m.tilt + (input.pitchDelta ?? 0),-.492,.624)
        }
        m.yaw=followAngle(m.yaw)
    }
    // At a tight corner the lens can lag the boom request. Steer against
    // the visible corridor, with a small lead so turning and walking agree.
    const yaw = target || fresh ? m.yaw : look+followClamp(followAngle(m.yaw-look),-.102,.102)
    return {view,target:m.lock,visible:!!target && (!m.hidden || was!==m.lock),
            forward:followAxis(yaw),right:followRight(yaw),yaw,
            options,previous:before,state:m,fresh}
}

/** Convert a keyboard or stick wish to a world direction. Forward is
 * positive. Under lock, lateral input circles the selected subject. */
function followMove(plan: FollowPlan, right: number, forward: number): Vec3 {
    const scale=1/Math.max(1,Math.sqrt(right*right+forward*forward))
    return followOffset(followOffset(followVec(),plan.forward,forward*scale),plan.right,right*scale)
}

/** Project a point into the view. UV starts at its upper left corner. */
function followProject(shot: {eye: Vec3; target: Vec3; fov: number}, point: Vec3, aspect=16/9) {
    const d = followSub(point,shot.eye), f = followUnit(followSub(shot.target,shot.eye))
    const depth = followDot(d,f)
    if (depth < .1) return undefined
    const right = followRight(followYaw(shot.eye,shot.target))
    const up = followVec(-right.z*f.y,right.z*f.x-right.x*f.z,right.x*f.y)
    const span = 2*depth*Math.tan(shot.fov*Math.PI/360)
    const u = .5+followDot(d,right)/(span*aspect), v = .5-followDot(d,up)/span
    return {u,v,depth,inside:u>=0 && u<=1 && v>=0 && v<=1}
}

/** Clearance of a boom, with the last four probes covering the lens. */
function followRoom(w: World, pivot: Vec3, azimuth: number, altitude: number,
                    distance: number, options: FollowOptions, width=0): number {
    const forward=followAxis(azimuth,altitude)
    let room = distance
    function probe(from: Vec3, skin: number) {
        const hit = followCast(w,from,followOffset(from,forward,-distance),options)
        if (!hit) return
        const incidence = Math.max(.31,followDot(forward,hit.normal))
        room=Math.min(room,Math.max(0,hit.distance-skin/incidence))
    }
    probe(pivot,.142)
    if (width) {
        const right=followRight(azimuth), up=followAxis(azimuth,altitude-Math.PI/2)
        for (const sign of [-1,1]) {
            const edge=followOffset(pivot,right,sign*width)
            probe(followOffset(edge,up,.085),.075)
            probe(followOffset(edge,up,-.085),.075)
        }
    }
    return room
}

// A centre ray can miss a column covering the blade and half the target.
// Check the chest and both sides of the upper body, in screen order.
function followCover(w: World, eye: Vec3, s: FollowSubject, opt: FollowOptions) {
    if (!opt.occluder && opt.lockPitch===undefined) return 0
    const right=followRight(followYaw(eye,s.position))
    const chest=followAt(s,.695)
    let covered=0
    for (const x of [-.1914,0,.1914]) {
        const point=followOffset(chest,right,x*s.height)
        const hit=opt.lockPitch===undefined ? opt.occluder?.(eye,point) : followCast(w,eye,point,opt)
        if (hit) covered+=x ? .89 : 1.65
    }
    return covered
}

interface FollowBoom { yaw:number; altitude:number; room:number; score:number }
function followChoose(w: World, pivot: Vec3, predicted: Vec3, desired: number, rise: number,
                      radius: number, locked: FollowSubject | undefined, state: FollowMemory,
                      options: FollowOptions, width:number): FollowBoom {
    const advance = followSize(followSub(predicted,pivot)) > .025
    const close = options.framing==="shoulder"
    // At a blind turn the cost of retracting can outweigh every reachable
    // orbit. Relax it while a stick is turning or the lens lags an orbit
    // request. Limit the incentive to climb above beams to regain clearance.
    const lag = Math.abs(followAngle(desired-state.azimuth))
    // Keep a close view stable after releasing the stick. Otherwise the
    // arm extends over the player's head as soon as the turn rate decays.
    const hold = !locked && state.arm>0 ? followClamp((2.29-state.arm)/.94)*.78 : 0
    const demand = close ? Math.max(hold,followClamp(Math.abs(state.turn)*33+Math.max(0,lag-.17)*3)) : 0
    function candidate(yaw: number, altitude: number, wide=false): FollowBoom {
        const free = followRoom(w,pivot,yaw,altitude,radius,options,wide ? width : 0)
        const future = advance ? followRoom(w,predicted,yaw,altitude,radius,options) : free
        const room = Math.min(free,followMix(free,future,.63))
        const cost = radius-room
        const eye = followOffset(pivot,followAxis(yaw,altitude),-room)
        const blind = locked && !followClear(w,eye,locked,options)
        const deviation = Math.abs(followAngle(yaw-desired))
        const shift = Math.abs(followAngle(yaw-state.azimuth))
        const compression = locked ?
            (close ? .43*cost+.24*cost*cost : .62*cost+.67*cost*cost) :
            (.372*cost+.314*cost*cost)*(1-.83*demand)
        const orbit = locked ?
            (close ? 1.24*deviation+.4*deviation*deviation : .88*deviation) :
            deviation*(1.12+1.89*deviation)
        // A low view loses the vertical gap between the figures. Prefer a
        // side view over stacking them or climbing to regain a long boom.
        const angled = locked && options.lockPitch!==undefined
        const climb = angled ? 6 : 1.62+demand*.6
        const overlap = angled ? Math.max(0,.27-Math.abs(followAngle(followYaw(eye,locked.position)-yaw))) : 0
        const score = compression + orbit + shift*.29 + Math.abs(altitude-rise)*climb + overlap*16 +
                      (blind ? 3.8 : 0) + (locked ? followCover(w,eye,locked,options) : 0)
        return {yaw,altitude,room,score}
    }
    let best = candidate(desired,rise,true)
    if (best.room < radius-.031 || best.score>1.3) {
        const consider = (a: number,b: number) => {
            const c=candidate(a,b)
            if (c.score < best.score-.0001) best=c
        }
        // Re-use a useful prior shoulder at an arch. Turn under a lintel,
        // along either face of a wall or over a low obstacle as needed.
        consider(state.azimuth,state.altitude)
        consider(desired,.034)
        consider(desired,Math.min(1.04,rise+.409))
        consider(desired,close ? Math.min(.83,rise+.524) : 1.23)
        for (const side of [-1,1]) {
            consider(state.azimuth+side*.21,rise)
            consider(state.azimuth+side*.058,rise)
        }
        for (const angle of [.263,.571,.941,1.336,1.564])
            for (const side of [-state.side,state.side])
                consider(desired+angle*side,rise)
    }
    return best
}

// Bias both the boom and the look direction by the same angle. When the
// boom retracts, leave a lane beside the near shoulder for a distant subject.
function followShoulder(arm:number, options:FollowOptions):number {
    const offset=options.shoulderAngle ?? .157
    if (options.framing!=="shoulder") return offset
    const close=.525*followClamp(offset/.157,-1,1)
    return offset+(close-offset)*followClamp((2.77-arm)/1.63)
}

function followAim(hero: FollowSubject, lock: FollowSubject | undefined,
                   eye: Vec3, boom: number, options: FollowOptions, blend: number, previous?: View,
                   closing=0, companion?: FollowSubject, bias=1): FollowShot {
    const aspect = options.aspect ?? 16/9
    const base = options.fov ?? 45
    const heading=followYaw(eye,hero.position,hero.yaw)
    const gap = lock ? followAngle(followYaw(eye,lock.position,heading)-heading) : 0
    const gap2 = companion ? followAngle(followYaw(eye,companion.position,heading)-heading) : 0
    const center = .5*(Math.min(0,gap,gap2)+Math.max(0,gap,gap2))
    const offset = bias*followShoulder(followSize(followSub(eye,followAt(hero,followPivot))),options)
    const shift = followMix(offset,followClamp(center+.078*gap,-.61,.61),blend)
    let yaw=heading+shift
    if (previous) {
        const before=followYaw(previous.position,previous.target)
        const delta=followAngle(yaw-before)
        yaw=before+followClamp(.51*delta,-.061,.061)
        yaw=heading+followClamp(followAngle(yaw-heading),-.657,.657)
    }
    const axis=followAxis(yaw)
    function angles(s: FollowSubject) {
        const depth=Math.max(.08,followDot(followSub(s.position,eye),axis))
        return {low:Math.atan2(eye.y-s.position.y+.025,depth),
                high:Math.atan2(eye.y-s.position.y-s.height-.064,depth),depth}
    }
    const player=angles(hero), other=lock && angles(lock)
    let high=player.high, low=player.low
    let span=Math.abs(followAngle(yaw-heading))+.096
    function include(s: ReturnType<typeof angles>, angle: number, weight: number) {
        const influence=blend * weight * followClamp((s.depth-.68)/.97)
        high=followMix(high,Math.min(high,s.high),influence)
        low=followMix(low,Math.max(low,s.low),influence)
        const delta=Math.abs(followAngle(heading+angle-yaw))
        span=Math.max(span,Math.min(1.13,delta+.112)*influence)
    }
    if (other) include(other,gap,1)
    if (companion) include(angles(companion),gap2,.98)
    const vertical = Math.tan((low-high)*.5)/.802
    const lateral = Math.tan(span)/(aspect*.85)
    const need = 360/Math.PI*Math.atan(Math.max(vertical,lateral))
    const preview=closing ? 360/Math.PI*Math.atan(.612*hero.height/Math.max(1.29,closing)) : 0
    const preferred = Math.max(base,Math.min(followWideFov,Math.max(need,preview)))
    let fov=preferred
    if (previous) fov=previous.fov+followClamp((preferred-previous.fov)*.24,-.56,1.92)
    const safe=Math.atan(.81*Math.tan(fov*Math.PI/360))
    const midpoint=(low+high)*.5
    // Track the resolved arm as the stick moves or a wall changes its
    // elevation. Fit the group inside the lens before easing the sightline.
    const free=options.initialPitch===undefined ? Math.max(low-safe,midpoint-.128) : boom
    const locked=options.lockPitch===undefined ? midpoint-.021 : boom
    let pitch=followMix(free,locked,blend)
    if (lock && options.lockPitch!==undefined)
        pitch=followClamp(pitch,Math.min(midpoint,low-safe),Math.max(midpoint,high+safe))
    // Keep the near subject in the picture even when the ceiling prevents
    // the preferred elevation. The near boot takes priority on descent.
    if (previous) {
        const last=followUnit(followSub(previous.target,previous.position))
        const prior=Math.asin(followClamp(-last.y,-1,1))
        pitch=prior+followClamp((pitch-prior)*.34,-.041,.041)
    }
    const limit=Math.atan(.908*Math.tan(fov*Math.PI/360))
    const near=(player.high+player.low)*.5
    pitch=followClamp(pitch,Math.min(near,player.low-limit),Math.max(near,player.high+limit))
    const reach=other ? followMix(player.depth,other.depth,.47*blend) : player.depth
    let sight=followAxis(yaw,pitch)
    if (previous && (options.occluder || options.initialPitch!==undefined || lock && options.lockPitch!==undefined)) {
        // A quick evade can carry the pivot past a column. The near-body
        // constraint above can then exceed both spring rates in one step.
        const last=followUnit(followSub(previous.target,previous.position))
        const cos=followDot(last,sight)
        const step=.074
        if (cos<Math.cos(step)) {
            const lateral=followOffset(sight,last,-cos)
            const tangent=followSize(lateral)>1e-8 ? followUnit(lateral)
                : followRight(followYaw(previous.position,previous.target))
            sight=followOffset(followOffset(followVec(),last,Math.cos(step)),tangent,Math.sin(step))
        }
    }
    return {eye,target:followOffset(eye,sight,Math.max(1,reach)),fov,
            lock:lock?.id ?? 0, visible:false,blocked:false}
}

/** An unobstructed initial camera for world authors. The first fixed tick
 * also checks the actual colliders and accepts a reset or a lock request. */
function followStart(hero: FollowSubject, options: FollowOptions = {}): FollowShot {
    followValidate(hero,[],options)
    const pivot=followAt(hero,followPivot)
    const distance=followDistance(hero,options)
    const pitch=followFreePitch(hero,options)
    const axis=followAxis((hero.yaw ?? 0)-followShoulder(distance,options),pitch)
    return followAim(hero,undefined,followOffset(pivot,axis,-distance),pitch,options,0)
}

function followCamera(w: World, plan: FollowPlan, hero: FollowSubject,
                      others: readonly FollowSubject[]): FollowShot {
    const opt=plan.options, view=w.view(plan.view)!
    if (hero.id!==plan.state.player) throw Error("Follow plan and camera need the same subject")
    const m={...plan.state}, fresh=plan.fresh
    const lock=others.find(s=>s.id===plan.target && s.alive!==false)
    const target=lock && plan.visible ? lock : undefined
    const root=hero.position
    const velocity=hero.velocity ?? followVec()
    const speed=followSize(velocity)
    const forward=followAxis(m.yaw)
    const next=followOffset(root,forward,1.14)
    const floor=w.raycast(followOffset(next,followVec(0,1),.83),
                          followOffset(next,followVec(0,1),-1.08),opt.ignore)
    const slope=floor && floor.normal.y>.65 ? followClamp((floor.point.y-root.y)/1.14,-.48,.48) : 0
    m.grade=followMix(m.grade,slope,fresh ? 1 : .128)
    m.level=followMix(m.level,root.y,fresh ? 1 : .306)
    m.floorx=root.x; m.floory=root.y; m.floorz=root.z
    const pivot=followVec(root.x,m.level+hero.height*followPivot,root.z)
    const shift=followOffset(followVec(),velocity,Math.min(.198,.86/Math.max(.1,speed)))
    const predicted=followOffset(pivot,shift,1)
    m.blend=followMix(m.blend,target ? 1 : 0,fresh ? 1 : .216)
    if (m.blend<.0001) m.blend=0
    const gap=target ? followSize(followSub(target.position,root)) : 0
    const separation=followClamp(.22+Math.atan2(1.76,Math.max(.8,gap)),.355,1.288)
    const lead=target ? followYaw(root,target.position,m.yaw) : m.yaw
    // When the arm and aim diverge, a wide lens can sweep a corner
    // of the near plane into a wall beside the eye. Allow for the
    // full 0.1 m near distance and the widest compression field.
    let width=.138
    if (target && opt.lockPitch!==undefined) {
        const tangent=Math.tan(Math.max(followWideFov,opt.fov ?? 45)*Math.PI/360)
        width=Math.max(width,.1*Math.hypot(1,tangent,tangent*(opt.aspect ?? 16/9)))
    }
    // At acquisition prefer the side with room for both the approaching
    // and close views. Keep that choice when the room estimates fluctuate.
    if ((opt.occluder || opt.lockPitch!==undefined) && target && plan.previous.lock!==plan.target) {
        // A low lock can shorten the arm. Keep its current side when there
        // is already room to approach without crossing the player.
        const path=(s:number)=>followRoom(w,pivot,lead-s*separation,opt.lockPitch ?? .385,3,opt,width)
                  + .69*followRoom(w,pivot,lead-s*1.17,opt.lockPitch ?? .48,3,opt,width)
        const available=path(m.side)
        if ((opt.lockPitch===undefined || available<3) && path(-m.side)>available+.24)
            m.side=-m.side
    }
    // On a blind turn leave space on the side the player is turning
    // toward. A later lock can then settle without crossing the player.
    const swap=opt.occluder && opt.framing==="shoulder"
    if (swap && !target && m.arm<2.1 && Math.abs(m.turn)>.025) m.side=Math.sign(m.turn)
    const bias=swap ? m.side : 1
    const shoulder=bias*followShoulder(fresh ? followDistance(hero,opt) : m.arm,opt)
    let azimuth=lead-followMix(shoulder,m.side*separation,m.blend)
    let companion:FollowSubject|undefined
    let reach=0
    if (target) {
        // Keep the nearest other subject in the same picture. A change of
        // selection changes the aim bias but leaves their shared axis alone.
        let nearest=Math.min(opt.range ?? 12,Math.max(5.5,gap*1.35))
        for (const other of others) {
            if (other.id===target.id || other.alive===false) continue
            const d=followSize(followSub(other.position,root))
            if (d>nearest || d===nearest && companion && other.id>companion.id) continue
            if (!followClear(w,followAt(hero,.71),other,opt)) continue
            nearest=d
            companion=other
        }
        if (companion) {
            const delta=followAngle(followYaw(root,companion.position,lead)-lead)
            const spread=Math.abs(delta)
            const midpoint=lead+delta*.5
            let pair=midpoint
            // Around a pincer there are two useful sides. Stay on this one
            // when the opponents cross their opposite bearings.
            if (!fresh && spread>2.12 && Math.abs(followAngle(pair-m.azimuth))>1.82)
                pair+=Math.PI
            const narrow=followClamp((.83-spread)/.47)
            pair-=m.side*separation*narrow*narrow*(3-2*narrow)
            azimuth+=followAngle(pair-azimuth)*m.blend
            reach=followClamp((spread-.92)*.55)*m.blend
        }
    } else if (lock) azimuth=m.azimuth
    const distance=Math.max(followDistance(hero,opt)+reach,m.arm-.04)
    const free=followFreePitch(hero,opt)+m.pitch-.65*m.grade
    const held=(opt.lockPitch ?? .331+.233*followClamp((3.45-gap)/2.75))-.46*m.grade
    const altitude=followClamp(followMix(free,held,m.blend),followMinPitch,followMaxPitch)
    if (fresh) {m.azimuth=azimuth; m.altitude=altitude}
    const best=followChoose(w,pivot,predicted,azimuth,altitude,distance,target,m,opt,width)
    if (fresh) {
        m.azimuth=best.yaw
        m.altitude=best.altitude
    } else {
        const turn=followAngle(best.yaw-m.azimuth)
        const rise=best.altitude-m.altitude
        m.spin+=followClamp((followClamp(turn*.24,-.058,.058)-m.spin)*.42,-.012,.012)
        m.swing+=followClamp((followClamp(rise*.188,-.04,.04)-m.swing)*.48,-.008,.008)
        m.azimuth=followAngle(m.azimuth+m.spin)
        m.altitude+=m.swing
    }
    let room=followRoom(w,pivot,m.azimuth,m.altitude,distance,opt,width)
    const advance=followSize(shift)>.03
    const soon=advance ? followRoom(w,predicted,m.azimuth,m.altitude,distance,opt,width) : room
    const ahead=!fresh && Math.abs(m.spin)>.012 ?
        followRoom(w,pivot,m.azimuth+5*m.spin,m.altitude,distance,opt) : room
    const minimum=opt.framing==="shoulder" ? (opt.occluder && !target ? .89 : 1.18) : 1.71
    let preferred=Math.max(minimum,Math.min(best.room,room,soon+.14,ahead+.28))
    // During acquisition the current arm may still clear a corner the
    // approaching lock cannot. Start drawing in before the turn reaches it.
    const acquiring=target && !companion && opt.lockPitch!==undefined && advance && m.blend<.99
    if (acquiring) {
        const end=followRoom(w,predicted,lead-m.side*separation,altitude,distance,opt,width)
        preferred=Math.max(minimum,Math.min(preferred,end))
    }
    // An offset view can see the player while a buttress hides the opponent.
    // Test the next stretch of the boom and ease inward until both fit.
    if (target && (opt.occluder || opt.lockPitch!==undefined) && preferred>minimum) {
        const axis=followAxis(m.azimuth,m.altitude)
        const covered=(d:number)=>followCover(w,followOffset(pivot,axis,-d),target,opt)
        const start=fresh ? preferred : Math.min(preferred,m.arm+.16)
        if (start>minimum && covered(start)) {
            let at=start-.21
            for (let n=1; n<16 && at>minimum && covered(at); ++n) at-=.21
            preferred=Math.max(minimum,at-.045)
        }
    }
    // Keep moving along a clear tangent while retracting. If the pivot
    // moved past a corner, even the previous angle can be in shadow now.
    if (!fresh && (m.arm-room>.109 || room<minimum+.002)) {
        const floor=Math.max(minimum+.002,m.arm-.106)
        const base=plan.previous.azimuth, pitch=plan.previous.altitude
        const side=m.spin>=0?1:-1
        function seek(yaw:number, altitude:number): boolean {
            const available=followRoom(w,pivot,yaw,altitude,distance,opt,width)
            if (available>room+.003) {
                room=available
                m.azimuth=followAngle(yaw)
                m.altitude=altitude
                m.spin=followAngle(yaw-base)
                m.swing=altitude-pitch
            }
            return room>=floor
        }
        if (!seek(base,pitch)) {
            for (const n of [.013,.029,.052,.076]) {
                if (seek(base-side*n,pitch) || seek(base+side*n,pitch) ||
                    seek(base,pitch+n) || seek(base,pitch-n)) break
            }
        }
    }
    if (fresh) m.arm=room
    else {
        if (preferred<m.arm-.02) m.hold=5
        else if (m.hold>0) --m.hold
        const delta=preferred-m.arm
        const step=delta<0 ? Math.max(acquiring ? -.15 : -.092,.235*delta)
                          : m.hold ? 0 : Math.min(.058,.093*delta)
        m.arm=Math.min(room,m.arm+step)
    }
    m.arm=Math.max(.02,m.arm)
    const eye=followOffset(pivot,followAxis(m.azimuth,m.altitude),-m.arm)
    const closing=preferred<m.arm-.08 ? Math.max(preferred,m.arm-.885) : 0
    const shot=followAim(hero,target,eye,m.altitude,opt,m.blend,fresh ? undefined : view,closing,companion,bias)
    shot.blocked=m.arm<distance-.04 || Math.abs(followAngle(best.yaw-azimuth))>.08 ||
                 Math.abs(best.altitude-altitude)>.08
    shot.lock=plan.target
    if (target) {
        const screen=followProject(shot,followAt(target,.68),opt.aspect)
        shot.visible=!!screen?.inside && followClear(w,eye,target,opt)
    }
    view.look(shot.eye,shot.target,shot.fov)
    followSave(w,plan,m)
    return shot
}
