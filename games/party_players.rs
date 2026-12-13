//! The only observations are current, visible panel captions. Negative
//! teams make a systematic mistake with the same reaction schedule.
const LEFT: i8 = -1;
const RIGHT: i8 = 1;

#[derive(Default, Clone, Copy)]
struct Hands {
    now: i8,
    next: i8,
    due: u64,
    release: u64,
}

pub struct Crew {
    seats: usize,
    trial: u32,
    follow: bool,
    clock: u64,
    calls: u32,
    cue: String,
    hands: [Hands; 4],
}

impl Crew {
    pub fn new(seats: usize, trial: u32, follow: bool) -> Self {
        Self {
            seats,
            trial,
            follow,
            clock: 0,
            calls: 0,
            cue: String::new(),
            hands: [Hands::default(); 4],
        }
    }

    fn call(&mut self, p: usize, direction: i8, base: u64, hold: u64) {
        // Full ten by ten grid for the first two reactions. Later
        // reactions also vary, independently of any game's state.
        let jitter = match self.calls {
            0 => self.trial % 10,
            1 => self.trial / 10,
            i => {
                let x = (137 * self.trial + i).wrapping_mul(2654435761);
                (x ^ (x >> 16)) % 10
            }
        };
        self.calls += 1;
        let h = &mut self.hands[p];
        h.next = direction;
        h.due = self.clock + base + u64::from(jitter) - 1;
        h.release = h.due + hold;
    }

    /// Returns -1 for left, 1 for right and 0 for neither, per seat.
    pub fn respond<'a>(&mut self, label: impl Fn(&str) -> Option<&'a str>) -> [i8; 4] {
        self.clock += 1;
        if let Some(text) = label("cue") {
            if !text.contains(" TOSS ") {
                self.cue.clear();
            } else if self.cue != text {
                let p = text.split_once('P').unwrap().1.as_bytes()[0] - b'1';
                let high = text.ends_with("HIGH");
                self.call(
                    p.into(),
                    if self.follow && high { RIGHT } else { LEFT },
                    16,
                    8,
                );
                self.cue = text.into();
            }
        } else if let Some(text) = label("trim") {
            let side = text.split_whitespace().next().unwrap();
            if side != self.cue {
                assert!(matches!(side, "<" | "RIGHT"));
                for p in 0..self.seats {
                    self.call(
                        p,
                        if (side == "RIGHT") == self.follow {
                            RIGHT
                        } else {
                            LEFT
                        },
                        6,
                        0,
                    );
                }
                self.cue = side.into();
            }
        } else if let Some(text) = label("foam") {
            if text.contains("REFILL") {
                self.hands = [Hands::default(); 4];
                self.cue.clear();
            } else if self.cue.is_empty() {
                for p in 0..self.seats {
                    let pump = label(&format!("pump{p}")).unwrap();
                    assert!(pump.starts_with(&format!("P{} ", p + 1)));
                    self.call(
                        p,
                        if pump.contains('>') { RIGHT } else { LEFT },
                        17,
                        if self.follow { 82 } else { 0 },
                    );
                }
                self.cue = text.into();
            }
        }
        let mut keys = [0; 4];
        for (i, h) in self.hands.iter_mut().enumerate() {
            if h.due == self.clock {
                h.now = h.next;
            }
            if self.clock == h.release && h.release > h.due {
                if label("foam").is_some() && self.follow && h.now == h.next {
                    h.now = -h.now;
                    h.release += 60;
                } else {
                    h.now = 0;
                }
            }
            keys[i] = h.now;
        }
        keys
    }
}
