// The paint workshop shares six average colours with the soft goods.
// Everything else, including the grain and finish, is made from the seed.
export function makeWare(palette, seed, write) {
    const cell = 256, width = cell*3, height = cell*2;
    const colour = Buffer.alloc(width*height*3);
    const normals = Buffer.alloc(colour.length);
    const material = Buffer.alloc(colour.length);
    // Each batch of paint has its own flecks and surface grain.
    // Mixing in the six pigments keeps the pattern stable on reissue.
    let state = seed;
    for (const component of palette.flat()) {
        state = Math.imul(state ^ component, 16777619) >>> 0;
    }
    function noise() {
        state = (Math.imul(state,1664525) + 1013904223) >>> 0;
        return state/4294967296 - .5;
    }
    const byte = x => Math.max(0,Math.min(255,Math.round(x)));
    const paint = [135,66,73,91,92,83];
    for (let tile=0; tile<6; tile++) {
        const [r,g,b] = palette[tile];
        const phase = 6.28*noise();
        const finishDepth = .75 + (Math.max(r,g,b)-Math.min(r,g,b))/320;
        for (let y=0; y<cell; ++y) {
            const row = noise();
            for (let x=0; x<cell; ++x) {
                const px = x+cell*(tile%3), py = y+cell*Math.floor(tile/3);
                const i=3*(py*width+px);
                const grain = .17*y+1.6*Math.sin(.036*x+.007*y+phase)+.07*row;
                const mottle = Math.sin(.045*y+phase)*Math.cos(.056*x-.034*y)
                    + .6*Math.sin(.069*y+.042*x+phase);
                let d = 3*mottle + 6*noise(), relief = 3;
                if (tile===0) {
                    d = 10*Math.sin(grain)+4*Math.sin(grain*4)+7*row+14*noise();
                    relief = 11;
                } else if (tile===3) {
                    d = 17*row+10*noise()+1.5*mottle;
                    relief = 6;
                } else if (tile===1 || tile===2) {
                    d += 24*Math.max(0,noise()*21-9.5);
                    relief = 5;
                }
                colour[i] = byte(r+d);
                colour[i+1] = byte(g+d);
                colour[i+2] = byte(b+d);
                normals[i] = byte(128+noise()*relief*finishDepth);
                normals[i+1] = byte(128+noise()*relief*finishDepth);
                normals[i+2] = 255;
                material[i] = 255;
                material[i+1] = byte(paint[tile]+.12*(116-.21*r-.72*g-.07*b)+d*.5);
                material[i+2] = tile===3 ? 237 : 0;
            }
        }
    }
    write("ware",width,height,colour);
    write("ware-relief",width,height,normals);
    write("ware-finish",width,height,material);
}
