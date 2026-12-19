// Avel measures the distance to the edge, including the step she will
// take on release. Her blows are committed once the hands start moving.
const briarCrownMeasure: Record<number,[goal: number,margin: number,inner: number,outer: number]> = {
    1:[2.76,.22,2.18,3.28],
    2:[3.1,.246,2.61,3.51],
    3:[2.54,.22,2.17,2.85],
    4:[2.96,.347,2.48,3.49],
    6:[1.54,.38,0,1.97],
    7:[1.65,.41,0,2.2],
    8:[2.96,.22,2.55,3.27]
}

function briarCrownCut(m: BriarMind,gap: number): number {
    if (gap < 2.13) {
        if (m.press === 7) return 6
        if (m.press === 6 || gap > 1.92) return 7
        return gap > 1.76 || m.turns%3 !== 2 ? 6 : 7
    }
    if (m.fury && !m.harvest) return 4
    if (m.press !== 8 && (m.shaken === 2 || m.fury && m.harvest === 1)) return 8
    if (m.press !== 2 && (m.read === 3 || m.turns%4 === 1 || m.press === 7)) return 2
    if (m.press !== 3 && (m.punish || m.press === 1 || m.fury && gap < 2.67)) return 3
    return 1
}

// A step-for-step pursuit can hold the pair just outside the chosen
// arc. Change the blow to match the distance actually being offered.
function briarCrownRange(m: BriarMind,range: number): number {
    if (range < 1.93) return briarCrownCut(m,range)
    if (range < 2.19) return m.press === 7 ? 6 : 7
    if (m.fury && !m.harvest && range > 2.49 && range < 3.53) return 4
    if (range < 2.61) return m.press === 3 ? 1 : 3
    if (range >= 3.19) return m.press === 2 ? 1 : 2
    if (m.plan === 2 && range > 2.615) return 2
    if (m.plan === 8 || m.shaken === 2 || m.fury && m.press !== 8) return 8
    return range > 2.92 && m.press === 1 ? 2 : 1
}

function briarCrownStrike(m: BriarMind,id: number,aim: Vec3): CombatIntent {
    m.claim = m.plan = m.punish = m.jam = m.shaken = 0
    m.press = id
    ++m.turns
    if (m.turns%3 !== 2) m.side = -m.side
    if (id === 4) m.harvest = 2
    else if (m.harvest) --m.harvest
    m.wait = (m.fury ? 12 : 26) + (m.turns%3)*5
    return {action:id,aim}
}

function briarCrown(w: World,f: CombatView,p: CombatView,m: BriarMind,
                    pack: BriarCompany): CombatIntent {
    const aim = p.position
    if (!m.fury && briarEnraged(f)) {
        m.fury = 1
        m.harvest = m.plan = m.claim = m.jam = 0
        m.side = -m.side
    }
    if (f.stagger) {
        // A successful parry earns a full opening. Try a broken cadence
        // next time if the Grafter lets the long blade back into play.
        if (!m.shaken) {
            m.shaken = f.stagger >= 50 ? 2 : 1
            m.wait = m.fury ? 12 : 18
            m.side = -m.side
        }
        m.claim = m.plan = 0
        return {aim}
    }
    const delta = motionSub(aim,f.position)
    const flat = motionVec(delta.x,0,delta.z)
    const range = motionLength(flat)
    const forward = motionUnit(flat)
    const side = motionVec(-forward.z,0,forward.x)
    const facing = motionVec(Math.sin(f.yaw),0,-Math.cos(f.yaw))
    const aligned = motionDot(facing,forward)
    const available = (id: number) => f.stamina >= combatMove(f.actor,id)!.cost
    const attack = f.move
    if (attack) {
        // Let the horizontal cut carry through into a rising return.
        // Stepping inside, circling or drawing away breaks this phrase.
        if (attack.id === 1 && attack.cancel && m.fury !== 1 && pack.open &&
            f.age+1 === attack.windup+attack.active+attack.cancel.after &&
            aligned > .931 && range >= 2.22 && range <= 2.79 && available(3) &&
            (m.fury || m.turns%3 === 0)) return briarCrownStrike(m,3,aim)
        return {aim}
    }
    if (m.fury === 1) {
        if (range < 1.07 && m.jam < 9) {
            ++m.jam
            return {move:motionMul(forward,-.82),aim}
        }
        // A single, interruptible loss of balance. Mark it spent at the
        // start, so an interruption cannot buy another free transition.
        m.fury = 2
        m.shaken = m.escape = m.press = m.jam = 0
        m.wait = 9
        return {action:9,aim}
    }

    if (m.wait) --m.wait
    const speed = motionDot(f.velocity,forward)
    const brake = speed*Math.abs(speed)/(2*(f.actor.braking ?? 30))
    const other = motionDot(p.velocity,forward)
    const gap = range - brake + motionClamp(other*.096,-.32,.19)
    const inside = gap < 2.13
    const short = m.plan === 6 || m.plan === 7
    if (!m.plan || inside && !short || short && gap > 2.15)
        m.plan = m.fury && !m.harvest && m.jam < 33 ? 4 : briarCrownCut(m,gap)
    const measured = m.jam > 19 && range < 3.66
    if (measured && !m.claim && (m.plan !== 4 || m.jam >= 33 && range < 2.48))
        m.plan = briarCrownRange(m,range)
    const id = m.plan
    const ready = available(id)
    const [goal,margin,inner,outer] = briarCrownMeasure[id]
    const close = id===6 || id===7
    const under = range < 2.13 && m.press === 7
    const crowded = range < 2.47 && m.fury && !m.harvest
    const home = motionSub(f.actor.spawn,f.position)
    const edge = motionLength(home) > 5.85
    if (edge && m.wait) m.side = motionDot(side,home) < 0 ? -1 : 1

    // Recover planting room after the hook. Close pressure against the
    // wall sends her along it instead of stepping back into the masonry.
    const answered = m.shaken === 2 && range < 2.58
    if (!m.escape && (!m.shaken || m.wait < 3) && (under || crowded || answered) &&
        aligned > .46 && (crowded || f.stamina > 42) && available(5)) {
        const pinned = edge && motionDot(home,forward) > 1
        const direction = motionAlong(motionMul(forward,pinned ? .06 : -1),side,m.side*(pinned ? 1 : .53))
        m.escape = 142
        m.claim = m.plan = m.jam = 0
        m.wait = 6
        return {action:5,move:motionUnit(direction),aim}
    }
    const near = gap < goal+margin && (close || gap > goal-margin) ||
                 measured && range >= inner && range <= outer
    const charge = !m.turns && !close && other < -2.04 && range < 4.25
    const opportunity = !charge && near && aligned > .94 && Math.abs(delta.y) < .84
    if (!m.wait && ready && opportunity && !pack.occupied) {
        if (m.claim && pack.open) return briarCrownStrike(m,id,aim)
        if (!m.claim) m.claim = w.tick+1
    } else m.claim = 0

    const waiting = pack.occupied || !pack.open && !!m.claim
    const room = waiting ? .93 : !ready ? .61 : m.wait > 10 ? .24 : 0
    const error = gap - goal - room
    const pace = .77+.23*Math.sin(f.clock*.061+1.23*m.turns)
    let drive = motionClamp(error*1.52,-.89,m.fury || m.punish || range > 4.67 ? 1 : .84)
    if (Math.abs(error) < .09) drive = 0
    let arc = (waiting || !ready ? .61 : m.wait ? .44 : .095) * m.side*pace
    if (range > 3.18 && !waiting) {
        const cross = motionDot(side,p.velocity)
        arc = .25*arc + motionClamp(cross*.381,-.94,.94)
    }
    if (charge) {
        drive = Math.min(drive,-.37)
        arc += m.side*.47
    }
    if (m.shaken && m.wait && range < 3.44) {
        drive = Math.min(drive,-.41)
        arc += m.side*.14
    }
    if (!m.wait && !waiting && !opportunity && range < 3.84) m.jam = Math.min(42,m.jam+1)
    if (m.jam > 30 && motionLength(f.velocity) < .26) {
        arc = m.side*.91
        drive *= .42
        if (m.jam > 39) {m.side = -m.side; m.jam = 21}
    }
    const velocity = motionAdd(motionAlong(motionMul(forward,drive),side,arc),pack.separate)
    return {move:motionMul(velocity,1/Math.max(1,motionLength(velocity))),aim}
}
