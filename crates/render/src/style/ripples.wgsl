// One deterministic ring field on the horizontal world plane. Bevy 0.20.1
// deferred/types.wesl stores the octahedral normal in the low 24 alpha bits.
struct Field {
    world_from_view: mat4x4<f32>,
    clip: vec4<f32>,
    settings: vec4<f32>,
    cover: Cover,
}
@group(0) @binding(0) var<uniform> field: Field;
@group(0) @binding(1) var depth_map: texture_depth_2d;
@group(0) @binding(2) var source_map: texture_2d<u32>;

@vertex
fn screen(@builtin(vertex_index) i: u32) -> @builtin(position) vec4<f32> {
    let v = vec2<f32>(f32((i << 1u) & 2u), f32(i & 2u));
    return vec4<f32>(v * 2.0 - 1.0, 0.0, 1.0);
}

fn decode(bits: u32) -> vec3<f32> {
    let p = vec2<f32>(f32(bits & 4095u), f32((bits >> 12u) & 4095u)) * (2.0 / 4095.0) - 1.0;
    let z = 1.0 - abs(p.x) - abs(p.y);
    let offset = vec2<f32>(saturate(-z));
    return normalize(vec3<f32>(p + select(offset, -offset, p >= vec2<f32>(0.0)), z));
}

fn encode(v: vec3<f32>, flags: u32) -> u32 {
    let n = v / dot(abs(v), vec3<f32>(1.0));
    let side = select(vec2<f32>(-1.0), vec2<f32>(1.0), n.xy >= vec2<f32>(0.0));
    let oct = select((1.0 - abs(n.yx)) * side, n.xy, n.z >= 0.0);
    let q = vec2<u32>(saturate(oct * 0.5 + 0.5) * 4095.0 + 0.5);
    return (flags & 0xff000000u) | q.x | (q.y << 12u);
}

fn mix_bits(input: u32) -> u32 {
    var p = (input ^ (input >> 16u)) * 0x7feb352du;
    p = (p ^ (p >> 15u)) * 0x846ca68bu;
    return p ^ (p >> 16u);
}

fn slope(x: f32) -> f32 {
    return x * exp(-x * x);
}

fn impact_slope(world: vec2<f32>, footprint: f32) -> vec2<f32> {
    // At most one source per half metre square. Fade out each wave before
    // it touches a boundary. Choose a different centre for the next drop.
    let p = world * 2.0;
    let mask = u32(field.settings.w * 2.0) - 1u;
    let cell = vec2<u32>(vec2<i32>(floor(p))) & vec2<u32>(mask);
    let seed = mix_bits(cell.y * 65537u + cell.x + 1u);
    let count = 64u + (seed & 127u);
    let cycle = field.settings.z * f32(count) + f32(seed >> 8u) * (1.0 / 16777216.0);
    let age = fract(cycle) * (128.0 / f32(count));
    if age > 0.60 {
        return vec2<f32>(0.0);
    }
    let drop = mix_bits(seed + (u32(floor(cycle)) % count) * 0x9e3779b9u);
    let centre = 0.29 + 0.42 * vec2<f32>(f32(drop & 65535u), f32(drop >> 16u)) / 65535.0;
    let offset = (fract(p) - centre) * 0.5;
    let r = length(offset);
    if r >= 0.144 {
        return vec2<f32>(0.0);
    }
    let width = 0.009 + 0.007 * age + 0.36 * footprint;
    let front = r - age * 0.235;
    let ring = slope(front / width) - 0.49 * slope((front + 0.032) / width);
    let envelope = smoothstep(0.0, 0.045, age) * (1.0 - smoothstep(0.14, 0.60, age));
    let damping = (1.0 - smoothstep(0.11, 0.144, r)) * (0.012 / width);
    return offset * (ring * envelope * damping / max(0.009, r));
}

@fragment
fn impact(@builtin(position) pos: vec4<f32>) -> @location(0) u32 {
    let pixel = vec2<i32>(pos.xy);
    let ndc = pos.xy / vec2<f32>(textureDimensions(depth_map)) * vec2<f32>(2.0, -2.0) + vec2<f32>(-1.0, 1.0);
    let z = textureLoad(depth_map, pixel, 0);
    let d = field.clip.z / max(0.00001, z);
    let ray = vec4<f32>(ndc / field.clip.xy, -1.0, 0.0);
    let world = field.world_from_view[3].xz + (field.world_from_view * ray).xz * d;
    let footprint = max(length(dpdx(world)), length(dpdy(world)));
    if z <= 0.0 || d >= 21.0 || footprint >= 0.065 {
        return 0u;
    }
    let raw = textureLoad(source_map, pixel, 0);
    let rough = f32(raw.r >> 24u) / 255.0;
    let metal = f32((raw.b >> 8u) & 255u) / 255.0;
    let limit = field.settings.y;
    if (raw.a & 0x01000000u) != 0u || metal >= 0.55 || rough >= limit {
        return 0u;
    }
    let n = decode(raw.a);
    if n.y <= 0.7 {
        return 0u;
    }
    let wet = smoothstep(0.70, 0.94, n.y) * (1.0 - smoothstep(limit - 0.06, limit, rough));
    let visible = (1.0 - smoothstep(11.0, 21.0, d)) * (1.0 - smoothstep(0.022, 0.065, footprint));
    let slope_xz = impact_slope(world, footprint) * (0.26 * field.settings.x * wet * visible);
    if dot(slope_xz, slope_xz) < 0.00000025 {
        return 0u;
    }
    return encode(n + vec3<f32>(slope_xz.x, 0.0, slope_xz.y), raw.a);
}

@fragment
fn stamp(@builtin(position) pos: vec4<f32>) -> @location(0) vec4<u32> {
    // A nonzero upward normal cannot encode as zero.
    let packed = textureLoad(source_map, vec2<i32>(pos.xy), 0).r;
    if packed == 0u {
        discard;
    }
    // Clip only the surviving rings. Keeping this out of impact preserves
    // the arithmetic of the original slope field on every exposed surface.
    if field.cover.low_count.w > 0.0 {
        let ndc = pos.xy / vec2<f32>(textureDimensions(depth_map)) * vec2<f32>(2.0, -2.0) + vec2<f32>(-1.0, 1.0);
        let z = textureLoad(depth_map, vec2<i32>(pos.xy), 0);
        let d = field.clip.z / max(0.00001, z);
        let ray = vec4<f32>(ndc / field.clip.xy, -1.0, 0.0);
        // Include receiver height and omit the wrapped world origin.
        if sheltered((field.world_from_view * ray).xyz * d) {
            discard;
        }
    }
    return vec4<u32>(0u, 0u, 0u, packed);
}
