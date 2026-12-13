//! Lossless state patches relative to a snapshot this peer has confirmed.
//! A lost or late patch never becomes another patch's implicit base.
use kernel::{BodyState, Result};
use std::{collections::BTreeMap, sync::Arc};

/// Physics, input and events continue at 60 Hz. A joining client always
/// gets a sample immediately.
pub const INTERVAL: u64 = 2;
/// Bound per-link history. A peer that stops acknowledging gets a fresh
/// full sample. Leave room at the receiver for late and reordered samples.
const BASE_AGE: u64 = 64;
pub const RETAIN: u64 = BASE_AGE + 32;
pub const MARKER: u8 = 0xff; // not a valid leading byte of control text
const VERSION: u8 = 1;
const CREATE: u16 = 1 << 15;
const REMOVE: u16 = 1 << 14;
const ALL: u16 = (1 << 13) - 1;
const HEADER: usize = 2 + 3 * 8 + 4;

#[derive(Default)]
pub struct Sender {
    confirmed: u64,
    sent: BTreeMap<u64, Arc<[BodyState]>>,
}

impl Sender {
    pub fn confirm(&mut self, tick: u64) {
        if tick > self.confirmed && self.sent.contains_key(&tick) {
            self.confirmed = tick;
        }
    }

    pub fn sent(&self, tick: u64) -> bool {
        self.sent.contains_key(&tick)
    }

    pub fn encode(&mut self, tick: u64, used: u64, bodies: Arc<[BodyState]>) -> Vec<u8> {
        // Count the current sample in the 64-tick retention limit.
        let oldest = tick.saturating_sub(BASE_AGE - 1).max(self.confirmed);
        while self
            .sent
            .first_key_value()
            .is_some_and(|(t, _)| *t < oldest)
        {
            self.sent.pop_first();
        }
        let base = self.sent.get(&self.confirmed);
        let reference = if base.is_some() { self.confirmed } else { 0 };
        let packet = encode(
            tick,
            used,
            reference,
            base.map_or(&[], AsRef::as_ref),
            &bodies,
        );
        self.sent.insert(tick, bodies);
        packet
    }
}

fn fields(body: &BodyState) -> [u32; 13] {
    let [x, y, z] = body.position;
    let [a, b, c, d] = body.rotation;
    let [vx, vy, vz] = body.linear_velocity;
    let [wx, wy, wz] = body.angular_velocity;
    [x, y, z, a, b, c, d, vx, vy, vz, wx, wy, wz].map(f32::to_bits)
}

fn row(out: &mut Vec<u8>, mut id: u64, mask: u16, values: &[u32]) {
    // Unsigned LEB128, one byte for the IDs in most small games.
    while id >= 128 {
        out.push((id as u8) | 0x80);
        id >>= 7;
    }
    out.push(id as u8);
    out.extend(mask.to_le_bytes());
    for (n, word) in values.iter().enumerate() {
        if mask & (1 << n) != 0 {
            out.extend(word.to_le_bytes());
        }
    }
}

fn encode(
    tick: u64,
    used: u64,
    reference: u64,
    mut base: &[BodyState],
    current: &[BodyState],
) -> Vec<u8> {
    let mut out = vec![MARKER, VERSION];
    for n in [tick, used, reference] {
        out.extend(n.to_le_bytes());
    }
    out.extend(0u32.to_le_bytes());
    let mut count = 0u32;
    // Both slices are sorted by stable ID. A single merge also covers
    // removals, additions, and changes between static and dynamic.
    for body in current {
        while let Some(old) = base.first().filter(|b| b.id < body.id) {
            row(&mut out, old.id, REMOVE, &[]);
            count += 1;
            base = &base[1..];
        }
        let values = fields(body);
        let mask = if let Some(old) = base.first().filter(|b| b.id == body.id) {
            let previous = fields(old);
            base = &base[1..];
            let mut mask = 0;
            for k in 0..13 {
                if values[k] != previous[k] {
                    mask |= 1 << k;
                }
            }
            mask
        } else {
            CREATE | ALL
        };
        if mask != 0 {
            row(&mut out, body.id, mask, &values);
            count += 1;
        }
    }
    for old in base {
        row(&mut out, old.id, REMOVE, &[]);
        count += 1;
    }
    out[HEADER - 4..HEADER].copy_from_slice(&count.to_le_bytes());
    out
}

fn read<const N: usize>(bytes: &mut &[u8]) -> Result<[u8; N]> {
    let (a, b) = bytes.split_first_chunk().ok_or("truncated binary state")?;
    *bytes = b;
    Ok(*a)
}

fn read_id(bytes: &mut &[u8]) -> Result<u64> {
    let mut id = 0;
    for shift in (0..64).step_by(7) {
        let [b] = read(bytes)?;
        if shift == 63 && b > 1 {
            break;
        }
        id |= u64::from(b & 127) << shift;
        if b < 128 {
            if shift > 0 && b == 0 {
                break;
            }
            return Ok(id);
        }
    }
    Err("invalid binary body ID".into())
}

#[derive(Debug)]
pub struct Sample {
    pub tick: u64,
    pub used: u64,
    pub bodies: Vec<BodyState>,
}

/// Decode atomically. An obsolete reference means an out-of-window
/// packet, which can be discarded without changing any client state.
pub fn decode(mut bytes: &[u8], history: &BTreeMap<u64, Vec<BodyState>>) -> Result<Option<Sample>> {
    if read::<2>(&mut bytes)? != [MARKER, VERSION] {
        return Err("unknown binary state version".into());
    }
    let tick = u64::from_le_bytes(read(&mut bytes)?);
    let used = u64::from_le_bytes(read(&mut bytes)?);
    let reference = u64::from_le_bytes(read(&mut bytes)?);
    let count = u32::from_le_bytes(read(&mut bytes)?) as usize;
    if reference >= tick || count > bytes.len() / 3 {
        return Err("invalid binary state header".into());
    }
    let mut base = if reference == 0 {
        &[][..]
    } else if let Some(b) = history.get(&reference) {
        b.as_slice()
    } else {
        return Ok(None);
    };
    let mut bodies = Vec::with_capacity(base.len());
    let mut last = None;
    for _ in 0..count {
        let id = read_id(&mut bytes)?;
        if last.is_some_and(|old| old >= id) {
            return Err("unordered binary body IDs".into());
        }
        last = Some(id);
        let mask = u16::from_le_bytes(read(&mut bytes)?);
        let first = base.partition_point(|b| b.id < id);
        bodies.extend_from_slice(&base[..first]);
        base = &base[first..];
        let mut words = if let Some(old) = base.first().filter(|b| b.id == id) {
            base = &base[1..];
            if mask == REMOVE {
                continue;
            }
            if mask == 0 || mask & !ALL != 0 {
                return Err("invalid binary change mask".into());
            }
            fields(old)
        } else {
            if mask != (CREATE | ALL) {
                return Err("incomplete new body in binary state".into());
            }
            [0; 13]
        };
        for (k, v) in words.iter_mut().enumerate() {
            if mask & (1 << k) != 0 {
                *v = u32::from_le_bytes(read(&mut bytes)?);
            }
        }
        let v = words.map(f32::from_bits);
        if !v.iter().all(|n| n.is_finite()) {
            return Err("non-finite field in binary state".into());
        }
        bodies.push(BodyState {
            id,
            position: [v[0], v[1], v[2]],
            rotation: [v[3], v[4], v[5], v[6]],
            linear_velocity: [v[7], v[8], v[9]],
            angular_velocity: [v[10], v[11], v[12]],
        });
    }
    if !bytes.is_empty() {
        return Err("trailing bytes in binary state".into());
    }
    bodies.extend_from_slice(base);
    Ok(Some(Sample { tick, used, bodies }))
}

#[cfg(test)]
mod tests {
    use super::*;
    fn body(id: u64) -> BodyState {
        BodyState {
            id,
            position: [1.5, -2.5, 3.0],
            rotation: [0., 0., 0., 1.],
            linear_velocity: [0.5, -2., 0.],
            angular_velocity: [1., 2., 3.],
        }
    }

    #[test]
    fn only_changed_bodies_and_fields_travel_including_signed_zero() {
        let mut bodies = vec![body(0), body(127), body(128), body(u64::MAX)];
        let history = BTreeMap::from([(1, bodies.clone())]);
        let patch = |b: &[BodyState]| encode(2, 7, 1, &history[&1], b);
        assert_eq!(patch(&bodies).len(), HEADER);
        bodies[1].rotation[2] = -0.;
        let packet = patch(&bodies);
        // Header, one ID, one 13-bit field mask and one raw f32.
        assert_eq!(packet.len(), HEADER + 1 + 2 + 4);
        let got = decode(&packet, &history).unwrap().unwrap();
        assert_eq!((got.tick, got.used), (2, 7));
        assert_eq!(got.bodies, bodies);
        assert_eq!(got.bodies[1].rotation[2].to_bits(), (-0_f32).to_bits());
        bodies[0].angular_velocity = [1., 2., 4.];
        bodies[2].position = [0.00001, f32::from_bits(1), -120.043];
        bodies[3].linear_velocity = [-f32::MAX, 0., 0.];
        assert_eq!(
            decode(&patch(&bodies), &history).unwrap().unwrap().bodies,
            bodies
        );
    }

    #[test]
    fn lost_and_reordered_samples_do_not_poison_a_later_delta() {
        let mut tx = Sender::default();
        let initial = vec![body(0), body(4), body(9), body(u64::MAX)];
        let first = tx.encode(1, 0, initial.clone().into());
        let mut history = BTreeMap::new();
        let full = decode(&first, &history).unwrap().unwrap();
        assert_eq!(full.bodies, initial);
        history.insert(full.tick, full.bodies);
        tx.confirm(1);
        let _lost = tx.encode(2, 1, vec![body(0), body(5)].into());
        let after = vec![body(2), body(4), body(9), body(130)];
        let late = tx.encode(3, 2, after.clone().into());
        let current = tx.encode(4, 4, vec![body(9)].into());
        assert!(decode(&current, &BTreeMap::new()).unwrap().is_none());
        let got = decode(&current, &history).unwrap().unwrap();
        assert_eq!(got.bodies, vec![body(9)]);
        history.insert(got.tick, got.bodies);
        tx.confirm(4);
        assert_eq!(decode(&late, &history).unwrap().unwrap().bodies, after);
        tx.confirm(3);
        tx.confirm(900);
        let same = tx.encode(5, 5, vec![body(9)].into());
        assert_eq!(same.len(), HEADER);
        assert_eq!(
            decode(&same, &history).unwrap().unwrap().bodies,
            vec![body(9)]
        );
        // Enough time with no confirmation forces a self-contained refresh.
        let refresh = tx.encode(BASE_AGE + 5, 9, initial.clone().into());
        assert_eq!(
            decode(&refresh, &BTreeMap::new()).unwrap().unwrap().bodies,
            initial
        );
        assert_eq!(tx.sent.len(), 1);
    }

    #[test]
    fn short_oversized_and_invalid_states_are_refused_whole() {
        let packet = encode(1, 0, 0, &[], &[body(1), body(2)]);
        let history = BTreeMap::new();
        for n in 0..packet.len() {
            assert!(decode(&packet[..n], &history).is_err(), "cut at {n}");
        }
        let mut extra = packet.clone();
        extra.push(0);
        assert!(decode(&extra, &history).is_err());
        let mut count = packet.clone();
        count[HEADER - 4..HEADER].fill(0xff);
        assert!(decode(&count, &history).is_err());
        let mut nan = packet.clone();
        nan[HEADER + 3..HEADER + 7].copy_from_slice(&f32::NAN.to_le_bytes());
        assert!(decode(&nan, &history).is_err());
        for (i, b) in [(0, 0), (1, 0), (HEADER + 2, 0), (HEADER + 55, 1)] {
            let mut bad = packet.clone();
            bad[i] = b;
            assert!(decode(&bad, &history).is_err(), "{i}");
        }
        let mut overflow = packet;
        overflow[HEADER..HEADER + 10].fill(0xff);
        assert!(decode(&overflow, &history).is_err());
    }
}
