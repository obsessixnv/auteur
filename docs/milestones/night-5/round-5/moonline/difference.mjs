// Read the lossless pictures in three streams. Each triplet is the
// original, a complete rebuild with a different style, and the empty sky.
import {spawn} from "node:child_process";
import {join} from "node:path";
import {readFileSync as read, writeFileSync, readdirSync} from "node:fs";
import assert from "node:assert/strict";
import {once} from "node:events";

const root = process.argv[2];
const names = ["first", "second", "sky"];
const dir = name => join(root, "studio-" + name);
const paths = readdirSync(dir("first")).filter(f => f.endsWith(".png")).sort();
assert.equal(paths.length, 720);
for (let i=0; i<720; ++i) {
    const file = "tick_" + String(i).padStart(6,"0") + ".png";
    assert.equal(file, paths[i]);
    assert(read(join(dir("second"),file)).equals(read(join(dir("again"),file))), "rebuild " + i);
}
console.log("720/720 repeated Moonline PNGs byte-identical");
const shots = read(join(root,"studies.tsv"),"utf8").trim().split("\n").slice(1).map(s => s.split("\t"));
assert.equal(new Set(shots.map(row=>row[1])).size,720);
assert.equal(new Set(shots.map(row=>row[2])).size,36);

function score(a,b,sky) {
    const gap = (p,q,i) => Math.abs(p[i]-q[i])+Math.abs(p[i+1]-q[i+1])+Math.abs(p[i+2]-q[i+2]);
    let changed = 0, visible = 0, pixels = 0, sum = 0;
    for (let i=0; i<a.length; i+=3) {
        const d=gap(a,b,i);
        // Keep only the pixels visibly occupied in BOTH takes.
        if (gap(a,sky,i)>24 && gap(b,sky,i)>24) {
            visible++;
            if (d>36) changed++;
            sum+=d;
        }
        pixels++;
    }
    return {visible, changed, percent:100*changed/visible, area:100*visible/pixels, error:sum/3/visible};
}
const decode = spawn("ffmpeg", ["-v","error","-nostdin", ...names.flatMap(name =>
    ["-threads","2","-i",join(dir(name),"tick_%06d.png")]),
    "-filter_complex_threads","2","-filter_complex","vstack=inputs=3",
    "-pix_fmt","rgb24","-threads","1","-f","rawvideo","-"],{stdio:["ignore","pipe","inherit"]});
const exit=once(decode,"exit");
const bytes = 480*270*3;
const slab = Buffer.alloc(3*bytes);
let count=0, at=0, stale=0, missing=0, faults=0;
const table=["tick\tseed\tname\tvisible\tchanged\tvisible_pct\tchanged_pct\tmean_abs_change"];
const groups=new Map();
const good = r => r.area>=2 && r.percent>=25 && r.error>=12;
for await (const part of decode.stdout) {
    let pos=0;
    while (pos<part.length) {
        const n=part.copy(slab,at,pos,Math.min(part.length,pos+slab.length-at));
        pos+=n;
        at+=n;
        if (at!==slab.length) continue;
        const [a,b,s]=[0,1,2].map(i=>slab.subarray(i*bytes,(i+1)*bytes));
        const r=score(a,b,s);
        if (!good(r)) faults++;
        if (!good(score(a,a,s))) stale++;
        if (!good(score(s,b,s))) missing++;
        const row=shots[count];
        assert.equal(Number(row[0]),count);
        if (!groups.has(row[2])) groups.set(row[2],[]);
        groups.get(row[2]).push(r);
        table.push([...row,r.visible,r.changed,r.area.toFixed(5),r.percent.toFixed(5),r.error.toFixed(5)].join("\t"));
        count++;
        at=0;
    }
}
assert.deepEqual(await exit,[0,null]);
assert.equal(at,0);
assert.equal(count,720);
writeFileSync(join(root,"differences.tsv"),table.join("\n")+"\n");
console.log("Per subject, minimum occupied area %, minimum changed foreground %, minimum foreground mean channel change /255");
for (const [name,rows] of groups) {
    assert.equal(rows.length,20);
    const low=key=>Math.min(...rows.map(r=>r[key])).toFixed(4);
    console.log(name, low("area"),low("percent"),low("error"));
}
console.log(count-faults,"of",count,"held,",stale,"stale pairs and",missing,"empty pairs refused");
assert.deepEqual([faults,stale,missing],[0,720,720]);
