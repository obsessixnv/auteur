use kernel::Result;
use std::fmt;

/// A cue emitted in rule order after a successful transaction.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Sound {
    /// The input tick seen by the rule, before stepping the physics.
    pub tick: u64,
    /// Empty only when stopping a channel, in which case gain is zero.
    pub name: String,
    pub output: Output,
}

/// Gains are in thousandths from 0 to 1000. Coordinates are world millimetres.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Output {
    #[default]
    Once,
    At {
        mm: [i32; 3],
        gain: u16,
    },
    Music {
        gain: u16,
    },
    Ambience {
        gain: u16,
    },
}

impl fmt::Display for Sound {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let name = if self.name.is_empty() {
            "-"
        } else {
            &self.name
        };
        write!(f, "sound {} {name}", self.tick)?;
        match self.output {
            Output::Once => Ok(()),
            Output::At {
                mm: [x, y, z],
                gain,
            } => write!(f, " at {x} {y} {z} {gain}"),
            Output::Music { gain } => write!(f, " music {gain}"),
            Output::Ambience { gain } => write!(f, " ambience {gain}"),
        }
    }
}

impl Sound {
    /// Read exactly one cue as written by Display, without a line ending.
    pub fn parse(line: &str) -> Result<Self> {
        // Even a positioned cue has at most eight words.
        let words: Vec<_> = line.splitn(9, ' ').collect();
        let ["sound", tick, rest @ ..] = words.as_slice() else {
            return Err("expected a sound cue".into());
        };
        let cue = Self::from_words(tick.parse()?, rest)?;
        // Reject alternate spellings of numbers such as +1, 00 and -0.
        if cue.to_string() != line {
            return Err("noncanonical sound cue".into());
        }
        Ok(cue)
    }

    /// Rule commands omit the tick. The host supplies it from the world.
    pub(super) fn from_words(tick: u64, words: &[&str]) -> Result<Self> {
        let (&name, tail) = words.split_first().ok_or("missing sound name")?;
        let gain = |word: &str| -> Result<u16> {
            let value = word.parse()?;
            if value > 1000 {
                return Err("sound gain must be in 0..=1000".into());
            }
            Ok(value)
        };
        let output = match tail {
            [] => Output::Once,
            ["at", x, y, z, g] => Output::At {
                mm: [x.parse()?, y.parse()?, z.parse()?],
                gain: gain(g)?,
            },
            ["music", g] => Output::Music { gain: gain(g)? },
            ["ambience", g] => Output::Ambience { gain: gain(g)? },
            _ => return Err("invalid sound output".into()),
        };
        let name = match (name, output) {
            ("-", Output::Music { gain: 0 } | Output::Ambience { gain: 0 }) => String::new(),
            _ if kernel::is_name(name) => name.to_owned(),
            _ => return Err("invalid sound name or stop".into()),
        };
        Ok(Self { tick, name, output })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn one_canonical_cue_per_line() {
        assert_eq!(Output::default(), Output::Once);
        for (text, name, output) in [
            ("sound 0 _bell2", "_bell2", Output::Once),
            (
                "sound 0 hit at -2147483648 0 2147483647 1000",
                "hit",
                Output::At {
                    mm: [i32::MIN, 0, i32::MAX],
                    gain: 1000,
                },
            ),
            (
                "sound 0 hit at 0 -1 1 0",
                "hit",
                Output::At {
                    mm: [0, -1, 1],
                    gain: 0,
                },
            ),
            ("sound 0 score music 0", "score", Output::Music { gain: 0 }),
            (
                "sound 0 sky ambience 128",
                "sky",
                Output::Ambience { gain: 128 },
            ),
            ("sound 0 - music 0", "", Output::Music { gain: 0 }),
            ("sound 0 - ambience 0", "", Output::Ambience { gain: 0 }),
        ] {
            let cue = Sound {
                tick: 0,
                name: name.into(),
                output,
            };
            assert_eq!(cue.to_string(), text);
            assert_eq!(Sound::parse(text).unwrap(), cue);
        }
        assert_eq!(
            Sound::parse("sound 18446744073709551615 bell")
                .unwrap()
                .tick,
            u64::MAX
        );
        for bad in [
            "",
            "sound",
            "sound 1",
            "sound 0 ",
            "note 0 bell",
            "sound -1 bell",
            "sound 18446744073709551616 bell",
            "sound +0 bell",
            "sound 00 bell",
            " sound 0 bell",
            "sound 0 bell ",
            "sound  0 bell",
            "sound\t0 bell",
            "sound 0 bell\n",
            "sound 0 bell\r\n",
            "sound 0 bell\nsound 0 bell",
            "sound 0 bell # hi",
            "sound 0 9bell",
            "sound 0 Bell",
            "sound 0 béll",
            "sound 0 -",
            "sound 0 - at 1 2 3 0",
            "sound 0  music 0",
            "sound 0 - music 1",
            "sound 0 - ambience 1000",
            "sound 0 bell music",
            "sound 0 bell music -1",
            "sound 0 bell music 00",
            "sound 0 bell music +1",
            "sound 0 bell music 1001",
            "sound 0 sky ambience 1.0",
            "sound 0 sky ambience 65536",
            "sound 0 sky ambience 0 x",
            "sound 0 hit at 0 0 0",
            "sound 0 hit at -2147483649 0 0 1",
            "sound 0 hit at 0 2147483648 0 1",
            "sound 0 hit at 0 -0 0 0",
            "sound 0 hit at 0 0 0 1001",
            "sound 0 hit at 0 0 0 1 x",
        ] {
            assert!(Sound::parse(bad).is_err(), "accepted {bad:?}");
        }
    }

    #[test]
    fn seeded_cues_round_trip_and_mutations_never_alias_a_valid_line() {
        for seed in 1..=20_u64 {
            let mut state = seed;
            let mut next = || {
                state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
                state
            };
            for _ in 0..64 {
                let tick = next();
                let gain = (next() % 1001) as u16;
                let mm = [next() as i32, next() as i32, next() as i32];
                for output in [
                    Output::Once,
                    Output::At { mm, gain },
                    Output::Music { gain },
                    Output::Ambience { gain },
                ] {
                    let cue = Sound {
                        tick,
                        name: format!("clip_{}", next()),
                        output,
                    };
                    let line = cue.to_string();
                    assert_eq!(Sound::parse(&line).unwrap(), cue, "seed {seed}");
                    let i = next() as usize % line.len();
                    for c in ['\t', '\n', '\0', '\u{a0}', ' ', '0', '-', '_'] {
                        let mut changed = line.clone();
                        changed.insert(i, c);
                        if let Ok(other) = Sound::parse(&changed) {
                            assert_eq!(other.to_string(), changed, "seed {seed}");
                            assert_ne!(other, cue);
                        }
                    }
                }
            }
        }
    }
}
