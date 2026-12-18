// A sampled glTF performance layered over body dynamics. Both boots and
// both grips still belong to the same solver as the unarmed stance.
function lungeActor(i: number): CombatActor {
    const actor = sparringActor(i)
    if (i) return actor
    const moves = actor.moves.map((move): CombatMove => {
        if (move.kind !== "strike" || move.id !== 4) return move
        return {...move, windup:34, active:18, recovery:travel_lunge.length-1-52,
                advance:undefined, travel:travel_lunge, poise:57, stop:5}
    })
    return {...actor,moves}
}

function lungeLayer(height: number, picture: number): HumanoidLayer {
    // Movement already applied Travel along the facing direction. Zero
    // its translation in the visual rig so it cannot double the advance.
    const size = height / humanoidBlock.height, bind = humanoidBind(height)
    // Some tools store the first key as the node default. Keep the
    // exported control axes and scale any translated controls about that
    // same default. The costume supplies the fixed torso lengths.
    function control(name:string, source:string, parent:number, position?:Vec3): ClipDestination {
        const node = clip_lunge.nodes[clipIndex(clip_lunge,source)]
        return {name,source,parent,rotation:node.rotation,
                position:position ?? motionMul(node.position,size),offsetScale:position ? 0 : size}
    }
    const target = {nodes:[
        control("root","Travel",-1,motionVec()),
        control("pelvis","Hips",0),
        control("chest","Ribs",1,motionSub(bind[2],bind[0])),
        control("head","Gaze",2,motionSub(bind[3],bind[2])),
        control("weapon","Hilt",0)
    ]}
    const source = clipAt(clip_lunge,picture,travel_lunge.length)
    const q = clipRetarget(source,target).world
    return {pelvis:q[1], chest:q[2].rotation, head:q[3].rotation, weapon:q[4],
            lift:motionSmooth(q[4].position.y / size,1.19,1.56), gripClearance:.288*size}
}

function lungePlants(height: number): HumanoidPlant[] {
    if (travel_lunge.every(d => Math.abs(d)<1e-6)) return []
    const size = height / humanoidBlock.height
    const boot = (side: -1|1, lift:number, land:number, x:number, z:number, yaw:number) =>
        ({side,lift,land,x:x*size,z:z*size,yaw})
    return [
        boot( 1,13,35, .178,-.548, .019),
        boot(-1,35,52,-.209, .335,-.488),
        boot( 1,59,76, .168, .064, .170),
        boot(-1,76,90,-.168,-.150,-.170)
    ]
}
function lungeWish(t: number, self: CombatView, all: readonly CombatView[]): CombatIntent {
    const first = self.actor.id === sparringRig[0].id
    const aim = all[first ? 1 : 0].position
    const v = motionSub(aim,self.position)
    const advance = t>=9 && t<46 && motionLength(v)>2.89 ? .368 : 0
    return {aim,action:first && t===72 ? 4 : 0,move:motionMul(motionUnit(v),advance)}
}
function lungePose(w: World, f: CombatView, all: readonly CombatView[],
                   ground: MotionGround): MotionPart[] {
    const hero = sparringRig[0]
    if (f.actor.id !== hero.id || f.move?.id !== 4) return sparringPose(w,f,all,ground)
    return humanoidPose(w,f,{ground,tip:motionVec(0,hero.tip),stroke:"thrust",
        secondGrip:hero.grip,plants:lungePlants(f.actor.height),layer:lungeLayer(f.actor.height,f.age+1)})
}
function lunge(w: World, control?: CombatControl, options?: CombatOptions): CombatResult {
    const ground: MotionGround = options?.ground ?? (p => motionFloor(w,p,.36))
    let previous: readonly CombatView[] = []
    return combatStep(w,[lungeActor(0),lungeActor(1)],(self,all) => {
        previous = all
        return control ? control(self,all) : lungeWish(w.tick,self,all)
    }, f => lungePose(w,f,previous,ground),{...options,ground})
}
function lungeView(actors: readonly CombatView[]) {
    const camera = sparringView(actors)
    const a = actors[0]
    if (a.move?.id !== 4) return camera
    const high = humanoidPulse(a.age,3,22,32,49)
    const lift = motionVec(0,.245*high)
    return {eye:motionAdd(motionAlong(camera.eye,motionSub(camera.eye,camera.target),.188*high),lift),
            target:motionAdd(camera.target,lift),fov:camera.fov}
}
