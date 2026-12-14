// Millimetres per second along the horizontal. This is a staged
// miniature. As on the crossing, the wheel radius sets its rotation.
rule("arrival", w => {
    const dx = w.player(1).value("speed") / 60000;
    const grade = w.value("grade");
    const count = w.value("car");
    const wheels = w.value("wheels");
    if (dx) {
        const half = -dx * Math.hypot(1, grade) / (2 * w.value("tyre"));
        const s = Math.sin(half), c = Math.cos(half);
        for (let id=1; id<=count; ++id) {
            const item = w.body(id)!;
            const p = item.position;
            item.place(p.x+dx, p.y+dx*grade, p.z);
            if (id >= wheels) {
                const q = item.rotation;
                item.turn(0, 0, q.z*c + q.w*s, q.w*c - q.z*s);
            }
        }
    }
    const pivot = w.body(w.value("pivot"))!.position;
    const seconds = (w.tick + 1)/60;
    const pendulum = .272 * Math.sin(Math.PI * seconds / .71);
    const sweep = -(2*Math.PI/60) * seconds;
    function rotate(name:string, angle:number) {
        const item = w.body(w.value(name))!;
        const p = item.position;
        const r = Math.hypot(p.x-pivot.x, p.y-pivot.y) * (name === "hand" ? 1 : -1);
        item.place(pivot.x-r*Math.sin(angle), pivot.y+r*Math.cos(angle), p.z);
        item.turn(0, 0, Math.sin(angle/2), Math.cos(angle/2));
    }
    rotate("hand", sweep);
    rotate("rod", pendulum);
    rotate("bob", pendulum);
    rotate("cap", pendulum);
});
