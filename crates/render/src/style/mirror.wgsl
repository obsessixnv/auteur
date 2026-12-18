// Trace one coherent ray against the current frame. No random lobe,
// jitter, history buffer or dependency on the order of camera visits.
struct Field {
    world_from_view: mat4x4<f32>,
    clip: vec4<f32>,
    quality: vec4<f32>,
};
@group(0) @binding(0) var<uniform> field: Field;
@group(0) @binding(1) var depth_map: texture_depth_2d;
@group(0) @binding(2) var properties: texture_2d<u32>;
@group(0) @binding(3) var radiance: texture_2d<f32>;
@group(0) @binding(4) var filtered: sampler;
@group(0) @binding(5) var sky: texture_cube<f32>;

@vertex
fn screen(@builtin(vertex_index) i: u32) -> @builtin(position) vec4<f32> {
    let v = vec2<f32>(f32((i << 1u) & 2u), f32(i & 2u));
    return vec4<f32>(v * 2.0 - 1.0, 0.0, 1.0);
}

// The prepass packs a signed octahedral normal into two 12-bit fields.
fn normal(bits: u32) -> vec3<f32> {
    let xy = vec2<f32>(f32(bits & 4095u), f32((bits >> 12u) & 4095u)) / 2047.5 - 1.0;
    let z = 1.0 - abs(xy.x) - abs(xy.y);
    let unfolded = xy + select(vec2<f32>(-min(z,0.0)), vec2<f32>(min(z,0.0)), xy >= vec2<f32>(0.0));
    return normalize(vec3<f32>(unfolded, z));
}

fn project(p: vec3<f32>) -> vec3<f32> {
    let u = (p.xy * field.clip.xy * vec2<f32>(0.5,-0.5)) / -p.z + 0.5;
    return vec3<f32>(u, field.clip.z / -p.z);
}

fn texel(uv: vec2<f32>, size: vec2<f32>) -> vec2<i32> {
    return vec2<i32>(clamp(uv*size, vec2<f32>(0.0), size-1.0));
}

fn inside(q: vec3<f32>, size: vec2<f32>) -> f32 {
    return textureLoad(depth_map, texel(q.xy, size), 0)-q.z;
}

// Binary refinement is in screen space. Under the infinite reverse-Z
// projection reciprocal distance is linear along the screen segment.
fn trace(start: vec3<f32>, r: vec3<f32>, size: vec2<f32>) -> vec3<f32> {
    var length_m = field.quality.z;
    if r.z > 0.0001 {
        length_m = min(length_m, (-field.clip.z-start.z) / r.z);
    }
    if length_m <= 0.005 {
        return vec3<f32>(0.0);
    }
    let a = project(start);
    let b = project(start+r*length_m);
    let edge = select(a.xy, vec2<f32>(1.0)-a.xy, b.xy > a.xy);
    let reach = edge / max(abs(b.xy-a.xy),vec2<f32>(0.000001));
    let delta = (b-a)*clamp(min(reach.x,reach.y),0.0,1.0);
    let pixels = length(delta.xy*size);
    if pixels < 2.0 {
        return vec3<f32>(0.0);
    }
    let n = min(field.quality.x, max(4.0, ceil(pixels*0.25)));
    var lo = 0.0;
    for (var i = 1u; i <= u32(n); i++) {
        let f = f32(i)/n;
        var hi = mix(f,f*f,0.82);
        if inside(a+delta*hi,size) > 0.0 {
            for (var j = 0u; j < u32(field.quality.y); j++) {
                let t = (lo + hi)*0.5;
                if inside(a+delta*t,size) > 0.0 {
                    hi=t;
                } else {
                    lo=t;
                }
            }
            // A short binary search can stop many centimetres beyond a
            // plane at grazing incidence. Intersect the sampled plane in
            // the final bracket and confirm its depth at the new texel.
            // Across silhouette breaks keep the original rejection.
            var hit = a + delta*hi;
            var surface = textureLoad(depth_map,texel(hit.xy,size),0);
            if delta.z < -0.000001 {
                let t = (surface-a.z)/delta.z;
                if t >= lo && t < hi {
                    let estimate = a+delta*t;
                    let sample_z = textureLoad(depth_map,texel(estimate.xy,size),0);
                    if abs(sample_z-estimate.z) < surface-hit.z {
                        hit = estimate;
                        surface = sample_z;
                    }
                }
            }
            let d = field.clip.z / max(hit.z,0.000001);
            let thickness = abs(d-field.clip.z / max(surface,0.000001));
            let tolerance = 0.075 + 3.0*d / (size.y*field.clip.y);
            // Reject depth discontinuities at a silhouette. Do not keep
            // tracing through a nearer, unresolved blocker.
            let confidence = (1.0-smoothstep(0.35*tolerance,tolerance,thickness))
                * smoothstep(1.0,4.0,hi*pixels);
            return vec3<f32>(hit.xy,confidence);
        }
        lo=hi;
    }
    return vec3<f32>(0.0);
}

// Spread the reflected image with distance and roughness. The budget
// profile uses one bilinear tap. Keep the centre of a thin object.
fn incident(uv: vec2<f32>, radius: f32, size: vec2<f32>) -> vec3<f32> {
    let centre = textureSampleLevel(radiance,filtered,uv,0.0).rgb;
    if radius <= 0.15 || field.quality.w==0.0 {
        return centre;
    }
    let o = vec2<f32>(0.85,0.37)*min(radius,8.0);
    let a = o/size;
    let b = vec2<f32>(-o.y,o.x)/size;
    return (centre*4.0 + textureSampleLevel(radiance,filtered,uv+a,0.0).rgb
        + textureSampleLevel(radiance,filtered,uv-a,0.0).rgb
        + textureSampleLevel(radiance,filtered,uv+b,0.0).rgb
        + textureSampleLevel(radiance,filtered,uv-b,0.0).rgb)*0.125;
}

@fragment
fn mirror(@builtin(position) pos: vec4<f32>) -> @location(0) vec4<f32> {
    let pixel = vec2<i32>(pos.xy);
    let colour = textureLoad(radiance,pixel,0);
    let g = textureLoad(properties,pixel,0);
    let rough = f32(g.x>>24u) / 255.0;
    let z = textureLoad(depth_map,pixel,0);
    if rough >= 0.42 || z <= 0.0 || (g.w & 0x01000000u)!=0u || g.w==0u {
        return colour;
    }
    let size = vec2<f32>(textureDimensions(depth_map));
    let uv = pos.xy / size;
    let d = field.clip.z / z;
    let ndc = uv * vec2<f32>(2.0,-2.0) + vec2<f32>(-1.0,1.0);
    let p = vec3<f32>(ndc / field.clip.xy,-1.0) * d;
    let w = field.world_from_view;
    let basis = mat3x3<f32>(w[0].xyz,w[1].xyz,w[2].xyz);
    let n = transpose(basis)*normal(g.w);
    let v = normalize(-p);
    let facing = dot(n,v);
    if facing < 0.015 || d > field.quality.z {
        return colour;
    }
    let r = reflect(-v,n);
    let offset = max(0.002, 2.4*d/(field.clip.y*size.y));
    let hit = trace(p+n*offset,r,size);
    if hit.z <= 0.0 {
        return colour;
    }
    let border = min(min(hit.xy,1.0-hit.xy),min(uv,1.0-uv));
    let confidence = hit.z*smoothstep(0.008,0.07,min(border.x,border.y))
        * (1.0 - smoothstep(0.18,0.42,rough))
        * (1.0 - smoothstep(0.6,1.0,d/field.quality.z));
    let base = pow(unpack4x8unorm(g.x).rgb,vec3<f32>(2.2));
    let props = unpack4x8unorm(g.z);
    let metal = props.g;
    let f0 = mix(vec3<f32>(0.16*props.r*props.r),base,metal);
    let fresnel = mix(f0,vec3<f32>(1.0-rough),pow(saturate(1.0-facing),5.0));
    let reflected = incident(hit.xy,length((uv-hit.xy)*size)*rough*rough*0.34,size);
    let dir = basis*r * vec3<f32>(1.0,1.0,-1.0);
    let level = rough*f32(textureNumLevels(sky)-1u);
    let ambient = textureSampleLevel(sky,filtered,dir,level).rgb*field.clip.w;
    // The base pass already includes specular sky. Replace only the share
    // supported by this hit. Leave direct highlights and dark AO intact.
    let old = min(ambient*fresnel, colour.rgb*0.86);
    let diff = (reflected*fresnel-old) * mix(0.94,0.62,metal);
    return vec4<f32>(max(vec3<f32>(0.0),colour.rgb + diff*confidence),colour.a);
}
