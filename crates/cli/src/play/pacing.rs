//! Optional observation at the boundary between play and the window.
//! Includes game work and time waiting for the next update, not scanout.
use crate::Args;
use kernel::Result;
use std::{
    cell::RefCell,
    collections::VecDeque,
    rc::Rc,
    time::{Duration, Instant},
};

const WINDOW: usize = 3600;

#[derive(Clone, Default)]
pub(super) struct Pacing(Option<Rc<RefCell<Samples>>>);

#[derive(Default)]
struct Samples {
    last: Option<(Instant, u64, bool)>,
    gaps: VecDeque<(Duration, u64, u64)>,
    total: u64,
    opening: Duration,
    opening_intervals: u64,
    worst_play: Option<(Duration, u64, u64)>,
}

impl Pacing {
    pub fn new(args: &Args) -> Result<Self> {
        match args.opt("pacing") {
            None => Ok(Self::default()),
            Some("summary") => Ok(Self(Some(Default::default()))),
            Some(_) => Err("use --pacing summary".into()),
        }
    }

    pub fn frame(&self, tick: u64, paused: bool, preparing: bool) {
        if let Some(samples) = &self.0 {
            samples
                .borrow_mut()
                .observe(Instant::now(), tick, paused, preparing);
        }
    }

    pub fn report(&self) {
        if let Some(samples) = &self.0 {
            let samples = samples.borrow();
            println!("{}", samples.summary());
            println!("{}", samples.phases());
        }
    }
}

impl Samples {
    fn observe(&mut self, time: Instant, tick: u64, paused: bool, preparing: bool) {
        if paused {
            self.last = None;
            return;
        }
        if let Some((before, prior, held)) = self.last.replace((time, tick, preparing)) {
            // The interval belongs to the pose just handed to the renderer,
            // including the last held pose before the clock starts.
            let gap = time - before;
            if held {
                self.opening += gap;
                self.opening_intervals += 1;
            } else if self.worst_play.is_none_or(|(worst, ..)| gap > worst) {
                self.worst_play = Some((gap, prior, tick));
            }
            if self.gaps.len() == WINDOW {
                self.gaps.pop_front();
            }
            self.total += 1;
            self.gaps.push_back((gap, tick - prior, tick));
        }
    }

    fn phases(&self) -> String {
        let mut line = format!(
            "pacing opening_intervals {} opening_ms {:.3} play_intervals {}",
            self.opening_intervals,
            self.opening.as_secs_f64() * 1000.,
            self.total - self.opening_intervals,
        );
        if let Some((gap, from, to)) = self.worst_play {
            line.push_str(&format!(
                " worst_play_ms {:.3} from_tick {from} to_tick {to}",
                gap.as_secs_f64() * 1000.
            ));
        }
        line
    }

    fn summary(&self) -> String {
        let n = self.gaps.len();
        if n == 0 {
            return "pacing intervals 0".into();
        }
        let mut elapsed: Vec<_> = self.gaps.iter().map(|g| g.0).collect();
        elapsed.sort_unstable();
        let ms = |t: Duration| t.as_secs_f64() * 1000.;
        let p95 = ms(elapsed[(n * 95).div_ceil(100) - 1]);
        let budget = 1000. / f64::from(kernel::TICKS_PER_SECOND);
        let late = elapsed.iter().filter(|&&d| ms(d) > budget).count();
        let worst = self.gaps.iter().find(|g| g.0 == elapsed[n - 1]).unwrap();
        let repeats = self.gaps.iter().filter(|g| g.1 == 0).count();
        let skipped: u64 = self.gaps.iter().map(|g| g.1.saturating_sub(1)).sum();
        format!(
            "pacing intervals {n} total {} p95_ms {p95:.3} worst_ms {:.3} at_tick {} budget_ms {budget:.3} over_budget {late} repeated {repeats} skipped_poses {skipped}",
            self.total,
            ms(worst.0),
            worst.2
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn time_the_opening_and_keep_the_worst_play_interval_across_pauses_and_rollover() {
        let mut s = Samples::default();
        let start = Instant::now();
        for (ms, tick, paused, preparing) in [
            (0, 60, false, true),
            (500, 60, false, true),
            (600, 60, false, false),
            (610, 60, false, false),
            (680, 64, false, false),
            (690, 64, true, false),
            (2000, 64, false, false),
        ] {
            s.observe(start + Duration::from_millis(ms), tick, paused, preparing);
        }
        assert!(s.summary().contains("worst_ms 500.000 at_tick 60"));
        assert!(s.summary().ends_with("repeated 3 skipped_poses 3"));
        assert_eq!(
            s.phases(),
            "pacing opening_intervals 2 opening_ms 600.000 play_intervals 2 worst_play_ms 70.000 from_tick 60 to_tick 64"
        );
        for i in 1..=WINDOW as u64 {
            s.observe(
                start + Duration::from_millis(2000 + i * 14),
                64 + i,
                false,
                false,
            );
        }
        assert!(s.summary().contains("worst_ms 14.000"));
        assert!(
            s.phases()
                .ends_with("worst_play_ms 70.000 from_tick 60 to_tick 64")
        );
    }

    #[test]
    fn report_global_ticks_excludes_pauses_and_keeps_only_recent_intervals() {
        let mut s = Samples::default();
        let start = Instant::now();
        assert_eq!(s.summary(), "pacing intervals 0");
        for (ms, tick, paused) in [
            (0, 40, false),
            (10, 40, false),
            (50, 43, false),
            (70, 43, true),
            (1000, 43, false),
            (1015, 44, false),
        ] {
            s.observe(start + Duration::from_millis(ms), tick, paused, false);
        }
        assert_eq!(
            s.summary(),
            "pacing intervals 3 total 3 p95_ms 40.000 worst_ms 40.000 at_tick 43 budget_ms 16.667 over_budget 1 repeated 1 skipped_poses 2"
        );
        for i in 1..=WINDOW as u64 {
            s.observe(
                start + Duration::from_millis(1015 + i * 14),
                44 + i,
                false,
                false,
            );
        }
        assert!(
            s.summary()
                .contains("intervals 3600 total 3603 p95_ms 14.000")
        );
        assert!(
            s.summary()
                .ends_with("over_budget 0 repeated 0 skipped_poses 0")
        );
    }
}
