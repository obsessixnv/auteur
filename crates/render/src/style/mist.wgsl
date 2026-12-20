// The depth attachment stores near / view distance. Reconstruct the
// unjittered world ray here, before translucent effects, weather and UI.
const MIST_VOLUMES: u32 = 32u;

struct Field {
    world_from_view: mat4x4<f32>,
    clip: vec4<f32>,
    air: vec4<f32>,   // linear scattering colour and extinction per metre
    band: vec4<f32>,  // base level, scale height, wind displacement XZ
    ground: vec4<f32>, // still air, linear colour and density
    taper: vec4<f32>,  // full below base, reciprocal thickness above it
    centres: array<vec4<f32>, 64>,
    tints: array<vec4<f32>, 64>,
    origins: array<vec4<f32>, 64>,
    axes: array<vec4<f32>, 64>,
    volumes: array<vec4<f32>, MIST_VOLUMES>,  // centre and bounding sphere radius
    radiance: array<vec4<f32>, MIST_VOLUMES>,
    profile: array<vec4<f32>, MIST_VOLUMES>,  // inverse radii and peak extinction

}
@group(0) @binding(0) var<uniform> field: Field;
@group(0) @binding(1) var depth_map: texture_depth_2d;

struct Vertex {
    @builtin(position) clip: vec4<f32>,
    @location(0) sight: vec3<f32>,
    @location(1) @interpolate(flat) lamp: vec4<f32>,
    @location(2) @interpolate(flat) tint: vec4<f32>,
    @location(3) @interpolate(flat) profile: vec4<f32>,
}

@vertex
fn volume(@builtin(vertex_index) corner:u32, @builtin(instance_index) index:u32) -> Vertex {
    let edge = 2.0 * vec2<f32>(f32(corner & 1u),f32(corner >> 1u)) - 1.0;
    var p = edge;
    var lamp = vec4<f32>(0.0);
    var tint = vec4<f32>(0.0);
    var profile = vec4<f32>(0.0);
    if index != 64u {
        var c = vec4<f32>(0.0);
        if index < 64u {
            // Bound the shadow's finite receiver region by a sphere.
            let a = field.origins[index];
            let axis = field.axes[index];
            c = vec4<f32>(a.xyz+0.5*axis.xyz,0.5*length(axis.xyz)+4.0*a.w);
            lamp = vec4<f32>(axis.xyz,-a.w);
            tint = vec4<f32>(a.xyz-field.world_from_view[3].xyz,axis.w);
        } else if index < 129u {
            c = field.centres[index-65u];
            lamp = vec4<f32>(c.xyz-field.world_from_view[3].xyz,c.w);
            tint = field.tints[index-65u];
        } else {
            let slot = index-129u;
            c = field.volumes[slot];
            lamp = vec4<f32>(c.xyz-field.world_from_view[3].xyz,c.w);
            profile = field.profile[slot];
            tint = field.radiance[slot];
        }
        let delta = c.xyz - field.world_from_view[3].xyz;
        let v = (vec4<f32>(delta,0.0) * field.world_from_view).xyz;
        if -v.z < -c.w {
            p = vec2<f32>(-3.0);
        } else if -v.z > c.w + field.clip.z {
            // A conservative projection of the bounding cube. The fragment
            // stage rejects everything outside the sphere itself.
            let uv = v.xy / (-v.z);
            let half_span = (1.0 + abs(uv)) * c.w / (-v.z - c.w);
            p = (uv + half_span * edge) * field.clip.xy;
        }
    }
    let dir = field.world_from_view * vec4<f32>(p / field.clip.xy,-1.0,0.0);
    return Vertex(vec4<f32>(p,0.0,1.0),dir.xyz,lamp,tint,profile);
}

// Periodic value noise. Both scale lengths divide the 512 metre wrap.
fn noise(p:vec2<f32>, period:u32) -> f32 {
    let lo = vec2<u32>(vec2<i32>(floor(p))) & vec2<u32>(period-1u);
    let hi = (lo + 1u) & vec2<u32>(period-1u);
    var h = vec4<u32>(lo.x,hi.x,lo.x,hi.x) + 211u * vec4<u32>(lo.yy,hi.yy);
    h = (h ^ (h >> vec4<u32>(13u))) * 0x7feb352du;
    h = (h ^ (h >> vec4<u32>(15u))) * 0x846ca68bu;
    let v = vec4<f32>(h >> vec4<u32>(8u)) * (1.0 / 16777216.0);
    let f = fract(p);
    let t = f*f*(3.0 - 2.0*f);
    return mix(mix(v.x,v.y,t.x),mix(v.z,v.w,t.x),t.y);
}

fn layer(origin:vec3<f32>, ray:vec3<f32>, d:f32)->vec4<f32> {
    let extent = min(d,96.0);
    // Quadratic spacing samples the ground near the camera more heavily.
    // Wind and structure vary along the path, including against open sky.
    var optical = 0.0;
    for (var i = 0; i < 6; i++) {
        let a = f32(i)/6.0;
        let b = f32(i+1)/6.0;
        let along = (a*a+b*b)*0.5*extent;
        let w = origin + ray*along;
        let level = (w.y-field.band.x)/field.band.y;
        let xz = w.xz - field.band.zw;
        let bank = noise(xz * 0.0625,32u);
        let detail = noise(xz*0.25 + vec2<f32>(level*0.2,0.0),128u);
        let mass = 0.78*bank+0.22*detail;
        let height = max(0.0,level + (0.53-mass)*2.65);
        let density = exp(-height) * (0.19 + 2.9*mass*mass);
        optical += density*(b*b-a*a);
    }
    let alpha = 1.0-exp(-field.air.w * optical * extent);
    return vec4<f32>(field.air.rgb*alpha,alpha);
}

// The still layer has a constant part and a linear taper. Clip the
// segment to each and integrate the taper as a trapezoid. Sorting the
// endpoints gives the same answer looking up as looking down.
fn ground_alpha(y:f32, dy:f32, d:f32)->f32 {
    let a = (y-field.taper.x)*field.taper.y;
    let delta = dy*field.taper.y;
    let lo = a+min(delta,0.0);
    let hi = a+max(delta,0.0);
    let span = abs(delta);
    // Rays wholly in the taper, including horizontal ones, use the
    // midpoint exactly. Divide only when crossing a boundary.
    var coverage = 1.0-(a+delta*0.5);
    if lo >= 1.0 {
        return 0.0;
    } else if hi <= 0.0 {
        coverage = 1.0;
    } else if lo < 0.0 {
        if hi > 1.0 {
            coverage = (0.5-lo)/span;
        } else {
            coverage = 1.0-0.5*hi*hi/span;
        }
    } else if hi > 1.0 {
        coverage = 0.5*(1.0-lo)*(1.0-lo)/span;
    }
    let optical = field.ground.w*d*coverage;
    return 1.0-exp(-optical*optical);
}

// Integrate (1 - radius^2)^2 through the ellipsoid. In unit-sphere
// coordinates t is the signed distance from the closest point on the
// ray. Both endpoints are clipped, including for a lens inside the mist.
fn integral(t:f32, a:f32) -> f32 {
    return t*(a*a + t*t*(0.2*t*t - (2.0/3.0)*a));
}

fn local_mist(v:Vertex, ray:vec3<f32>, d:f32)->vec4<f32> {
    let towards = v.lamp.xyz*v.profile.xyz;
    let scaled = ray*v.profile.xyz;
    let speed = length(scaled);
    let direction = scaled/speed;
    let closest = dot(towards,direction);
    let offset = towards - closest*direction;
    let a = 1.0-dot(offset,offset);
    if a <= 0.0 { discard; }
    let chord = sqrt(a);
    let first = max(-chord,-closest);
    let last = min(chord,d*speed-closest);
    if last <= first { discard; }
    let optical = v.profile.w * max(0.0,integral(last,a)-integral(first,a))/speed;
    let alpha = 1.0-exp(-optical);
    return vec4<f32>(v.tint.rgb*(v.tint.w*alpha),alpha);
}

@fragment
fn scatter(v:Vertex)->@location(0) vec4<f32> {
    let z = textureLoad(depth_map,vec2<i32>(v.clip.xy),0);
    let position = v.sight * (field.clip.z / max(z,0.000001));
    let gradient = cross(dpdy(position),dpdx(position));
    if v.lamp.w < 0.0 {
        // Approximate the solid angle hidden by the nearest point of
        // the capsule. The local surface normal rejects back-facing
        // receivers, including the outer face of the caster itself.
        let axis = v.lamp.xyz;
        let a = v.tint.xyz-position;
        let t = clamp(-dot(a,axis)/max(1e-8,dot(axis,axis)),0.0,1.0);
        let to_axis = a+t*axis;
        let radius = -v.lamp.w;
        let h2 = dot(to_axis,to_axis)/(radius*radius);
        if h2 >= 16.0 || h2 < 0.0001 || dot(gradient,gradient)<1e-18 {
            discard;
        }
        let cosine = saturate(dot(normalize(gradient),normalize(to_axis)));
        let amount = v.tint.w*cosine/max(1.0,h2) * (1.0-smoothstep(4.0,16.0,h2));
        return vec4<f32>(0.0,0.0,0.0,amount);
    }
    let scale = length(v.sight);
    let d = scale*field.clip.z / max(z,0.000001);
    let ray = v.sight / scale;
    if v.profile.w > 0.0 {
        return local_mist(v,ray,d);
    }
    if v.lamp.w == 0.0 {
        let origin = field.world_from_view[3].xyz;
        var drift = vec4<f32>(0.0);
        if field.air.w > 0.0 {
            drift = layer(origin,ray,d);
        }
        if field.ground.w > 0.0 {
            let alpha = ground_alpha(origin.y,ray.y*d,d);
            return drift+vec4<f32>(field.ground.rgb*alpha,alpha)*(1.0-drift.a);
        }
        return drift;
    }
    let r = v.lamp.w;
    let p = dot(ray,v.lamp.xyz);
    let delta = (v.lamp.xyz - p*ray)/r;
    let b2 = dot(delta,delta);
    if p <= 0.0 || b2>=1.0 || d<=p-r {
        discard;
    }
    // Finite chord through a source, clipped by the first visible surface.
    // Fade as the camera passes the light to avoid a full-screen flash.
    let half_chord = sqrt(1.0-b2);
    let visible = clamp((d-p)/r+half_chord,0.0,2.0*half_chord);
    let attenuation = smoothstep(0.0,0.67*r,p)*(1.0-smoothstep(64.0,100.0,p/r));
    let glow = visible*attenuation*(1.0-b2)*(1.0-b2) / (1.0+78.0*b2);
    return vec4<f32>(v.tint.rgb*(0.39*v.tint.w*glow),0.0);
}
