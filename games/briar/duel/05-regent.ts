// The back of the point is curved. Follow the actual bevel where the
// overhead bites the paving and the wounded carry drags across it.
const briarBevel = [[.86,1.07],[.858,1.108,.0001],[.852,1.154,-.0002],
                    [.839,1.211,-.0003],[.821,1.256,-.0004],[.799,1.302,-.0005],[.767,1.349,-.0006]]

function briarCrownTip(blade: MotionFrame): Vec3 {
    let low = motionLocal(blade,motionVec(...briarBevel[0]))
    for (let i=1;i<briarBevel.length;++i) {
        const point = motionLocal(blade,motionVec(...briarBevel[i]))
        if (point.y < low.y) low = point
    }
    return low
}

function briarStoneBeat(f: CombatView): number {
    if (f.actor.height !== briarCast.regent.height || f.fallen || f.stagger) return 0
    if (f.move?.id === 2) return humanoidPulse(f.age,69,74,89,97)
    if (f.move?.id === 9) return humanoidPulse(f.age,18,22,34,39)
    return 0
}

function briarSeatCrescent(f: CombatView,hand: Vec3,q: Quat,ground: MotionGround): Quat {
    const beat = briarStoneBeat(f)
    if (!beat) return q
    const low = briarCrownTip(motionFrame(hand,q))
    const floor = ground(low)
    if (!floor || floor.normal.y < .998 || Math.abs(floor.point.y-f.position.y) > .003) return q
    const drop = low.y - floor.point.y
    const gap = .001
    if (drop > .214 || drop <= gap) return q
    const v = motionSub(low,hand)
    const length = motionLength(v)
    const sink = (drop-gap)*beat*motionSmooth(drop,.214,.071)
    const pitch = Math.asin(motionClamp((v.y-sink)/length,-1,1)) -
                  Math.asin(motionClamp(v.y/length,-1,1))
    let seated = motionCompose(motionAxis(motionVec(-v.z,0,v.x),pitch),q)
    // As the crescent rolls the next point can become the lowest.
    for (const point of briarBevel)
        seated = humanoidClearBlade(hand,seated,motionVec(...point),floor.point.y+gap)
    return seated
}

// These are hilt marks. The Regent's trailing hand never leaves its
// brass ferrule. The pose solver must reach both grips at once.
const briarRegent: Record<number,BriarClip> = {
    1: {
        steps: [[1,5,21,.253,.199,31],[-1,27,46,-.179,-.207,-16],
                [1,43,60,.238,.174,31],[-1,65,84,-.169,-.156,-11]],
        marks: [
            [12,[.037,.877,.02,16,38,6,-6,-2,.22],[.554,1.229,-.316,93,42,152]],
            [23,[.066,.791,.076,27,62,14,-5,5,.279],[.709,1.102,-.203,132,11,166]],
            [33,[.089,.78,.073,34,80,9,-9,2,.365],[.778,1.251,.028,145,4,173]],
            [40,[.039,.779,.018,14,61,13,-4,3,.319],[.765,1.36,-.13,108,-2,172]],
            [44,[-.008,.756,-.048,-4,38,18,0,5,.473],[.718,1.17,-.382,75,-1,173]],
            [49,[-.038,.734,-.105,-18,-15,21,-4,7,.73],[.117,1.021,-.797,19,2,176]],
            [54,[-.062,.732,-.126,-29,-48,29,2,10,.44],[-.49,.791,-.491,-13,4,181]],
            [59,[-.077,.762,-.093,-34,-94,25,6,12,.09],[-.854,.786,-.171,-34,-11,186]],
            [64,[-.071,.79,-.062,-33,-95,22,12,10,.09],[-.763,.875,-.056,-45,-18,177]],
            [74,[-.05,.834,-.017,-21,-79,15,7,5,.149],[-.53,.978,-.281,-30,-33,172]],
            [85,[.003,.887,.011,4,-19,5,-3,1,.353],[.075,1.235,-.712,17,3,145]]
        ]
    },
    2: {
        steps: [[1,3,22,.222,.241,36],[-1,22,35,-.231,-.124,-11],
                [-1,43,63,-.173,-.422,-6],[1,57,76,.242,.235,27],[-1,85,110,-.175,-.159,-12]],
        marks: [
            [12,[.019,.827,.037,14,32,14,-4,9,.21],[.528,1.007,-.427,68,31,128]],
            [23,[.038,.736,.061,18,41,26,-9,14,.34],[.596,.959,-.467,65,21,114]],
            [36,[.047,.867,.042,15,24,-3,-5,-5,.92],[.309,1.662,-.426,21,79,103]],
            [45,[.035,.924,.073,12,9,-14,-4,-11,1],[.159,1.943,-.217,9,121,96]],
            [54,[.032,.918,.083,10,7,-16,-4,-8,1],[.138,1.993,-.162,5,133,91]],
            [59,[.002,.86,.021,3,6,-4,-5,-3,1],[.114,1.968,-.342,4,117,92]],
            [63,[-.029,.772,-.08,-7,-4,12,-2,3,.95],[.062,1.738,-.733,3,85,92]],
            [68,[-.044,.702,-.154,-16,-12,32,2,13,.63],[.038,1.298,-1.089,0,29,94]],
            [73,[-.069,.643,-.184,-23,-23,48,6,23,.32],[-.042,.816,-1.079,-7,4,99]],
            [79,[-.066,.625,-.157,-21,-25,54,7,29,.19],[-.109,.673,-.934,-12,-6,104]],
            [88,[-.064,.628,-.143,-19,-24,52,6,31,.18],[-.089,.687,-.902,-9,-5,106]],
            [99,[-.033,.741,-.033,-9,-16,33,3,19,.27],[.018,.917,-.747,6,8,113]],
            [112,[.014,.859,.009,3,12,13,-2,4,.34],[.348,1.211,-.516,47,45,129]]
        ]
    },
    3: {
        steps: [[-1,1,16,-.251,.112,-37],[1,16,33,.201,-.354,11],
                [-1,31,47,-.236,.143,-34],[1,48,65,.181,.036,17]],
        marks: [
            [0,[-.021,.858,-.009,-9,-11,4,3,5,.24],[.049,1.183,-.617,13,36,157]],
            [7,[-.044,.801,.018,-22,-49,12,8,9,.376],[-.31,1.151,-.665,-48,26,126]],
            [15,[-.071,.754,.033,-32,-71,34,20,13,.432],[-.524,.706,-.307,-93,-12,49]],
            [21,[-.07,.741,.062,-33,-75,29,19,11,.452],[-.7,.65,-.166,-122,-10,-3]],
            [25,[-.039,.727,.018,-17,-77,20,15,7,.487],[-.665,.843,-.379,-101,10,-9]],
            [29,[-.009,.726,-.056,-1,-84,19,5,4,.52],[-.443,.993,-.354,-56,14,-12]],
            [33,[.029,.752,-.123,16,-46,14,-8,1,.71],[-.121,1.027,-.485,-17,8,-7]],
            [37,[.061,.78,-.083,28,-10,5,-4,-3,.915],[.232,1.303,-.443,24,13,-8]],
            [43,[.072,.824,-.014,32,51,2,-11,-5,.888],[.675,1.522,-.214,84,30,-4]],
            [50,[.066,.857,.024,29,69,4,-10,-3,.674],[.814,1.495,.021,115,43,16]],
            [60,[.024,.866,.015,18,45,4,-4,2,.408],[.548,1.357,-.231,104,48,82]]
        ]
    },
    // The Harvest. Withdraw, hoist the crescent, turn on the left heel,
    // pass the weight right then left, and drop the blade below the ribs.
    4: {
        steps: [[1,0,15,.213,.186,22],[-1,12,27,-.191,-.034,-21],
                [-1,29,42,-.151,-.071,-24],[1,39,54,.167,-.047,-16],
                [-1,50,65,-.222,-.081,-22],[1,61,75,.181,-.343,8],
                [-1,72,87,-.252,.146,-43],[1,90,110,.213,-.026,18],
                [-1,112,131,-.167,-.144,-14]],
        marks: [
            [12,[.018,.826,.072,16,33,17,-9,7,.278],[.492,1.2,-.42,81,36,142]],
            [22,[.051,.712,.087,26,53,27,-14,13,.327],[.653,1.016,-.289,119,14,148]],
            [30,[.043,.717,.074,32,67,20,-12,8,.498],[.674,1.291,-.097,134,41,154]],
            [39,[-.012,.843,.001,4,37,8,-7,1,.827],[.481,1.594,-.217,102,72,162]],
            [49,[-.02,.867,-.009,-9,7,3,-4,-4,.946],[.195,1.702,-.427,71,81,163]],
            [57,[.026,.832,-.036,4,25,16,-11,2,.792],[.304,1.474,-.276,68,66,163]],
            [65,[.012,.711,-.044,12,47,24,-11,9,.552],[.538,1.327,-.221,82,29,171]],
            [70,[-.021,.712,-.064,8,47,19,-2,7,.672],[.727,1.209,-.357,84,7,177]],
            [75,[.022,.728,-.121,-11,20,20,3,9,.694],[.556,1.047,-.669,58,-4,182]],
            [80,[.039,.688,-.181,-23,-24,25,11,13,.502],[-.007,.804,-1.015,18,-12,184]],
            [85,[-.018,.67,-.166,-37,-78,31,20,18,.196],[-.765,.599,-.693,-27,-19,191]],
            [90,[-.059,.704,-.102,-42,-94,31,26,23,.09],[-1.013,.612,-.02,-57,-22,193]],
            [96,[-.087,.717,-.03,-43,-113,32,24,24,.158],[-.887,.78,.176,-71,-29,189]],
            [105,[-.071,.711,.004,-36,-115,31,15,21,.189],[-.737,.8,-.07,-55,-28,187]],
            [116,[-.05,.766,.018,-23,-86,22,8,16,.387],[-.506,.907,-.356,-34,-26,174]],
            [127,[-.006,.834,.03,3,-16,18,-3,7,.571],[-.049,1.117,-.61,9,7,161]],
            [135,[.024,.86,.015,11,25,9,-5,4,.4],[.402,1.16,-.477,55,19,154]]
        ]
    },
    // The tight end of the weapon is as deliberate as the crescent.
    // Fold it along the right flank and punch the brass ferrule forward.
    6: {
        steps: [[1,4,18,.24,.21,35],[-1,17,32,-.17,-.358,-11],
                [1,28,43,.221,.173,26],[-1,46,62,-.164,-.133,-15]],
        marks: [
            [9,[.037,.833,.033,17,33,14,-11,6,.263],[.589,1.118,-.252,99,36,156]],
            [17,[.059,.774,.064,18,32,14,-13,8,.41],[.558,1.115,-.037,126,25,162]],
            [23,[.048,.762,.058,12,31,3,-14,6,.497],[.583,1.179,.055,125,29,156]],
            [27,[.019,.749,.003,17,21,13,-4,6,.327],[.318,1.157,-.207,137,19,146]],
            [31,[-.037,.724,-.121,28,33,25,-9,12,.19],[.317,1.075,-.512,141,12,147]],
            [35,[-.072,.695,-.174,32,43,33,-16,14,.235],[.267,.96,-.805,144,5,151]],
            [42,[-.061,.709,-.151,34,62,34,-11,16,.233],[.259,.935,-.687,146,8,157]],
            [54,[.022,.796,-.012,27,52,21,-6,9,.23],[.567,1.048,-.218,118,16,164]],
            [62,[.034,.837,.024,19,37,8,-6,2,.207],[.567,1.201,-.302,89,38,147]]
        ]
    },
    // Hook down inside the leading arm and step well back as the
    // waist uncoils. The two shorter beats belong to the same cut.
    7: {
        steps: [[1,1,16,.241,.287,39],[-1,26,43,-.171,.177,-9],
                [1,40,58,.201,.244,27],[-1,53,75,-.176,-.157,-13]],
        marks: [
            [8,[.059,.822,.013,19,26,4,-7,4,.32],[.56,1.219,-.29,93,58,153]],
            [16,[.075,.767,.069,32,40,-3,-11,11,.46],[.51,1.324,-.419,91,78,155]],
            [23,[.089,.769,.109,39,68,-6,-9,9,.61],[.792,1.322,-.195,26,72,171]],
            [29,[.083,.736,.075,33,85,4,-9,5,.46],[.871,1.284,.096,9,14,178]],
            [34,[.067,.703,-.008,28,86,22,-9,9,.19],[.835,1.196,-.007,-7,-36,171]],
            [37,[.049,.683,-.046,22,70,25,-7,12,.13],[.753,1.036,-.142,-10,-23,174]],
            [41,[.012,.703,-.093,11,51,24,-2,14,.18],[.602,1.007,-.57,-10,-11,190]],
            [46,[-.044,.736,-.087,-7,39,18,4,7,.31],[.352,.789,-.704,-26,-16,206]],
            [51,[-.057,.778,-.028,-17,19,12,6,3,.43],[.1,.833,-.631,-50,-17,199]],
            [60,[-.036,.842,.083,-11,4,3,3,1,.48],[-.11,.922,-.566,-63,3,171]],
            [71,[.026,.849,.076,11,-9,11,-4,4,.34],[.238,1.209,-.498,19,55,151]]
        ]
    },
    // Feint the overhead. Break towards the left shoulder on the first
    // descent, sit back on the heel, then turn the steel under the ribs.
    8: {
        steps: [[1,1,18,.227,.203,29],[-1,22,39,-.249,.055,-26],
                [1,40,55,.218,.088,16],[-1,55,72,-.213,-.103,-54],
                [1,67,86,.177,-.273,12],[-1,81,98,-.206,.056,-28],
                [1,105,125,.182,.034,14]],
        marks: [
            [10,[.014,.823,.036,17,32,13,-4,8,.27],[.544,1.021,-.41,83,29,127]],
            [21,[.037,.748,.073,22,42,24,-8,13,.4],[.581,.971,-.453,89,17,114]],
            [30,[.061,.841,.051,17,23,2,-7,1,.86],[.391,1.556,-.51,39,67,83]],
            [38,[.047,.852,.026,11,12,-10,-1,-1,1],[.211,1.906,-.368,11,114,92]],
            [49,[-.046,.791,.021,-11,-31,4,8,5,.54],[-.352,1.339,-.479,-10,58,58]],
            [56,[-.098,.731,.041,-27,-67,3,12,11,.42],[-.611,1.324,.068,-18,49,36]],
            [64,[-.108,.684,.074,-34,-91,12,12,17,.29],[-.728,1.182,.139,-31,31,17]],
            [77,[-.072,.719,-.018,-24,-99,14,11,10,.31],[-.804,1.134,.152,-46,21,3]],
            [81,[-.032,.734,-.092,-13,-84,19,7,8,.32],[-.792,1.111,-.098,-32,-1,-1]],
            [86,[.018,.721,-.129,7,-53,25,2,9,.36],[-.486,1.025,-.571,1,-9,-4]],
            [91,[.062,.714,-.134,21,-24,25,-5,13,.37],[-.137,.917,-.716,39,-3,-9]],
            [96,[.084,.737,-.118,28,7,27,-10,14,.39],[.214,.944,-.628,81,3,-7]],
            [103,[.072,.778,-.069,34,39,22,-11,11,.43],[.651,1.107,-.171,124,17,8]],
            [112,[.056,.832,-.017,29,66,15,-8,5,.48],[.691,1.333,.023,126,37,44]],
            [123,[.031,.876,-.014,17,31,7,-5,4,.31],[.512,1.305,-.349,81,49,114]]
        ]
    },
    // The weight of the crown wins for a breath. Show the heel of the
    // shears against the paving as both hands try to recover the weight.
    9: {
        steps: [[-1,4,19,-.29,-.026,-49],[1,15,32,.245,.224,39],
                [-1,35,51,-.188,-.104,-17]],
        marks: [
            [6,[.043,.76,.072,11,11,24,-5,25,.258],[.296,1.172,-.538,63,69,132]],
            [13,[.018,.697,.096,-12,-39,12,5,33,.19],[-.597,1.173,-.401,10,64,113]],
            [16,[-.005,.675,.09,-18,-54,16,6,35,.203],[-.744,1.155,-.226,-3,27,100]],
            [19,[-.032,.659,.076,-23,-59,26,6,36,.235],[-.836,1.184,.061,-23,-10,89]],
            [24,[-.068,.65,.013,-35,-58,25,9,34,.504],[-.906,.993,.306,-20,-32,85]],
            [30,[-.089,.633,-.009,-43,-72,31,9,36,.469],[-.934,.877,.192,-14,-39,87]],
            [36,[-.107,.653,-.041,-41,-68,38,5,29,.427],[-.887,.926,.096,-13,-37,83]],
            [41,[-.072,.684,-.064,-22,-61,23,7,9,.339],[-.883,1.051,.162,-8,-8,86]],
            [48,[-.01,.726,-.068,-15,-19,10,1,-1,.274],[-.42,1.244,-.387,22,68,97]],
            [55,[.041,.794,-.021,12,22,11,-4,-4,.291],[.325,1.198,-.509,86,62,149]]
        ]
    }
}

// The leap and the landing are different beats. The arms keep carrying
// the shaft for a moment after the knees take the returning weight.
function briarRetreat(t: number,d: Vec3,pose: BriarPerformance) {
    const body = [...pose.body], hilt = [...pose.hilt]
    const load = humanoidPulse(t,0,8,8,15)
    const catchStep = humanoidPulse(t,13,22,25,43)
    const cross = humanoidPulse(t,2,12,16,35)
    const hands = humanoidPulse(t,5,14,22,41)
    const sail = humanoidPulse(t,7,13,14,21)
    const bend = .79*load + catchStep
    body[0] += (.031*cross+.027*catchStep)*d.x
    body[1] = motionMix(body[1],.733,load)
    body[1] = motionMix(body[1],.798,sail)
    body[1] = motionMix(body[1],.707,catchStep)
    body[2] += (.051*cross+.017*load)*d.z
    body[3] += (9*cross+7*catchStep)*d.x
    body[4] += (12*d.x-11*d.z)*cross
    body[5] += (14-6*d.z)*bend+4*hands
    body[6] += (-9*cross+4*catchStep)*d.x
    body[7] += 7*bend
    hilt[0] -= .046*d.x*hands
    hilt[1] += .044*sail-.105*bend
    hilt[2] += .04*d.z*cross
    hilt[4] = motionMix(hilt[4],21,hands)
    hilt[5] = motionMix(hilt[5],164,hands)
    return {body,hilt}
}

// The last stride can still pull the first tick of a turn sideways.
// Keep each heel in its own plant slot even when the lead changes.
function briarGatherHeel(w: World,f: CombatView,d: Vec3,marks: HumanoidPlant[]): HumanoidPlant[] {
    const move = f.move!, t = f.age+1
    // Brake for one beat if the old walk can mask the new direction.
    if (!f.age && !f.fresh) {
        const prefix = combatPrefix(f.actor.id)
        const stride = motionVec(w.value(prefix+"vx"),0,w.value(prefix+"vz"))
        if (motionLength(stride)>f.actor.speed*.4) return []
    }
    if (!f.fresh && t===4) {
        const heel = w.body(f.actor.id+(marks[1].side===1 ? 15 : 12))!.position
        const lag = motionDot(motionSub(f.position,heel),motionRotate(motionYaw(f.yaw),d))
        if (lag>.54) marks[1].lift = t-1
    }
    // A heel already in a walking stride must touch down before it
    // can push off. Keep twelve beats for that flight even if late.
    const key = humanoidPrefix(f.actor.id)
    for (const mark of marks) {
        const which = key+(mark.side<0 ? "l" : "r")
        const begun = f.age && w.value(which+"step")>=5
        const age = w.value(which+"age")
        if (begun && age<=0) continue
        const land = begun ? t+w.value(which+"span")-age-1 :
                     Math.max(mark.land,Math.min(t+11,move.windup+move.active+move.recovery))
        if (land === mark.land) continue
        mark.z += motionTravelDelta(move,t,land) - motionTravelDelta(move,t,mark.land)
        mark.land = land
    }
    if (marks[0].side===1) marks.reverse()
    return marks
}

// The heavy boots travel in a much flatter arc than a running stride.
// Keep a little flex in each knee and leave both contact marks alone.
function briarSkim(f: CombatView,parts: MotionPart[],ground: MotionGround) {
    const t = f.age+1
    if (t <= 3 || t >= 32 || f.fresh || f.fallen || f.stagger) return
    const s = f.actor.height/humanoidBlock.height
    const b = humanoidBlock
    const reach = s*(b.thigh+b.shin-.008)
    for (const slot of [12,15]) {
        const boot = parts[slot]
        const sole = ground(boot.position)
        if (!sole || sole.normal.y < .999 || Math.abs(sole.point.y-f.position.y) > .003) continue
        const local = (z: number) => motionLocal(boot,motionVec(0,0,z*s)).y
        const height = Math.min(local(-b.toe),local(b.rear))-sole.point.y
        if (height <= .003) continue
        const ankle = motionLocal(boot,motionVec(0,b.ankle*s,b.heel*s))
        const hip = motionSub(parts[slot-2].position,ankle)
        const limit = Math.sqrt(Math.max(0,reach*reach-hip.x*hip.x-hip.z*hip.z))-hip.y
        const lower = Math.min(limit,height*.59*humanoidPulse(t,3,7,25,32))
        if (lower <= .0001) continue
        boot.position = motionSub(boot.position,motionVec(0,lower))
        const right = motionRotate(parts[slot-2].rotation,motionVec(1))
        briarBentLeg(parts,slot,s,right)
    }
}
