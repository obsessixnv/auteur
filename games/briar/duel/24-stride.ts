// Walking rises over the supporting boot. In a sprint the knee yields
// under the weight and the hips crest in flight. Both use the same beat
// as the planted heels. Keep the helm steadier than the breastplate.
function briarCadence(pose: BriarPerformance,weight: number,beat: number,balance: number,
                      run: number,breath: number): number {
    const {body,free,hilt} = pose
    const load = 2*beat*beat-1
    const spring = motionMix(-.020,.028,run)*load
    const y = .904-.013*run+spring+.004*breath
    const mix = (a: number,b: number) => motionMix(a,b,weight)
    body[1] = mix(body[1],y)
    body[5] -= weight*(.82+2.6*run)*load
    body[6] += weight*(.49-.36*run)*balance
    body[7] -= weight*(.43+.28*run)*load

    // The free hand swings across the chest as the opposite leg drives
    // through. Keep a bend in that elbow. The heavier shear trails lower.
    const drive = .975*beat+.214*balance
    free[0] = mix(free[0],-.361+(.026+.034*run)*Math.max(0,drive)+.010*balance)
    free[1] = mix(free[1],y-.094+.137*run+(.027+.057*run)*drive+.04*drive*drive)
    free[2] = mix(free[2],-.128-.052*run-(.235+.066*run)*drive)
    hilt[0] = mix(hilt[0],.372-.009*balance+.029*run+.011*drive)
    hilt[1] = mix(hilt[1],y-.086+.096*run-.033*drive+.021*drive*drive)
    hilt[2] += weight*(.032*run*drive-.022)
    hilt[4] += weight*(1.35*drive+1.12*load)
    return weight*(.76*balance+.28*beat)
}
