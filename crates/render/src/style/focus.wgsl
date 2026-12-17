// Thin-lens blur in linear colour, before bloom and the 2D camera.
// Radius is signed in display pixels. The foreground has negative CoC.
struct Optical {
    lens: vec4<f32>,
    // Unit disc coordinates and the fraction of the disc represented.
    taps: array<vec4<f32>, 45>,
}
@group(0) @binding(0) var<uniform> optical: Optical;
@group(0) @binding(1) var depth_map: texture_depth_2d;
@group(0) @binding(2) var linear_clamp: sampler;
@group(0) @binding(3) var picture: texture_2d<f32>;
@group(0) @binding(4) var distant: texture_2d<f32>;
@group(0) @binding(5) var close: texture_2d<f32>;

@vertex
fn screen(@builtin(vertex_index) i: u32) -> @builtin(position) vec4<f32> {
    let v = vec2<f32>(f32((i << 1u) & 2u), f32(i & 2u));
    return vec4<f32>(v * 2.0 - 1.0, 0.0, 1.0);
}

fn radius(pixel: vec2<i32>) -> f32 {
    let lens = optical.lens;
    let z = textureLoad(depth_map, pixel, 0);
    return clamp(lens.y * (1.0 - z * lens.x), -lens.z, lens.z);
}

// A half-size tap stores one layer. Keep a blurred foreground silhouette
// in preference to a distant point shining through its edge.
@fragment
fn sieve(@builtin(position) pos: vec4<f32>) -> @location(0) vec4<f32> {
    let top = vec2<i32>(pos.xy) * 2;
    let last = vec2<i32>(textureDimensions(picture)) - 1;
    var q: array<vec4<f32>, 4>;
    var nearest = optical.lens.z;
    var farthest = -optical.lens.z;
    for (var i = 0; i < 4; i++) {
        let p = min(last, top + vec2<i32>(i & 1, i >> 1u));
        let r = radius(p);
        q[i] = vec4<f32>(textureLoad(picture, p, 0).rgb, r);
        nearest = min(nearest, r);
        farthest = max(farthest, r);
    }
    let chosen = select(farthest, nearest, nearest < -0.75);
    var total = vec4<f32>(0.0);
    for (var i = 0; i < 4; i++) {
        let w = 1.0 - smoothstep(0.55, 2.5, abs(chosen - q[i].a));
        total += vec4<f32>(q[i].rgb, 1.0) * w;
    }
    return vec4<f32>(total.rgb / total.a, chosen);
}

struct Layers {
    @location(0) back: vec4<f32>,
    @location(1) front: vec4<f32>,
}

// Each sample is a disc of confusion. Only its covered part contributes.
// Accumulate the two sides of the focus plane independently. The final
// receiver decides which distant colours may cover it at full resolution.
@fragment
fn iris(@builtin(position) pos: vec4<f32>) -> Layers {
    let step = 1.0 / vec2<f32>(textureDimensions(picture));
    let uv = pos.xy * step;
    let centre = textureLoad(picture, vec2<i32>(pos.xy), 0);
    let extent = optical.lens.z;
    var behind = vec4<f32>(0.0);
    var nearer = vec4<f32>(0.0);
    for (var i = 0; i < 45; i++) {
        let tap = optical.taps[i];
        let q = textureSampleLevel(picture, linear_clamp, uv + tap.xy * step * (0.5 * extent), 0.0);
        let d = tap.z * extent;
        let area = tap.w * extent * extent;
        let far_radius = min(centre.a, q.a);
        let f = smoothstep(-1.3, 1.3, far_radius - d) * smoothstep(0.1, 1.5, far_radius);
        let n = smoothstep(-1.3, 1.3, -q.a - d) * smoothstep(0.65, 2.8, -q.a);
        let weight = area / max(1.0, q.a * q.a);
        let colour = vec4<f32>(q.rgb, 1.0);
        behind += colour * (f * weight);
        nearer += colour * (n * weight);
    }
    var out: Layers;
    // The alpha of each half-resolution plane is its own coverage. Keep the
    // colour premultiplied so upsampling cannot pull in a black neighbour.
    out.back = behind / max(0.001, behind.a);
    out.front = nearer / max(1.0, nearer.a);
    return out;
}

@fragment
fn resolve(@builtin(position) pos: vec4<f32>) -> @location(0) vec4<f32> {
    let pixel = vec2<i32>(pos.xy);
    let original = textureLoad(picture, pixel, 0);
    // Use the physical pitch even for an odd viewport.
    let uv = pos.xy / (vec2<f32>(textureDimensions(distant)) * 2.0);
    let back = textureSampleLevel(distant, linear_clamp, uv, 0.0);
    let front = textureSampleLevel(close, linear_clamp, uv, 0.0);
    let r = radius(pixel);
    let clear = mix(original.rgb, back.rgb / max(back.a, 0.001),
                    smoothstep(0.75, 3.0, r) * smoothstep(0.0, 0.35, back.a));
    let cover = max(front.a, smoothstep(1.0, 3.2, -r) * smoothstep(0.03, 0.4, front.a));
    return vec4<f32>(mix(clear, front.rgb / max(0.001, front.a), cover), original.a);
}
