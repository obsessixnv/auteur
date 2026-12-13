//! Locate a continuous highlight using a window over the recorded simulation.
//! No drawing during selection. Give the renderer the source ticks and
//! hashes so it can check its replay before writing each picture.
pub(crate) mod soundtrack;
use crate::{Args, Result, Session};
use kernel::{BodyState, TICKS_PER_SECOND};
use std::path::{Path, PathBuf};

const RATE: usize = TICKS_PER_SECOND as usize;
const DEFAULT_SECONDS: u64 = 5;
#[cfg(test)]
const LENGTH: usize = RATE * DEFAULT_SECONDS as usize;

pub(super) struct Cut {
    pub first: u64,
    pub last: u64,
    pub hashes: Vec<u64>,
    pub description: String,
    cues: Vec<script::Sound>,
}

impl Cut {
    /// Audio is not in the physical state hash. Check it independently.
    pub fn check_cues(&self, tick: u64, cues: &[script::Sound]) -> Result<()> {
        let start = self.cues.partition_point(|s| s.tick < tick);
        let end = self.cues.partition_point(|s| s.tick <= tick);
        if self.cues[start..end] != *cues {
            return Err(format!("highlight sound replay diverged at tick {tick}").into());
        }
        Ok(())
    }

    pub fn soundtrack(
        &self,
        out: &Path,
        bank: &store::sound::Sounds,
        cameras: &crate::mix::Cameras,
    ) -> Result<Option<PathBuf>> {
        soundtrack::write(out, &self.cues, bank, self.first, self.last, cameras)
    }
}

#[derive(Clone, Copy, Default, Debug, PartialEq, Eq)]
struct Activity {
    contacts: u64,
    speed: u64,
}

/// Read the declared span and the actions from exactly the same bytes.
/// Hand-written logs have no header and still need an explicit duration.
pub(super) fn recording(args: &Args) -> Result<(kernel::InputLog, (u64, usize))> {
    let source = std::fs::read_to_string(args.req("inputs")?)?;
    let span = duration(args, &source)?;
    Ok((kernel::InputLog::parse(&source)?, span))
}

fn duration(args: &Args, source: &str) -> Result<(u64, usize)> {
    let seconds = if args.opt("seconds").is_some() {
        args.num("seconds")?
    } else {
        DEFAULT_SECONDS
    };
    let length = seconds
        .checked_mul(TICKS_PER_SECOND.into())
        .and_then(|n| u32::try_from(n).ok())
        .filter(|n| *n > 0)
        .ok_or("--seconds needs a positive whole number that fits in a recording")?;
    let mut recorded = None;
    for line in source.lines() {
        let Some(comment) = line.trim().strip_prefix('#') else {
            continue;
        };
        let Some(header) = comment.trim_start().strip_prefix("played with ") else {
            continue;
        };
        let n = header
            .strip_suffix(" ticks")
            .and_then(|s| s.rsplit_once(": "))
            .and_then(|(_, n)| n.parse::<u64>().ok())
            .ok_or("invalid recorded duration in input log")?;
        if recorded.replace(n).is_some() {
            return Err("multiple recorded durations in input log".into());
        }
    }
    let ticks = if args.opt("ticks").is_some() {
        let requested = args.num("ticks")?;
        if let Some(end) = recorded
            && requested > end
        {
            return Err(format!(
                "--ticks {requested} exceeds the recorded duration of {end} ticks"
            )
            .into());
        }
        requested
    } else {
        recorded.ok_or("supply --ticks N for a log without a recorded duration")?
    };
    if ticks < u64::from(length) {
        return Err(format!(
            "highlight needs at least {length} ticks ({seconds} seconds), got {ticks}"
        )
        .into());
    }
    Ok((ticks, length as usize))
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

fn windows(samples: &[Activity], length: usize) -> impl Iterator<Item = Activity> + '_ {
    let mut sum = Activity::default();
    samples
        .iter()
        .enumerate()
        .map(move |(i, a)| {
            sum.contacts += a.contacts;
            sum.speed += a.speed;
            if i >= length {
                sum.contacts -= samples[i - length].contacts;
                sum.speed -= samples[i - length].speed;
            }
            sum
        })
        .skip(length - 1)
}

/// Equal weight after normalising each quantity by its best allowed window.
/// Cross multiply so comparisons and ties are exact, even on quiet logs.
fn best(samples: &[Activity], length: usize) -> (usize, Activity) {
    let mut peak = Activity::default();
    for a in windows(samples, length) {
        peak.contacts = peak.contacts.max(a.contacts);
        peak.speed = peak.speed.max(a.speed);
    }
    let score = |a: Activity| {
        u128::from(a.contacts) * u128::from(peak.speed.max(1))
            + u128::from(a.speed) * u128::from(peak.contacts.max(1))
    };
    windows(samples, length)
        .enumerate()
        .max_by_key(|(i, a)| (score(*a), std::cmp::Reverse(*i)))
        .expect("at least one whole window")
}

pub(super) fn find(
    args: &Args,
    session: &mut Session,
    view: u64,
    (ticks, length): (u64, usize),
) -> Result<Cut> {
    let include = match args.opt("include") {
        None => false,
        Some("result") => true,
        Some(_) => return Err("--include accepts result".into()),
    };
    let mut cues = Vec::new();
    let mut outcome: Option<(usize, kernel::Outcome)> = None;
    let mut hashes = vec![session.kernel.state_hash()];
    let mut samples = Vec::new();
    let mut previous = session.kernel.bodies();
    let mut touching = session.kernel.touching();
    for tick in 0..ticks {
        cues.extend(session.step_with(session.inputs.at(tick))?);
        if include {
            let current = session.kernel.structure().outcome.as_ref();
            if let Some((index, result)) = &outcome {
                if samples.len() <= *index + RATE && current != Some(result) {
                    return Err("--include result needs the same result and score for a full second after the outcome".into());
                }
            } else if let Some(o) = current
                && matches!(o.result.as_str(), "won" | "lost")
            {
                outcome = Some((samples.len(), o.clone()));
            }
        }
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
    let (offset, sum) = if include {
        let (index, _) = outcome
            .as_ref()
            .ok_or("--include result needs a won or lost outcome")?;
        through(&samples, length, *index)?
    } else {
        best(&samples, length)
    };
    // Each activity sample belongs to the state after the step.
    let first = offset as u64 + 1;
    let last = first + length as u64 - 1;
    let peak = samples[offset..offset + length]
        .iter()
        .map(|a| a.speed)
        .max()
        .unwrap();
    let mut description = format!(
        "recording {ticks} ticks hash {:016x}\nhighlight ticks {first} to {last} inclusive, {length} frames, view {view}\n{} new contacts, fastest body mean {:.3} m/s, peak {:.3} m/s\n",
        hashes.last().unwrap(),
        sum.contacts,
        sum.speed as f64 / length as f64 / 1000.,
        peak as f64 / 1000.
    );
    if let Some((
        index,
        kernel::Outcome {
            result: name,
            score,
        },
    )) = outcome
    {
        description += &format!("result {name} {score} at tick {}\n", index + 1);
    }
    Ok(Cut {
        cues,
        first,
        last,
        hashes,
        description,
    })
}

/// The reporting frame and at least a second of actual play after it
/// must both be in the recording. Keep the same scoring rule within
/// this interval. A frozen last frame cannot stand in for missing play.
fn through(samples: &[Activity], length: usize, index: usize) -> Result<(usize, Activity)> {
    if length <= RATE || index + RATE >= samples.len() {
        return Err("--include result needs the outcome and a full second after it".into());
    }
    let from = (index + RATE + 1).saturating_sub(length);
    let to = index.saturating_add(length).min(samples.len());
    let (offset, sum) = best(&samples[from..to], length);
    Ok((offset + from, sum))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exact_windows_balance_events_and_motion_and_keep_the_earliest_tie() {
        let mut a = vec![Activity::default(); 4 * LENGTH];
        assert_eq!(best(&a, LENGTH).0, 0);
        a[LENGTH - 1].contacts = 10;
        a[3 * LENGTH].speed = 10000;
        a[2 * LENGTH - 1] = Activity {
            contacts: 6,
            speed: 6000,
        };
        assert_eq!(best(&a, LENGTH).0, LENGTH);
        assert_eq!(windows(&a, LENGTH).count(), 3 * LENGTH + 1);
        a[3 * LENGTH].contacts = 8;
        assert_eq!(best(&a, LENGTH).0, 2 * LENGTH + 1);
        a.fill(Activity::default());
        a.last_mut().unwrap().speed = 2;
        assert_eq!(best(&a, LENGTH).0, 3 * LENGTH);
        a.last_mut().unwrap().speed = 0;
        a.last_mut().unwrap().contacts = 1;
        assert_eq!(best(&a, LENGTH).0, 3 * LENGTH);
    }

    #[test]
    fn result_window_needs_a_full_readable_second_and_obeys_the_score() {
        let n = 30 * RATE;
        let mut a = vec![Activity::default(); 2300];
        let result = 2050;
        a[0].contacts = 500;
        assert_eq!(best(&a, n).0, 0);
        assert_eq!(through(&a, n, result).unwrap().0, 311);
        a[2201].speed = 15;
        assert_eq!(through(&a, n, result).unwrap().0, 402);
        a[2202].contacts = 1;
        assert_eq!(through(&a, n, result).unwrap().0, 403);
        assert!(through(&a[..2110], n, result).is_err());
        assert_eq!(through(&a[..2111], n, result).unwrap().0, 311);
        assert!(through(&a, RATE, result).is_err());
        // A later spectacular collision must not move the start past the result.
        a[2299].contacts = 3000;
        assert_eq!(through(&a, n, 10).unwrap().0, 0);
    }

    #[test]
    fn thirty_seconds_cannot_be_filled_with_padding_or_an_overflow() {
        for (seconds, ticks, want) in [
            ("30", "1800", true),
            ("30", "1799", false),
            ("0", "5000", false),
            ("18446744073709551615", "5000", false),
        ] {
            let args = Args::parse(
                &["--inputs", "log", "--seconds", seconds, "--ticks", ticks].map(String::from),
            )
            .unwrap();
            let found = duration(&args, "");
            assert_eq!(found.is_ok(), want);
            if want {
                assert_eq!(found.unwrap(), (1800, 1800));
            }
        }
    }

    #[test]
    fn recorded_footage_can_be_trimmed_but_never_extended() {
        let header = "# played with `eng play game.world`: 400 ticks\n";
        let requested =
            Args::parse(&["--inputs", "log", "--ticks", "351"].map(String::from)).unwrap();
        let all = Args::parse(&["--inputs", "log"].map(String::from)).unwrap();
        assert_eq!(duration(&all, header).unwrap(), (400, 300));
        assert_eq!(duration(&requested, header).unwrap(), (351, 300));
        assert!(duration(&requested, &header.replace("400", "350")).is_err());
        assert!(duration(&requested, &header.replace("400", "?")).is_err());
        assert!(duration(&requested, &header.repeat(2)).is_err());
    }

    #[test]
    fn a_matching_hash_does_not_authorise_a_changed_note() {
        let cue = script::Sound {
            output: Default::default(),
            tick: 85,
            name: "low".into(),
        };
        let cut = Cut {
            first: 70,
            last: 90,
            hashes: vec![],
            description: String::new(),
            cues: vec![cue.clone()],
        };
        assert!(cut.check_cues(85, &[]).is_err());
        assert!(cut.check_cues(84, std::slice::from_ref(&cue)).is_err());
        cut.check_cues(85, std::slice::from_ref(&cue)).unwrap();
        assert!(
            cut.check_cues(
                85,
                &[script::Sound {
                    output: Default::default(),
                    tick: 85,
                    name: "high".into()
                }]
            )
            .is_err()
        );
        assert!(cut.check_cues(85, &[cue.clone(), cue]).is_err());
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
