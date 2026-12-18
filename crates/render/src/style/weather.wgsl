// A stationary lattice seen through the moving camera. Each instance has
// one horizontal wind component, a whole number of descents per cycle and
// an individual phase. Motions match at the time and spatial wrap points.
struct Field {
    clip: mat4x4<f32>,
    view: mat4x4<f32>,
    origin: vec4<f32>, // wind minus camera in cells, phase
    wind: vec4<f32>,   // x and z m/s, pixel size at 1 m, kind
    units: vec4<f32>,  // cell size, fall speed for one descent per cycle
    cover: Cover,
}
@group(0) @binding(0) var<uniform> field: Field;

struct Sprite {
    @builtin(position) clip: vec4<f32>,
    @location(0) uv: vec2<f32>,
    @location(1) ink: vec4<f32>,
    @location(2) kind: f32,
    @location(3) relative: vec3<f32>,
}

fn noise(seed: u32) -> f32 {
    var n = seed ^ (seed >> 16u);
    n = (n ^ (n >> 15u)) * 0x7feb352du;
    n = (n ^ (n >> 16u)) * 0x846ca68bu;
    return f32(n >> 8u) * (1.0 / 16777216.0);
}

@vertex
fn particle(@builtin(vertex_index) corner: u32, @builtin(instance_index) id: u32) -> Sprite {
    let uv = 2.0 * vec2<f32>(f32(corner & 1u), f32(corner >> 1u)) - 1.0;
    let seed = (id + 1u) * 0x9e3779b9u;
    let a = noise(seed + 11u);
    let b = noise(seed + 29u);
    let c = noise(seed + 37u);
    let ash = field.wind.w > 0.0;
    let ember = ash && c > 0.79;
    let phase = field.origin.w;
    let angle = 6.2831853 * (a + phase * (6.0 + floor(b * 23.0)));
    let sway = 6.2831853 * (b + phase * (3.0 + floor(a * 13.0)));
    let falls = select(39.0 + floor(a * 25.0), 1.0 + floor(a * 4.0), ash);
    var p = vec3<f32>(noise(seed),noise(seed+1u),noise(seed+2u)) + field.origin.xyz;
    p.y -= phase * falls;
    if ash {
        p += vec3<f32>(0.42*sin(sway)+0.21*sin(angle), 0.31*cos(angle),
                       0.38*cos(sway)-0.25*sin(angle)) / field.units.x;
    }
    // Fade to zero before any particle can wrap to the opposite face.
    let world = (fract(p + 0.5) - 0.5) * field.units.x;
    let distance = length(world);
    let fade = smoothstep(0.65, 1.92, distance) * (1.0 - smoothstep(10.2, 15.7, distance));
    var pos = (field.view * vec4<f32>(world, 0.0)).xyz;
    if fade <= 0.0 || pos.z > 0.45 {
        return Sprite(vec4<f32>(2.0,2.0,0.0,1.0),uv,vec4<f32>(0.0),0.0,vec3<f32>(0.0));
    }
    let pixel = field.wind.z * max(0.2, -pos.z);
    var ink: vec4<f32>;
    if ash {
        // A tumbling flake shows a broad side then a fine edge. The hot
        // centre has a larger, very faint surround, even without bloom.
        let spin = 2.0 * angle + 0.81 * sin(sway);
        let turn = vec2<f32>(cos(spin),sin(spin));
        let wide = vec2<f32>(-turn.y,turn.x);
        let size = (0.008 + 0.017 * b*b) * select(1.0, 1.82, ember);
        let width = 0.42 + 0.58 * abs(cos(1.5*angle));
        let radius = max(size, 1.18 * pixel);
        let offset = (turn * uv.x * width + wide * uv.y) * radius;
        pos += vec3<f32>(offset, 0.0);
        let grey = mix(vec3<f32>(0.091,0.074,0.086),vec3<f32>(0.94,0.89,0.86),c);
        let hot = vec3<f32>(3.82,0.51,0.052) * (0.77 + 0.23 * sin(3.0*angle));
        ink = vec4<f32>(select(grey, hot, ember), fade * 0.81 * size / radius);
    } else {
        // Sweep during a short exposure. Construct the long edge in world
        // space, then give it a camera-facing, subpixel-filtered cross section.
        let velocity = vec3<f32>(field.wind.x, -falls*field.units.y, field.wind.y);
        let drift = (field.view * vec4<f32>(velocity,0.0)).xyz;
        let normal = cross(pos,drift);
        let right = normal * inverseSqrt(max(1e-9, dot(normal,normal)));
        let radius = 0.0031 + 0.0044 * b*b;
        let width = max(radius, 1.05 * pixel);
        pos += right * uv.x * width + drift * uv.y * (0.0061 + 0.0058 * c);
        let silver = mix(vec3<f32>(0.29,0.41,0.55),vec3<f32>(0.91,1.09,1.29),c*c);
        ink = vec4<f32>(silver, fade * (0.33 + 0.32*b) * radius / width);
    }
    // Rotate the expanded corners back to world axes. Interpolating this
    // position clips a wind-blown streak exactly where it enters the room.
    let relative = (vec4<f32>(pos,0.0) * field.view).xyz;
    return Sprite(field.clip * vec4<f32>(pos,1.0),uv,ink,select(field.wind.w,2.0,ember),relative);
}

@fragment
fn shade(input: Sprite) -> @location(0) vec4<f32> {
    if sheltered(input.relative) {
        discard;
    }
    let p = input.uv;
    var weight: f32;
    if input.kind < 0.5 {
        let t = 0.5*(1.0 + p.y);
        weight = (1.0 - smoothstep(0.0,1.0,abs(p.x))) *
                 smoothstep(0.0,0.7,t) * (1.0 - smoothstep(0.80,1.0,t));
    } else {
        let d = dot(p,p);
        let flake = 1.0 - smoothstep(0.07,0.95,d + 0.29*p.x*p.y);
        let glow = 0.86 * (1.0 - smoothstep(0.0,0.21,d)) +
                   0.14 * (1.0 - smoothstep(0.0,1.0,d));
        weight = select(flake,glow,input.kind > 1.5);
    }
    return vec4<f32>(input.ink.rgb,input.ink.a*weight);
}
