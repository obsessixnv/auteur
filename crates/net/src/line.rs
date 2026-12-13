//! One end of a link, as a network would have it: late, uneven and lossy.
//!
//! Lag, jitter and loss are made here, in front of Lightyear's in-memory
//! channel, from a seed. So every run of a test is the same, and no clock of
//! the machine is read. Time is the frame number the caller gives.

use crate::link;

/// What the link does to messages on their way out of this end.
#[derive(Clone, Copy, Debug)]
pub struct Conditions {
    /// Frames every message is held back.
    pub lag: u64,
    /// Up to this many frames more, chosen for each message.
    pub jitter: u64,
    /// How many of 100 fast messages are thrown away.
    pub loss: u64,
    pub seed: u64,
}

impl Conditions {
    /// A link that changes nothing.
    pub fn none() -> Self {
        Self {
            lag: 0,
            jitter: 0,
            loss: 0,
            seed: 1,
        }
    }

    /// The link of the M5 pass test: 200 ms each way (12 frames), up to 50 ms
    /// of jitter (3 frames) and 5 fast messages of 100 lost.
    pub fn poor(seed: u64) -> Self {
        Self {
            lag: 12,
            jitter: 3,
            loss: 5,
            seed,
        }
    }

    /// How much later a sure message comes for each time it is "lost": the
    /// way there and back, and a wait.
    fn resend(&self) -> u64 {
        2 * self.lag + 6
    }
}

/// What a line has done, for reports.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Count {
    pub fast_sent: u64,
    pub fast_lost: u64,
    pub sure_sent: u64,
    pub sure_resent: u64,
    /// Outgoing application payload, including lost attempts and simulated retries.
    pub payload_bytes: u64,
    /// Framed Lightyear bytes actually flushed to the in-memory link.
    pub link_bytes: u64,
    pub packets: u64,
}

enum Transport {
    Simulated(Box<link::End>),
    Local(crate::local::End),
}

pub struct Line {
    end: Transport,
    conditions: Conditions,
    /// Sub-frame part of the one-way delay, in thousandths of a tick.
    lag_fraction: u64,
    random: u64,
    /// What waits to go: the frame it goes in, whether it is sure, the line.
    waiting: Vec<(u64, bool, Vec<u8>)>,
    /// The frame the last sure message goes in: none may go before it.
    last_sure: u64,
    count: Count,
}

impl Line {
    pub fn new(end: link::End, conditions: Conditions) -> Self {
        Self::with(Transport::Simulated(Box::new(end)), conditions)
    }

    pub(crate) fn is_local(&self) -> bool {
        matches!(self.end, Transport::Local(_))
    }

    pub(crate) fn belongs_to(&self, socket: &crate::local::Socket) -> bool {
        matches!(&self.end, Transport::Local(end) if socket.owns(end))
    }

    pub(crate) fn local(end: crate::local::End) -> Self {
        Self::with(Transport::Local(end), Conditions::none())
    }

    fn with(end: Transport, conditions: Conditions) -> Self {
        Self {
            end,
            conditions,
            lag_fraction: 0,
            // Never 0: the generator would stay there.
            random: conditions.seed.wrapping_mul(0x9E37_79B9_7F4A_7C15) | 1,
            waiting: Vec::new(),
            last_sure: 0,
            count: Count::default(),
        }
    }

    /// A number below `n`, the next of a fixed series (xorshift).
    fn draw(&mut self, n: u64) -> u64 {
        let mut x = self.random;
        x ^= x << 13;
        x ^= x >> 7;
        x ^= x << 17;
        self.random = x;
        (x >> 11) % n
    }

    fn lost(&mut self) -> bool {
        self.draw(100) < self.conditions.loss
    }

    /// Quantize cumulative time, so that a fractional delay such as
    /// 40 ms (2.4 ticks) averages exactly that many ticks over a cycle.
    /// No extra random draw changes the seeded jitter or loss sequence.
    pub fn with_lag_ms(mut self, millis: u32) -> Self {
        let milli_ticks = u64::from(millis) * u64::from(kernel::TICKS_PER_SECOND);
        self.conditions.lag = milli_ticks / 1000;
        self.lag_fraction = milli_ticks % 1000;
        self
    }

    fn late(&mut self, now: u64) -> u64 {
        let phase = (now % 1000 * self.lag_fraction + 500) % 1000;
        let carry = (phase + self.lag_fraction) / 1000;
        self.conditions.lag + carry + self.draw(self.conditions.jitter + 1)
    }

    /// Sends a line that may be lost, and may pass or be passed by others.
    pub fn send_fast(&mut self, now: u64, line: String) {
        self.send_packet(now, line.into_bytes());
    }

    pub(crate) fn send_packet(&mut self, now: u64, line: Vec<u8>) {
        self.count.fast_sent += 1;
        self.count.payload_bytes += line.len() as u64;
        if let Transport::Local(end) = &self.end {
            end.send(&line);
            return;
        }
        if self.lost() {
            self.count.fast_lost += 1;
            return;
        }
        let at = now + self.late(now);
        self.waiting.push((at, false, line));
    }

    /// Sends a line that comes once, after every sure line sent before it.
    pub fn send_sure(&mut self, now: u64, line: String) {
        let line = line.into_bytes();
        self.count.sure_sent += 1;
        self.count.payload_bytes += line.len() as u64;
        if let Transport::Local(end) = &self.end {
            end.send(&line);
            return;
        }
        let mut at = now + self.late(now);
        while self.lost() {
            self.count.sure_resent += 1;
            self.count.payload_bytes += line.len() as u64;
            at += self.conditions.resend() + (2 * self.lag_fraction + 500) / 1000;
        }
        self.last_sure = at.max(self.last_sure);
        self.waiting.push((self.last_sure, true, line));
    }

    /// Runs one frame: sends what is due and gives what has arrived.
    pub fn frame(&mut self, now: u64) -> Vec<String> {
        // The host accepts text only. Bad input is one refused line.
        self.packets(now)
            .into_iter()
            .map(|p| String::from_utf8(p).unwrap_or_default())
            .collect()
    }

    pub(crate) fn packets(&mut self, now: u64) -> Vec<Vec<u8>> {
        let end = match &mut self.end {
            Transport::Local(end) => return end.receive(),
            Transport::Simulated(end) => end,
        };
        let (due, waiting): (Vec<_>, Vec<_>) =
            (self.waiting.drain(..)).partition(|(at, ..)| *at <= now);
        self.waiting = waiting;
        for (_, sure, line) in due {
            end.packet(line, sure);
        }
        end.packets()
    }

    pub fn count(&self) -> Count {
        let mut count = self.count;
        if let Transport::Simulated(end) = &self.end {
            (count.link_bytes, count.packets) = end.written();
        }
        count
    }
}

#[test]
fn the_base_delay_is_exact_on_average_with_no_jitter() {
    for (millis, expected) in [(40, [2, 3, 2, 3, 2]), (100, [6; 5]), (200, [12; 5])] {
        let (end, _) = link::pair();
        let mut line = Line::new(end, Conditions::none()).with_lag_ms(millis);
        for tick in 0..900 {
            assert_eq!(line.late(tick), expected[tick as usize % 5]);
        }
    }
}

#[test]
fn the_line_separates_attempted_payload_from_framed_packets() {
    let (a, b) = link::pair();
    let mut line = Line::new(a, Conditions::none());
    let mut other = Line::new(b, Conditions::none());
    let text = "a".repeat(4500);
    line.send_sure(0, text.clone());
    assert_eq!(line.count().payload_bytes, 4500);
    assert_eq!(line.count().link_bytes, 0);
    let mut seen = Vec::new();
    for frame in 0..15 {
        line.frame(frame);
        seen.extend(other.frame(frame));
    }
    assert_eq!(seen, [text]);
    let c = line.count();
    println!("4500 byte message: {c:?}");
    assert!(c.link_bytes > c.payload_bytes && c.packets > 1, "{c:?}");
    let (a, _) = link::pair();
    let mut lost = Line::new(
        a,
        Conditions {
            loss: 100,
            ..Conditions::none()
        },
    );
    lost.send_fast(0, "lost".into());
    assert_eq!(lost.count().payload_bytes, 4);
    assert_eq!(lost.count().link_bytes, 0);
}
