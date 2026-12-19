// The Sealer leads with her left hand, a handspan above the ring.
// A low pendulum swing and a straight jab come off the same hip.
// Only the thorn shot makes the sign of a raised spade.
const briarThornSpec = {
    move:3, lock:42, fire:66, end:111,
    speed:14, radius:.045, damage:18, poise:20, guardCost:16, life:56
}

const briarSealer: Record<number,BriarClip> = {
    1: {
        steps: [[-1,2,17,-.286,.062,-43],[1,24,44,.212,-.342,12],
                [-1,41,57,-.227,.113,-14],[1,61,79,.173,.045,12]],
        marks: [
            [8,  [-.004,.853,.021,7,9,10,5,4,.27],[.292,.987,-.299,-71,24,19]],
            [17, [-.068,.829,.047,-16,-23,18,8,7,.31],[.143,.92,-.442,-98,6,5.9]],
            [26, [-.084,.749,.07,-31,-54,23,11,8,.35],[-.182,.853,-.442,-132,-3,-15.5]],
            [34, [-.066,.739,.018,-24,-48,23,9,6,.45],[-.163,.86,-.481,-127,-9,-28.3]],
            [38, [-.037,.73,-.052,-10,-21,25,6,6,.46],[.004,.888,-.526,-96,-8,-31.3]],
            [42, [.029,.729,-.103,9,13,25,0,8,.47],[.287,.885,-.388,-61,-6,-29.7]],
            [46, [.057,.743,-.124,24,45,19,-4,7,.55],[.498,.815,-.197,-19,1,-18.4]],
            [50, [.083,.763,-.091,37,74,14,-9,4,.51],[.586,.822,.074,13,6,-13.6]],
            [55, [.068,.798,-.053,36,94,11,-11,3,.44],[.464,.863,.161,53,21,-8.2]],
            [61, [.049,.825,-.023,28,81,8,-9,1,.34],[.359,.928,.291,51,35,20.4]],
            [69, [.026,.842,.01,21,35,12,-5,2,.29],[.59,1.043,.054,25,65,62.1]],
            [78, [-.032,.897,-.021,13,16,6,-3,3,.21],[.254,1.037,-.311,-25,58,30]]
        ]
    },
    2: {
        steps: [[1,1,13,.242,.166,28],[-1,13,31,-.168,-.484,-7],
                [1,28,44,.227,.184,24],[-1,48,69,-.161,-.157,-13]],
        marks: [
            [8,  [.036,.846,.039,23,31,9,-3,6,.2],[.423,.911,-.138,-22,17,47.3]],
            [15, [.079,.767,.124,37,48,13,-3,9,.17],[.458,.876,.106,-14,-8,67.8]],
            [23, [.087,.716,.143,43,59,12,-4,6,.25],[.52,.901,.168,-14,-9,63.9]],
            [29, [.076,.708,.111,37,53,14,-6,5,.32],[.51,.861,.105,-15,-5,68.4]],
            [33, [.017,.683,-.041,23,35,25,-5,9,.28],[.48,.786,-.184,-15,2,72.2]],
            [37, [-.056,.682,-.178,16,24,31,1,13,.26],[.46,.792,-.401,-13,7,75.7]],
            [41, [-.056,.693,-.201,14,21,35,6,15,.24],[.408,.784,-.457,-12,8,75.7]],
            [48, [-.047,.745,-.127,19,31,31,4,9,.11],[.424,.834,-.374,-16,11,70.2]],
            [56, [.035,.826,.029,32,43,14,-2,5,.13],[.407,.904,-.112,-20,9,59.3]],
            [65, [.021,.893,.018,24,34,8,-4,3,.17],[.392,1.012,-.127,-32,23,61]]
        ]
    },
    3: {
        steps: [[1,2,16,.224,.251,27],[-1,18,37,-.189,-.319,-9],
                [1,66,77,.233,.291,26],[-1,84,102,-.171,-.158,-11]],
        marks: [
            [8,  [.038,.821,.067,21,31,19,-6,8,.24],[.381,.865,-.191,-59,28,33]],
            [16, [.062,.913,.034,28,41,5,-12,1,.48],[.383,1.161,-.201,-38,75,25]],
            [23, [.036,.931,.007,23,31,-6,-9,-3,.82],[.364,1.382,-.209,-26,84,14]],
            [29, [.016,.891,.012,21,28,-1,-5,0,.69],[.627,1.276,-.583,-61,62,-35]],
            [36, [-.018,.821,-.043,26,34,10,-3,3,.44],[.602,1.579,-.003,-27,12,39]],
            [43, [-.035,.804,-.067,29,39,14,-3,4,.35],[.383,1.43,-.15,-2,4,5]],
            [54, [-.039,.793,-.064,29,41,14,-3,4,.32],[.395,1.427,-.154,-3,-3,1]],
            [63, [-.034,.787,-.05,30,42,15,-3,5,.34],[.392,1.411,-.152,-3,-3,0]],
            [67, [-.044,.781,-.078,28,39,16,-4,6,.36],[.385,1.409,-.199,-3,-3,0]],
            [70, [.006,.802,.018,31,45,2,-6,-3,.41],[.394,1.475,.011,-4,9,6]],
            [75, [.067,.847,.105,36,49,-7,-8,-5,.43],[.485,1.416,.066,-13,22,32]],
            [82, [.071,.809,.073,33,40,5,-6,4,.23],[.469,1.089,.067,-25,19,46]],
            [92, [.017,.837,.015,18,19,16,3,8,.12],[.318,.847,-.202,-58,7,30]],
            [103,[-.031,.878,-.029,12,16,10,2,4,.18],[.267,.925,-.342,-54,31,31]]
        ]
    },
    4: {
        steps: [[1,2,19,.252,-.236,4],[-1,26,42,-.157,.112,-17],
                [1,40,56,.183,.043,15]],
        marks: [
            [6,  [.051,.849,.023,24,31,11,-5,4,.25],[.382,1.037,-.332,-78,41,21]],
            [13, [.074,.792,.064,32,49,9,-7,7,.38],[.497,1.105,-.431,-88,29,25]],
            [18, [.04,.742,.018,13,18,16,-3,9,.48],[.341,1.125,-.527,-105,25,11]],
            [22, [.013,.721,-.085,-7,-19,23,2,9,.52],[.081,1.102,-.64,-119,22,4]],
            [26, [-.029,.727,-.144,-24,-44,27,6,8,.49],[-.179,1.058,-.764,-133,19,0]],
            [30, [-.041,.741,-.103,-29,-48,19,6,7,.45],[-.25,1.093,-.731,-131,27,2]],
            [38, [-.057,.778,.024,-16,-31,13,1,5,.3],[-.073,1.138,-.482,-121,37,8]],
            [49, [.008,.842,.043,7,4,11,-3,3,.18],[.199,.882,-.466,-83,22,16]],
            [56, [.019,.868,.01,17,21,8,-2,3,.21],[.294,.915,-.304,-58,34,32]]
        ]
    }
}

// Tuck the rear elbow when the iron bow passes her sleeve. Rotate
// both links about the line of the grip to keep the spade on course.
function briarRing(w: World,f: CombatView,parts: MotionPart[]): void {
    const t = f.age, id = f.move!.id
    const angle = id===1 ? 16*humanoidPulse(t,31,40,59,68) :
                  id===2 ? 18*humanoidPulse(t,0,9,47,63)+3*humanoidPulse(t,23,36,43,54) :
                  id===3 ? 17*humanoidPulse(t,68,73,78,87) : 0
    if (!angle) return
    const upper = parts[7], cuff = parts[8], hand = parts[9]
    const size = f.actor.height/humanoidBlock.height
    const arm = humanoidArm(upper.position,hand.position,parts[2].rotation,1,size,0,true)
    const turn = motionAxis(motionSub(hand.position,upper.position),briarRadians(angle))
    upper.rotation = motionCompose(turn,arm[0].rotation)
    cuff.rotation = motionCompose(turn,arm[1].rotation)
    cuff.position = motionLocal(upper,motionVec(0,-humanoidBlock.upper*size))
    humanoidGrip([upper,cuff,hand],parts[16].rotation,w.body(hand.id)!.rotation)
}

interface BriarThorn {
    age: number
    tip: Vec3
    aim: Vec3
    direction: Vec3
    fire: boolean
}

function briarThornTarget(w: World,f: CombatView): Vec3 | undefined {
    if (f.move?.kind!=="action" || f.move.id!==briarThornSpec.move) return
    const key = briarMindPrefix(f.actor.id)
    // A dormant room can resume on the firing picture. Never launch
    // a shot unless its uninterrupted preparation belongs to this move.
    if (w.value(key+"stamp")!==w.tick || w.value(key+"armed")!==f.clock-f.age) return
    return motionVec(w.value(key+"aimx"),w.value(key+"aimy"),w.value(key+"aimz"))
}

function briarThorn(w: World,f: CombatFrame): BriarThorn | undefined {
    if (!f.parts.length || f.health<=0 || f.stagger) return
    const aim = briarThornTarget(w,f)
    if (!aim) return
    const pole = f.parts[humanoidSlots.weapon]
    const tip = motionLocal(pole,briarEdge("sealer",f.actor))
    const axis = motionRotate(pole.rotation,motionVec(0,1))
    const direction = motionUnit(motionSub(aim,tip),axis)
    return {tip,aim,direction,age:f.age,fire:f.age===briarThornSpec.fire && motionDot(axis,direction)>.985}
}

// Lower the point to the sight line. The final alignment after solving
// the two wrists accounts for the slight shift as the elbows straighten.
function briarSight(f: CombatView,p: BriarPerformance,aim: Vec3): void {
    const a = humanoidPulse(f.age,28,42,66,74)
    if (!a) return
    const target = motionRotate(motionInverse(motionYaw(f.yaw)),motionSub(aim,f.position))
    const s = f.actor.height/humanoidBlock.height
    const [x,y,z] = p.hilt
    const d = motionSub(target,motionVec(x*s,y*s,z*s))
    const yaw = Math.atan2(d.x,-d.z)*180/Math.PI
    const pitch = Math.atan2(d.y,Math.sqrt(d.x*d.x+d.z*d.z))*180/Math.PI
    p.hilt[3] = motionMix(p.hilt[3],yaw,a)
    p.hilt[4] = motionMix(p.hilt[4],pitch,a)
    p.body[7] = motionMix(p.body[7],3-pitch*.74,a)
}
