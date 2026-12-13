// Follow the car partway. The near trees cross frame faster than the peaks.
rule("crossing", w => {
    const view = w.view(9000)!;
    const duration = 240;
    if (w.tick >= duration) return;
    const t = (w.tick + 1) / duration;
    const truck = t * (0.62 + 0.38 * t * (3 - 2 * t));
    const eye = {x: 1.16 * truck, y: 0.19 * truck, z: -0.5 * truck};
    view.look(eye, {x: 0.52 * truck, y: w.value("aim_y") + 0.08 * truck, z: eye.z - 16});
    const dx = w.value("travel_x") / duration;
    const dy = w.value("travel_y") / duration;
    const dz = w.value("travel_z") / duration;
    const end = w.value("car_end");
    for (let i = 1; i <= end; i++) {
        const part = w.body(i)!;
        const p = part.position;
        part.place(p.x + dx, p.y + dy, p.z + dz);
    }
});
