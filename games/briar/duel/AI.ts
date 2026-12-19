// The orchard guard sees last tick's fighters. A held shield, a raised
// blade or an exposed recovery has to remain visible before it changes a
// decision. No opponent consults a player's controls or queued action.
const briarMind = {
    stamp: 0, side: 0, wait: 0, plan: 0, claim: 0, turns: 0, escape: 0,
    cue: 0, lag: 0, read: 0, punish: 0, shaken: 0, fury: 0, harvest: 0, jam: 0, press: 0,
    aimx: 0, aimy: 0, aimz: 0, armed: 0
}
type BriarMind = typeof briarMind
type BriarMindKey = keyof BriarMind

function briarMindPrefix(id: number): string { return "watch"+id+"_" }

function briarEnemyDeclarations(ids: readonly number[]): string {
    const lines: string[] = []
    for (const id of ids) for (const key of Object.keys(briarMind))
        lines.push("value."+briarMindPrefix(id)+key+" 0")
    return lines.join("\n")+"\n"
}

function briarObserve(p: CombatView,kind: BriarKind,m: BriarMind) {
    const sign = p.stagger || p.move?.kind === "action" ? 2 : p.guard ? 3 : !p.move ? 0 :
                 p.move.kind === "strike" ? (p.phase > 2 ? 2 : 1) :
                 p.move.kind === "parry" ? 4 : 5
    if (m.punish) --m.punish
    if (sign !== m.cue) {
        m.cue = sign
        m.lag = kind === "warden" ? 13 : kind === "cutter" ? 9 : 11
    } else if (m.lag) {
        if (--m.lag === 0) {
            m.read = m.cue
            if (sign === 2 || sign === 4) {
                m.punish = 24
                m.wait = Math.min(m.wait,5)
            }
        }
    }
}

interface BriarCompany {
    // At most one invited attack. Flankers keep space for its arc.
    open: boolean
    occupied: boolean
    separate: Vec3
}

function briarCompany(w: World,f: CombatView,player: CombatView,company: readonly CombatView[],
                      m: BriarMind): BriarCompany {
    let open = true, occupied = false, separate = motionVec()
    for (const other of company) {
        if (other.actor.id === f.actor.id || other.actor.team !== f.actor.team || !other.health) continue
        const d = motionSub(f.position,other.position)
        const gap = motionLength(d)
        const room = f.actor.radius+other.actor.radius+1.09
        if (gap < room) separate = motionAlong(separate,motionUnit(motionVec(d.x,0,d.z)),(room-gap)*.82)
        const gardener = other.actor.height === briarCast.sealer.height
        if (motionLength(motionSub(player.position,other.position)) > (gardener ? 10.96 : 5.85)) continue
        const move = other.move
        if (move?.kind === "strike" && other.age < move.windup + move.active + 7) occupied = true
        if (gardener && move?.kind === "action" && other.age < move.windup + 27) {
            occupied = true
            // A companion in front of a raised spade steps out of the
            // firing line, including during the thorn's flight.
            const aim = briarThornTarget(w,other) ?? player.position
            const line = motionSub(aim,other.position)
            const axis = motionUnit(motionVec(line.x,0,line.z))
            const across = motionVec(-axis.z,0,axis.x)
            const depth = motionDot(axis,d)
            const side = motionDot(across,d)
            const width = f.actor.radius+.83
            if (depth>0 && depth<motionLength(line) && Math.abs(side)<width) {
                const sign = side<0 ? -1 : 1
                separate = motionAlong(separate,across,sign*Math.min(1.13,2.4*(width-Math.abs(side))))
            }
        }
        if (other.stagger || other.freeze || move) continue
        // Every member reads the same previous claims, even on a tie.
        const prefix = briarMindPrefix(other.actor.id)
        const first = w.value(prefix+"claim")
        if (first && w.value(prefix+"stamp") === w.tick &&
            (!m.claim || first < m.claim || first === m.claim && other.actor.id < f.actor.id)) open = false
    }
    return {open: open && !occupied, occupied, separate}
}

function briarChoose(kind: BriarKind,m: BriarMind,gap: number): number {
    if (kind === "warden") {
        if (gap < 1.37) return 2
        if (m.punish && gap > 1.6) return 3
        return m.turns%3 === 0 ? 3 : 1
    }
    if (kind === "cutter") {
        if (gap < 1.24) return 4
        if (gap < 1.47) return 2
        if (m.read === 3 || (!m.punish && m.turns%4 === 2)) return 3
        return 1
    }
    if (gap < 1.77) return 6
    if (m.fury && !m.harvest) return 4
    if (m.read === 3 && m.turns%2 === 0 || m.turns%3 === 1) return 2
    return m.fury && m.turns%3 === 2 ? 3 : 1
}

function briarSpacing(kind: BriarKind,id: number): number {
    const base = briarReach(kind,id)
    if (kind === "regent") return base + (id === 2 ? .53 : id === 4 ? .17 : .22)
    if (kind === "cutter") return base + (id === 1 ? -.116 : id === 3 ? .21 : .064)
    return base
}

function briarCommit(kind: BriarKind,m: BriarMind,id: number,aim: Vec3): CombatIntent {
    m.claim = m.plan = m.punish = m.jam = 0
    ++m.turns
    if (m.turns%3 !== 2) m.side = -m.side
    if (m.harvest) --m.harvest
    if (kind === "regent" && id === 4) m.harvest = 2
    m.wait = (kind === "warden" ? 27 : kind === "cutter" ? 19 : m.fury ? 16 : 29)
             + (m.turns%3)*4
    return {action:id,aim}
}

function briarTactic(w: World,f: CombatView,kind: BriarKind,p: CombatView,
                     company: readonly CombatView[],m: BriarMind): CombatIntent {
    const delta = motionSub(p.position,f.position)
    const flat = motionVec(delta.x,0,delta.z)
    const range = motionLength(flat)
    const forward = motionUnit(flat)
    const side = motionVec(-forward.z,0,forward.x)
    const facing = motionVec(Math.sin(f.yaw),0,-Math.cos(f.yaw))
    const aligned = motionDot(facing,forward)
    const aim = p.position
    if (!p.health || !f.health) return {}
    if (f.freeze) return {aim}
    if (m.escape) --m.escape
    briarObserve(p,kind,m)
    if (kind === "regent" && !m.fury && briarEnraged(f)) {
        m.fury = 1
        m.wait = Math.max(m.wait,33)
        m.harvest = m.plan = m.claim = 0
        m.side = -m.side
    }
    if (f.stagger) {
        if (!m.shaken) {
            m.side = -m.side
            m.wait = kind === "warden" ? 19 : 13
        }
        m.shaken = 1
        m.claim = m.plan = 0
        return {aim}
    }

    const pack = briarCompany(w,f,p,company,m)
    if (kind === "sealer") return briarGardener(w,f,p,company,m,pack)
    const available = (id: number) => f.stamina >= combatMove(f.actor,id)!.cost
    const attack = f.move
    if (attack) {
        // Follow through only on a recovery beat with room for a second
        // contact. A miss or a sidestep can make the riposte impossible.
        const chain = attack.cancel
        if (chain && pack.open && aligned > .91 &&
            f.age+1 === attack.windup+attack.active+chain.after) {
            let second = 0
            if (kind === "cutter" && attack.id === 1 && range >= 1.22 && range <= 1.82) second = 2
            if (kind === "warden" && attack.id === 2 && range < 2.26)
                second = range >= 1.35 ? 1 : m.turns%2 === 1 ? 3 : 0
            if (kind === "regent" && attack.id === 1 && (m.fury || m.turns%3 === 0) &&
                range >= 2.21 && range <= 2.83) second = 3
            if (second && chain.into.includes(second) && available(second)) return briarCommit(kind,m,second,aim)
        }
        return {aim}
    }

    // Stop at the distance the edge needs after braking. Leave tracking
    // of the windup and the irreversible step to the combat controller.
    if (m.wait) --m.wait
    const speed = motionDot(f.velocity,forward)
    const brake = speed*Math.abs(speed)/(2*(f.actor.braking ?? 30))
    const retreat = motionClamp(motionDot(p.velocity,forward)*.083,-.28,.22)
    const gap = range - brake + retreat
    const clinch = kind === "warden" ? 2 : kind === "cutter" ? 4 : 6
    const inside = gap < (kind === "warden" ? 1.36 : kind === "cutter" ? 1.24 : 1.77)
    if (!m.plan || inside || m.plan === clinch && gap > briarReach(kind,clinch)+.61)
        m.plan = briarChoose(kind,m,gap)
    const goal = briarSpacing(kind,m.plan)
    const ready = available(m.plan)
    const tired = !ready || f.stamina < (kind === "warden" ? 24 : 21)
    const closing = motionDot(p.velocity,forward) < -1.42
    if (kind === "warden" && closing && range < 3.9) m.press = 22
    else if (m.press) --m.press
    const close = inside && !closing && m.turns%3 === 1
    const danger = m.read === 1 && kind === "cutter" && m.turns%3 === 2 && range < 1.98
    if (kind !== "warden" && !m.escape && (close || danger) && available(5) &&
        f.stamina > 32 && aligned > .47) {
        const sweep = kind === "regent" ? .26 : .48
        const direction = motionAlong(motionMul(forward,-1),side,m.side*sweep)
        m.escape = kind === "regent" ? 89 : 112
        m.wait = 7
        m.claim = m.shaken = 0
        if (kind === "cutter") m.plan = 1
        return {action:5,move:motionUnit(direction),aim}
    }
    const width = kind === "warden" ? .32 : kind === "cutter" ? .19 : m.plan === 2 || m.plan === 3 ? .152 : .23
    const inReach = Math.abs(gap-goal) <= width || m.plan === clinch && gap < goal
    const threat = aligned > (kind === "warden" ? .945 : .914) &&
                   Math.abs(delta.y) < .842 && inReach
    const brace = kind === "warden" && f.stamina > 25 && !m.punish && range > 1.02 &&
                  (m.press > 0 || !m.turns && m.read === 1)
    if (!m.wait && !brace && ready && threat && !pack.occupied) {
        if (m.claim && pack.open) return briarCommit(kind,m,m.plan,aim)
        if (!m.claim) m.claim = w.tick+1
    } else m.claim = 0

    const guard = kind === "warden" && f.stamina > 22 && range < 3.63 &&
                  (brace || pack.occupied || m.wait >= 5 || m.read === 1 || gap > goal+.19)
    const holding = pack.occupied || !pack.open && !!m.claim
    const room = holding ? 1.02 : tired ? .67 : m.wait > 9 ? .27 : 0
    const error = gap - goal - room
    const rhythm = .83+.17*Math.sin(f.clock*.061+1.23*m.turns)
    const pressure = kind === "warden" ? .82 : kind === "cutter" ? .94 : m.fury ? .96 : .81
    let drive = motionClamp(error*1.52,-.86,pressure)
    if (Math.abs(error) < .075) drive = 0
    if (brace && range < 2.3) drive = Math.min(drive,-.79)
    const turn = kind === "warden" ? .23 : kind === "cutter" ? .49 : .32
    let arc = (holding ? .62 : m.wait ? turn : .064) * m.side*rhythm
    if (range > 4.65 && !holding) arc *= .3
    if (m.shaken && m.wait) {
        drive = Math.min(drive,-.39)
        arc += m.side*.17
    } else m.shaken = 0
    if (Math.abs(error) > .52 && motionLength(f.velocity) < .18) ++m.jam
    else m.jam = Math.max(0,m.jam-1)
    if (m.jam > 13) {
        arc = m.side*.91
        drive *= .42
        if (m.jam > 34) {m.side = -m.side; m.jam = 4}
    }
    const velocity = motionAdd(motionAlong(motionMul(forward,drive),side,arc),pack.separate)
    return {move:motionMul(velocity,1/Math.max(1,motionLength(velocity))),aim,guard}
}

function briarEnemy(w: World, f: CombatView, kind: BriarKind, player: CombatView,
                    company: readonly CombatView[]): CombatIntent {
    if (kind === "grafter") return {}
    const key = briarMindPrefix(f.actor.id)
    const before = {...briarMind}
    const keys = Object.keys(before).filter(k => kind==="sealer" ||
        k!=="armed" && !k.startsWith("aim")) as BriarMindKey[]
    for (const field of keys) before[field] = w.value(key+field)
    let m = {...before}
    if (f.fresh || !before.stamp || before.stamp+3 < w.tick || kind==="sealer" && before.stamp!==w.tick ||
        f.clock === 1 && !f.freeze) {
        const left = company.filter(a => a.actor.team === f.actor.team &&
            a.actor.id < f.actor.id && a.health > 0).length
        m = {...briarMind,side:left%2 ? -1 : 1,
             wait:(kind === "warden" ? 28 : kind === "cutter" ? 18 : 37)+left*5}
    }
    m.stamp = w.tick+1
    const intent = briarTactic(w,f,kind,player,company,m)
    for (const field of keys) if (m[field] !== before[field]) w.set(key+field,m[field])
    return intent
}
