// Advance one physical guard. The moving target is a controlled observation
// so two different journeys behind cover can be compared tick for tick.
const assert = require("node:assert/strict")
const plane = 3.83
const at = (x,z) => motionVec(x,plane,z)
const floor = p => ({point:at(p.x,p.z),normal:motionVec(0,1)})
const length = (a,b) => motionLength(motionSub(a,b))

function blocked(a,b) {
    for (const [x,z,rx,rz] of briarArcade.walls) {
        let start = 0, end = 1
        for (const [p,q,c,r] of [[a.x,b.x,x,rx],[a.z,b.z,z,rz]]) {
            const d = q-p
            if (Math.abs(d)<1e-8) {
                if (Math.abs(p-c)>r) start = Infinity
                continue
            }
            const t = (c-p)/d
            start = Math.max(start,t-r/Math.abs(d))
            end = Math.min(end,t+r/Math.abs(d))
        }
        if (start<=end) return true
    }
    return false
}

function rehearsal(home,hero,span,blind=()=>false) {
    const target = briarActor("grafter",100,hero(0),0)
    const guard = briarActor("cutter",900,home,.4)
    const who = [100,900]
    const rows = combatDeclarations(who)+humanoidDeclarations(who)+briarEnemyDeclarations(who)+trialValues
    const values = Object.fromEntries(rows.trim().split("\n").map(row=>[row.slice(6).split(" ")[0],0]))
    const bodies = {}, obstacles = []
    let writes = {}, poses = {}
    for (let i=900;i<918;++i) {
        bodies[i] = {id:i,position:motionVec(),rotation:motionQuat(),
            place(x,y,z){poses[i] = {...poses[i],position:motionVec(x,y,z)}},
            turn(x,y,z,w){poses[i] = {...poses[i],rotation:motionQuat(x,y,z,w)}}}
    }
    for (const [x,z,rx,rz] of briarArcade.walls) {
        const id = 300+obstacles.length
        bodies[id] = {id,position:motionVec(x,plane+2,z),rotation:motionQuat(),moves:false,
            shape:{kind:"box",size:motionVec(2*rx,4,2*rz)}}
        obstacles.push({body:id,material:"stone"})
    }
    const w = {
        tick:0,body:id=>bodies[id],
        value(k){assert(Object.hasOwn(values,k),k);return values[k]},
        set(k,v){assert(Object.hasOwn(values,k)&&Number.isFinite(v),k);writes[k]=v},
        raycast(a,b){return blind(w.tick)||blocked(a,b) ? {distance:1} : undefined}
    }
    assert.equal(briarHunt(w,{actor:{id:300}},[],"cutter"),undefined)
    let old = hero(0), position = home, seen = 0, hidden = 0, search = 0, stroke = -1
    const history = []
    for (let t=0;t<span;++t) {
        w.tick = t
        const point = hero(t)
        const p = {...combatView(target,combatSpawn(target),false),clock:t,position:point,
                   velocity:motionMul(motionSub(point,old),60)}
        const covered = blind(t) || blocked(position,point)
        const result = combatStep(w,[guard],f=>{
            const request = briarHunt(w,f,[p,f],"cutter")
            if (covered) assert(!request.action)
            return request
        },f=>briarPose(w,f,"cutter",floor),{ground:floor,obstacles})
        Object.assign(values,writes)
        for (const key of Object.keys(poses)) Object.assign(bodies[key],poses[key])
        poses = {}
        writes = {}
        old = point
        const f = result.actors[0]
        position = f.position
        const phase = values.hunt900_phase
        if (phase===1) {assert(!covered); ++seen}
        if (phase===2) ++hidden
        if (phase===3) ++search
        history.push([position.x,position.z,f.yaw,phase,values.hunt900_x,values.hunt900_z])
        if (f.move?.kind==="strike") {stroke=t;break}
    }
    return {seen,hidden,search,stroke,history,away:length(position,home),phase:values.hunt900_phase}
}

const piers = briarArcade.walls.filter(([x,z,rx,rz])=>Math.abs(rx-.6335)<.004 && Math.abs(rz-.6335)<.004)
assert.equal(piers.length,4)
const cuts = []
for (const [x,z] of piers) {
    for (let k=0;k<4;++k) for (const sign of [-1,1]) {
        const q = motionYaw(k*Math.PI/2)
        const p = (a,b)=>motionAdd(at(x,z),motionRotate(q,motionVec(a*sign,0,b)))
        const still = rehearsal(p(1.65,0),()=>p(-2.12,0),46)
        assert.equal(still.seen,0)
        assert.equal(still.away,0)
        const cross = rehearsal(p(1.47,1.63),t=>p(Math.max(-2.28,.6-.08*t),-1.8),212)
        assert(cross.hidden>0 && cross.stroke>0)
        cuts.push(cross.stroke)
    }
}
for (const side of [-1,1]) {
    const home = at(-18.31,-18.626+side*4.12)
    const into = rehearsal(home,t=>at(Math.min(-11.48,-17.5+t*.078),-18.626-side*.21),240)
    const out = rehearsal(at(-14.35,-18.626+side*.41),
                          t=>at(-17.88,-18.626+side*Math.min(4.75,.41+t*.08)),240)
    assert(into.stroke>0 && out.stroke>0)
    // At a doorway the eyes can keep sight while a shoulder touches
    // the jamb. Detours must not restart the reaction delay each step.
    for (const x of [-16.41,-16.115,-15.84,-15.65,-15.21]) {
        const wedged = rehearsal(at(-18.4,-18.626+side*1.73),()=>at(x,-18.626+side*1.6145),178)
        assert(wedged.stroke>0)
    }
    const back = rehearsal(home,t=>at(Math.min(-7.35,-17.41+t*.078),-18.626+.45*side),626)
    assert(back.search===57 && !back.phase && back.away<.11)
}
const post = at(-21.33,-12.84)
for (const ticks of [1,3,7,15,28,44]) {
    const peek = rehearsal(post,()=>at(-18.33,-16.73),196,t=>t>=12 && t<12+ticks)
    assert(peek.hidden===ticks && peek.stroke>0)
}
const pair = [0,1].map(k=>rehearsal(post,t=>t<21?at(-18.25,-17.31):at(-24.4+k*6,-15.08),438,t=>t>=21))
assert.deepEqual(pair[0].history,pair[1].history)
assert(pair[0].search===57 && !pair[0].phase && pair[0].away<.11)
console.log(cuts.length,"pier chases reached a first strike in",Math.min(...cuts),"to",Math.max(...cuts),"ticks")
console.log("Initial cover, brief occlusion, hidden movement, both jambs and return to post passed.")
