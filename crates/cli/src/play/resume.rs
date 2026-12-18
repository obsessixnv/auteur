//! Window play verifies a saved run before the first window can open.
use std::{
    io::{self, IsTerminal, Write},
    time::{Duration, Instant},
};

pub(super) fn notice() -> impl FnMut(u64, u64) {
    let mut output = io::stderr();
    let terminal = output.is_terminal();
    let mut start = None;
    let mut notice = Notice::default();
    move |tick, total| {
        if terminal {
            let since = start.get_or_insert_with(Instant::now).elapsed();
            notice.update(&mut output, since, tick, total);
        }
    }
}

#[derive(Default)]
struct Notice {
    last: Option<(Duration, u8)>,
}

impl Notice {
    fn update(&mut self, out: &mut impl Write, elapsed: Duration, tick: u64, total: u64) {
        if tick == total {
            if self.last.take().is_some() {
                let _ = writeln!(out, "Saved game verified.");
            }
            return;
        }
        let percent = (u128::from(tick) * 100 / u128::from(total)) as u8;
        let (when, threshold) = self.last.map_or((Duration::ZERO, 0), |(t, p)| (t, p + 10));
        if elapsed.saturating_sub(when) >= Duration::from_secs(1) && percent >= threshold {
            // Diagnostics must never decide whether a save can be opened.
            let _ = writeln!(out, "Checking saved game... {percent}%");
            self.last = Some((elapsed, percent));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn short_checks_stay_quiet_and_a_failed_check_never_claims_success() {
        let mut out = Vec::new();
        let mut short = Notice::default();
        for tick in [0, 60, 120] {
            short.update(&mut out, Duration::from_millis(tick * 8), tick, 120);
        }
        assert!(out.is_empty());
        let mut failed = Notice::default();
        failed.update(&mut out, Duration::from_secs(1), 60, 300);
        failed.update(&mut out, Duration::from_millis(1999), 120, 300);
        assert_eq!(out, b"Checking saved game... 20%\n");
    }

    #[test]
    fn a_long_check_has_at_most_ten_updates_and_one_confirmation() {
        let mut out = Vec::new();
        let mut notice = Notice::default();
        for n in 0..=1000 {
            notice.update(&mut out, Duration::from_secs(n), n * 60, 60000);
        }
        let text = String::from_utf8(out).unwrap();
        assert_eq!(text.lines().count(), 11);
        assert!(text.contains("Checking saved game... 90%\n"));
        assert!(!text.contains("100%"));
        assert_eq!(text.lines().last(), Some("Saved game verified."));
    }
}
