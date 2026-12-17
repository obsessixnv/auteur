// The rectangle starts at source.xyz facing travel.xyz. Across and down
// span one entire image in world metres. Image coordinates start at the top.
struct Beam {
    source: vec4<f32>,   // aperture centre and gain on a receiver
    across: vec4<f32>,   // local +X scaled by width, scattering per metre
    down: vec4<f32>,     // local -Y scaled by height
    travel: vec4<f32>,   // local -Z and finite distance
    pixels: vec4<f32>,   // first pixel centre and span to last centre
}
struct Field {
    world_from_view: mat4x4<f32>,
    clip: vec4<f32>,
    beams: array<Beam,160>,
}
@group(0) @binding(0) var<uniform> field: Field;
@group(0) @binding(1) var depth_map: texture_depth_2d;
@group(0) @binding(2) var sheet: texture_2d<f32>;
@group(0) @binding(3) var linear_sampler: sampler;

struct Vertex {
    @builtin(position) clip: vec4<f32>,
    @location(0) sight: vec3<f32>,
    @location(1) @interpolate(flat) index: u32,
}

@vertex
fn prism(@builtin(vertex_index) corner:u32, @builtin(instance_index) index:u32) -> Vertex {
    let edge = vec2<f32>(f32(corner & 1u),f32(corner >> 1u));
    let beam = field.beams[index];
    let eye = field.world_from_view[3].xyz;
    var low = vec2<f32>(1.0);
    var high = vec2<f32>(-1.0);
    var beyond = false;
    var crosses = false;
    var extent = vec4<f32>(-1e30);
    for (var i = 0u; i < 8u; i++) {
        let q = beam.source.xyz - eye + beam.across.xyz*(f32(i & 1u) - 0.5)
            + beam.down.xyz*(f32((i >> 1u) & 1u) - 0.5)
            + beam.travel.xyz*(f32(i >> 2u)*beam.travel.w);
        let v = (vec4<f32>(q,0.0) * field.world_from_view).xyz;
        // Test the side planes before dividing. A parked mark far below
        // the floor can straddle near Z while remaining entirely offscreen.
        // Bounding that case by the full frame costs one image per mark.
        let xy = v.xy * field.clip.xy;
        extent = max(extent, vec4<f32>(xy, -xy) - vec4<f32>(v.z));
        if -v.z < field.clip.z {
            crosses = true;
        } else {
            beyond = true;
            let uv = (v.xy / -v.z) * field.clip.xy;
            low = min(low,uv);
            high = max(high,uv);
        }
    }
    // A conservative bound when the aperture straddles the near plane.
    var p = clamp(mix(low,high,edge),vec2<f32>(-1.0),vec2<f32>(1.0));
    if crosses { p = edge * 2.0 - 1.0; }
    if !beyond || any(extent < vec4<f32>(0.0)) { p = vec2<f32>(-2.0); }
    let dir = field.world_from_view * vec4<f32>(p / field.clip.xy,-1.0,0.0);
    return Vertex(vec4<f32>(p,0.0,1.0),dir.xyz,index);
}

fn local(beam:Beam, v:vec3<f32>) -> vec3<f32> {
    let a = beam.across.xyz;
    let b = beam.down.xyz;
    return vec3<f32>(dot(a,v) / dot(a,a), dot(b,v) / dot(b,b), dot(beam.travel.xyz,v));
}

fn pattern(beam:Beam, uv:vec2<f32>) -> vec3<f32> {
    let point = beam.pixels.xy + clamp(uv,vec2<f32>(0.0),vec2<f32>(1.0))*beam.pixels.zw;
    let p = textureSampleLevel(sheet,linear_sampler,point/vec2<f32>(textureDimensions(sheet)),0.0);
    return p.rgb*p.a;
}

// A decal has an independently authored opacity and linear radiance.
// The central slab keeps its full density. Fade at either end of the box
// and on steep faces to avoid painting nearby risers and vertical boots.
@fragment
fn paint(i:Vertex) -> @location(0) vec4<f32> {
    let beam = field.beams[i.index];
    let depth = textureLoad(depth_map,vec2<i32>(i.clip.xy),0);
    let delta = i.sight * (field.clip.z / max(0.000001,depth));
    let n = cross(dpdy(delta),dpdx(delta));
    let p = local(beam,field.world_from_view[3].xyz - beam.source.xyz + delta)
            + vec3<f32>(0.5,0.5,0.0);
    if depth <= 0.0 || any(p < vec3<f32>(0.0)) || any(p > vec3<f32>(1.0,1.0,beam.travel.w)) {
        return vec4<f32>(0.0);
    }
    let cosine = -dot(n,beam.travel.xyz) * inverseSqrt(max(1e-27,dot(n,n)));
    let face = smoothstep(0.42,0.76,cosine);
    let slab = 1.0 - smoothstep(0.69,1.0,abs(2.0*p.z/beam.travel.w-1.0));
    let at = beam.pixels.xy + p.xy * beam.pixels.zw;
    let ink = textureSampleLevel(sheet,linear_sampler,at/vec2<f32>(textureDimensions(sheet)),0.0);
    let alpha = ink.a*beam.across.w*face*slab;
    return vec4<f32>(ink.rgb*(beam.source.w*alpha),alpha);
}

// The destination colour supplies the underlying texture and shade. Only
// opaque surfaces facing the opening, within the finite shaft, gain light.
@fragment
fn illuminate(i:Vertex) -> @location(0) vec4<f32> {
    let beam = field.beams[i.index];
    let depth = textureLoad(depth_map,vec2<i32>(i.clip.xy),0);
    let delta = i.sight * (field.clip.z / max(0.000001,depth));
    let n = cross(dpdy(delta),dpdx(delta));
    let p = local(beam,field.world_from_view[3].xyz - beam.source.xyz + delta)
            + vec3<f32>(0.5,0.5,0.0);
    if depth <= 0.0 || beam.source.w == 0.0 || any(p < vec3<f32>(0.0))
        || any(p > vec3<f32>(1.0,1.0,beam.travel.w)) {
        return vec4<f32>(0.0);
    }
    let cosine = max(0.0, -dot(n,beam.travel.xyz) * inverseSqrt(max(1e-27,dot(n,n))));
    let fade = 1.0 - smoothstep(0.78,1.0,p.z/beam.travel.w);
    let light = pattern(beam,p.xy) * (cosine*beam.source.w*fade);
    return vec4<f32>(light,0.0);
}

// Intersect the actual sight line with all six sides. Integrate only
// between the near plane and the first visible surface. Never sample history.
@fragment
fn scatter(i:Vertex) -> @location(0) vec4<f32> {
    let beam = field.beams[i.index];
    if beam.across.w == 0.0 {return vec4<f32>(0.0);}
    let depth = textureLoad(depth_map,vec2<i32>(i.clip.xy),0);
    let max_t = field.clip.z / max(0.000001,depth);
    let origin = local(beam,field.world_from_view[3].xyz - beam.source.xyz) + vec3<f32>(0.5,0.5,0.0);
    let ray = local(beam,i.sight);
    let extent = vec3<f32>(1.0,1.0,beam.travel.w);
    let parallel = abs(ray) < vec3<f32>(1e-8);
    if any(parallel & ((origin < vec3<f32>(0.0)) | (origin > extent))) {
        return vec4<f32>(0.0);
    }
    let divisor = select(ray,vec3<f32>(1.0),parallel);
    let a = -origin / divisor;
    let b = (extent - origin) / divisor;
    let low = select(min(a,b),vec3<f32>(0.0),parallel);
    let high = select(max(a,b),vec3<f32>(max_t),parallel);
    let start = max(field.clip.z,max(max(low.x,low.y),low.z));
    let end = min(max_t,min(min(high.x,high.y),high.z));
    if end <= start { return vec4<f32>(0.0); }
    let step = (end - start)/field.clip.w;
    var total = vec3<f32>(0.0);
    for (var k = 0u; k < u32(field.clip.w); k++) {
        let p = origin + ray*(start+(f32(k)+0.5)*step);
        total += pattern(beam,p.xy)*(1.0-smoothstep(0.66,1.0,p.z/beam.travel.w));
    }
    let energy = 1.0 - exp(-beam.across.w * (end-start) * length(i.sight));
    return vec4<f32>(total*(energy/field.clip.w),0.0);
}
