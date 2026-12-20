// One diffuse bounce in world space. The sun and environment already
// illuminate the PBR image. This pass replaces some incident sky light
// with what is reflected from the closest surface in that direction.
enable wgpu_ray_query;

// Prefix of the Bevy 0.20 view uniform. The rest of the block is unused.
struct View {
    clip_from_world: mat4x4f,
    unjittered_clip_from_world: mat4x4f,
    world_from_clip: mat4x4f,
    world_from_view: mat4x4f,
    view_from_world: mat4x4f,
    clip_from_view: mat4x4f,
    view_from_clip: mat4x4f,
    eye: vec3f,
    exposure: f32,
}

@group(0) @binding(0) var<uniform> view: View;
@group(0) @binding(1) var depth: texture_depth_2d;
@group(0) @binding(2) var normals: texture_2d<f32>;
@group(0) @binding(3) var scene: acceleration_structure;
@group(0) @binding(4) var<storage, read> surfaces: array<vec4f>;
@group(0) @binding(5) var<storage, read> faces: array<vec4f>;
@group(0) @binding(6) var image: texture_2d<f32>;
@group(0) @binding(7) var indirect: texture_2d<f32>;

const SUN = vec3f(SUN_DIRECTION);
const SUN_LUX = SUN_ILLUMINANCE;
const PI = 3.14159265;
const RANGE = 4.0;
const SAMPLES = 12u;
const EPS = 0.002;

@vertex
fn fullscreen(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f {
    let v = vec2f(f32((i << 1u) & 2u), f32(i & 2u));
    return vec4f(v * 2.0 - 1.0, 0.0, 1.0);
}

// All triangle inputs are opaque. Proceed goes directly to the nearest
// committed intersection, also when the geometry is outside this view.
fn trace(p: vec3f, direction: vec3f) -> RayIntersection {
    var q: ray_query;
    rayQueryInitialize(&q, scene, RayDesc(1u, 255u, EPS, RANGE, p, direction));
    _ = rayQueryProceed(&q);
    return rayQueryGetCommittedIntersection(&q);
}

fn sunlight(p: vec3f, n: vec3f) -> f32 {
    let c = dot(n, SUN);
    if c <= 0.0 { return 0.0; }
    var q: ray_query;
    // Terminate on the first blocker. The sun can be obscured by objects
    // well beyond the local radius used for the diffuse bounce.
    rayQueryInitialize(&q, scene, RayDesc(5u, 255u, EPS, 160.0, p, SUN));
    _ = rayQueryProceed(&q);
    let hit = rayQueryGetCommittedIntersection(&q);
    return select(0.0, c, hit.kind == 0u);
}

fn sky(n: vec3f) -> vec3f {
    // Smooth irradiance estimate, after the camera exposure, for surfaces
    // at a secondary hit. The camera still sees the filtered cubemap.
    return mix(vec3f(0.18, 0.205, 0.235), vec3f(0.44, 0.60, 0.79), n.y * 0.5 + 0.5);
}

fn n_at(pixel: vec2i) -> vec3f {
    return normalize(textureLoad(normals, pixel, 0).xyz * 2.0 - 1.0);
}

@fragment
fn gather(@builtin(position) frag: vec4f) -> @location(0) vec4f {
    let pixel = vec2i(frag.xy);
    let z = textureLoad(depth, pixel, 0);
    if z <= 0.0 { return vec4f(1.0); }
    let uv = frag.xy / vec2f(textureDimensions(depth));
    let ndc = uv * vec2f(2.0, -2.0) + vec2f(-1.0, 1.0);
    let wp = view.world_from_clip * vec4f(ndc, z, 1.0);
    let n = n_at(pixel);
    let p = wp.xyz / wp.w + n * EPS;
    let axis = select(vec3f(0.0, 1.0, 0.0), vec3f(0.0, 0.0, 1.0), abs(n.y) > 0.93);
    let t = normalize(cross(axis, n));
    let b = cross(n, t);
    let sun = SUN_LUX * view.exposure / PI * vec3f(1.0, 0.906, 0.768);
    let room = sky(n);
    let baseline = room + sun * sunlight(p, n);
    // Rotate the sampling spiral between pixels. No previous frame or
    // changing random state is needed after a cut or a seek.
    let noise = fract(52.982 * fract(dot(frag.xy, vec2f(0.06711056, 0.00583715))));
    let turn = 2.0 * PI * noise;
    var change = vec3f(0.0);
    for (var i = 0u; i < SAMPLES; i++) {
        let u = (f32(i) + fract(noise * 19.0 + 0.5)) / f32(SAMPLES);
        let a = 2.39996323 * f32(i) + turn;
        let dir = sqrt(u) * (t * cos(a) + b * sin(a)) + n * sqrt(1.0 - u);
        let hit = trace(p, dir);
        if hit.kind == 0u { continue; }
        let m = surfaces[hit.instance_custom_data];
        let index = bitcast<u32>(m.a) + hit.primitive_index;
        let triangle = faces[index];
        let local = triangle.xyz;
        let tint = vec3f(1.0) - unpack4x8unorm(u32(triangle.w)).rgb;
        let inv = hit.world_to_object;
        let normal_matrix = transpose(mat3x3f(inv[0], inv[1], inv[2]));
        let nw = normal_matrix * local;
        let face = nw * inverseSqrt(max(1e-12, dot(nw, nw)));
        let outward = select(face, -face, dot(face, dir) > 0.0);
        let surface = p + hit.t * dir + EPS * outward;
        let incoming = sky(outward) * 0.72 + sun * sunlight(surface, outward);
        let weight = 1.0 - smoothstep(1.25, RANGE, hit.t);
        change += weight * (m.rgb * tint * incoming - room);
    }
    // Preserve the textured receiver, including detail finer than a
    // quantised face colour. Clamp extreme energy loss in enclosed corners.
    let ratio = 1.0 + change / (f32(SAMPLES) * baseline);
    return vec4f(clamp(ratio, vec3f(0.12), vec3f(3.0)), 1.0);
}

@fragment
fn apply_light(@builtin(position) frag: vec4f) -> @location(0) vec4f {
    let pixel = vec2i(frag.xy);
    let z = textureLoad(depth, pixel, 0);
    let c = textureLoad(image, pixel, 0);
    if z <= 0.0 { return c; }
    let n = n_at(pixel);
    let high = vec2i(textureDimensions(depth)) - 1;
    var sum = vec3f(0.0);
    var total = 0.0;
    for (var y = -2; y <= 2; y++) {
        for (var x = -2; x <= 2; x++) {
            let at = clamp(pixel + vec2i(x, y), vec2i(0), high);
            let d = textureLoad(depth, at, 0);
            let plane = clamp(1.0 - abs(d - z) / (0.03 * z), 0.0, 1.0);
            let edge = smoothstep(0.80, 0.98, dot(n_at(at), n));
            let w = plane * edge * f32((3-abs(x)) * (3-abs(y)));
            sum += w * textureLoad(indirect, at, 0).rgb;
            total += w;
        }
    }
    return vec4f(c.rgb * (sum / max(total, 1.0)), c.a);
}
