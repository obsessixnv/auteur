//! Render the music room, locations and short cues without any audio device.
//! The native player's 48 kHz clock divides evenly by both rehearsal rates.

mod acoustic;
mod chamber;
mod effects;
mod score;

use acoustic::*;
use std::path::Path;

fn main() {
    let mut args = std::env::args().skip(1);
    let path = args.next().expect("destination directory");
    let bank = Bank {
        path: Path::new(&path),
        rate: match args.next().as_deref() {
            Some("draft") => 12_000,
            Some("full") => 24_000,
            _ => panic!("choose draft or full"),
        },
    };
    score::music(&bank);
    effects::places(&bank);
    score::stings(&bank);
    effects::cues(&bank);
}
