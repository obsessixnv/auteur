// Carriage 07 brakes to a stop on the far line. The luggage cart
// moves across the foreground. Only the wheel of cheese is dynamic.
rule("arrive", w => {
    const time = w.value("rail_time");
    if (w.tick === 0) {
        w.ambience("breeze", .48);
        w.sound("bell");
    }
    const caller = w.value("call");
    if (caller) {
        w.soundAt("bell", {x: caller*8, y: 3, z: 8}, .82);
        w.set("call", 0);
    }
    if (w.tick >= time) return;
    const floor = w.body(172)!;
    const left = time - w.tick;
    const dx = (w.value("rail_stop") - floor.position.x) * (2*left - 1) / (left*left);
    const grade = w.value("rail_grade");
    const angle = -(floor.position.x + dx) * Math.hypot(1, grade) / w.value("rolling_radius");
    for (const part of w.bodies) {
        if (part.id > 552) break;
        const p = part.position;
        part.place(p.x + dx, p.y + dx*grade, p.z);
        if (part.id >= 545) part.turn(0, 0, Math.sin(angle/2), Math.cos(angle/2));
    }
});

rule("dispatch", w => {
    const route = w.value("route");
    if (!route || w.outcome) return;
    const age = w.value("elapsed");
    w.set("elapsed", age + 1);
    const cheese = w.body(2300)!;
    const pivot = w.body(2100)!.position;
    if (age === 0) w.sound("latch");

    if (route === 2) {
        // The entire level platform ascends on the express cable.
        const dy = Math.min(.075, age * .002);
        for (let id=2100; id<=2107; ++id) {
            const part = w.body(id)!;
            const p = part.position;
            part.place(p.x, p.y + dy, p.z);
        }
        if (cheese.position.y > 8) {
            w.sound("bell");
            w.report("summit");
        }
        return;
    }

    // Turn the rack around its axle. Gravity takes over from here.
    if (age < 42) {
        const pitch = -.38 * route / 42;
        const a = pitch*(age+1);
        const c = Math.cos(pitch), s = Math.sin(pitch);
        for (let id=2100; id<=2107; ++id) {
            const part = w.body(id)!;
            const p = part.position;
            const x = p.x-pivot.x, y = p.y-pivot.y;
            part.place(pivot.x + c*x-s*y, pivot.y + s*x+c*y, p.z);
            part.turn(0, 0, Math.sin(a/2), Math.cos(a/2));
        }
    }

    // A second set of hands on the same keyboard, or a second stream.
    const holding = (key: string) => w.player(1).held(key) || w.player(2).held(key);
    const direction = (holding("right") ? 1 : 0) - (holding("left") ? 1 : 0);
    const limit = w.value("cart_limit");
    const cart = w.body(2200)!;
    const x = cart.position.x;
    const stop = Math.max(-limit, Math.min(limit, x + direction*w.value("cart_speed")/60));
    if (stop !== x) {
        const a = -stop/w.value("rolling_radius");
        for (let id=2200; id<=2215; ++id) {
            const part = w.body(id)!;
            const p = part.position;
            part.place(p.x + stop-x, p.y, p.z);
            if (id === 2211 || id === 2212) part.turn(0, 0, Math.sin(a/2), Math.cos(a/2));
        }
    }

    // A glance off an end board does not count. The wheel has to
    // sit on the bed inside the cart for a quarter of a second.
    const p = cheese.position;
    const seated = w.touching(cheese.id, cart.id) && Math.abs(p.x-x) < .57;
    const rest = seated ? w.value("seated")+1 : 0;
    w.set("seated", rest);
    if (rest === 1) {
        w.effect("dust", {x:p.x, y:cart.position.y, z:p.z});
        w.soundAt("latch", p);
    }
    if (rest === 15) {
        w.sound("chord");
        w.report(x > 0 ? "pasture" : "fondue");
    } else if (p.y < -2) {
        w.soundAt("latch", p);
        w.report("valley");
    }
});
