// The puppeteer's controls, in the facing frame of a 1.84 m performer.
// Distances use metres. Continuous angles in degrees preserve the direction
// of cuts which travel through more than half a turn.
type BriarBody = [x: number,y: number,z: number,hips: number,chest: number,
                  lean: number,bank: number,nod: number,raise: number]
type BriarHilt = [x: number,y: number,z: number,yaw: number,elevation: number,edge: number]
type BriarFree = [x: number,y: number,z: number,yaw: number]
type BriarMark = [picture: number,body: BriarBody,hilt: BriarHilt,free?: BriarFree]
type BriarStep = [side: -1 | 1,lift: number,land: number,x: number,z: number,yaw: number]
interface BriarClip { marks: BriarMark[], steps: BriarStep[] }
interface BriarPerformance { body: BriarBody, hilt: BriarHilt, free: BriarFree, gaze?: number }

function briarRadians(value: number): number { return value * Math.PI / 180 }

// A monotone Hermite curve. A reversal has to settle at its extreme, but
// intermediate marks such as a contact don't take the speed out of a cut.
function briarSample<T extends number[]>(t: number, ticks: number[], a: T,b: T,c: T,d: T): T {
    const [ta,tb,tc,td] = ticks, span = tc-tb
    const u = motionClamp((t-tb)/span), v = 1-u
    const smooth = u*u*(3-2*u)
    const tangent = (p: number, q: number) => p*q > 0 ? 2*p*q/(p+q) : 0
    return b.map((val,i) => {
        const rate = (c[i]-val) / span
        const enter = tangent((val-a[i]) / Math.max(1,tb-ta),rate)
        const leave = tangent(rate,(d[i]-c[i]) / Math.max(1,td-tc))
        return motionMix(val,c[i],smooth) + span*u*v*(v*enter-u*leave)
    }) as T
}

function briarSampleClip(t: number, end: number, marks: BriarMark[], rest: BriarPerformance): BriarPerformance {
    const {body,hilt,free} = rest
    const start: BriarMark = [0,body,hilt,free], finish: BriarMark = [end,body,hilt,free]
    let i = 0
    while (i < marks.length && marks[i][0] < t) ++i
    const a = marks[i-2] ?? start, b = marks[i-1] ?? start
    const c = marks[i] ?? finish, d = marks[i+1] ?? finish
    const ticks = [a[0],b[0],c[0],d[0]]
    return {body: briarSample(t,ticks,a[1],b[1],c[1],d[1]),
            hilt: briarSample(t,ticks,a[2],b[2],c[2],d[2]),
            free: briarSample(t,ticks,a[3] ?? free,b[3] ?? free,c[3] ?? free,d[3] ?? free)}
}

function briarStance(w: World,f: CombatView,kind: BriarKind): BriarPerformance {
    const prefix = humanoidPrefix(f.actor.id)
    const state = (key: string) => f.fresh ? 0 : w.value(prefix+key)
    const move = state("speed"), run = move * state("run")
    const v = motionRotate(motionInverse(motionYaw(f.yaw)),f.velocity)
    const gait = state("beat") * move
    const arms = gait * motionClamp(-v.z/1.26,-1,1)
    const turn = f.fresh ? 0 : humanoidTurn(state("yaw"),f.yaw)
    const bob = .044 * (gait*gait - .52*move) - .019 * run
    const tilt = motionClamp(-turn * 39 - v.x*1.72,-12,12)
    const rate = kind === "regent" ? .032 : kind === "cutter" ? .057 : .041
    const breath = f.clock * rate + f.actor.id * 1.37
    const air = Math.sin(breath) + .16*Math.sin(2*breath + .6)
    const sway = Math.sin(breath*.53 + .46)
    const drag = Math.sin(breath-.69)
    const x = .026*gait + .009*sway
    const up = bob + .007*air
    const reach = 1 + .35*run

    if (kind === "grafter") {
        if (f.guard) return {
            body: [x,.817+up,-.045, -9-6*arms,-18+12*arms,17-air,3+tilt,7,.35],
            hilt: [.36,1.04+up,-.548+.08*arms,-39,52+drag,117],
            free: [-.316,1.261+up,-.274-.086*arms,-34]
        }
        // Keep the broken half of the shears low, outside the hem. The
        // arms and shoulders counter the advancing foot with a slight lag.
        return {
            body: [x-.051*(1-move),.906+up,-.027-.031*move, 10-13*arms,
                   4+18*arms+2*sway,5+5*move+11*run-air,3-4*move+tilt,3+drag,.07*move],
            hilt: [.389+.066*run-.021*(1-move),.858+up+.111*run-.036*arms,.112+.19*arms*reach+.058*run,
                   119+12*run+7*arms+1.6*sway,-36+8*run-3*arms+1.4*drag,106+7*arms],
            free: [-.36-.04*run,.792+up+.053*move+.124*run+.097*arms,
                   -.152-.263*arms*reach-.017*drag,-26+7*arms]
        }
    }
    if (kind === "warden") {
        const pose: BriarPerformance = f.guard ? {
            body: [x-.022,.839+up,-.046,16-9*arms,28+7*arms,15-air,-3+tilt,5,.25],
            hilt: [.462,1.107+up,.073+.11*arms,27+3*drag,56+2*air,128],
            free: [-.048,1.075+up,-.419-.032*arms,1]
        } : {
            body: [x,.923+up,0,9-9*arms,13+11*arms,3.8+7*move-.7*air,tilt,4+.6*air,.12],
            hilt: [.402,1.131+up-.061*arms,-.237+.117*arms,21+2*sway,74-11*move+3*arms+drag,84],
            free: [-.256,1.024+up+.04*arms,-.452-.08*arms-.017*drag,-9+2*sway]
        }
        briarVigil(w,f,pose,air,sway,drag)
        return pose
    }
    if (kind === "cutter") return {
        body: [x+.028,.827+up,0,16-13*arms,33+21*arms+3*sway,20+10*run-2*air,tilt-7,1+2*drag,.22],
        hilt: [.539+.09*arms,1.129+up-.104*arms,-.001+.25*arms*reach,122+23*arms,42+9*arms+3*drag,114],
        free: [-.412-.068*run,1.037+up+.126*arms,-.537-.238*arms+.022*drag,-38]
    }
    // Keep the spade across the body and well clear of the leading knee.
    if (kind === "sealer") return {
        body: [x-.008,.893+up,-.033,16-8*arms,21+9*arms+2*sway,8+6*move-air,
               -3+tilt,3+drag,.19],
        hilt: [.286+.033*arms,.957+up+.041*run,-.306+.09*arms,-48+5*gait,
               44+2*air-8*move,33+2*sway],
        free: [-.19,1.12,-.36,0]
    }
    // A ceremonial high carry yields to a low, far-reaching one when
    // the matriarch is wounded. The measured breath remains in both poses.
    const rage = motionSmooth(f.health/f.actor.health,.55,.42)
    return {
        body: [x,.928+up-.088*rage,0,10-8*arms,22+10*arms+7*rage,1+.8*air+10*rage+6*move,
               -2+.64*tilt,-4+drag+9*rage,.21+.13*rage],
        hilt: [.423+.03*arms+.053*rage,1.29+up-.051*arms-.262*rage,-.425+.083*arms+.041*rage,
               69+5*arms+43*rage,62+2*drag+4*arms-66*rage,133+6*sway+23*rage],
        free: [-.1,1,-.42,0]
    }
}

function briarLayer(f: CombatView,pose: BriarPerformance,look?: Vec3): HumanoidLayer {
    const size = f.actor.height/humanoidBlock.height
    const {body,hilt,free} = pose
    const point = (p: number[]) => motionVec(p[0]*size,p[1]*size,p[2]*size)
    const rad = briarRadians
    let yaw = rad(.145*body[4])+(pose.gaze ?? 0), nod = rad(body[7])
    if (look) {
        const target = motionRotate(motionInverse(motionYaw(f.yaw)),motionSub(look,f.position))
        const dist = Math.sqrt(target.x**2 + target.z**2)
        yaw += motionClamp(Math.atan2(target.x,-target.z),-.72,.72)
        nod += motionClamp(Math.atan2((body[1]+.722)*size - target.y,dist),-.429,.419)
    }
    return {
        pelvis: motionFrame(point(body),humanoidRotation(rad(body[3]),rad(4+body[5]*.16),rad(body[6]*.25))),
        chest: humanoidRotation(rad(body[4]),rad(body[5]),rad(body[6])),
        head: humanoidRotation(yaw,nod,rad(.33*body[6])),
        lift: body[8],
        weapon: motionFrame(point(hilt),humanoidWeapon(rad(hilt[3]),rad(hilt[4]),rad(hilt[5]))),
        guard: motionFrame(point(free),humanoidRotation(rad(free[3]),.024,rad(body[6]*.34))),
        gripClearance: (f.actor.height === briarCast.sealer.height ? .365 :
            .54 - (f.move?.id === 6 && f.actor.height === briarCast.regent.height ?
            .217 * humanoidPulse(f.age+1,4,16,24,34) : 0))*size
    }
}
