// Optional melee decisions for Auteur API 2. Requires combat and motion.
// Ask once per controlled actor inside combatStep's control callback.
interface TacticsOptions {
    role: "sentinel" | "pursuer"
    /** Distances in metres from the actor, its home and its opponent respectively. */
    sight?: number
    leash?: number
    reach?: number
    home?: Vec3
    /** Positive numbers of 60 Hz simulation steps. */
    reaction?: number
    memory?: number
    /** Ignore non-occluding bodies in both sight and steering rays. */
    ignore?: readonly number[]
    /** Collaborating IDs. Otherwise use all actors sharing a defined team. */
    squad?: readonly number[]
    /** Configure the move list. Zero disables a slot. */
    cut?: number
    returnCut?: number
    heavy?: number
    thrust?: number
    parry?: number
    evade?: number
}

const tacticsModes = {
    watch:0, advance:1, seek:2, home:3, hold:4, feint:5, strike:6,
    defend:7, recover:8, flank:9, interrupted:10
}
const tacticsCues = {
    calm:0, windup:1, active:2, recovery:3, guard:4, stagger:5, evade:6, fallen:7
}
const tacticsDefaults = {
    target:0, mode:0, stamp:0, clock:0, slot:0, sample:0,
    seen:0, memory:0, x:0, y:0, z:0, vx:0, vz:0, yaw:0, cue:0, age:0,
    wait:0, cool:0, bid:0, swings:0, feint:0, probed:0, counter:0, breath:0, energy:0,
    returning:0, side:0, turn:0
}
const tacticsPicture = {due:0, seen:0, x:0, y:0, z:0, vx:0, vz:0, yaw:0, cue:0}
type TacticsMemory = typeof tacticsDefaults
type TacticsPicture = typeof tacticsPicture
function tacticsPrefix(id:number): string { return "ta"+id+"_" }
function tacticsDeclarations(ids: readonly number[]): string {
    const rows:string[]=[]
    for (const id of ids) {
        const name="value."+tacticsPrefix(id)
        for (const key of Object.keys(tacticsDefaults)) rows.push(name+key+" 0")
        for (const slot of ["a","b"])
            for (const key of Object.keys(tacticsPicture)) rows.push(name+slot+key+" 0")
    }
    return rows.join("\n")+"\n"
}
function tacticsRead<T extends Record<string,number>>(w:World, prefix:string, fields:T):T {
    const state={...fields}
    const values:Record<string,number>=state
    for (const key of Object.keys(state)) values[key]=w.value(prefix+key)
    return state
}
function tacticsWrite(w:World, prefix:string, old:Record<string,number>, next:Record<string,number>):void {
    for (const key of Object.keys(next)) if (old[key]!==next[key]) w.set(prefix+key,next[key])
}

/** Read the last published decision. This never accesses the live target. */
function tacticsStatus(w:World, id:number) {
    const m=tacticsRead(w,tacticsPrefix(id),tacticsDefaults)
    const keys=Object.keys(tacticsModes) as (keyof typeof tacticsModes)[]
    const mode=keys.find(k=>tacticsModes[k]===m.mode) ?? "watch"
    return {mode,visible:!!m.seen,memory:m.memory,opponent:m.target,
            last:m.memory ? motionVec(m.x,m.y,m.z) : undefined,swings:m.swings}
}

function tacticsForward(yaw:number):Vec3 { return motionVec(Math.sin(yaw),0,-Math.cos(yaw)) }
function tacticsFlat(v:Vec3):Vec3 { return motionVec(v.x,0,v.z) }
function tacticsCue(frame:CombatView):number {
    if (!frame.health) return tacticsCues.fallen
    if (frame.stagger) return tacticsCues.stagger
    if (frame.guard) return tacticsCues.guard
    if (frame.move?.kind==="evade") return tacticsCues.evade
    if (frame.move?.kind!=="strike") return tacticsCues.calm
    if (frame.active) return tacticsCues.active
    return frame.age<frame.move.windup ? tacticsCues.windup : tacticsCues.recovery
}

/** The only reader of the live opponent's pose. A negative observation
 * carries no position, resource, action or movement information. */
function tacticsObserve(w:World, self:CombatView, target:CombatView, sight:number,
                        due:number, alert:boolean, options:TacticsOptions):TacticsPicture {
    const absent={...tacticsPicture,due}
    const delta=motionSub(target.position,self.position)
    const range=motionLength(delta)
    if (range>sight*(alert ? 1.17 : 1)) return absent
    if (!alert && range>1.45 && motionDot(motionUnit(tacticsFlat(delta)),tacticsForward(self.yaw))<-.18)
        return absent
    const eye=motionAdd(self.position,motionVec(0,.866*self.actor.height))
    function clear(fraction:number) {
        const to=motionAdd(target.position,motionVec(0,fraction*target.actor.height))
        return motionLength(motionSub(to,eye))<.0001 || !w.raycast(eye,to,options.ignore)
    }
    if (!clear(.66) && !clear(.88)) return absent
    const {x,y,z}=target.position
    return {due,seen:1,x,y,z,vx:target.velocity.x,vz:target.velocity.z,yaw:target.yaw,cue:tacticsCue(target)}
}

function tacticsSense(w:World, prefix:string, m:TacticsMemory, self:CombatView, target:CombatView,
                      options:TacticsOptions, reset:boolean) {
    const reaction=options.reaction ?? (options.role==="sentinel" ? 10 : 8)
    const memory=options.memory ?? 96
    const time=self.clock+1
    if (m.memory>0) --m.memory
    ++m.age
    // Two alternating samples. Read the one that matured before replacing
    // its slot. A visible change needs the whole reaction delay to arrive.
    const sample=time>=m.sample
    for (let slot=0;slot<2;++slot) {
        const key=prefix+(slot ? "b" : "a")
        const old=tacticsRead(w,key,tacticsPicture)
        let next=reset ? {...tacticsPicture} : old
        if (next.due && next.due<=time) {
            m.seen=next.seen
            if (next.seen) {
                if (next.cue!==m.cue || !m.memory) m.age=0
                m.cue=next.cue
                m.x=next.x; m.y=next.y; m.z=next.z
                m.vx=next.vx; m.vz=next.vz; m.yaw=next.yaw
                m.memory=next.cue===tacticsCues.fallen ? 0 : memory
            }
            next={...next,due:0}
        }
        if (sample && m.slot===slot)
            next=tacticsObserve(w,self,target,options.sight ?? 9,time+reaction,!!m.memory,options)
        tacticsWrite(w,key,old,next)
    }
    if (sample) {
        m.slot=1-m.slot
        m.sample=time+Math.ceil(reaction/2)
    }
    if (!m.memory) m.seen=0
}

/** Every participant elects from the same prior-tick requests. A frozen,
 * interrupted or missing fighter cannot reserve the next attack. */
function tacticsPeers(w:World, self:CombatView, team:readonly CombatView[], target:number,
                      options:TacticsOptions) {
    const eligible=(f:CombatView)=>f.health>0 && f.actor.id!==target &&
        (options.squad ? options.squad.includes(f.actor.id) :
         self.actor.team!==undefined && f.actor.team===self.actor.team)
    const others=team.filter(f=>f.actor.id!==self.actor.id && eligible(f))
                     .sort((a,b)=>a.actor.id-b.actor.id)
    let leader=0, high=0, committed=false, settling=false
    for (const f of [self,...others]) {
        if (f.move?.kind==="strike") {
            committed=true
            const end=f.move.windup+f.move.active+f.move.recovery
            if (end-f.age<19) settling=true
        }
        if (f.move || f.fresh || f.freeze || f.stagger) continue
        const id=f.actor.id, prefix=tacticsPrefix(id)
        if (w.value(prefix+"stamp")!==w.tick || w.value(prefix+"target")!==target) continue
        const bid=w.value(prefix+"bid")
        if (bid>0 && (bid>high || bid===high && id<leader)) {leader=id; high=bid}
    }
    return {others,leader:committed ? 0 : leader,committed,settling}
}

/** Seek a clear step and slide along a near wall. Combat owns final spacing,
 * ground support and continuous collision tests. */
function tacticsSteer(w:World, self:CombatView, wish:Vec3, m:TacticsMemory, options:TacticsOptions):Vec3 {
    const speed=motionLength(wish)
    if (speed<.025) return motionVec()
    const forward=motionMul(wish,1/speed)
    const right=motionVec(-forward.z,0,forward.x)
    const eye=motionAdd(self.position,motionVec(0,.48*self.actor.height))
    const distance=self.actor.radius+.15+Math.min(.62,speed*self.actor.speed*.16)
    const cast=(axis:Vec3)=>w.raycast(eye,motionAlong(eye,axis,distance),options.ignore)
    const hit=cast(forward)
    if (!hit) {
        if (m.turn) m.turn-=Math.sign(m.turn)
        return motionMul(wish,1/Math.max(1,speed))
    }
    const slide=motionDot(right,hit.normal)
    const sign=m.turn ? Math.sign(m.turn) : Math.abs(slide)>.2 ? Math.sign(slide) : m.side
    for (const side of [sign,-sign]) {
        for (const angle of [.69,1.18,1.61]) {
            const axis=motionAdd(motionMul(forward,Math.cos(angle)),motionMul(right,side*Math.sin(angle)))
            if (!cast(axis)) {
                m.turn=side*12
                return motionMul(axis,Math.min(.61,speed))
            }
        }
    }
    return motionVec()
}

function tacticsValidate(options:TacticsOptions):void {
    const positive=(v:number)=>Number.isFinite(v) && v>0
    const count=(v:number)=>Number.isSafeInteger(v) && v>0
    if ((options.role!=="sentinel" && options.role!=="pursuer") ||
        !positive(options.sight ?? 9) || !positive(options.leash ?? 14) ||
        !positive(options.reach ?? 2.4) || !count(options.memory ?? 96) ||
        !count(options.reaction ?? 10) || options.home && !motionFinite(options.home) ||
        options.squad?.some(id=>!count(id)) ||
        [options.cut,options.returnCut,options.heavy,options.thrust,options.evade,options.parry]
            .some(id=>id!==undefined && (!Number.isSafeInteger(id) || id<0)))
        throw Error("Invalid tactics options")
}

function tacticsIntent(w:World, self:CombatView, team:readonly CombatView[], target:CombatView,
                       options:TacticsOptions):CombatIntent {
    tacticsValidate(options)
    const actor=self.actor, id=actor.id
    if (id===target.actor.id) throw Error("A fighter cannot pursue itself")
    if (self.freeze) return {}
    const prefix=tacticsPrefix(id)
    const old=tacticsRead(w,prefix,tacticsDefaults)
    const reset=self.fresh || old.clock>self.clock || old.target!==target.actor.id
    const m=reset ? {...tacticsDefaults,target:target.actor.id,side:id%2===0 ? 1 : -1} : {...old}
    m.stamp=w.tick+1
    m.clock=self.clock
    m.bid=0
    const sentinel=options.role==="sentinel"
    const home=options.home ?? actor.spawn
    const leash=options.leash ?? 14
    const reach=options.reach ?? .68*actor.height+target.actor.radius+.807
    const fromHome=tacticsFlat(motionSub(self.position,home))
    const distance=motionLength(fromHome)
    function finish(mode:number, answer:CombatIntent={}):CombatIntent {
        m.mode=mode
        m.energy=self.stamina
        if (answer.move) {
            let wish=tacticsSteer(w,self,answer.move,m,options)
            if (distance>leash-.8) {
                const outward=motionUnit(fromHome)
                const fade=motionClamp(1-(leash-distance)/.8)
                wish=motionAlong(wish,outward,-Math.max(0,motionDot(wish,outward))*fade)
            }
            answer.move=wish
        }
        tacticsWrite(w,prefix,old,m)
        return answer
    }
    if (self.health<=0) {
        m.memory=m.seen=m.feint=m.wait=0
        return finish(tacticsModes.interrupted)
    }
    tacticsSense(w,prefix,m,self,target,options,reset)
    if (m.counter) --m.counter
    if (self.guard && self.stamina<m.energy-.5) m.counter=32
    if (self.stagger) {
        m.feint=m.counter=m.wait=0
        return finish(tacticsModes.interrupted)
    }
    const last=motionVec(m.x,m.y,m.z)
    const velocity=motionVec(m.vx,0,m.vz)
    const speed=motionLength(velocity)
    const delay=(options.reaction ?? (sentinel ? 10 : 8))/60
    const lead=m.seen ? Math.min(delay+.071,.67/Math.max(.01,speed)) : 0
    const aim=motionAlong(last,velocity,lead)
    if (self.move) {
        // The combat clock owns the commitment, including recovery. It also
        // decides when windup tracking must stop.
        return finish(self.move.kind==="strike" ? tacticsModes.strike : tacticsModes.defend,
                      m.memory ? {aim} : {})
    }
    if (m.cool) --m.cool
    const excursion=motionLength(tacticsFlat(motionSub(last,home)))
    if (distance>leash || m.memory && excursion>leash+reach*.5)
        m.returning=1
    if (m.returning && distance<.26 && (!m.memory || m.seen && excursion<leash*.86)) m.returning=0
    if (m.returning || !m.memory) {
        m.wait=m.feint=m.counter=m.probed=m.breath=0
        if (distance<.13)
            return finish(tacticsModes.watch,{aim:motionAdd(self.position,tacticsForward(actor.yaw))})
        return finish(tacticsModes.home,{aim:home,
            move:motionMul(fromHome,-Math.min(.64/distance,1.08))})
    }
    const toward=tacticsFlat(motionSub(aim,self.position))
    const gap=motionLength(toward)
    const axis=motionUnit(toward,tacticsForward(self.yaw))
    const right=motionVec(-axis.z,0,axis.x)
    if (!m.seen) {
        m.feint=m.wait=0
        return finish(tacticsModes.seek,{aim:last,
            move:motionMul(axis,motionClamp((gap-.39)*.84,0,sentinel ? .39 : .63))})
    }

    const peers=tacticsPeers(w,self,team,m.target,options)
    let press=0, avoid=motionVec(), nearby=false
    for (const other of peers.others) {
        const to=tacticsFlat(motionSub(other.position,self.position))
        const range=motionLength(to)
        if (range>reach*2.6) continue
        nearby=true
        const adjacent=motionDot(right,to)
        const sign=Math.abs(adjacent)>.13 ? -Math.sign(adjacent) : id<other.actor.id ? -1 : 1
        const split=motionClamp((1.9-Math.abs(adjacent))*.68)
        press+=sign*split*motionClamp((reach*2.4-range)*.43)
        const space=actor.radius+other.actor.radius+.97
        if (range<space)
            avoid=motionAlong(avoid,motionUnit(to,motionMul(right,-sign)),-.92*(space-range))
    }
    if (Math.abs(press)>.1) m.side=Math.sign(press)
    function movement(advance:number,strafe:number) {
        const wish=motionAdd(motionMul(axis,advance),motionMul(right,strafe+.41*press))
        return motionAdd(wish,avoid)
    }
    const unavailable=peers.committed || peers.leader!==0 && peers.leader!==id
    const vitality=actor.stamina ? self.stamina/actor.stamina : 1
    if (vitality<.214 || self.poise<actor.poise*.17) m.breath=1
    if (vitality>.524 && self.poise>actor.poise*.45) m.breath=0
    const facing=motionDot(tacticsForward(self.yaw),axis)
    const seenFront=motionDot(tacticsForward(m.yaw),axis)<-.32
    const threat=seenFront && gap<reach+.88 && (m.cue===tacticsCues.windup || m.cue===tacticsCues.active)
    const opening=m.cue===tacticsCues.stagger || m.cue===tacticsCues.recovery || !!m.counter
    const guarded=m.cue===tacticsCues.guard && m.age>=13
    const shield=!!actor.guard && vitality>.236 && facing>.6
    function available(id:number,kind:CombatMove["kind"]) {
        return actor.moves.find(move=>move.id===id && move.kind===kind && move.cost<=self.stamina)
    }
    if (threat) {
        m.feint=0
        if (!sentinel && m.cue===tacticsCues.windup && m.age<7 && gap<reach+.28 &&
            (m.breath || !shield || m.swings%3===1)) {
            const evade=available(options.evade ?? 6,"evade")
            if (evade) return finish(tacticsModes.defend,
                {aim,action:evade.id,move:movement(-.56,.74*m.side)})
        }
        if (shield)
            return finish(tacticsModes.defend,{aim,guard:true,move:movement(-.09,.033*m.side)})
        const parry=available(options.parry ?? 5,"parry")
        if (parry && m.cue===tacticsCues.windup && m.age>=8 && gap<reach)
            return finish(tacticsModes.defend,{aim,action:parry.id})
        return finish(tacticsModes.defend,{aim,move:movement(-.57,.34*m.side)})
    }
    if (m.breath) {
        m.feint=0
        return finish(tacticsModes.recover,
            {aim,move:movement(motionClamp((gap-reach-.94)*.85,-.56,.35),.112*m.side)})
    }
    const inPlay=gap<reach+1.23 && Math.abs(aim.y-self.position.y)<actor.height*.49
    if (inPlay) m.wait=Math.min(152,m.wait+1)
    else m.wait=0
    if (!sentinel && inPlay && !m.cool && !m.probed && !unavailable &&
        !opening && !guarded && gap>reach-.33 && gap<reach+.64) {
        // A false step and a check of distance. No active swing is cancelled.
        m.feint=23
        m.probed=1
    }
    if (m.feint && (opening || guarded || !inPlay || unavailable)) m.feint=0
    if (m.feint) {
        const n=m.feint--
        const step=n>13 ? .467 : n>9 ? 0 : -.41
        return finish(tacticsModes.feint,{aim,move:movement(step,.18*m.side)})
    }
    const cut=options.cut ?? 1, back=options.returnCut ?? 2
    const chop=options.heavy ?? 3, point=options.thrust ?? 4
    const retreat=motionDot(velocity,axis)>.91
    const order=guarded ? [chop,point,cut,back] :
        opening ? [back,cut,point,chop] :
        retreat || m.swings%3===(sentinel ? 0 : 1) ? [point,cut,back,chop] :
        m.swings%3===2 ? [chop,cut,point,back] : [cut,back,point,chop]
    const strike=order.map(n=>available(n,"strike")).find(move=>move &&
        (opening || move.cost+actor.stamina*.106<=self.stamina))
    const extra=strike?.id===point ? .264 : strike?.id===back ? .09 : 0
    const waiting=!opening && m.wait<(sentinel ? guarded ? 30 : 55 : 17)
    const ready=!!strike && !m.cool && inPlay && facing>.93 && gap<reach+extra && !waiting
    if (strike && ready && !peers.committed) {
        m.bid=1+Math.min(90,m.wait)*.67+(opening ? 27 : 0)+(m.counter ? 28 : 0)+(sentinel ? 0 : 7)
        if (peers.leader===id && !reset) {
            m.bid=m.wait=m.counter=0
            // Leave time after recovery for a nearby partner to take the
            // next opening. Do not pause a lone fighter for a distant ally.
            m.cool=nearby ? 36 : sentinel ? 30 : 17
            ++m.swings
            m.probed=m.swings%2
            return finish(tacticsModes.strike,{aim,action:strike.id})
        }
    }
    const standOff=unavailable ? peers.settling ? .014 : .49 :
        m.cool ? .33 : sentinel && waiting ? .056 : -.16
    const limit=sentinel ? .517 : .78
    const advance=motionClamp((gap-reach-standOff)*.96,-.495,limit)
    const drift=m.side*(unavailable ? .187 : inPlay && !opening ? .075 : .018)
    const guard=sentinel && shield && gap<reach+.64 && !opening && vitality>.42
    const mode=unavailable ? tacticsModes.flank : m.cool ? tacticsModes.recover :
               advance>.11 ? tacticsModes.advance : tacticsModes.hold
    return finish(mode,{aim,guard,move:movement(advance,drift)})
}
