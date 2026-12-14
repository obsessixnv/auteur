// Compile tangent normals and roughness/metalness for six opaque materials.
// Colour comes directly from the immutable, provider-supplied atlas.
import {spawnSync} from "node:child_process";
import {join} from "node:path";
import {makeWare} from "./ware.mjs";

const folder = process.argv[2];
const input = join(folder, "station.png");
const probe = invoke("ffprobe", ["-v", "error", "-select_streams", "v:0",
    "-show_entries", "stream=width,height", "-of", "csv=p=0", input]);
const [width, height] = probe.toString().trim().split(",").map(Number);
if (!(width >= 384 && height >= 256 && width * height <= 4194304)) {
    throw new Error("expected a six-sample atlas within the import limits");
}
function invoke(program, args, data) {
    const proc = spawnSync(program, args, {input: data, timeout: 60000,
        maxBuffer: 16 * 1024 * 1024});
    if (proc.status !== 0) throw new Error(String(proc.error || proc.stderr));
    return proc.stdout;
}

const ff = ["-nostdin", "-loglevel", "error", "-threads", "1"];
const rgb = invoke("ffmpeg", [...ff, "-i", input, "-vframes", "1",
    "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]);
if (rgb.length !== width * height * 3) throw new Error("bad atlas length");
const depth = new Float64Array(width * height);
const normal = Buffer.alloc(rgb.length);
const surface = Buffer.alloc(rgb.length);

// wood, red enamel, blue paint, brass, canvas and rubber in reading order
const base = [136, 78, 91, 87, 206, 166];
const relief = [.005, .0028, .0031, .003, .009, .013];
const clamp = x => Math.max(0, Math.min(255, Math.round(x)));
for (let y = 0; y < height; ++y) {
    for (let x = 0; x < width; ++x) {
        const i = y * width + x;
        const k = 3*i;
        const material = Math.floor(y * 2 / height)*3 + Math.floor(x * 3 / width);
        const luminance = .2126 * rgb[k] + .7152 * rgb[k+1] + .0722 * rgb[k+2];
        const worn = material === 1 ? rgb[k+1] - .44*rgb[k] :
            material === 2 ? rgb[k] - .68*rgb[k+2] : 0;
        depth[i] = luminance * relief[material] - Math.max(0,worn)*.007;
        surface[k] = 255;
        surface[k+1] = clamp(base[material] + .31*(115-luminance) + Math.max(0,worn));
        surface[k+2] = material === 3 ? 237 : 0;
    }
}
for (let i = 0; i < depth.length; ++i) {
    const x = i % width, y = Math.floor(i / width);
    const dx = (depth[x ? i-1 : i] - depth[x+1 < width ? i+1 : i])*.5;
    const dy = (depth[y+1 < height ? i+width : i] - depth[y ? i-width : i])*.5;
    const unit = 127/Math.hypot(dx,dy,1);
    normal[3*i] = clamp(128 + dx*unit);
    normal[3*i+1] = clamp(128 + dy*unit);
    normal[3*i+2] = clamp(128 + unit);
}
function write(name,width,height,pixels) {
    invoke("ffmpeg", [...ff, "-f", "rawvideo", "-pixel_format", "rgb24", "-s",
        width+"x"+height, "-i", "-", "-frames:v", "1", "-threads", "1",
        "-bitexact", "-pred", "mixed", "-compression_level", "8",
        "-update", "1", "-y", join(folder,name+".png")], pixels);
}

write("station-relief",width,height,normal);
write("station-finish",width,height,surface);
const seed = Number(process.argv[3]);
if (!Number.isInteger(seed) || seed<0 || seed>=2**32) throw new Error("invalid enamelware seed");
const palette = Array.from({length:6}, (_,n)=>{
    const average=[0,0,0];
    let count=0;
    for (let y=0;y<height;y+=3) {
        for (let x=0;x<width;x+=3) {
            if (Math.abs(3*x/width-(n%3+.5))>.375 ||
                Math.abs(2*y/height-(Math.floor(n/3)+.5))>.375) continue;
            const i=3*(y*width+x);
            for (let k=0;k<3;k++) average[k]+=rgb[i+k];
            count++;
        }
    }
    return average.map(x=>Math.round(x/count));
});
makeWare(palette,seed,write);
