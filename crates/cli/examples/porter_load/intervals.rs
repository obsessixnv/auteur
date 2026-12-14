//! For each stance, integrate the loaded material point's displacement
//! and the absolute shoulder/elbow torques. No rule clocks or step counts.
use super::{FEET, HZ};

pub const MOTORS: [u64; 8] = [53, 54, 63, 64, 153, 154, 163, 164];

#[derive(Default)]
pub struct Sample {
    pub slip: [Option<f32>; 4],
    pub moving: bool,
    pub torques: [f32; 8],
}

#[derive(Default)]
pub struct Plant {
    pub id: u64,
    pub start: u64,
    pub end: u64,
    pub metres: f32,
    pub peak: f32,
    pub peak_at: u64,
    phases: [f32; 5],
}

fn torques(samples: &[Sample]) -> String {
    let mut fields = Vec::new();
    for i in 0..MOTORS.len() {
        let peak = samples.iter().map(|s| s.torques[i]).fold(0., f32::max);
        let dose = samples.iter().map(|s| f64::from(s.torques[i])).sum::<f64>() / f64::from(HZ);
        fields.push(format!("{peak:.5}\t{dose:.5}"));
    }
    fields.join("\t")
}

pub fn analyse(file: &str, samples: &[Sample], lift: u64, lower: u64) -> Plant {
    let detail = std::env::var_os("PORTER_DETAIL").is_some();
    let t0 = samples
        .iter()
        .position(|s| s.moving)
        .map_or(0, |t| t as u64 + 1);
    let t1 = samples
        .iter()
        .rposition(|s| s.moving)
        .map_or(0, |t| t as u64 + 1);
    if detail {
        let header = MOTORS
            .map(|id| format!("peak_{id}_Nm\tabs_{id}_Nms"))
            .join("\t");
        eprintln!("# {file} raised {lift}..{lower} travelling {t0}..{t1}");
        eprintln!(
            "foot\tfirst\tlast\tskid\tpeak_at\tpeak_m\tbefore\tup\tmoving\tdown\tafter\t{header}"
        );
        if lift > 0 {
            eprintln!(
                "# all lifted torques\t{}",
                torques(&samples[lift as usize - 1..lower as usize])
            );
        }
    }
    let mut worst = Plant::default();
    for (i, id) in FEET.into_iter().enumerate() {
        let mut current = None;
        for t in 0..=samples.len() {
            let tick = t as u64 + 1;
            if let Some(distance) = samples.get(t).and_then(|s| s.slip[i]) {
                let p = current.get_or_insert_with(|| Plant {
                    id,
                    start: tick,
                    ..Plant::default()
                });
                p.end = tick;
                p.metres += distance;
                let phase = if tick < lift {
                    0
                } else if tick < t0 {
                    1
                } else if tick <= t1 {
                    2
                } else if tick <= lower {
                    3
                } else {
                    4
                };
                p.phases[phase] += distance;
                if distance > p.peak {
                    p.peak = distance;
                    p.peak_at = tick;
                }
            } else if let Some(p) = current.take() {
                if detail {
                    let phases = p.phases.map(|x| format!("{x:.7}")).join("\t");
                    let moments = torques(&samples[p.start as usize - 1..p.end as usize]);
                    eprintln!(
                        "{}\t{}\t{}\t{:.7}\t{}\t{:.7}\t{phases}\t{moments}",
                        id, p.start, p.end, p.metres, p.peak_at, p.peak
                    );
                }
                if p.metres > worst.metres || worst.id == 0 {
                    worst = p;
                }
            }
        }
    }
    worst
}
