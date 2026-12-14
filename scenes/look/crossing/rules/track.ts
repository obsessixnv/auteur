// The show is a six-second tracking shot. The winding drum takes up the
// cable at constant speed. Wheel rotation is distance over rolling radius.
rule("crossing", w => {
    const duration = w.value("duration");
    if (w.tick >= duration) return;
    const player = w.player(1);
    const offset = (action:string) => player.value(action) / 1000;
    const grade = w.value("grade");
    const dx = w.value("run") / duration *
               (1 + Math.max(-.1, Math.min(.1, offset("drive"))));
    const distance = w.value("distance") + dx;
    w.set("distance", distance);
    const angle = -distance * Math.hypot(1, grade) / w.value("tyre");
    const s = Math.sin(angle * .5), c = Math.cos(angle * .5);
    const wheels = w.value("first_wheel"), end = w.value("last_car");
    for (let id=1; id<=end; ++id) {
        const part = w.body(id)!;
        const p = part.position;
        part.place(p.x + dx, p.y + dx*grade, p.z);
        if (id >= wheels) {
            if ((id-wheels)%2 === 0) part.turn(0,0,s,c);
            else part.turn(-s,c,0,0);
        }
    }

    // Roll from the uphill lamps toward the rear, drawing closer at
    // midspan. An input stream can give the camera a different path.
    const view = w.view(9000)!;
    const lens = (t:number) => {
        const fade = Math.min(1, t*6);
        const trim = fade*fade*(3-2*fade);
        return {
            x: -13.1*t + trim*offset("dolly"),
            y: 1.86*t + 2.24*t*t + trim*offset("crane"),
            z: .89*t - 1.56*Math.sin(Math.PI*t) + trim*offset("pullback")
        };
    };
    const t = w.tick/duration;
    const a = lens(t), b = lens((w.tick+1)/duration);
    const p = view.position, q = view.target;
    view.look({x:p.x + dx + b.x-a.x, y:p.y + grade*dx + b.y-a.y, z:p.z + b.z-a.z},
              {x:q.x + dx - .49/duration, y:q.y + grade*dx + .113/duration, z:q.z});
});
