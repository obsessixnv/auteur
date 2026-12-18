// A 7 by 5 grid of patches. The pole holds the first column fixed.
// All 48 pivots are bodies. The previous free points are world values.
type Knot = { x:number, y:number, z:number };

function between(a:Vec3,b:Vec3):Knot {
    return {x:a.x-b.x,y:a.y-b.y,z:a.z-b.z};
}

function unit(v:Vec3):Knot {
    const n = Math.sqrt(v.x*v.x+v.y*v.y+v.z*v.z) || 1;
    return {x:v.x/n,y:v.y/n,z:v.z/n};
}

function cross(a:Vec3,b:Vec3):Knot {
    return {x:a.y*b.z-a.z*b.y,y:a.z*b.x-a.x*b.z,z:a.x*b.y-a.y*b.x};
}

function distance(q:Knot[], i:number, j:number, rest:number, strength:number) {
    const a=q[i], b=q[j];
    const x=b.x-a.x, y=b.y-a.y, z=b.z-a.z;
    const d=Math.sqrt(x*x+y*y+z*z);
    const wa = i%8===0 ? 0 : 1, wb = j%8===0 ? 0 : 1;
    if (wa+wb && d>1e-8) {
        const f=strength*(1-rest/d)/(wa+wb);
        a.x+=wa*x*f; a.y+=wa*y*f; a.z+=wa*z*f;
        b.x-=wb*x*f; b.y-=wb*y*f; b.z-=wb*z*f;
    }
    return Math.abs(d/rest-1);
}

rule("wind", w => {
    const t=(w.tick+1)/60;
    const q:Knot[]=[];
    for (let i=0; i<48; i++) {
        const id=i+10, source=w.body(id)!.position;
        const p={x:source.x,y:source.y,z:source.z};
        q.push(p);
        if (i%8===0) continue;
        const front = 7.36*t-2.85*p.x+.47*p.y;
        const gust = .7+.3*Math.cos(.82*t);
        p.x+=.966*(source.x-w.value("px"+id))+(12+12*gust)/3600;
        p.y+=.966*(source.y-w.value("py"+id))+(-9.81+4*gust*Math.sin(.71*front))/3600;
        p.z+=.966*(source.z-w.value("pz"+id))+
            (18*Math.sin(front)+8*Math.cos(1.7*front+2.7*p.y)+7*Math.sin(2*t))*gust/3600;
        w.set("px"+id,source.x);
        w.set("py"+id,source.y);
        w.set("pz"+id,source.z);
    }
    // Alternate sweep direction to reduce bias. Nearest edges carry
    // tension, diagonals resist shear and skip-one links resist bending.
    const diag=Math.sqrt(.32);
    for (let pass=0;pass<36;pass++) {
        for (let k=0;k<48;k++) {
            const i = pass%2 ? k : 47-k;
            const x=i%8;
            if (i>=16) distance(q,i,i-16,.8,.025);
            if (x>=2) distance(q,i,i-2,.8,.025);
            if (i>=8 && x>0) {
                distance(q,i,i-9,diag,.38);
                distance(q,i-1,i-8,diag,.38);
            }
            if (x) distance(q,i,i-1,.4,1);
            if (i>=8) distance(q,i,i-8,.4,1);
        }
    }
    let stretch=0;
    for (let i=0;i<48;i++) {
        const p=q[i], col=i%8;
        if (col) stretch=Math.max(stretch,distance(q,i,i-1,.4,0));
        if (i>=8) stretch=Math.max(stretch,distance(q,i,i-8,.4,0));
        // Attach each local frame to both cloth tangents, including
        // the pinned edge. The camera never sees the control spheres.
        const x=unit(between(q[col===7?i:i+1],q[col?i-1:i]));
        const up=between(q[i<40?i+8:i],q[i>=8?i-8:i]);
        const z=unit(cross(x,up)), y=cross(z,x);
        const a=z.y-y.z, b=x.z-z.x, c=y.x-x.y, d=1+x.x+y.y+z.z;
        const norm=Math.sqrt(a*a+b*b+c*c+d*d);
        const body=w.body(10+i)!;
        body.place(p.x,p.y,p.z);
        body.turn(-a/norm,-b/norm,-c/norm,d/norm);
    }
    w.set("stretch",stretch);
    const phase=t*Math.PI/6;
    w.view(1)!.look({x:1.24-2.2*Math.sin(phase), y:1.57+.75*Math.sin(.5*phase),
                     z:6.72-1.78*(1-Math.cos(phase))*.5},{x:-.1,y:2.08-.18*(1-Math.exp(-2*t)),z:0});
    w.set("ev",.085*(1-Math.cos(phase)));
    w.set("chroma",1-.06*(1-Math.cos(phase)));
});
