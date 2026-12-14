//! A boot cannot own a second, disconnected patch on the glove.
//! Use the welded topology so an ordinary UV cut never splits a limb.
use super::Rig;
use kernel::Result;

pub(super) fn check(rig: &Rig, welded: &[usize]) -> Result<()> {
    let mut neighbours = vec![Vec::new(); welded.len()];
    for &[a, b, c] in rig.mesh.indices.as_chunks::<3>().0 {
        // The closed shell check has already established that the reverse
        // of each edge appears on the adjoining triangle.
        for (u, v) in [(a, b), (b, c), (c, a)] {
            neighbours[welded[u as usize]].push(welded[v as usize]);
        }
    }

    // One bit for each set of positive weights, and one for the subset
    // carrying half or more. A thin trail of near-zero weights must not
    // connect two unrelated patches of dominant influence.
    let mut pending = vec![0_u32; welded.len()];
    for (i, &v) in welded.iter().enumerate() {
        if i != v {
            continue;
        }
        for (joint, weight) in rig.joints[i].into_iter().zip(rig.weights[i]) {
            if weight > 0. {
                pending[i] |= 1 << joint;
                if weight >= 0.5 {
                    pending[i] |= 1 << (joint + 16);
                }
            }
        }
    }
    let mut visited = 0u32;
    let mut stack = Vec::new();
    for start in 0..pending.len() {
        while pending[start] != 0 {
            let bit = pending[start].trailing_zeros();
            let mask = 1u32 << bit;
            if visited & mask != 0 {
                let name = Rig::NAMES[(bit % 16) as usize];
                let kind = if bit >= 16 { "dominant" } else { "positive" };
                return Err(
                    format!("disconnected {kind} weights for {name} at vertex {start}").into(),
                );
            }
            visited |= mask;
            stack.push(start);
            pending[start] &= !mask;
            while let Some(i) = stack.pop() {
                for &j in &neighbours[i] {
                    if pending[j] & mask != 0 {
                        pending[j] &= !mask;
                        stack.push(j);
                    }
                }
            }
        }
    }
    Ok(())
}
