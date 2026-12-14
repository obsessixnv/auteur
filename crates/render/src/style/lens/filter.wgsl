// Every pass uses a filtered clamp-to-edge sampler and a single source level.
@group(0) @binding(0) var frame: texture_2d<f32>;
@group(0) @binding(1) var linear_clamp: sampler;

fn colour(uv: vec2f) -> vec4f {
    return textureSampleLevel(frame, linear_clamp, uv, 0.0);
}

fn spacing() -> vec2f {
    return 1.0 / vec2f(textureDimensions(frame));
}

// Apply a soft knee in exposed linear light before averaging. A narrow
// moving glint can light up a whole pixel even if its neighbours are black.
fn bright(uv: vec2f) -> vec3f {
    let c = max(colour(uv).rgb, vec3f(0.0));
    let peak = max(c.r, max(c.g, c.b));
    let over = peak - 0.88;
    let knee = clamp(over + 0.25, 0.0, 0.5);
    let response = min(max(over, knee * knee), 8.0);
    return c * (response / max(peak, 0.001));
}

@fragment
fn highlights(@location(0) uv: vec2f) -> @location(0) vec4f {
    let a = 0.5 * spacing();
    let b = vec2f(a.x, -a.y);
    let light = bright(uv - a) + bright(uv + a) + bright(uv - b) + bright(uv + b);
    return vec4f(0.25 * light, 1.0);
}

// Overlapping footprints keep the wider glow from jumping between cells.
fn blur(uv: vec2f, radius: f32) -> vec3f {
    let a = radius * spacing();
    let b = vec2f(a.x, -a.y);
    let taps = colour(uv - a) + colour(uv + a) + colour(uv - b) + colour(uv + b);
    return 0.25 * taps.rgb;
}

@fragment
fn reduce(@location(0) uv: vec2f) -> @location(0) vec4f {
    return vec4f(blur(uv, 1.0), 1.0);
}

@fragment
fn spread(@location(0) uv: vec2f) -> @location(0) vec4f {
    return vec4f(0.72 * blur(uv, 0.625), 0.0);
}

// Four levels scatter around 12.5% of light above the knee.
@fragment
fn combine(@location(0) uv: vec2f) -> @location(0) vec4f {
    return vec4f(0.048 * blur(uv, 0.625), 0.0);
}

// Find stair steps in display luminance after tone mapping. Search along
// an edge to estimate how much of this pixel lies on the other side.
fn luma(c: vec3f) -> f32 {
    return sqrt(max(0.0, dot(c, vec3f(0.2126, 0.7152, 0.0722))));
}

fn grey(uv: vec2f) -> f32 {
    return luma(colour(uv).rgb);
}

fn endpoint(start: vec2f, direction: vec2f, level: f32, threshold: f32) -> vec2f {
    let steps = array<f32, 7>(0.75, 1.5, 2.5, 3.75, 5.5, 8.0, 12.0);
    for (var i = 0; i < 7; i++) {
        let distance = steps[i];
        let delta = grey(start + distance * direction) - level;
        if abs(delta) >= threshold {
            return vec2f(distance, delta);
        }
    }
    return vec2f(16.0, 0.0);
}

// Blend coverage in display space. A linear interpolation between
// saturated colours of equal display luma can draw a bright fringe.
fn srgb(c: vec3f) -> vec3f {
    return select(1.055 * pow(max(c, vec3f(0.0)), vec3f(1.0 / 2.4)) - 0.055,
                  12.92 * c, c <= vec3f(0.0031308));
}

fn linear(c: vec3f) -> vec3f {
    return select(pow(max((c + 0.055) / 1.055, vec3f(0.0)), vec3f(2.4)),
                  c / 12.92, c <= vec3f(0.04045));
}

@fragment
fn smooth_edges(@location(0) uv: vec2f) -> @location(0) vec4f {
    let pixel = colour(uv);
    let c = luma(pixel.rgb);
    let dx = vec2f(spacing().x, 0.0);
    let dy = vec2f(0.0, spacing().y);
    let n = grey(uv - dy);
    let s = grey(uv + dy);
    let e = grey(uv + dx);
    let w = grey(uv - dx);
    let high = max(c, max(max(n, s), max(e, w)));
    let low = min(c, min(min(n, s), min(e, w)));
    let contrast = high - low;
    if contrast < max(0.035, high * 0.10) {
        return pixel;
    }

    let nw = grey(uv - dx - dy);
    let ne = grey(uv + dx - dy);
    let sw = grey(uv - dx + dy);
    let se = grey(uv + dx + dy);
    let rows = abs(nw + sw - 2.0*w) + 2.0*abs(n + s - 2.0*c) + abs(ne + se - 2.0*e);
    let cols = abs(nw + ne - 2.0*n) + 2.0*abs(w + e - 2.0*c) + abs(sw + se - 2.0*s);
    let horizontal = rows >= cols;
    let tangent = select(dy, dx, horizontal);
    let before = select(w, n, horizontal) - c;
    let after = select(e, s, horizontal) - c;
    let positive = abs(after) >= abs(before);
    let jump = select(before, after, positive);
    let across = select(dx, dy, horizontal) * select(-1.0, 1.0, positive);

    let origin = uv + 0.5 * across;
    let level = c + 0.5 * jump;
    let limit = max(0.25 * abs(jump), 0.01);
    let a = endpoint(origin, -tangent, level, limit);
    let b = endpoint(origin, tangent, level, limit);
    let close = select(b, a, a.x < b.x);
    // A convex corner needs smoothing only if the nearer endpoint lies
    // on the opposite side of the contrast transition from this pixel.
    let extent = select(0.0, 0.5 - close.x / (a.x + b.x), close.y * jump > 0.0);

    // Suppress isolated dots and thin diagonals, preserving broad flat edges.
    let mean = (2.0 * (n + s + e + w) + nw + ne + sw + se) / 12.0;
    let detail = 0.36 * smoothstep(0.28, 0.92, abs(mean - c) / contrast);
    let coverage = max(extent, detail);
    if coverage <= 0.0 {
        return pixel;
    }
    let neighbour = colour(uv + across).rgb;
    let resolved = mix(srgb(pixel.rgb), srgb(neighbour), coverage);
    return vec4f(linear(resolved), pixel.a);
}
