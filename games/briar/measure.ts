// Sample the published wrist and crank on the next picture. This also sees
// placement error after a run, the grip as drawn, and a change of heading.
function orchardGrip(w: World) {
    if (w.value("cb100_move")!==8) return
    const age = w.value("cb100_age")
    if (age<briarCrank.catch || age>briarCrank.release) return
    const crank = orchardMarks.catch_bar
    const grip = motionLocal(w.body(crank.body)!,motionVec(...crank.grip))
    const palm = motionLocal(w.body(106)!,briarPalmSeat)
    w.set("grip_mm",1000*motionLength(motionSub(grip,palm)))
    w.set("grip_samples",w.value("grip_samples")+1)
}

// A cut between poses can conceal a jump. Sample the wrist from the
// actual published pose at the handoff and compare with the empty cup.
function orchardMeasureFruit(w: World) {
    if (w.value("scene")!==3 || w.value("cue")!==briarStage.graft.catch+1) return
    const palm = motionLocal(w.body(106)!,briarPalmSeat)
    const cup = orchardFruit(w.value("branch")).at
    w.set("grasp_mm",1000*motionLength(motionSub(palm,motionVec(...cup))))
    w.set("grasp_samples",w.value("grasp_samples")+1)
}

// Inspect the committed feet, deck and actor root during the translating
// portion of the ride. Both ankles use their actual independent bodies.
function orchardRideCheck(w: World) {
    const i = w.value("lift_time")
    if (!w.value("lift_rider") || i<34 || i>252) return
    const y = w.body(orchardMarks.lift.body)!.position.y+.122
    const delta = (body: number) => Math.abs(w.body(body)!.position.y-y)
    w.set("ride_gap",1000*Math.abs(w.value("cb100_y")-y))
    w.set("sole_gap",1000*Math.max(delta(112),delta(115)))
    w.set("ride_samples",w.value("ride_samples")+1)
}
