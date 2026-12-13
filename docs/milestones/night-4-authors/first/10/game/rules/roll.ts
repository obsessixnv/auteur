// The assembly pivots about the centre of its top surface. Rotate the marble's
// frame with the deck, then let gravity and contacts do the rolling.
function tilt(x: number, z: number): Quat {
    const a = Math.sqrt(x*x + z*z);
    const s = a ? Math.sin(a/2) / a : 0;
    return {x:z*s, y:0, z:-x*s, w:Math.cos(a/2)};
}
function inverse(q: Quat): Quat {
    return {x:-q.x,y:-q.y,z:-q.z,w:q.w};
}
function product(a: Quat, b: Quat): Quat {
    return {
        x:a.w*b.x + a.x*b.w + a.y*b.z - a.z*b.y,
        y:a.w*b.y + a.y*b.w + a.z*b.x - a.x*b.z,
        z:a.w*b.z + a.z*b.w + a.x*b.y - a.y*b.x,
        w:a.w*b.w - a.x*b.x - a.y*b.y - a.z*b.z
    };
}
function rotate(q: Quat, p: Vec3): Vec3 {
    const x = 2*(q.y*p.z - q.z*p.y);
    const y = 2*(q.z*p.x - q.x*p.z);
    const z = 2*(q.x*p.y - q.y*p.x);
    return {
        x:p.x + q.w*x + q.y*z - q.z*y,
        y:p.y + q.w*y + q.z*x - q.x*z,
        z:p.z + q.w*z + q.x*y - q.y*x
    };
}
function approach(now: number, target: number, gain: number): number {
    return Math.abs(now-target) < 0.00005 ? target : now+(target-now)*gain;
}

// Only count a left-to-right crossing with the entire ball between the posts.
function crossed(w: World, i: number, frame: Quat, p: Vec3, radius: number): boolean {
    const a = w.body(i+4), b = w.body(i+5);
    if (!a || !b || a.shape.kind !== "box" || b.shape.kind !== "box") return false;
    const start = rotate(frame,a.position), end = rotate(frame,b.position);
    const x = w.value("prev_x"), z = w.value("prev_z");
    if (x >= start.x || p.x < start.x) return false;
    const at = z + (p.z-z) * (start.x-x) / (p.x-x);
    return at-radius >= start.z+a.shape.size.z/2 && at+radius <= end.z-b.shape.size.z/2;
}

rule("slalom", w => {
    const marble = w.body(10), deck = w.body(1), cup = w.body(5);
    if (!marble || !deck || !cup || marble.shape.kind !== "ball" ||
        deck.shape.kind !== "box" || cup.shape.kind !== "box") return;
    const r = marble.shape.radius;
    const keys = w.player(1);
    const finished = w.outcome && w.outcome.result !== "playing";
    const message = w.outcome && w.outcome.result === "won"
        ? "WON IN " + (w.value("elapsed")/60).toFixed(1) + "S    ENTER RETRIES"
        : "FELL OFF!    ENTER RETRIES";
    const clicked = finished && w.button("again",message,{x:126,y:8,width:388,height:40});
    const retry = keys.pressed("retry") || clicked;
    const brake = finished || retry || keys.held("brake");
    const dx = brake ? 0 : (keys.held("right") ? 1 : 0) - (keys.held("left") ? 1 : 0);
    const dz = brake ? 0 : (keys.held("down") ? 1 : 0) - (keys.held("up") ? 1 : 0);
    const max = w.value("max_tip") / Math.max(1,Math.sqrt(dx*dx+dz*dz));
    const oldX = w.value("tilt_x"), oldZ = w.value("tilt_z");
    const gain = brake ? 0.28 : w.value("response");
    const tx = retry ? 0 : approach(oldX,dx*max,gain);
    const tz = retry ? 0 : approach(oldZ,dz*max,gain);
    const local = inverse(tilt(oldX,oldZ)), pose = tilt(tx,tz);
    const delta = product(pose,local);
    w.set("tilt_x",tx);
    w.set("tilt_z",tz);

    const p = rotate(local,marble.position);
    const home = rotate(local,cup.position);
    const before = w.value("gates");
    let gates = retry ? 0 : before;
    if (retry) {
        if (finished) w.report("playing");
        w.set("elapsed",0);
    } else if (!finished) {
        const elapsed = w.value("elapsed") + 1;
        w.set("elapsed",elapsed);
        if (before < 2 && crossed(w,before === 0 ? 30 : 60,local,p,r)) {
            gates++;
            w.sound(gates === 1 ? "amber" : "ice");
        }
        if (gates === 2 && p.y < 0 &&
            Math.abs(p.x-home.x) < cup.shape.size.x/2 &&
            Math.abs(p.z-home.z) < cup.shape.size.z/2) {
            w.sound("cup");
            w.report("won",elapsed);
        } else if (p.y < -deck.shape.size.y) {
            w.sound("drop");
            w.report("lost",gates);
        }
    }
    w.set("gates",gates);
    w.set("prev_x",retry ? w.value("spawn_x") : p.x);
    w.set("prev_z",retry ? w.value("spawn_z") : p.z);

    const moved = tx !== oldX || tz !== oldZ;
    if (moved || before !== gates) {
        for (const body of w.bodies) {
            if (body.moves) continue;
            // Raise green lamps through the white finials and lower the cover.
            let lift = 0;
            if (body.id === 11 || body.id === 97 || body.id === 98) lift = deck.shape.size.y*((before === 2 ? 1 : 0)-(gates === 2 ? 1 : 0));
            if (body.id === 38 || body.id === 39) lift = 1.78*r*((gates >= 1 ? 1 : 0)-(before >= 1 ? 1 : 0));
            if (body.id === 68 || body.id === 69) lift = 1.78*r*((gates >= 2 ? 1 : 0)-(before >= 2 ? 1 : 0));
            if (!moved && lift === 0) continue;
            const prev = rotate(local,body.position);
            const next = rotate(pose,{x:prev.x,y:prev.y+lift,z:prev.z});
            const q = product(delta,body.rotation);
            body.place(next.x,next.y,next.z);
            body.turn(q.x,q.y,q.z,q.w);
        }
    }
    if (retry) {
        marble.stop();
        marble.place(w.value("spawn_x"),r,w.value("spawn_z"));
        marble.turn(0,0,0,1);
        return;
    }
    if (moved) {
        const next = rotate(pose,p);
        marble.place(next.x,next.y,next.z);
    }
    if (finished && p.y < -4) {
        marble.stop();
        return;
    }
    // Rolling resistance acts along the board. Leave vertical falls unimpeded.
    const retain = 1 - w.value(brake ? "brake" : "drag")/60;
    const v = rotate(local,marble.velocity);
    const speed = rotate(pose,{x:v.x*retain,y:v.y,z:v.z*retain});
    const spin = rotate(delta,marble.angularVelocity);
    marble.push(speed.x-marble.velocity.x,speed.y-marble.velocity.y,speed.z-marble.velocity.z);
    marble.spin(spin.x*retain-marble.angularVelocity.x,spin.y*retain-marble.angularVelocity.y,
                spin.z*retain-marble.angularVelocity.z);
});
