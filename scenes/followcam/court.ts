// A host for followcam and the existing motion study. The camera module
// owns no input names, path data, character slots or movement decisions.
function courtActors(): CombatActor[] {
    const first=sparringActor(0)
    if (courtPath().length) {
        const start=courtPath()[0]
        return [{...first,spawn:start,yaw:followYaw(start,courtPath()[1])}]
    }
    function opponent(id:number, spawn:Vec3): CombatActor {
        const source=sparringActor(1)
        const remap=<T extends CombatVolume>(part:T): T =>
            ({...part,body:part.body+id-source.id})
        const moves=source.moves.map(m=>m.kind==="strike" ? {...m,edges:m.edges.map(remap)} : m)
        const guard=source.guard && {...source.guard,surfaces:source.guard.surfaces?.map(remap)}
        return {...source,id,team:2,spawn,yaw:followYaw(spawn,first.spawn),
                guard,moves,hurt:source.hurt.map(remap)}
    }
    return [{...first,team:1},opponent(200,motionVec(-1.51,0,-2.36)),
            opponent(300,motionVec(2.77,0,-.87))]
}
function courtPose(w: World,f:CombatView,team:readonly CombatView[],floor:MotionGround) {
    if (team.length>1) return sparringPose(w,f,team,floor)
    const gear=sparringRig[0]
    return humanoidPose(w,f,{ground:floor,tip:motionVec(0,gear.tip),secondGrip:gear.grip})
}

function courtInput(w:World, self:CombatView, near:Vec3 | undefined): FollowInput {
    const p=w.player(1)
    if (courtLive) return {
        toggle:p.pressed("focus"), recenter:p.pressed("centre"),
        cycle:+p.pressed("next") - +p.pressed("previous"),
        orbit:p.value("turn_right")-p.value("turn_left")+p.value("pan")/1000,
        pitch:p.value("down")-p.value("up")+p.value("tilt")/1000,
        yawDelta:p.value("drag_x")*.0024, pitchDelta:p.value("drag_y")*.0018
    }
    if (near) {
        const facing=followYaw(self.position,near,self.yaw)
        const yaw=self.fresh ? self.yaw : w.value("fc1_yaw")
        return {orbit:motionClamp(followAngle(facing-yaw)*2.65,-1,1)}
    }
    const t=w.tick
    return {toggle:t===18 || t===523,cycle:t===124 || t===335 ? 1 : t===236 ? -1 : 0,
            orbit:t>=543 && t<573 ? -.84 : 0, recenter:t===596}
}

function courtWish(w: World, plan: FollowPlan, self:CombatView, all:readonly CombatView[],
                   near:Vec3 | undefined):CombatIntent {
    const t=w.tick, p=w.player(1)
    const aim=all.find(f=>f.actor.id===plan.target)?.position
    if (courtLive) {
        const right=p.value("right")-p.value("left")+p.value("strafe")/1000
        const forward=p.value("forward")-p.value("back")-p.value("run")/1000
        const action=p.pressed("cut") ? self.move?.id===1 ? 2 : 1 :
                     p.pressed("chop") ? 3 : p.pressed("evade") ? 6 : 0
        return {move:followMove(plan,right,forward),aim,action,guard:p.held("guard")}
    }
    if (near) {
        const v=motionSub(near,self.position)
        const wanted=motionMul(motionUnit(motionVec(v.x,0,v.z)),Math.min(.717,motionLength(v)*1.12))
        return {move:followMove(plan,motionDot(wanted,plan.right),motionDot(wanted,plan.forward)),aim:near}
    }
    const delta=aim ? motionLength(motionSub(aim,self.position)) : 3.2
    const right=t>=62 && t<118 ? .473 : t>=157 && t<222 ? -.54 : t>=351 && t<408 ? .448 : 0
    const forward=t<17 ? .67 : t<523 ? motionClamp((delta-2.37)*.84,-.61,.64) : 0
    const action=t===45 || t===258 || t===449 ? 1 : t===130 ? 6 : 0
    return {move:followMove(plan,right,forward),aim,action,guard:t>=370 && t<417}
}
function courtOther(t:number, self:CombatView, all:readonly CombatView[]): CombatIntent {
    const hero=all[0], d=motionSub(hero.position,self.position)
    const gap=motionLength(d), axis=motionUnit(d)
    const side=self.actor.id===200 ? -1 : 1
    const goal=side<0 ? 2.43 : 2.76
    const advance=motionClamp((gap-goal)*.87,-.314,.394)
    const turn=.093*side*Math.cos(t*.029)
    return {aim:hero.position,move:motionVec(axis.x*advance-axis.z*turn,0,axis.z*advance+axis.x*turn),
            action:t===(side<0 ? 79 : 360) ? 4 : 0}
}
function courtNext(w:World,self:CombatView):Vec3|undefined {
    if (!courtPath().length || courtLive) return undefined
    let i=Math.max(1,w.value("station"))
    if (motionLength(motionSub(courtPath()[i],self.position))<.38 && i<courtPath().length-1) i++
    w.set("station",i)
    return courtPath()[i]
}

rule("study",w=>{
    const cast=courtActors()
    const previous=cast.map(actor=>{
        const state=combatLoad(w,actor.id)
        return combatView(actor,state.ready ? state : combatSpawn(actor),!state.ready)
    })
    const hero=previous[0]
    const near=courtNext(w,hero)
    const plan=followPlan(w,1,followSubject(hero),previous.slice(1).map(followSubject),
                          courtInput(w,hero,near))
    const {ground,obstacles,step}=courtStage(w,previous.map(f=>f.position))
    const result=combatStep(w,cast,
        (self,all)=>self.actor.id===hero.actor.id ? courtWish(w,plan,self,all,near) : courtOther(w.tick,self,all),
        f=>courtPose(w,f,previous,ground),{ground,obstacles,step})
    const [player,...others]=result.actors
    const subjects=[player,...others].map(followSubject)
    const shot=followCamera(w,plan,subjects[0],subjects.slice(1))
    const watched=shot.lock ? subjects : [subjects[0]]
    w.set("clear",+watched.every(s=>!followCast(w,shot.eye,followAt(s,.64),{})))
    w.set("seen",+shot.visible)
    w.set("crowded",+shot.blocked)
    w.set("contacts",w.value("contacts")+result.contacts.length)
})
