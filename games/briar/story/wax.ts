// The faces are indexed by the same seats that support the solid plinths.
function orchardSeats() {
    return [orchardMarks.face0,orchardMarks.face1,orchardMarks.face2]
}

function orchardWaxOffer(w: World,p: Vec3) {
    const seat = orchardSeats().findIndex(m=>p.z>m.at[2]+.382 && orchardNear(p,m.at,2.081))
    if (seat>=0) return 17+seat
    const [x,y,z] = orchardMarks.bier_gate.at
    if (!w.value("litany") && orchardNear(p,[x,y-1.855,z],2.549)) return 20
    return 0
}

function orchardListenWax(w: World,offer: number) {
    if (offer===20) {
        orchardCaption(w,23)
        orchardCue(w,"creak",motionVec(...orchardMarks.bier_gate.at))
        return
    }
    const index = offer-17
    w.set("scene",7)
    w.set("cue",0)
    w.set("visit",index)
    w.set("remembered",w.value("litany"))
    w.set("vigil",w.value("vigil")|(1<<index))
    orchardCue(w,index===0 ? "mother" : "branch",motionVec(...orchardSeats()[index].at))
}

function orchardWeep(w: World,phase: number) {
    const m = orchardMarks.weep
    const [x,y,z] = m.at
    const [a,b,c] = m.fruit
    const ease = motionSmooth(phase,12,66)
    const drop = Math.pow(motionSmooth(phase,56,96),1.68)
    // The amber bead starts just below the eyelid. It follows the cheek
    // out to the chin and then falls. A bright fruit beats in the hands.
    const fall = m.fall*(.338*ease+.662*drop)
    const forward = .033*ease+.031*drop
    const pulse = motionSmooth(phase,21,80)*motionSmooth(phase,131,84)
    const out = .031*pulse
    if (phase<=96) orchardPlace(w,m.body,x+m.axis[0]*forward,y-fall,z+m.axis[2]*forward)
    else orchardPlace(w,m.body,0,-83,0)
    if (phase===96) w.set("tears",w.value("tears")+1)
    orchardPlace(w,m.pear,a+m.axis[0]*out,b+.032*pulse,c+m.axis[2]*out)
    orchardPlace(w,m.light,m.lamp[0],m.lamp[1]-fall-.145*pulse,m.lamp[2]+.214*pulse)
}

function orchardWaxLens(w: World,i: number,age: number,p: Vec3) {
    const s = orchardSeats()[i]
    const t = motionSmooth(age,1,153)
    const [x,y,z] = s.at
    const eyes = motionVec(x+s.eyes[0]*.001,y+s.eyes[1]*.001,z+s.eyes[2]*.001)
    // Stay on the free side of the plinth even if the player walked up close.
    const side = p.x<x ? 1 : -1
    const eye = motionAdd(eyes,motionVec(side*(.548-.306*t),-.159+.213*t,.715-.109*t))
    const aim = motionAdd(eyes,motionVec(.004,-.104+.096*t,.092))
    const focus = motionAdd(eyes,motionVec(.011,0,.097))
    w.set("focus_m",motionLength(motionSub(eye,focus)))
    w.set("pupil",6.4+3.9*t)
    w.view(1)!.look(eye,aim,57-11*t)
}

function orchardMourning(w: World,take: OrchardTake,p: Vec3) {
    const looking = take.id===7
    const seat = w.value("visit")
    const known = w.value("litany")
    if (looking && !take.skip) orchardWaxLens(w,seat,take.age,p)
    else if (w.value("pupil")) w.set("pupil",0)
    if (w.value("chapter")===5 || looking) {
        orchardWeep(w,looking && seat===0 ? (take.age+2)%132 : w.tick%132)
    }
    const gate = orchardMarks.bier_gate
    if (looking && (!seat && !known) && (take.age===92 || take.skip)) {
        w.set("litany",1)
        orchardCue(w,"unlock",motionVec(...gate.at))
    }
    if (looking && (take.skip || take.age+1===take.length)) {
        orchardCaption(w,seat===0 && w.value("remembered") ? 24 : 20+seat)
    }
    const age = w.value("bier")
    if (!known || age>=159) return
    const [x,y,z] = gate.at
    if (age===1 || age===137) orchardCue(w,"gate",motionVec(x,y,z),.841)
    orchardPlace(w,gate.body,x,y+gate.travel*motionSmooth(age+1,19,159),z)
    w.set("bier",age+1)
}
