//! Locate five seconds using a window over the recorded simulation.
//! No drawing during selection. Give the renderer the source ticks and
//! hashes so it can check its replay before writing each picture.
use crate::{Args, Result, Session};
use kernel::{BodyState, TICKS_PER_SECOND};
use std::io::BufRead;

const LENGTH: usize = TICKS_PER_SECOND as usize * 5;

pub(super) struct Cut {
    pub first: u64,
    pub last: u64,
    pub hashes: Vec<u64>,
    pub description: String,
}

#[derive(Clone, Copy, Default, Debug, PartialEq, Eq)]
struct Activity {
    contacts: u64,
    speed: u64,
}

fn duration(args: &Args) -> Result<u64> {
    let path = args.req("inputs")?;
    let ticks = if args.opt("ticks").is_some() {
        args.num("ticks")?
    } else {
        let file = std::fs::File::open(path)?;
        let header = std::io::BufReader::new(file)
            .lines()
            .next()
            .transpose()?
            .unwrap_or_default();
        header
            .strip_prefix("# played with ")
            .and_then(|s| s.strip_suffix(" ticks"))
            .and_then(|s| s.rsplit_once(": "))
            .and_then(|(_, n)| n.parse().ok())
            .ok_or("supply --ticks N for a log without a recorded duration")?
    };
    if ticks < LENGTH as u64 {
        return Err(
            format!("highlight needs at least {LENGTH} ticks (5 seconds), got {ticks}").into(),
        );
    }
    Ok(ticks)
}

/// The fastest centre displacement, in mm/s. Include movement by rules.
/// A new body's first velocity avoids counting its spawn as a leap from
/// the origin. Both slices are sorted by stable ID.
fn speed(previous: &[BodyState], now: &[BodyState]) -> u64 {
    let mut before = previous.iter().peekable();
    let mut fastest = 0_f64;
    for b in now {
        while before.peek().is_some_and(|p| p.id < b.id) {
            before.next();
        }
        let v = match before.peek() {
            Some(p) if p.id == b.id => std::array::from_fn(|i| {
                (f64::from(b.position[i]) - f64::from(p.position[i])) * f64::from(TICKS_PER_SECOND)
            }),
            _ => b.linear_velocity.map(f64::from),
        };
        fastest = fastest.max(v.into_iter().map(|x| x * x).sum());
    }
    (fastest.sqrt() * 1000.).round() as u32 as u64
}

fn windows(samples: &[Activity]) -> impl Iterator<Item = Activity> + '_ {
    let mut sum = Activity::default();
    samples
        .iter()
        .enumerate()
        .map(move |(i, a)| {
            sum.contacts += a.contacts;
            sum.speed += a.speed;
            if i >= LENGTH {
                sum.contacts -= samples[i - LENGTH].contacts;
                sum.speed -= samples[i - LENGTH].speed;
            }
            sum
        })
        .skip(LENGTH - 1)
}

/// Equal weight after normalising each quantity by its best five seconds.
/// Cross multiply so comparisons and ties are exact, even on quiet logs.
fn best(samples: &[Activity]) -> (usize, Activity) {
    let mut peak = Activity::default();
    for a in windows(samples) {
        peak.contacts = peak.contacts.max(a.contacts);
        peak.speed = peak.speed.max(a.speed);
    }
    let score = |a: Activity| {
        u128::from(a.contacts) * u128::from(peak.speed.max(1))
            + u128::from(a.speed) * u128::from(peak.contacts.max(1))
    };
    windows(samples)
        .enumerate()
        .max_by_key(|(i, a)| (score(*a), std::cmp::Reverse(*i)))
        .expect("at least five seconds")
}

pub(super) fn find(args: &Args, session: &mut Session, view: u64) -> Result<Cut> {
    let ticks = duration(args)?;
    let mut hashes = vec![session.kernel.state_hash()];
    let mut samples = Vec::new();
    let mut previous = session.kernel.bodies();
    let mut touching = session.kernel.touching();
    for tick in 0..ticks {
        session.step_with(session.inputs.at(tick))?;
        let bodies = session.kernel.bodies();
        let pairs = session.kernel.touching();
        let contacts = pairs
            .iter()
            .filter(|p| touching.binary_search(p).is_err())
            .count() as u64;
        samples.push(Activity {
            contacts,
            speed: speed(&previous, &bodies),
        });
        hashes.push(session.kernel.state_hash());
        previous = bodies;
        touching = pairs;
    }
    let (offset, sum) = best(&samples);
    // Each activity sample belongs to the state after the step.
    let first = offset as u64 + 1;
    let last = first + LENGTH as u64 - 1;
    let peak = samples[offset..offset + LENGTH]
        .iter()
        .map(|a| a.speed)
        .max()
        .unwrap();
    let description = format!(
        "recording {ticks} ticks hash {:016x}\nhighlight ticks {first} to {last} inclusive, {LENGTH} frames, view {view}\n{} new contacts, fastest body mean {:.3} m/s, peak {:.3} m/s\n",
        hashes.last().unwrap(),
        sum.contacts,
        sum.speed as f64 / LENGTH as f64 / 1000.,
        peak as f64 / 1000.
    );
    Ok(Cut {
        first,
        last,
        hashes,
        description,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exact_windows_balance_events_and_motion_and_keep_the_earliest_tie() {
        let mut a = vec![Activity::default(); 4 * LENGTH];
        assert_eq!(best(&a).0, 0);
        a[LENGTH - 1].contacts = 10;
        a[3 * LENGTH].speed = 10000;
        a[2 * LENGTH - 1] = Activity {
            contacts: 6,
            speed: 6000,
        };
        assert_eq!(best(&a).0, LENGTH);
        assert_eq!(windows(&a).count(), 3 * LENGTH + 1);
        a[3 * LENGTH].contacts = 8;
        assert_eq!(best(&a).0, 2 * LENGTH + 1);
        a.fill(Activity::default());
        a.last_mut().unwrap().speed = 2;
        assert_eq!(best(&a).0, 3 * LENGTH);
        a.last_mut().unwrap().speed = 0;
        a.last_mut().unwrap().contacts = 1;
        assert_eq!(best(&a).0, 3 * LENGTH);
    }

    #[test]
    fn a_spawn_is_not_a_teleport_and_placing_a_body_is_visible_motion() {
        let scene = kernel::Scene::parse("body 7 dynamic ball 1 at 1000 0 0").unwrap();
        let mut b = kernel::Kernel::new(&scene).bodies();
        assert_eq!(speed(&[], &b), 0);
        let previous = b.clone();
        b[0].position[1] += 0.5;
        assert_eq!(speed(&previous, &b), 30_000);
    }
}
