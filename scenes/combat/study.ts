// Isolated fixture only. In a combined scene, call sparring(w) in the host rule.
function studyControl(w: World): CombatControl {
    return (self, all) => {
        if (self.actor.id !== sparringRig[0].id) return sparringWish(w.tick,self,all)
        const player = w.player(1)
        const action = player.pressed("cut") ? self.move?.id === 1 ? 2 : 1 :
                       player.pressed("chop") ? 3 : player.pressed("thrust") ? 4 :
                       player.pressed("parry") ? 5 : player.pressed("evade") ? 6 : 0
        const aim = all[1].position, delta = motionSub(aim,self.position)
        const forward = motionUnit(motionVec(delta.x,0,delta.z))
        const cross = motionVec(-forward.z,0,forward.x)
        const push = player.value("forward") - player.value("back")
        const side = player.value("right") - player.value("left")
        return {action, guard:player.held("guard"), aim,
                move:motionAlong(motionMul(forward,push),cross,side)}
    }
}
rule("study",w => {
    const result = sparring(w,STUDY_CONTROL,STUDY_OPTIONS)
    // STUDY_IMPACT
    const view = sparringView(result.actors)
    w.view(1)!.look(view.eye,view.target,view.fov)
    for (const contact of result.contacts) {
        const name = "drill_" + contact.kind
        w.set(name,w.value(name)+1)
        w.set("drill_last",contact.tick)
        w.set("drill_time",contact.time)
        w.set("drill_speed",contact.speed)
        w.set("drill_energy",contact.energy)
        w.set("drill_damaged",contact.damage)
        w.set("drill_zone",contact.zone)
        w.set("drill_material",["plate","leather","stone"].indexOf(contact.material)+1)
        w.set("drill_attacker",contact.attacker)
        w.set("drill_target",contact.target)
        w.set("drill_move",contact.move)
        w.set("drill_gap",contact.separation)
        w.set("drill_x",contact.point.x)
        w.set("drill_y",contact.point.y)
        w.set("drill_z",contact.point.z)
        w.set("drill_nx",contact.normal.x)
        w.set("drill_ny",contact.normal.y)
        w.set("drill_nz",contact.normal.z)
        w.set("drill_dx",contact.direction.x)
        w.set("drill_dy",contact.direction.y)
        w.set("drill_dz",contact.direction.z)
    }
    if (result.contacts.length)
        w.set("drill_contacts",w.value("drill_contacts")+result.contacts.length)
})
