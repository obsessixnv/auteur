// An independent host. Only this part of the exercise reads player inputs.
// Both decisions and sword paths are produced by the installed helpers.
function trialActors():CombatActor[] {
    const hero={...sparringActor(0),team:1,spawn:motionVec(0,0,1.53),health:206}
    const shield={...sparringActor(1),team:2,
        spawn:trialDuel ? motionVec(0,0,-.8) : motionVec(-1.5,0,-1.42)}
    if (trialDuel) return [hero,shield]
    const sword=combatInstance(shield,300,motionVec(1.81,0,-2.14),Math.PI,18)
    return [hero,shield,{...sword,guard:undefined}]
}

function trialPilot(w:World, self:CombatView, actors:readonly CombatView[]):CombatIntent {
    const p=w.player(1)
    const other=p.held("switch") && actors[2] ? actors[2] : actors[1]
    const aim=other.health ? other.position : actors.find(f=>f.actor.team===2 && f.health)?.position
    const action=p.pressed("cut") ? self.move?.id===1 ? 2 : 1 :
        p.pressed("chop") ? 3 : p.pressed("thrust") ? 4 :
        p.pressed("parry") ? 5 : p.pressed("evade") ? 6 : 0
    return {aim,action,guard:p.held("guard"),
        move:motionVec(p.value("right")-p.value("left"),0,p.value("back")-p.value("forward"))}
}

function trialPose(w: World, f: CombatView, team: readonly CombatView[], ground: MotionGround) {
    const hero=f.actor.id===100
    const rig=sparringRig[hero ? 0 : 1]
    const focus=hero ? team[1].position : tacticsStatus(w,f.actor.id).last
    const strokes:HumanoidStroke[]=["cut","return","chop","thrust"]
    return humanoidPose(w,f,{ground,tip:motionVec(0,rig.tip),secondGrip:rig.grip,
        stroke:strokes[(f.move?.id ?? 1)-1],look:focus && motionAdd(focus,motionVec(0,1.31))})
}

rule("trial", w=>{
    const roster=trialActors()
    let prior:readonly CombatView[]=[]
    const stage=trialStage(w,roster)
    const result=combatStep(w,roster,(self,team)=>{
        prior=team
        if (self.actor.id===100) return trialPilot(w,self,team)
        return tacticsIntent(w,self,team,team[0],{role:self.actor.id===200 ? "sentinel" : "pursuer"})
    },f=>trialPose(w,f,prior,stage.ground),stage)
    for (const c of result.contacts) {
        w.set("contact",c.tick)
        w.set("attacker",c.attacker)
        w.set("victim",c.target)
        w.set("action",c.move)
        w.set("damage",c.damage)
        w.set("blocked",+(c.kind==="block" && !c.broken))
    }
})
