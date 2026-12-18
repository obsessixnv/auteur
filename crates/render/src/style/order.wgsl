// One invocation owns one disjoint cluster. Light, probe and decal data
// and every range header keep the values written by Bevy's culling pass.
struct Header {
    counts: vec4<u32>,
    other: vec4<u32>,
}

@group(0) @binding(0) var<storage, read> headers: array<Header>;
@group(0) @binding(1) var<storage, read_write> indices: array<u32>;
@group(0) @binding(2) var<storage, read> ranks: array<u32>;

@compute @workgroup_size(64)
fn order(@builtin(global_invocation_id) id: vec3<u32>) {
    if id.x >= arrayLength(&headers) {
        return;
    }
    let range = headers[id.x].counts;
    // clustered_forward.wesl iterates separate contiguous ranges. Each
    // entry must remain in the range for its light type.
    by_owner(range.x, range.y);
    by_owner(range.x + range.y, range.z);
}

fn by_owner(start: u32, count: u32) {
    let capacity = arrayLength(&indices);
    if count < 2u || start >= capacity || count > capacity - start {
        return;
    }

    // Shell sort uses constant scratch space even for a dense light volume.
    // End with a unit stride, so each list is ordered by its stable 64-bit owner.
    var step = 1u;
    while step < count / 3u {
        step = 3u * step + 1u;
    }
    while step > 0u {
        for (var i = step; i < count; i++) {
            let item = indices[start + i];
            let key = ranks[item];
            var j = i;
            while j >= step {
                let prior = indices[start + j - step];
                if ranks[prior] <= key {
                    break;
                }
                indices[start + j] = prior;
                j -= step;
            }
            if j != i {
                indices[start + j] = item;
            }
        }
        step /= 3u;
    }
}
