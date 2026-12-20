// The salute ends on the same axis, distance and field as live play.
function orchardFinalShot(w: World,t: OrchardTake,play: FollowShot) {
    const m = orchardMarks, k = t.age
    const blend = motionBlend
    let pos: Vec3, aim: Vec3, lens: number
    if (t.act==="regent") {
        const regent = motionVec(...orchardCast[orchardRegent].at)
        const from = (x:number,y:number,z:number)=>motionAdd(regent,motionVec(x,y,z))
        if (k<51) {
            const s = motionSmooth(k,0,50)
            pos = from(-1.64+.96*s,1.203-.496*s,8.633-.832*s)
            aim = from(.27,2.016+.49*s,1.582)
            lens = 55-5*s
        } else if (k<128) {
            const s = motionSmooth(k,51,127)
            pos = from(2.746-.955*s,1.628+.363*s,2.067+.54*s)
            aim = from(.061,1.663+.036*s,.139)
            lens = 47-8*s
        } else if (k<170) {
            const side = motionSmooth(k,128,168)
            pos = from(-6.535+.367*side,1.132+.183*side,4.057)
            aim = from(0,1.326,3.54)
            lens = 51
        } else {
            // Cut on the salute. The side view and the combat shoulder
            // are separated by a pier. Pull back along the clear sight
            // line of the live camera while Avel lowers the crescent.
            const linger = 1-motionSmooth(k,170,213)
            pos = blend(play.eye,play.target,.193*linger)
            aim = motionAdd(play.target,motionVec(0,.274*linger,0))
            lens = play.fov-10*linger
        }
    } else {
        const cut = t.act==="cut"
        const root = motionVec(...m.knot.at)
        const from = (x:number,y:number,z:number)=>motionAdd(root,motionVec(x,y,z))
        const hand = motionVec(...m.knot.hand)
        const seam = motionVec(...m.knot.seam)
        const eyes = motionVec(...m.knot.eyes)
        const side = cut ? 1 : -1
        const enter = motionSmooth(k,2,68)
        const still = w.value("curtain")
        if (k<75) {
            pos = from(side*(2.635-.73*enter),1.867-.556*enter,2.733-.46*enter)
            aim = from(-.215,1.622-.571*enter,.233)
            lens = 48-5*enter
        } else if (k<147) {
            const beat = motionSmooth(k,75,146)
            pos = cut ? from(1.165-.123*beat,1.017,.537+.348*beat) :
                from(-1.688+.239*beat,1.627,.933+.141*beat)
            aim = cut ? motionAdd(seam,motionVec(-.033,.143-.099*beat,.173)) :
                blend(motionAdd(hand,motionVec(0,.019,.019)),eyes,motionSmooth(k,124,159))
            lens = 48-7*beat
        } else {
            const settle = motionSmooth(k,147,204)
            const drift = motionSmooth(still,0,357)
            pos = from(side*(1.928+.991*settle+.84*drift),1.554+.626*drift,
                       3.566+1.231*settle+1.311*drift)
            aim = from(-.116,(cut ? .964 : 1.916)+.747*drift,-.083-.391*drift)
            lens = 48+6*drift
        }
    }
    w.view(1)!.look(pos,aim,lens)
}
