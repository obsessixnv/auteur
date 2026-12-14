// Build the pigment, roughness and normal of the loading deck. The three
// paint jobs all go on the same board joins and the same two cargo bays.
import {spawnSync} from "node:child_process";
import {join} from "node:path";

const [folder, style, key] = process.argv.slice(2);
const edition = ["stylised","semi-realistic","realistic"].indexOf(style);
if (edition < 0 || !Number.isInteger(Number(key))) throw new Error("expected look and seed");
const W=1536, H=1152, seed=Number(key);
const pigment = Buffer.alloc(3*W*H), normal = Buffer.alloc(pigment.length);
const surface = Buffer.alloc(pigment.length), depth = new Float32Array(W*H);
const [wood, cream, red, blue, gold] = [
    ["f7c977","fff2c7","eb4b38","187e89","ffb73b"],
    ["ab7244","f8dfa1","b3452e","29585c","e29b3b"],
    ["947659","e5d6b3","9e3923","28484f","d69b40"]
][edition].map(x=>Buffer.from(x,"hex"));
function hash(i,j) {
    let n=seed ^ Math.imul(i,57493187) ^ Math.imul(j,93218267);
    n=Math.imul(n^(n>>>16),0x7feb352d);
    n=Math.imul(n^(n>>>15),0x846ca68b);
    return ((n^(n>>>16))>>>0)/4294967296-.5;
}
const byte = x=>Math.max(0,Math.min(255,Math.round(x)));
const pos = x=>x-Math.floor(x);
const {abs,sin,floor,hypot} = Math;
const strength=[.1,.64,1][edition];
for (let py=0;py<H;py++) {
    // The top face has v=.5-z/15, aligned with the actual board edges.
    const z=(.5-(py+.5)/H)*15-.5;
    const course=floor(py/16), v=pos((py+.5)/16);
    const row=hash(course,py);
    const offset=hash(course,4);
    for (let px=0;px<W;px++) {
        const x=((px+.5)/W-.5)*20;
        const i=py*W+px;
        const u=(x+offset*4)/3.85;
        const a=pos(u), b=hash(course,floor(u));
        const edge=Math.min(v,1-v,a*18,(1-a)*18);
        const fleck=hash(px,py);
        const stroke=hash(floor((px+py*.64)/23),floor(py/3));
        const bend=v+.09*sin(11*u+42*b)+.036*sin(23*u+3*v);
        const knot=hypot(1.7*(a-.5-b*.65),(bend-.45+.19*b)*.23);
        const grain=sin(35*bend+sin(62*knot)*Math.max(0,2.4-16*knot)+.26*row);
        let shade= (24+25*strength)*b+strength*(11*grain+12*row+34*fleck+10*stroke);
        if (edition===1) shade=13*Math.round((shade+18*stroke)/13);
        const join = edge<.046 ? .51 : (edge<.10 ? 1.14 : 1);
        // A poster uses grouped planes of ochre. Keep fine joins only
        // every sixth plank, with no relief or metal dots between them.
        const plank = floor(course/6);
        const keyline = course%6===0 && v<.066;
        const dark = edition===0 ? (keyline ? .83 : 1) : join;
        if (edition===0) shade=13*hash(plank,5)+3*hash(plank,floor(x/5));
        let paint=wood;
        // A pair of loading bays flank a compass rose, with chipped enamel
        // over the screws and a broken cream border around the walk.
        const bay=Math.max(abs(abs(x)-6.4)-1.9,abs(z-2.65)-1.32);
        if (bay<.07) {
            paint=x>0?red:blue;
            if (bay>-.17 && pos((abs(x)+z)*1.76)<.45) paint=cream;
            if (bay>-.055) paint=gold;
        }
        const r=hypot(x,z-2.12);
        if (abs(r-1.42)<.065 || abs(r-1.56)<.018) paint=cream;
        if (r<1.38) {
            const ang=Math.atan2(x,z-2.12)*4;
            if (r < .251/(.24+abs(sin(ang)))) paint=sin(ang)*Math.cos(ang)>0?cream:blue;
            if (r<.28) paint=red;
            if (r<.185) paint=gold;
        }
        if (abs(abs(x)-4.21)<.046 && z>-3.24 && z<4.64 && pos(z*1.1)<.70) paint=cream;
        const wear=strength*(fleck*.98+.27*grain+.59*row+.23*stroke);
        if (wear>.51) paint=wood;
        let screw=(abs(Math.min(a,1-a)*18-.35)<.073 && abs(abs(v-.5)-.28)<.08);
        if (edition===0) screw=false;
        if (screw) paint=blue;
        const layer=paint===wood?0:1;
        for (let k=0;k<3;k++) pigment[3*i+k]=byte((paint[k]+shade*(1-.35*layer))*dark);
        depth[i]=Math.min(0,edge-.092)*6+.06*layer+strength*(.047*grain+.11*fleck+.04*row)
                 -(screw ? .15 : 0);
        if (edition===0) depth[i]=(keyline ? -.09 : 0)+.023*layer;
        surface[3*i]=255;
        surface[3*i+1]=byte(181+strength*29-67*layer+.74*shade);
        surface[3*i+2]=screw?172:0;
    }
}
for (let i=0;i<depth.length;i++) {
    const x=i%W, y=floor(i/W);
    const dx=(depth[x?i-1:i]-depth[x<W-1?i+1:i])*.72;
    const dy=(depth[y<H-1?i+W:i]-depth[y?i-W:i])*.72;
    const n=127/hypot(dx,dy,1);
    normal[3*i]=byte(128+n*dx);
    normal[3*i+1]=byte(128+n*dy);
    normal[3*i+2]=byte(128+n);
}
for (const [file, input] of [["deck",pigment],["deck-relief",normal],["deck-finish",surface]]) {
    const p=spawnSync("ffmpeg",["-nostdin","-v","error","-f","rawvideo","-pixel_format",
        "rgb24","-s",W+"x"+H,"-i","-","-frames:v","1","-threads","1","-bitexact",
        "-pred","mixed","-compression_level","6","-update","1","-y",join(folder,file+".png")],
        {input,timeout:60000});
    if (p.status!==0) throw new Error(String(p.error||p.stderr));
}
