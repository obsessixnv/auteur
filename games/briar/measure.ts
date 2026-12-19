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
