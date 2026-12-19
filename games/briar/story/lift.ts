// The chains and drum follow travel in metres. Opening a landing and
// carrying a rider use the same height as the actual floor contact.
interface OrchardLift {
    rider: boolean
    y: number
    shift: number
}

function orchardDeck(p: Vec3) {
    const m = orchardMarks.lift
    return Math.abs(p.x-m.at[0])<m.width/2+.001 && Math.abs(p.z-m.at[2])<m.depth/2
}

function orchardBoard(w: World,p: Vec3) {
    if (w.value("lift_move")) return 0
    const m = orchardMarks.lift
    const [x,y,z] = m.at
    const high = Math.abs(p.y-y)<.135
    if (!high && Math.abs(p.y-m.low)>.144) return 0
    if (Math.abs(p.z-z)>1.177 || Math.abs(p.x-x)>2.38) return 0
    if (high ? p.x<x-.868 : p.x>x+.868) return 0
    if (!high && !w.value("lift_ready")) return 14
    if (high===!!w.value("lift_high")) return high ? 12 : 13
    return high ? 16 : 15
}

function orchardLiftOrder(w: World,offer: number) {
    if (offer===14) {
        orchardCaption(w,18)
        orchardCue(w,"creak",motionVec(...orchardMarks.lo_bar.at),.86)
    } else if (offer===12 || offer===13) {
        w.set("order",offer)
        w.set("process",0)
    } else {
        w.set("lift_move",offer===16 ? 1 : -1)
        w.set("lift_time",0)
    }
}

function orchardLift(w: World): OrchardLift {
    const m = orchardMarks, deck = m.lift
    const [x,hi,z] = deck.at
    const lo = deck.low, high = w.value("lift_high")
    const move = w.value("lift_move")
    if (!move) return {y:high ? hi : lo,shift:0,rider:false}
    const rider = !!w.value("lift_rider")
    const age = w.value("lift_time")+1
    const from = high ? hi : lo
    const to = high ? lo : hi
    const at = (i: number)=>motionMix(from,to,motionSmooth(i,34,252))
    const y = at(age)
    const travel = y-hi
    const a = m.lift_axle
    const roll = .5*travel/a.radius
    w.body(a.body)!.turn(0,0,Math.sin(roll),Math.cos(roll))
    for (const [chain,sign] of [[m.chainup,1],[m.chaindown,-1]] as const) {
        const [u,h,v] = chain.at
        orchardPlace(w,chain.body,u,h+sign*travel%chain.period,v)
    }
    for (const [gate,end] of [[m.hi_bar,1],[m.lo_bar,0]] as const) {
        const [u,h,v] = gate.at
        const rise = high===end ? motionSmooth(age,31,0) : motionSmooth(age,254,286)
        orchardPlace(w,gate.body,u,h+2.664*rise,v)
    }
    orchardPlace(w,deck.body,x,y-.122,z)
    orchardPlace(w,m.car_light.body,x,m.car_light.at[1]+travel,z)
    const anchor = motionVec(x,y+1,z)
    if (age===1 || age===253) orchardCue(w,"gate",anchor,.817)
    if (age===28 || age===123 || age===212) orchardCue(w,"creak",anchor)
    if (age===250) orchardCue(w,"unlock",anchor,.72)
    if (age>=286) {
        w.set("lift_high",1-high)
        w.set("lift_move",0)
        w.set("lift_time",0)
        w.set("lift_rider",0)
        if (rider) {
            w.set("lift_trips",w.value("lift_trips")+1)
            if (high && !w.value("lift_ready")) {
                w.set("lift_ready",1)
                orchardCaption(w,19)
            }
        }
    } else w.set("lift_time",age)
    return {rider,y,shift:y-at(age-1)}
}

function orchardRideView(w: World, lift: OrchardLift) {
    const m = orchardMarks.lift
    const p = motionVec(m.at[0],lift.y,m.at[2])
    const side = w.value("lift_move")
    const d = motionSmooth(w.value("lift_time"),14,234)
    const eye = motionAdd(p,motionVec(-1.068*side,1.605+.534*(1-d),.983*side))
    const aim = motionAdd(p,motionVec(.317*side,1.092,-.069*side))
    w.view(1)!.look(eye,aim,69)
}
