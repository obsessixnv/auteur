// RIDGE LINE. A point locks in the route for a train when its centre passes.
// The train positions and switch blades follow the survey ties in game.world.
interface Point { x: number; z: number }
interface Pose extends Point { yaw: number; home: boolean }

function tie(w: World, id: number): Vec3 {
    const tie = w.body(id);
    if (!tie) throw new Error("Missing tie " + id);
    return tie.position;
}

function gap(a: Point, b: Point): number {
    return Math.hypot(b.x - a.x, b.z - a.z);
}

function lengthOf(path: Point[]): number {
    let total = 0;
    for (let i = 1; i < path.length; ++i) total += gap(path[i-1], path[i]);
    return total;
}

function sample(path: Point[], distance: number): Point {
    for (let i = 1; i < path.length; ++i) {
        const a = path[i-1], b = path[i];
        const d = gap(a,b);
        if (distance <= d) {
            const t = Math.max(0, distance / d);
            return {x:a.x + (b.x-a.x)*t, z:a.z + (b.z-a.z)*t};
        }
        distance -= d;
    }
    return path[path.length-1];
}

function locate(w: World, id: number, approach: Point[], route: number, distance: number): Pose {
    const chassis = w.body(id);
    if (!chassis || chassis.shape.kind !== "box") throw new Error("Missing chassis");
    const path = approach.concat([tie(w, route === 1 ? 29 : 30), tie(w, route === 1 ? 31 : 32)]);
    const half = chassis.shape.size.x / 2;
    const front = sample(path, distance + half);
    const rear = sample(path, distance - half);
    const centre = sample(path, Math.min(distance,lengthOf(path)));
    return {x:centre.x, z:centre.z, yaw:Math.atan2(front.z-rear.z, front.x-rear.x), home:distance >= lengthOf(path)};
}

function moveTrain(w: World, id: number, pose: Pose): void {
    const base = w.body(id);
    if (!base) return;
    const delta = pose.yaw + 2 * Math.atan2(base.rotation.y, base.rotation.w);
    const cs = Math.cos(delta), sn = Math.sin(delta);
    for (let i = 0; i < 11; i++) {
        const part = w.body(id+i);
        if (!part) continue;
        const x = part.position.x - base.position.x;
        const z = part.position.z - base.position.z;
        part.place(pose.x + x*cs - z*sn, part.position.y, pose.z + x*sn + z*cs);
        part.turn(0, -Math.sin(pose.yaw/2), 0, Math.cos(pose.yaw/2));
    }
}

function setBlade(w: World, id: number, from: number, to: number): void {
    const body = w.body(id);
    if (!body || body.shape.kind !== "box") return;
    const a = tie(w,from), b = tie(w,to);
    const yaw = Math.atan2(b.z-a.z,b.x-a.x);
    const half = body.shape.size.x / 2;
    body.place(a.x + half*Math.cos(yaw), body.position.y, a.z + half*Math.sin(yaw));
    body.turn(0, -Math.sin(yaw/2), 0, Math.cos(yaw/2));
}

// Project both chassis onto their four local axes. This also catches a
// following train hitting a parked one if D stays pointed at blue.
function trainsMeet(w: World, r: Pose, b: Pose): boolean {
    const red = w.body(100), blue = w.body(120);
    if (!red || !blue || red.shape.kind !== "box" || blue.shape.kind !== "box") return false;
    const rs = red.shape.size, bs = blue.shape.size;
    for (const axis of [r.yaw, r.yaw + Math.PI/2, b.yaw, b.yaw + Math.PI/2]) {
        const d = Math.abs((r.x-b.x)*Math.cos(axis) + (r.z-b.z)*Math.sin(axis));
        const re = rs.x*Math.abs(Math.cos(r.yaw-axis)) + rs.z*Math.abs(Math.sin(r.yaw-axis));
        const be = bs.x*Math.abs(Math.cos(b.yaw-axis)) + bs.z*Math.abs(Math.sin(b.yaw-axis));
        if (d * 2 > re + be) return false;
    }
    return true;
}

rule("dispatch", w => {
    if (w.outcome) {
        const caption = w.outcome.result === "won" ? "BOTH HOME!   LINE CLEAR"
            : !w.value("crash") ? "WRONG PLATFORM"
            : w.value("entered") ? "COLLISION AT BLUE PLATFORM" : "COLLISION AT THE BRIDGE";
        w.button("result", caption, {x:130, y:302, width:380, height:38});
        return;
    }
    const p = w.player(1);
    let running = w.value("running");
    let travel = w.value("travel");
    let ridge = w.value("ridge");
    let blueExit = w.value("exit_blue");
    let redRoute = w.value("red_route");
    let blueRoute = w.value("blue_route");
    const aLocked = travel >= gap(tie(w,20),tie(w,21));
    const aLabel = ridge ? "RIDGE" : "DIRECT";
    const aClick = w.button("a", aLocked ? "RED ON " + aLabel : "A  RED " + aLabel,
        {x:20, y:306, width:190, height:37});
    const go = w.button("go",running ? "SPACE  PAUSE" : travel ? "SPACE  RESUME" : "SPACE  START",
        {x:225, y:306, width:190, height:37});
    const dClick = w.button("d", redRoute && blueRoute ? "EXIT LOCKED" : blueExit ? "D  EXIT BLUE" : "D  EXIT RED",
        {x:430, y:306, width:190, height:37});

    if (!aLocked && (p.pressed("route") || aClick)) {
        ridge = 1-ridge;
        setBlade(w,40,21,ridge ? 23 : 22);
        w.set("ridge",ridge);
    }
    if ((!redRoute || !blueRoute) && (p.pressed("platform") || dClick)) {
        blueExit = 1-blueExit;
        setBlade(w,41,28,blueExit ? 29 : 30);
        w.set("exit_blue",blueExit);
    }
    if (p.pressed("dispatch") || go) {
        running = 1-running;
        w.set("running",running);
    }
    if (!running) return;

    travel += w.value("speed") / 60;
    const redPath = (ridge ? [20,21,23,24,27,28] : [20,21,22,27,28]).map(n => tie(w,n));
    const bluePath = [25,26,27,28].map(n => tie(w,n));
    // Each crossing samples the switch independently. 1 = blue platform, 2 = red.
    const route = blueExit ? 1 : 2;
    if (!redRoute && travel >= lengthOf(redPath)) redRoute = route;
    if (!blueRoute && travel >= lengthOf(bluePath)) blueRoute = route;
    const red = locate(w,100,redPath,redRoute || route,travel);
    const blue = locate(w,120,bluePath,blueRoute || route,travel);
    moveTrain(w,100,red);
    moveTrain(w,120,blue);
    w.set("travel",travel);
    w.set("blue_route",blueRoute);
    w.set("red_route",redRoute);
    w.set("entered", Number(blueRoute > 0) + Number(redRoute > 0));
    const arrived = Number(blue.home && blueRoute === 1) + Number(red.home && redRoute === 2);
    w.set("delivered",arrived);

    const crash = trainsMeet(w,red,blue);
    const miss = (blue.home && blueRoute !== 1) || (red.home && redRoute !== 2);
    if (crash || miss || arrived === 2) {
        w.set("crash",Number(crash));
        w.set("miss",Number(miss));
        w.set("running",0);
        w.report(arrived === 2 ? "won" : "lost",arrived);
    }
});
