// The silk is carried on two split mounts. Its metal ring is only a
// guide for the eye. A moving edge has to meet the actual wound thread.
function orchardThreads(w: World,battle: CombatResult) {
    const m = orchardMarks
    // Each of the two drains draws a different pulse. The head of the
    // stream falls from rest under the hook and exits below the grate.
    if (w.value("chapter")===6) {
        for (const [drop,offset,period] of [[m.drain0drop,0,119],[m.drain2drop,48,143]] as const) {
            const [x,y,z] = drop.at
            const t = (w.tick+offset)%period/60
            orchardPlace(w,drop.body,x,Math.max(-.34,y-4.905*t*t),z)
        }
    }
    for (const [key,s] of [["weft",m.weft],["warp",m.warp]] as const) {
        const age = w.value(key)
        if (age>=39) continue
        if (!age) {
            const blade = battle.contacts.find(c=>c.kind==="wall" && c.zone===s.body && c.energy>0)
            if (!blade) continue
            orchardCue(w,"break",blade.point,.896)
            w.set(key+"_by",blade.attacker)
        }
        // On the first dozen pictures the lit knot recoils downward.
        // Pull the whole hit volume beneath the floor with the same mount.
        const [x,y,z] = s.at
        const rise = 1.583*motionSmooth(age+1,0,26)
        const drop = 2.474*motionSmooth(age+1,0,39)
        orchardPlace(w,s.body,x,y-drop,z)
        orchardPlace(w,s.crown,x,y+rise,z)
        orchardPlace(w,s.tip,x,age<14 ? y-drop : -83,z+.089)
        w.set(key,age+1)
    }
    const age = w.value("tithe")
    if (!w.value("weft") || !w.value("warp") || age>=141) return
    const gate = m.tithe
    const [x,y,z] = gate.at
    if (!age) orchardCue(w,"unlock",motionVec(x,y,z))
    if (age===26 || age===127) orchardCue(w,"gate",motionVec(x,y,z),.84)
    orchardPlace(w,gate.body,x,y+gate.travel*motionSmooth(age+1,18,141),z)
    w.set("tithe",age+1)
}

// The bar must clear the iron catches before either pintle turns. Update
// both the visible leaf and combat's moving shape from the hinge angle.
function orchardBolt(w: World,solids: CombatObstacle[]) {
    const t = w.value("bolt")
    if (!t || t>=166) return
    const m = orchardMarks.bolt
    const [x,y,z] = m.at
    if (t===1 || t===39) orchardCue(w,"creak",motionVec(x,y,z))
    if (t===53 || t===144) orchardCue(w,"gate",motionVec(x,y,z),.83)
    orchardPlace(w,m.body,x,y,z-4.25*motionSmooth(t,5,50))
    if (t>50) for (const leaf of m.leaves) {
        const q = motionAxis(motionVec(0,1),leaf.side*1.418*motionSmooth(t,51,165))
        const v = motionVec(...leaf.offset)
        const to = motionFrame(motionAdd(motionVec(...leaf.pivot),motionRotate(q,v)),q)
        w.body(leaf.hinge)!.turn(q.x,q.y,q.z,q.w)
        const index = solids.findIndex(o=>o.body===leaf.box)
        const box = {body:leaf.box,material:"wood",to,offset:v}
        if (index<0) solids.push(box)
        else solids[index] = box
    }
    w.set("bolt",t+1)
}

function orchardRootOffer(w: World,p: Vec3) {
    const m = orchardMarks, portal = m.bolt.leaves[0].pivot
    if (!w.value("bolt") && orchardNear(p,[portal[0],portal[1],m.bolt.at[2]],1.948))
        return p.x<portal[0] ? 21 : 5
    if (!w.value("tithe")) {
        const [x,,z] = m.tithe.at
        if (p.z>z && orchardNear(p,[x,m.west_graft.foot[1],z],3.286)) return 22
    }
    return 0
}

function orchardUnbar(w: World) {
    w.set("bolt",1)
    orchardCaption(w,27)
    orchardCue(w,"unlock",motionVec(...orchardMarks.bolt.at))
}

// Let the player take the branch with the household still alive, but
// never cut away with a blade or a loaded dart about to land at the cup.
function orchardCupClear(w: World,battle: CombatResult) {
    if (orchardMarks.quiver.darts.some(q=>w.value("dart"+q.owner))) return false
    return !battle.actors.slice(1).some(f=> f.health>0 &&
        (f.move?.id===briarThornSpec.move && orchardMarks.quiver.darts.some(q=>q.owner===f.actor.id)
        || motionLength(motionSub(f.position,battle.actors[0].position))<4.326))
}
