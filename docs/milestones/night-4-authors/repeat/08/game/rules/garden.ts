// Sides are numbered clockwise from north. An elbow d joins d to d+1.
const dx = [0, 1, 0, -1];
const dy = [1, 0, -1, 0];

interface Bend {
    cell: number;
    entry: number;
    exit: number;
}

function trace(pipes: number[], inlet: number, outlet: number, width: number) {
    const path: Bend[] = [];
    let cell = inlet;
    let entry = 3;
    while (cell >= 0 && cell < pipes.length && path.length < pipes.length) {
        const a = pipes[cell];
        const b = (a + 1) % 4;
        if (a < 0 || (entry !== a && entry !== b)) break;
        const exit = entry === a ? b : a;
        path.push({ cell, entry, exit });
        if (cell === outlet && exit === 1) return { path, connected: true };
        const col = cell % width + dx[exit];
        if (col < 0 || col >= width) break;
        cell += dx[exit] - dy[exit] * width;
        entry = (exit + 2) % 4;
    }
    return { path, connected: false };
}

function center(w: World, i: number) {
    const column = i % w.value("columns");
    const row = Math.floor(i / w.value("columns"));
    return {
        x: w.value("first_x") + column * w.value("cell"),
        y: w.value("first_y") - row * w.value("cell")
    };
}

function select(w: World, cell: number) {
    const {x, y} = center(w, cell);
    for (const id of [330,331]) {
        const cursor = w.body(id)!;
        cursor.place(x, y, cursor.position.z);
    }
    w.set("cursor", cell);
}

function showPipe(w: World, cell: number, turn: number, wet: boolean) {
    const {x, y} = center(w, cell);
    const angle = -Math.PI * turn / 4;
    for (let k = 1; k <= 3; k++) {
        const part = w.body(200 + cell*5 + k)!;
        const offset = w.value(k === 1 ? "brass_offset" : "channel_offset");
        const visible = k === 1 || ((k === 3) === wet);
        const z = w.value(k === 1 ? "metal_depth" : "water_depth");
        part.place(x + offset * (turn <= 1 ? 1 : -1),
                   visible ? y + offset * (turn === 0 || turn === 3 ? 1 : -1) : -10, z);
        part.turn(0, 0, Math.sin(angle), Math.cos(angle));
    }
}

// White glints follow the two straight runs and quarter circle inside each elbow.
function bubbles(w: World, path: Bend[], filled: number, elapsed: number) {
    const half = w.value("cell") / 2;
    const radius = w.value("bend");
    const count = Math.min(3, Math.ceil(filled/4));
    for (let i=0; i<3; i++) {
        const bead = w.body(340+i)!;
        if (i >= count) {
            bead.place(0,-10,0);
            continue;
        }
        const u = (elapsed / 19 + i * filled / count) % filled;
        const segment = path[Math.floor(u)];
        const p = center(w,segment.cell);
        const t = u - Math.floor(u);
        let incoming = 0, outgoing = 0;
        if (t < .25) incoming = half - 4*t*(half - radius);
        else if (t > .75) outgoing = radius + (4*t-3)*(half - radius);
        else {
            const a = (t-.25)*Math.PI;
            incoming = radius * (1-Math.sin(a));
            outgoing = radius * (1-Math.cos(a));
        }
        bead.place(p.x+incoming*dx[segment.entry]+outgoing*dx[segment.exit],
                   p.y+incoming*dy[segment.entry]+outgoing*dy[segment.exit],
                   w.value("ripple_depth"));
    }
}

function floodBed(w: World, percent: number, active: boolean) {
    const cover = w.body(26)!;
    cover.place(cover.position.x,cover.position.y,active ? .02 : -1);
    const levels = w.value("levels");
    const rows = Math.floor(percent * levels / 100);
    for (let j=0; j<levels; j++) {
        const bar = w.body(30+j)!;
        const water = w.body(120+j)!;
        bar.place(bar.position.x,bar.position.y,j<rows ? .1 : -1);
        water.place(water.position.x,water.position.y,j<rows ? .625 : -1);
    }
    const y = w.value("waterline_y") + rows * w.value("rise") / levels;
    for (let j=0; j<4; j++) {
        const wave = w.body(135+j)!;
        wave.place(wave.position.x,y-(j===0 ? 0 : .18),rows ? .68 : -1);
    }
}

function risingBubbles(w: World, percent: number, elapsed: number) {
    const levels = w.value("levels");
    const rows = Math.floor(percent * levels / 100);
    const floor = w.value("waterline_y");
    const height = rows * w.value("rise") / levels;
    for (let j=0; j<7; j++) {
        const bubble = w.body(140+j)!;
        const h = (j*1.93+elapsed*(.008+j*.0015))%w.value("rise");
        bubble.place(bubble.position.x, h>.16 && h<height-.4 ? floor+h : -10,.745);
    }
}

function flower(w: World, bloom: boolean) {
    const x = w.value("face_x"), y = w.value("face_y");
    const tube = w.body(87)!;
    tube.place(tube.position.x,tube.position.y,bloom ? w.value("intake_depth") : -1);
    for (let j=0; j<8; j++) {
        const a = Math.PI*j/4;
        const r = w.value(bloom ? "bloom_radius" : "bud_radius");
        const petal = w.body(100+j)!;
        petal.place(x+r*Math.sin(a),y+r*Math.cos(a),petal.position.z);
    }
}

function replay(w: World, won: boolean) {
    return w.button("replay", won ? "IN BLOOM!   CLICK OR R TO REPLAY" :
                    "GARDEN FLOODED!   CLICK OR R TO REPLAY",
                    { x:9, y:315, width:622, height:36 });
}

rule("water", w => {
    const player = w.player(1);
    const ended = w.outcome && (w.outcome.result === "won" || w.outcome.result === "lost");
    const restart = ended && replay(w, w.outcome!.result === "won");
    const reset = restart || player.pressed("reset");
    if (ended && !reset) return;
    const cols = w.value("columns"), rows = w.value("rows");
    const limit = w.value("limit");
    const inlet = w.value("inlet"), outlet = w.value("outlet");
    let cursor = w.value("cursor");
    let turns = w.value("turns");
    let elapsed = w.value("elapsed");
    if (reset) {
        for (let i=0; i<rows*cols; i++) {
            const d = w.value("start_"+i);
            if (d>=0) {
                w.set("pipe_"+i,d);
                showPipe(w,i,d,i===inlet);
            }
        }
        select(w,inlet);
        w.set("turns",0);
        w.set("elapsed",0);
        w.set("flood",0);
        w.set("seconds",limit/60);
        w.set("filled",1);
        floodBed(w,0,false);
        risingBubbles(w,0,0);
        flower(w,false);
        bubbles(w,[],0,0);
        w.report("playing");
        w.sound("tap");
        return;
    }
    const horizontal = Number(player.pressed("right")) - Number(player.pressed("left"));
    const vertical = Number(player.pressed("down")) - Number(player.pressed("up"));
    let step = player.pressed("turn") ? 1 : player.pressed("back") ? -1 : 0;
    if (horizontal || vertical) {
        const column = Math.max(0,Math.min(cols-1,cursor%cols+horizontal));
        const row = Math.max(0,Math.min(rows-1,Math.floor(cursor/cols)+vertical));
        cursor = column + cols*row;
    }
    if (player.held("pointer_inside") && player.held("pointer_click")) {
        const px = player.value("pointer_x"), py = player.value("pointer_y");
        // View looks straight at the board and spans a 640 x 360 logical screen.
        const unit = 360 / (2*w.view(1)!.position.z*Math.tan(w.view(1)!.fov*Math.PI/360));
        const col = Math.round(((px-320)/unit-w.value("first_x"))/w.value("cell"));
        const row = Math.round(((py-180)/unit+w.value("first_y"))/w.value("cell"));
        if (col>=0 && col<cols && row>=0 && row<rows) {
            cursor = col + cols*row;
            step = 1;
        }
    }
    if (cursor !== w.value("cursor")) {
        select(w,cursor);
        if (!step) w.sound("tap");
    }
    if (w.value("pipe_"+cursor)<0) step = 0;
    if (!turns && !step) return;
    elapsed++;
    const seconds = Math.ceil((limit-elapsed)/60);
    const flood = Math.floor(elapsed*100/limit);
    w.set("elapsed",elapsed);
    if (seconds !== w.value("seconds")) {
        w.set("seconds",seconds);
        if (seconds>0 && seconds<=5) w.sound("warning");
    }
    if (elapsed === 1 || flood !== w.value("flood")) {
        w.set("flood",flood);
        floodBed(w,flood,true);
    }
    risingBubbles(w,flood,elapsed);
    const pipes: number[] = [];
    for (let i=0; i<cols*rows; i++) pipes.push(w.value("pipe_"+i));
    const previous = trace(pipes,inlet,outlet,cols).path;
    const oldFilled = w.value("filled");
    let filled = oldFilled;
    if (step) {
        pipes[cursor] = (pipes[cursor]+step+4)%4;
        w.set("pipe_"+cursor,pipes[cursor]);
        w.set("turns",++turns);
        w.sound("turn");
        for (let j=0; j<oldFilled; j++) {
            if (previous[j].cell === cursor) filled = j;
        }
    }
    const route = trace(pipes,inlet,outlet,cols);
    filled = Math.min(filled,route.path.length);
    if (elapsed % w.value("travel")===0 && filled<route.path.length) {
        filled++;
        if (filled===route.path.length && !route.connected) w.sound("pour");
    }
    if (step || filled!==oldFilled) {
        const oldWet = previous.slice(0,oldFilled).map(p=>p.cell);
        const wet = route.path.slice(0,filled).map(p=>p.cell);
        for (let i=0; i<pipes.length; i++) {
            if ((step && i===cursor) || wet.includes(i)!==oldWet.includes(i)) {
                showPipe(w,i,pipes[i],wet.includes(i));
            }
        }
        w.set("filled",filled);
    }
    bubbles(w,route.path,filled,elapsed);
    if (elapsed>=limit) {
        w.sound("flooded");
        w.report("lost");
        replay(w,false);
    } else if (route.connected && filled===route.path.length) {
        // Drain the bed when water is diverted into the flower.
        for (let id=120; id<=138; id++) {
            const water = w.body(id)!;
            water.place(water.position.x,water.position.y,-1);
        }
        risingBubbles(w,0,0);
        flower(w,true);
        w.effect("sparks",{x:w.value("face_x"),y:w.value("face_y"),z:.45});
        w.sound("bloom");
        w.report("won",limit-elapsed);
        replay(w,true);
    }
});
