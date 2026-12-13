// A slow approach, picking up speed between the first and last posts.
rule("crossing", w => {
    const duration = 240;
    if (w.tick >= duration) return;
    const ease = (u: number) => .38*u + .62*u*u*(3 - 2*u);
    const now = ease(w.tick / duration);
    const fraction = (ease((w.tick + 1) / duration) - now) / (1 - now);
    const approach = (start: number, end: string) => start + (w.value(end) - start)*fraction;
    const move = (p: Vec3, goal: string) => ({
        x: approach(p.x, goal + "_x"),
        y: approach(p.y, goal + "_y"),
        z: approach(p.z, goal + "_z")
    });
    const cam = w.view(8000)!;
    cam.look(move(cam.position, "eye"), move(cam.target, "aim"));

    // All parts of the skiff rise together with the swell. The free play
    // at its cleat accommodates the two-centimetre change in water level.
    const swell = (tick: number) => .022 * Math.sin(tick * 4 * Math.PI / duration);
    const change = swell(w.tick + 1) - swell(w.tick);
    for (let id = w.value("skiff_first"); id <= w.value("skiff_last"); ++id) {
        const part = w.body(id)!;
        const p = part.position;
        part.place(p.x, p.y + change, p.z);
    }
    const dx = w.value("glide_x") / duration;
    const dy = w.value("glide_y") / duration;
    const dz = w.value("glide_z") / duration;
    for (let id = w.value("sky_first"); id <= w.value("sky_last"); ++id) {
        const bird = w.body(id)!;
        const p = bird.position;
        bird.place(p.x + dx, p.y + dy, p.z + dz);
    }
});
