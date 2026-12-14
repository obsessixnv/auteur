// Three-four at 120 beats/minute. Choose the closest eighth note on the
// cylinder, but strike immediately. Without a player the whole part is silent.
const low = [
    "d", "d", "e", "fs", "e", "fs",
    "g", "g", "d", "e", "g", "fs",
    "e", "fs", "g", "e", "d", "e",
    "e", "e", "fs", "g", "e", "e",

    "fs", "d", "e", "fs", "d", "fs",
    "g", "g", "fs", "e", "d", "e",
    "e", "e", "g", "e", "g", "e",
    "e", "e", "d", "d", "d", "d",
];
const high = [
    "a", "a", "b", "high_d", "a", "b",
    "b", "high_d", "high_d", "b", "b", "a",
    "b", "b", "high_d", "high_e", "high_d", "b",
    "cs", "high_d", "high_e", "cs", "a", "cs",

    "a", "b", "high_d", "high_fs", "high_d", "a",
    "b", "a", "b", "high_d", "b", "high_d",
    "b", "high_d", "high_e", "high_fs", "high_d", "b",
    "cs", "a", "high_d", "high_d", "high_d", "high_d",
];

function swingBell(part: Body, yaw: number, tilt: number) {
    // The bells are turned towards the listener, with a second local roll.
    const s = Math.sin(yaw / 2);
    const c = Math.cos(yaw / 2);
    part.turn(s * Math.sin(tilt / 2), s * Math.cos(tilt / 2),
              c * Math.sin(tilt / 2), c * Math.cos(tilt / 2));
}

function ring(w: World, player: number, pitch: string) {
    const host = w.player(1);
    const shared = player === 2 && !host.held("session_players") && host.pressed("treble");
    const hit = w.player(player).pressed("fire") || shared;
    const key = player === 1 ? "west" : "east";
    const inward = player === 1 ? 1 : -1;
    const id = w.value(key);
    const size = w.value(key + "_size");
    const bell = w.body(id)!;
    const pivot = bell.position;
    const yaw = Math.atan2(-pivot.x, -pivot.z);
    const count = w.value(key + "_count");
    const since = w.tick - w.value(key + "_last");
    const age = hit ? 0 : since;
    if (hit) {
        w.set(key + "_last", w.tick);
        w.set(key + "_count", count + 1);
    }

    // Superimpose the last three blows. Keep the notes alive independently
    // of their bell, even if the player repeats during a swing.
    let impulse = 0;
    for (let k = 0; k < 3; k++) {
        const name = key + "_note" + k;
        const fresh = hit && count % 3 === k;
        if (fresh) w.set(name, w.tick);
        const t = fresh ? 0 : w.tick - w.value(name);
        impulse += Math.sin(.223 * t) * Math.exp(-t / 23);
        const note = w.body(id + 2 + k)!;
        if (t <= 56) {
            const u = t / 56;
            const x = pivot.x + inward * (.94 + 1.41 * u + .118 * Math.sin(9 * u));
            note.place(x, pivot.y - size * 2.26 + 3.99 * u, pivot.z + .7 - 1.6 * u * u);
            swingBell(note, 0, inward * (.24 * Math.sin(u * 11) - .22));
        } else if (t === 57) {
            note.place(0, -9, 0);
        }
    }

    // A felt stop on the post side cushions the backswing.
    const tilt = inward * (impulse < 0 ? .144 : .386) * Math.tanh(impulse * 1.6);
    const tongue = tilt + inward * .289 * Math.cos(.307 * age) * Math.exp(-age / 21);
    swingBell(bell, yaw, tilt);
    swingBell(w.body(id + 1)!, yaw, tongue);

    if (hit) {
        // Sound radiates from the shoulder of the moving bell. The flash
        // belongs on the lip closest to the striking ball.
        const position = (x: number, y: number) => {
            const reach = size * (x * Math.cos(tilt) - y * Math.sin(tilt));
            return {x: pivot.x + reach * Math.cos(yaw),
                    y: pivot.y + size * (x * Math.sin(tilt) + y * Math.cos(tilt)),
                    z: pivot.z - reach * Math.sin(yaw)};
        };
        w.soundAt(pitch, position(0, -1.25), Math.min(.86, .13 + .049 * since));
        w.effect("sparks", position(inward * .925, -2.175), {x: inward, y: .55, z: .37});
    }
}

function refrain(w: World) {
    if (w.tick === 0) {
        w.music("waltz", .84);
        w.ambience("valley", .86);
    }
    const note = Math.floor((w.tick + 7) / 15) % low.length;
    ring(w, 1, low[note]);
    ring(w, 2, high[note]);
    swingBell(w.body(w.value("needle"))!, 0, .362 * Math.cos(Math.PI * (w.tick % 60) / 30));

    // Cross behind both bells once per phrase, re-entering out of view.
    const car = w.value("car");
    const t = ((w.tick + 1) % 720) / 720;
    const dx = w.value("start") * (1 - 2 * t) - w.body(car)!.position.x;
    for (let id = car; id <= w.value("last_car"); id++) {
        const part = w.body(id)!;
        const p = part.position;
        part.place(p.x + dx, p.y + dx * w.value("slope"), p.z);
    }
}
