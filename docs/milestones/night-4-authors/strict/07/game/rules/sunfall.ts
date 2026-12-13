// Coordinates are grid columns and rows, starting at the upper left.
// A turned pane is normalized at its bounding box's upper-left corner.
const panes = [
    [[0,0],[1,0],[2,0],[1,1]],
    [[0,0],[1,0],[1,1],[2,1]],
    [[0,0],[1,0],[2,0],[0,1]],
    [[0,0],[1,0],[0,1]],
    [[0,0],[1,0],[0,1],[1,1]]
];
const shortcuts = ["one", "two", "three", "four", "five"];
const messages = [
    "READY TO FIT", "PICK A PANE", "OUTSIDE FRAME", "OVERLAP",
    "PANE ALREADY SET", "WON + ARCH LIT", "LOST + NO MOVES", "NOTHING TO LIFT"
];

function extent(cells: number[][], axis: number): number {
    let edge = 0;
    for (const cell of cells) edge = Math.max(edge, cell[axis]);
    return edge;
}

function rotatePane(i: number, turns: number): number[][] {
    let cells = panes[i];
    for (let t = 0; t < turns; t++) {
        const height = extent(cells,1);
        cells = cells.map(p => [height-p[1],p[0]]);
    }
    return cells;
}

function moveSprite(w: World, id: number, x: number, y: number) {
    const body = w.body(id)!;
    const z = body.position.z;
    const s = (24-z) / 960;
    body.place((x-320)*s,(180-y)*s,z);
}

function showMessage(w: World, notice: number) {
    w.button("readout", messages[notice], { x: 58, y: 302, width: 216, height: 28 });
}

rule("sunfall", w => {
    const p = w.player(1);
    const reset = p.pressed("restart");
    if (w.outcome && w.outcome.result !== "playing" && !reset) {
        showMessage(w,w.value("notice"));
        return;
    }
    const slideX = Number(p.pressed("right")) - Number(p.pressed("left"));
    const slideY = Number(p.pressed("down")) - Number(p.pressed("up"));
    const turn = Number(p.pressed("cw")) - Number(p.pressed("ccw"));
    if (!reset && w.tick > 0 && !slideX && !slideY && !turn &&
        !p.pressed("lift") && !p.pressed("fit") && !shortcuts.some(key => p.pressed(key))) {
        showMessage(w,w.value("notice"));
        return;
    }

    // slot is the order in which the piece was set, or zero in the rack.
    const all = panes.map((_,i) => ({
        x: reset ? 1 : w.value("x"+i),
        y: reset ? 2 : w.value("y"+i),
        turns: reset ? 0 : w.value("turn"+i),
        slot: reset ? 0 : w.value("slot"+i)
    }));
    let selected = reset ? 0 : w.value("selected")-1;
    let moves = reset ? 12 : w.value("moves");
    let fitted = reset ? 0 : w.value("fitted");
    let notice = 0;
    if (reset) {
        w.report("playing");
    } else if (p.pressed("lift")) {
        const last = all.findIndex(a => a.slot === fitted);
        if (fitted > 0 && last >= 0) {
            selected = last;
            all[last].slot = 0;
            fitted--;
            w.sound("turn");
        } else notice = 7;
    } else {
        for (let i=0;i<5;i++) {
            if (!p.pressed(shortcuts[i])) continue;
            if (all[i].slot === 0) selected = i;
            else notice = 4;
        }
    }

    // Build the set of occupied locations from the actual mounted shapes.
    const used: number[] = [];
    for (let i=0;i<5;i++) {
        const a = all[i];
        if (!a.slot) continue;
        for (const d of rotatePane(i,a.turns)) used.push((a.y+d[1])*5+a.x+d[0]);
    }

    let sound = "";
    if (selected >= 0) {
        const a = all[selected];
        if (!reset && !notice && turn && selected !== 4) {
            a.turns = (a.turns + turn + 4)%4;
            moves--;
            sound = "turn";
        }
        const cells = rotatePane(selected,a.turns);
        a.x = Math.min(4-extent(cells,0),Math.max(0,a.x+(reset ? 0 : slideX)));
        a.y = Math.min(4-extent(cells,1),Math.max(0,a.y+(reset ? 0 : slideY)));
        for (const d of cells) {
            const x = a.x+d[0], y = a.y+d[1];
            if (Math.abs(x-2)>y) notice = 2;
            if (used.includes(y*5+x)) notice = 3;
        }
        if (!reset && !turn && p.pressed("fit") && !p.pressed("lift")) {
            moves--;
            if (notice === 0) {
                fitted++;
                a.slot = fitted;
                selected = -1;
                sound = "clink";
            } else sound = "bump";
        }
    }
    if (selected < 0 && !notice) notice = 1;

    let filled = 0;
    for (let i=0;i<5;i++) {
        const a = all[i];
        w.set("x"+i,a.x);
        w.set("y"+i,a.y);
        w.set("turn"+i,a.turns);
        w.set("slot"+i,a.slot);
        if (a.slot) filled+=panes[i].length;
    }
    const win = fitted === 5 && filled === 19;
    const done = win || moves === 0;
    if (done) {
        notice = win ? 5 : 6;
        w.report(win ? "won" : "lost",filled);
        sound = win ? "dawn" : "dusk";
        selected = -1;
    }
    if (sound) w.sound(sound);
    w.set("selected",selected+1);
    w.set("fitted",fitted);
    w.set("filled",filled);
    w.set("moves",moves);
    w.set("notice",notice);
    showMessage(w,notice);

    // Empty cells can show the gold preview. If a location is occupied,
    // the original pane stays visible beneath a red cross.
    const ring = selected < 0 ? -70 : 376+51*selected;
    moveSprite(w,1100,ring,114);
    moveSprite(w,1101,ring,123);
    for (let i=0;i<12;i++) moveSprite(w,1200+i,i<moves ? 368+i*20 : -50,184);
    const gold = [-60,-60,-60,-60], cross = [-60,-60,-60,-60];
    const rows = [0,0,0,0];
    for (let i=0;i<5;i++) {
        const a = all[i], cells = rotatePane(i,a.turns);
        const rack = 376+i*51;
        const check = a.slot ? rack : -80;
        moveSprite(w,1110+i,check,124);
        moveSprite(w,1120+i,check-6,127);
        moveSprite(w,1130+i,check+3,123);
        for (let j=0;j<cells.length;j++) {
            const d = cells[j];
            const rx = a.slot ? -60 : rack+(d[0]-.5*extent(cells,0))*13;
            const ry = 124+(d[1]-.5*extent(cells,1))*13;
            moveSprite(w,2000+i*10+j,rx,ry);
            moveSprite(w,2100+i*10+j,rx,ry);
            const x = a.x+d[0], y = a.y+d[1];
            let tx = a.slot || selected === i ? 74+46*x : -60;
            const ty = 71+46*y;
            if (selected === i) {
                rows[j] = ty;
                if (Math.abs(x-2)>y || used.includes(5*y+x)) {
                    cross[j] = tx;
                    tx = -60;
                } else gold[j] = tx;
            }
            const id = 3000+i*100+j*10;
            for (let n=0;n<6;n++) moveSprite(w,id+n,tx,ty);
            moveSprite(w,id+6,tx-12,ty-12);
        }
    }
    for (let j=0;j<4;j++) {
        moveSprite(w,4000+j,gold[j],rows[j]);
        for (let n=1;n<5;n++) moveSprite(w,4000+10*n+j,cross[j],rows[j]);
    }
});
