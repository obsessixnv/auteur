//! Rig-local rotation tracks. The caller chooses the motor and playback clock.
mod import;
#[cfg(test)]
mod tests;

pub(super) use import::read;
use std::collections::BTreeMap;

#[derive(Clone, Debug, PartialEq)]
pub struct Clip {
    tracks: BTreeMap<usize, Track>,
}

#[derive(Clone, Debug, PartialEq)]
struct Track {
    step: bool,
    keys: Vec<(f64, [f64; 4])>,
}

impl Clip {
    /// Time of the last key in seconds. Leading holds count towards duration.
    pub fn duration(&self) -> f64 {
        self.tracks
            .values()
            .map(|t| t.keys.last().unwrap().0)
            .fold(0., f64::max)
    }

    /// Local XYZW targets in joint order. Each track holds its own endpoints.
    pub fn rotations(&self, seconds: f64) -> impl Iterator<Item = (usize, [f32; 4])> + '_ {
        self.tracks
            .iter()
            .map(move |(&joint, track)| (joint, track.sample(seconds).map(|v| v as f32)))
    }

    /// All authored targets, including intermediate keys and short STEP pulses.
    pub fn keys(&self) -> impl Iterator<Item = (usize, [f32; 4])> + '_ {
        self.tracks.iter().flat_map(|(&joint, track)| {
            track
                .keys
                .iter()
                .map(move |&(_, q)| (joint, q.map(|v| v as f32)))
        })
    }
}

impl Track {
    fn sample(&self, seconds: f64) -> [f64; 4] {
        let next = self.keys.partition_point(|&(time, _)| time <= seconds);
        if next == 0 {
            return self.keys[0].1;
        }
        let (start, a) = self.keys[next - 1];
        if self.step || seconds == start || next == self.keys.len() {
            return a;
        }
        let (end, b) = self.keys[next];
        let t = (seconds - start) / (end - start);
        // Import places neighbours on the same hemisphere. At a vanishing
        // angle use the linear limit of the two spherical weights.
        let cosine = dot(a, b);
        let (left, right) = if cosine >= 1. - f64::EPSILON {
            (1. - t, t)
        } else {
            let angle = libm::acos(cosine);
            let sine = libm::sin(angle);
            (
                libm::sin((1. - t) * angle) / sine,
                libm::sin(t * angle) / sine,
            )
        };
        std::array::from_fn(|i| left * a[i] + right * b[i])
    }
}

fn dot(a: [f64; 4], b: [f64; 4]) -> f64 {
    a.into_iter().zip(b).map(|(x, y)| x * y).sum()
}

/// Pick the shortest arc once, so q and -q give identical targets. For
/// a half turn use the first nonzero axis of b * conjugate(a) in the
/// parent's frame, as in decision 0054.
fn shortest(a: [f64; 4], b: [f64; 4]) -> [f64; 4] {
    let [x, y, z, w] = a;
    let [u, v, s, r] = b;
    let turn = [
        dot(a, b),
        w * u - r * x + y * s - z * v,
        w * v - r * y + z * u - x * s,
        w * s - r * z + x * v - y * u,
    ];
    let negate = turn.into_iter().find(|&v| v != 0.).is_some_and(|v| v < 0.);
    // The sign of a zero scalar affects atan2 at an exact half turn.
    b.map(|v| {
        if v == 0. {
            0.
        } else if negate {
            -v
        } else {
            v
        }
    })
}
