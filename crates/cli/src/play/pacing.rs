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
const RECENT_ENTRIES: usize = 32;
const BUDGET_MS: f64 = 1000. / kernel::TICKS_PER_SECOND as f64;

#[derive(Clone, Default)]
pub(super) struct Pacing(Option<Rc<RefCell<Samples>>>);

#[derive(Default)]
struct Samples {
    startup: Option<Startup>,
    last: Option<(Instant, u64, bool)>,
    visit: u64,
    entries: VecDeque<Entry>,
    changes: u64,
    pending: bool,
    gaps: VecDeque<(Duration, u64, u64, bool)>,
    total: u64,
    opening: Duration,
    opening_intervals: u64,
    play_submissions: u64,
    play: Intervals,
}

// The engine can prepare graphics even with the simulation waiting for
// a live input chord. Record first submission and release independently
// of the rolling window, including submissions while the clock is held.
struct Startup {
    started: Instant,
    loading: Instant,
    window: Instant,
    first: Option<Instant>,
    ready: Option<Instant>,
    adapter: Option<String>,
}

impl Startup {
    fn new(started: Instant, loading: Instant, window: Instant) -> Self {
        Self {
            started,
            loading,
            window,
            first: None,
            ready: None,
            adapter: None,
        }
    }

    fn submit(&mut self, now: Instant, preparing: bool) {
        self.first.get_or_insert(now);
        if !preparing {
            self.ready.get_or_insert(now);
        }
    }

    fn line(&self) -> String {
        let ms = |time: Duration| format!("{:.3}", time.as_secs_f64() * 1000.);
        let observed = |span: Option<Duration>| span.map(ms).unwrap_or_else(|| "unobserved".into());
        format!(
            "pacing startup dispatch_ms {} load_ms {} window_ms {} warmup_ms {} ready_ms {} adapter {:?}",
            ms(self.loading - self.started),
            ms(self.window - self.loading),
            observed(self.first.map(|t| t - self.window)),
            observed(self.ready.zip(self.first).map(|(t, f)| t - f)),
            observed(self.ready.map(|t| t - self.started)),
            self.adapter.as_deref().unwrap_or("unobserved"),
        )
    }
}

// A change of level can spend time on either side of the first new
// submission. Measure both intervals without doing I/O while playing.
struct Entry {
    start: u64,
    submitted: u64,
    before: Duration,
    after: Option<Duration>,
}

impl Entry {
    fn line(&self) -> String {
        let ms = |time: Duration| format!("{:.3}", time.as_secs_f64() * 1000.);
        format!(
            "pacing entry_tick {} submitted_tick {} before_ms {} after_ms {}",
            self.start,
            self.submitted,
            ms(self.before),
            self.after.map(ms).unwrap_or_else(|| "unobserved".into())
        )
    }
}

// Use the same definitions for the rolling window and the entire game.
#[derive(Default)]
struct Intervals {
    over_budget: u64,
    repeated: u64,
    skipped: u64,
    worst: Option<(Duration, u64, u64)>,
    worst_skip: Option<(u64, u64, u64)>,
}

impl Intervals {
    fn add(&mut self, gap: Duration, from: u64, to: u64) {
        let skipped = (to - from).saturating_sub(1);
        self.over_budget += u64::from(gap.as_secs_f64() * 1000. > BUDGET_MS);
        self.repeated += u64::from(to == from);
        self.skipped += skipped;
        if self.worst.is_none_or(|(worst, ..)| gap > worst) {
            self.worst = Some((gap, from, to));
        }
        if skipped > 0 && self.worst_skip.is_none_or(|(worst, ..)| skipped > worst) {
            self.worst_skip = Some((skipped, from, to));
        }
    }
}

impl Pacing {
    pub fn new(args: &Args, started: Instant, loading: Instant) -> Result<Self> {
        match args.opt("pacing") {
            None => Ok(Self::default()),
            Some("summary") => {
                let samples = Samples {
                    startup: Some(Startup::new(started, loading, Instant::now())),
                    ..Samples::default()
                };
                Ok(Self(Some(Rc::new(RefCell::new(samples)))))
            }
            Some(_) => Err("use --pacing summary".into()),
        }
    }

    pub fn frame(&self, tick: u64, paused: bool, window: &render::WindowInput) {
        self.campaign_frame(tick, tick, paused, window);
    }

    pub fn campaign_frame(
        &self,
        tick: u64,
        local: u64,
        paused: bool,
        window: &render::WindowInput,
    ) {
        if let Some(samples) = &self.0 {
            let mut samples = samples.borrow_mut();
            if let Some(start) = &mut samples.startup
                && start.adapter.is_none()
            {
                start.adapter = window.adapter().map(str::to_owned);
            }
            samples.submit(
                Instant::now(),
                tick,
                paused,
                window.preparing(),
                tick - local,
            );
        }
    }

    pub fn report(&self) {
        if let Some(samples) = &self.0 {
            let samples = samples.borrow();
            println!("{}", samples.summary());
            println!("{}", samples.phases());
            println!("{}", samples.play_totals());
            if let Some(start) = &samples.startup {
                println!("{}", start.line());
            }
            if let Some(stats) = samples.recent_play() {
                println!("pacing gameplay {}", stats.line());
            }
            if samples.changes != 0 {
                println!(
                    "pacing level_changes {} reported {}",
                    samples.changes,
                    samples.entries.len()
                );
                for entry in &samples.entries {
                    println!("{}", entry.line());
                }
            }
        }
    }
}

impl Samples {
    #[cfg(test)]
    fn observe(&mut self, time: Instant, tick: u64, paused: bool, preparing: bool) {
        self.submit(time, tick, paused, preparing, 0);
    }

    fn submit(&mut self, time: Instant, tick: u64, paused: bool, preparing: bool, visit: u64) {
        if let Some(start) = &mut self.startup {
            start.submit(time, preparing);
        }
        if paused {
            self.last = None;
            self.pending = false;
            return;
        }
        // A first or resumed pose is a submission even without a preceding interval.
        self.play_submissions += u64::from(!preparing);
        if let Some((before, prior, held)) = self.last.replace((time, tick, preparing)) {
            // The interval belongs to the pose just handed to the renderer,
            // including the last held pose before the clock starts.
            let gap = time - before;
            if held {
                self.opening += gap;
                self.opening_intervals += 1;
            } else {
                self.play.add(gap, prior, tick);
                if self.pending {
                    self.entries.back_mut().unwrap().after = Some(gap);
                    self.pending = false;
                }
                if visit != self.visit {
                    self.changes += 1;
                    if self.entries.len() == RECENT_ENTRIES {
                        self.entries.pop_front();
                    }
                    self.entries.push_back(Entry {
                        start: visit,
                        submitted: tick,
                        before: gap,
                        after: None,
                    });
                    self.pending = true;
                }
            }
            if self.gaps.len() == WINDOW {
                self.gaps.pop_front();
            }
            self.total += 1;
            self.gaps.push_back((gap, prior, tick, held));
        }
        self.visit = visit;
    }

    fn phases(&self) -> String {
        let mut line = format!(
            "pacing opening_intervals {} opening_ms {:.3} play_intervals {}",
            self.opening_intervals,
            self.opening.as_secs_f64() * 1000.,
            self.total - self.opening_intervals,
        );
        if let Some((gap, from, to)) = self.play.worst {
            line.push_str(&format!(
                " worst_play_ms {:.3} from_tick {from} to_tick {to}",
                gap.as_secs_f64() * 1000.
            ));
        }
        line
    }

    fn play_totals(&self) -> String {
        let mut line = format!(
            "pacing play_submissions {} play_over_budget {} play_repeated {} play_skipped_poses {}",
            self.play_submissions, self.play.over_budget, self.play.repeated, self.play.skipped
        );
        if let Some((skipped, from, to)) = self.play.worst_skip {
            line.push_str(&format!(
                " worst_skip_poses {skipped} skip_from_tick {from} skip_to_tick {to}"
            ));
        }
        line
    }

    fn recent_play(&self) -> Option<crate::profile::Distribution> {
        crate::profile::Distribution::from_samples(
            self.gaps
                .iter()
                .filter_map(|&(elapsed, from, _, held)| (!held).then_some((elapsed, from)))
                .collect(),
        )
    }

    fn summary(&self) -> String {
        let n = self.gaps.len();
        if n == 0 {
            return "pacing intervals 0".into();
        }
        let mut recent = Intervals::default();
        let mut elapsed = Vec::with_capacity(n);
        for &(gap, from, to, _) in &self.gaps {
            recent.add(gap, from, to);
            elapsed.push(gap);
        }
        elapsed.sort_unstable();
        let ms = |t: Duration| t.as_secs_f64() * 1000.;
        let p95 = ms(elapsed[(n * 95).div_ceil(100) - 1]);
        let (worst, _, at) = recent.worst.unwrap();
        format!(
            "pacing intervals {n} total {} p95_ms {p95:.3} worst_ms {:.3} at_tick {at} budget_ms {BUDGET_MS:.3} over_budget {} repeated {} skipped_poses {}",
            self.total,
            ms(worst),
            recent.over_budget,
            recent.repeated,
            recent.skipped
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn gameplay_tail_excludes_the_opening_and_pauses_but_keeps_repeated_poses_and_skips() {
        let mut s = Samples::default();
        let start = Instant::now();
        let time = |ms| start + Duration::from_millis(ms);
        s.observe(time(0), 30, false, true);
        s.observe(time(800), 30, false, false);
        assert!(s.recent_play().is_none());
        s.observe(time(816), 31, false, false);
        s.observe(time(832), 31, false, false);
        s.observe(time(882), 34, false, false);
        s.observe(time(900), 34, true, false);
        s.observe(time(3800), 34, false, false);
        s.observe(time(3806), 35, false, false);
        assert_eq!(
            s.recent_play().unwrap().line(),
            "samples 4 mean_ms 22.000 p50_ms 16.000 p95_ms 50.000 p99_ms 50.000 worst_ms 50.000 slow_tick 31"
        );
        for i in 1..=WINDOW as u64 {
            s.observe(time(3806 + i * 15), 35 + i, false, false);
        }
        assert_eq!(
            s.recent_play().unwrap().line(),
            "samples 3600 mean_ms 15.000 p50_ms 15.000 p95_ms 15.000 p99_ms 15.000 worst_ms 15.000 slow_tick 35"
        );
        assert!(s.phases().contains("worst_play_ms 50.000"));
    }

    #[test]
    fn measure_launch_once_with_verification_warmup_and_a_waiting_player() {
        let start = Instant::now();
        let at = |ms| start + Duration::from_millis(ms);
        let mut samples = Samples {
            startup: Some(Startup::new(start, at(33), at(254))),
            ..Samples::default()
        };
        let report = |s: &Samples| s.startup.as_ref().unwrap().line();
        assert_eq!(
            report(&samples),
            r#"pacing startup dispatch_ms 33.000 load_ms 221.000 window_ms unobserved warmup_ms unobserved ready_ms unobserved adapter "unobserved""#
        );
        samples.submit(at(1000), 4000, true, true, 2800);
        assert!(
            report(&samples).contains("window_ms 746.000 warmup_ms unobserved ready_ms unobserved")
        );
        samples.startup.as_mut().unwrap().adapter = Some("A\nB".into());
        samples.submit(at(3000), 4000, true, true, 2800);
        samples.submit(at(3144), 4000, true, false, 2800);
        samples.submit(at(9404), 4001, false, false, 2800);
        samples.submit(at(9420), 4002, false, false, 2800);
        assert_eq!(
            report(&samples),
            r#"pacing startup dispatch_ms 33.000 load_ms 221.000 window_ms 746.000 warmup_ms 2144.000 ready_ms 3144.000 adapter "A\nB""#
        );
        assert_eq!((samples.total, samples.play_submissions), (1, 2));
        assert_eq!(samples.opening, Duration::ZERO);
        assert_eq!(
            samples.play.worst,
            Some((Duration::from_millis(16), 4001, 4002))
        );
    }

    #[test]
    fn a_ready_first_pose_has_zero_warmup_and_an_observed_total() {
        let start = Instant::now();
        let mut startup = Startup::new(start, start, start);
        startup.submit(start + Duration::from_millis(42), false);
        assert!(
            startup
                .line()
                .contains("window_ms 42.000 warmup_ms 0.000 ready_ms 42.000")
        );
    }

    #[test]
    fn campaign_entries_cover_both_sides_of_the_first_shown_pose() {
        let mut s = Samples::default();
        let start = Instant::now();
        // Start from an existing save. The first new pose is already
        // two ticks into the next level. Its second submission repeats.
        for (ms, tick, entry, paused, preparing) in [
            (0, 100, 91, false, true),
            (200, 100, 91, false, false),
            (207, 101, 91, false, false),
            (239, 104, 102, false, false),
            (324, 104, 102, false, false),
            (332, 105, 105, false, false),
            (334, 105, 105, true, false),
            (900, 105, 105, false, false),
            (910, 106, 105, false, false),
        ] {
            s.submit(
                start + Duration::from_millis(ms),
                tick,
                paused,
                preparing,
                entry,
            );
        }
        assert_eq!(s.changes, 2);
        assert_eq!(
            s.entries[0].line(),
            "pacing entry_tick 102 submitted_tick 104 before_ms 32.000 after_ms 85.000"
        );
        assert_eq!(
            s.entries[1].line(),
            "pacing entry_tick 105 submitted_tick 105 before_ms 8.000 after_ms unobserved"
        );
        assert_eq!(s.play.worst, Some((Duration::from_millis(85), 104, 104)));
    }

    #[test]
    fn consecutive_entries_share_an_interval_and_reports_remain_bounded() {
        let start = Instant::now();
        let mut s = Samples::default();
        for i in 0..=100 {
            s.submit(start + Duration::from_millis(i * i), i, false, false, i);
        }
        assert_eq!(s.changes, 100);
        assert_eq!(s.entries.len(), RECENT_ENTRIES);
        assert_eq!(s.entries[0].start, 101 - RECENT_ENTRIES as u64);
        for i in 1..RECENT_ENTRIES {
            assert_eq!(s.entries[i - 1].after, Some(s.entries[i].before));
        }
        assert_eq!(s.entries.back().unwrap().after, None);
    }

    #[test]
    fn play_totals_and_biggest_skip_survive_multiple_windows() {
        let mut s = Samples::default();
        let start = Instant::now();
        for (ms, tick, paused, preparing) in [
            (0, 40, false, true),
            (500, 40, false, false),
            (600, 40, false, false), // longest play interval, but no skip
            (650, 45, false, false), // four skipped poses
            (660, 47, false, false), // another skip inside the time budget
            (665, 47, true, false),
            (5000, 47, false, false),
        ] {
            s.observe(start + Duration::from_millis(ms), tick, paused, preparing);
        }
        let mut capacity = 0;
        let count = 4 * WINDOW as u64;
        for i in 1..=count {
            s.observe(
                start + Duration::from_millis(5000 + i * 14),
                47 + i,
                false,
                false,
            );
            if i == WINDOW as u64 {
                capacity = s.gaps.capacity();
            }
        }
        assert_eq!(s.gaps.len(), WINDOW);
        assert_eq!(s.gaps.capacity(), capacity);
        assert_eq!(
            s.summary(),
            "pacing intervals 3600 total 14404 p95_ms 14.000 worst_ms 14.000 at_tick 10848 budget_ms 16.667 over_budget 0 repeated 0 skipped_poses 0"
        );
        assert_eq!(
            s.phases(),
            "pacing opening_intervals 1 opening_ms 500.000 play_intervals 14403 worst_play_ms 100.000 from_tick 40 to_tick 40"
        );
        assert_eq!(
            s.play_totals(),
            "pacing play_submissions 14405 play_over_budget 2 play_repeated 1 play_skipped_poses 5 worst_skip_poses 4 skip_from_tick 40 skip_to_tick 45"
        );
        // A later tie contributes to the total without moving the first maximum.
        s.observe(
            start + Duration::from_millis(5050 + count * 14),
            52 + count,
            false,
            false,
        );
        assert_eq!(
            s.play_totals(),
            "pacing play_submissions 14406 play_over_budget 3 play_repeated 1 play_skipped_poses 9 worst_skip_poses 4 skip_from_tick 40 skip_to_tick 45"
        );
    }

    #[test]
    fn count_only_gameplay_submissions_and_use_the_unrounded_budget() {
        let mut s = Samples::default();
        let start = Instant::now();
        s.observe(start, 0, false, true);
        assert_eq!(
            s.play_totals(),
            "pacing play_submissions 0 play_over_budget 0 play_repeated 0 play_skipped_poses 0"
        );
        for (tick, ns) in [(0, 0), (1, 16_666_666), (2, 33_333_333)] {
            s.observe(start + Duration::from_nanos(ns), tick, false, false);
        }
        assert_eq!(
            s.play_totals(),
            "pacing play_submissions 3 play_over_budget 1 play_repeated 0 play_skipped_poses 0"
        );
    }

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
