//! E5. Four separate guest processes over loopback, one continuous host.
//! --smoke exercises the same protocol quickly. Only --hour paces a real hour.
#[path = "soak/activity.rs"]
mod activity;
#[path = "soak/wire.rs"]
mod wire;
use kernel::{Edit, Fnv64, Input, Kernel, Outcome, Result, Scene, TICKS_PER_SECOND};
use net::{Host, local::Listener};
use std::{
    io::Write,
    thread,
    time::{Duration, Instant},
};
use wire::Peer;

const HZ: u64 = TICKS_PER_SECOND as u64;
const MINUTE: u64 = 60 * HZ;
const WARM: u64 = 2 * HZ;
const SEED: u64 = 0x5e447a394beecf81;

fn random(n: u64) -> u64 {
    let z = SEED.wrapping_add(n.wrapping_mul(0x9e3779b97f4a7c15));
    let z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    let z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    z ^ (z >> 31)
}

// A seeded stick changes every twelve frames. An independent sequence
// value also detects duplicated or stale inputs during a long hold.
fn controls(player: u32, tick: u64) -> Input {
    let v = random((tick / 12) * 8 + u64::from(player));
    let mut keys = Input::xyz((v % 11) as i32 - 5, 0, ((v >> 16) % 11) as i32 - 5);
    keys.hold(1, "sequence", tick as i32);
    keys
}

// Read only this process's Linux resident-set counter. Every child
// supplies its own measurement while the connection is still live.
fn rss() -> Result<u64> {
    let stat = std::fs::read_to_string("/proc/self/status")?;
    let kib = stat
        .lines()
        .find(|line| line.starts_with("VmRSS:"))
        .and_then(|line| line.split_whitespace().nth(1))
        .ok_or("this measurement needs Linux VmRSS")?
        .parse::<u64>()?;
    assert!(kib > 0);
    Ok(kib)
}

struct Turnover {
    slot: usize,
    out: u64,
    back: u64,
    action: &'static str,
}

fn churn(index: u64) -> Turnover {
    // One long-lived guest. Each other seat is vacated once per minute.
    let slot = 1 + ((index + index / 3) % 3) as usize;
    let bits = random(u64::MAX - index);
    let out = WARM + index / 3 * MINUTE + (9 + 18 * (index % 3)) * HZ + bits % 180;
    Turnover {
        slot,
        out,
        back: out + HZ + (bits >> 16) % 91,
        action: if index.is_multiple_of(2) {
            "leave"
        } else {
            "cut"
        },
    }
}

fn yard() -> Result<Scene> {
    let world = include_str!("../../../scenes/m5_peers.scene");
    // A ceiling keeps the balls in play after a pile-up. The host and
    // all four guests have distinct driven bodies. Keep the four boxes.
    Scene::parse(&format!(
        "{world}\nbody 6 static box 16 1 16 at 0 2.5 0
body 15 dynamic ball 0.5 at 0 0.5 -4 driven 0.02 player 5
value minute 0"
    ))
}

type Roster = [Option<Peer>; 4];

#[derive(Default)]
struct Stats {
    inputs: u64,
    full: u64,
    leaves: u64,
    cuts: u64,
    rejoins: u64,
    stalled_ms: f64,
    previous_events: usize,
    peak_rss: u64,
    digest: Fnv64,
    distance: [f64; 5],
    last_position: [[f32; 3]; 5],
}

impl Stats {
    fn observe(&mut self, host: &mut Host, peers: &mut Roster) {
        let t = host.tick();
        let seats = host.players();
        assert_eq!(
            seats,
            peers.iter().flatten().map(|p| p.player).collect::<Vec<_>>()
        );
        for p in peers.iter_mut().flatten() {
            p.joined(host);
            assert_eq!(host.refused(p.player), 0);
        }
        let all = host.world().bodies();
        for b in &all {
            assert!(
                b.position
                    .iter()
                    .chain(&b.rotation)
                    .chain(&b.linear_velocity)
                    .chain(&b.angular_velocity)
                    .all(|n| n.is_finite()),
                "nonfinite body {} at {t}",
                b.id
            );
            if b.id < 11 {
                continue;
            }
            let [x, y, z] = b.position;
            assert!(
                x.abs() < 8. && z.abs() < 8. && (-0.01..2.01).contains(&y),
                "body {} left the yard at {t}",
                b.id
            );
            if b.id <= 15 {
                let i = (b.id - 11) as usize;
                if t > WARM {
                    let [a, _, c] = self.last_position[i];
                    self.distance[i] += f64::from((x - a).hypot(z - c));
                }
                self.last_position[i] = b.position;
            }
        }
        if t > WARM {
            self.full += u64::from(seats.len() == 4);
            self.inputs += seats.len() as u64;
        }
        self.digest.write_u64(host.world().state_hash());
    }

    fn sample(&mut self, host: &mut Host, peers: &mut Roster, elapsed: f64) -> Result<u64> {
        let tick = host.tick();
        let mut detail = Vec::new();
        let mut total = rss()?;
        detail.push(total);
        let mut views = Vec::new();
        for seat in peers {
            let (kib, n) = seat
                .as_mut()
                .expect("all four seats required")
                .memory(tick)?;
            detail.push(kib);
            total += kib;
            views.push(n);
        }
        self.peak_rss = self.peak_rss.max(total);
        let contacts = host.events().len();
        let minutes = (tick - WARM) / MINUTE;
        if minutes > 0 {
            assert!(
                contacts > self.previous_events,
                "no new contact events in minute {minutes}"
            );
            assert!(
                self.distance.iter().all(|&d| d > 5.),
                "inactive player in minute {minutes}"
            );
        }
        self.previous_events = contacts;
        let hash = host.world().state_hash();
        println!(
            "minute={minutes:02} seconds={elapsed:.3} tick={tick} rss_KiB={detail:?} sum={total} views={views:?} travel_m={:.1?} contacts={contacts} hash={hash:016x} max_gap_ms={:.2}",
            self.distance, self.stalled_ms
        );
        self.distance = [0.; 5];
        std::io::stdout().flush()?;
        Ok(total)
    }
}

fn step(host: &mut Host, peers: &mut Roster, terminal: u64) -> Result<()> {
    let tick = host.tick() + 1;
    let msg = format!("step {tick}");
    for peer in peers.iter_mut().flatten() {
        peer.request(&msg)?;
    }
    let own = controls(1, tick);
    let mut expected = own.clone();
    for peer in peers.iter_mut().flatten() {
        peer.input(tick)?;
        for (_, key, n) in controls(peer.player, tick).iter() {
            expected.hold(peer.player, key, n);
        }
    }
    assert!(
        host.ready_with_vacancies()?,
        "all local packets must precede their receipts"
    );
    host.frame(tick - 1, &own, |k, input| {
        assert_eq!(*input, expected, "wrong input at {tick}");
        score(k, tick, terminal)
    })?;
    assert_eq!(host.tick(), tick);
    Ok(())
}

fn score(k: &mut Kernel, tick: u64, terminal: u64) -> Result<()> {
    if tick > WARM && (tick - WARM).is_multiple_of(MINUTE) {
        k.apply(&[Edit::Value(
            "minute".into(),
            ((tick - WARM) / MINUTE) as f64,
        )])?;
    }
    if tick == terminal {
        k.apply(&[Edit::Outcome(Outcome {
            result: "complete".into(),
            score: tick as f64,
        })])?;
    }
    Ok(())
}

// A separate process, no sockets, reconstructs the schedule without
// reading any of the host's received inputs or hashes. This can check
// the whole trajectory. It cannot count as the real-time soak.
fn reference(first_minute: Option<&std::path::Path>, activity_only: bool) -> Result<()> {
    let mut k = Kernel::new(&yard()?);
    let mut activity = activity_only.then(|| activity::Activity::new(&mut k));
    let transitions: Vec<_> = (0..180).map(churn).collect();
    let terminal = WARM + 60 * MINUTE;
    let mut digest = Fnv64::new();
    let mut count = 0;
    for tick in 1..=terminal {
        let mut input = controls(1, tick);
        for seat in 2..=5 {
            if transitions.iter().any(|change| {
                change.slot as u32 + 2 == seat && change.out < tick && tick < change.back
            }) {
                continue;
            }
            if tick > WARM {
                count += 1;
            }
            for (_, key, n) in controls(seat, tick).iter() {
                input.hold(seat, key, n);
            }
        }
        score(&mut k, tick, terminal)?;
        k.step(input);
        let hash = k.state_hash();
        digest.write_u64(hash);
        if let Some(activity) = activity.as_mut() {
            activity.observe(&mut k);
            continue;
        }
        if tick == WARM + MINUTE
            && let Some(path) = first_minute
        {
            // An optional replay for a cutaway film. The measured
            // host and its guests never allocate this copy.
            std::fs::write(path, k.snapshot().to_text())?;
        }
        if tick >= WARM && (tick - WARM).is_multiple_of(MINUTE) {
            println!("reference tick={tick} hash={hash:016x} rss_KiB={}", rss()?);
        }
    }
    if activity_only {
        return Ok(());
    }
    println!(
        "no network, reference guest_inputs={count} digest={:016x}",
        digest.finish()
    );
    Ok(())
}

fn session(hour: bool) -> Result<()> {
    let minutes = if hour { 60 } else { 2 };
    let budget = minutes * MINUTE;
    let terminal = budget + WARM;
    let lobby = Listener::bind(0)?;
    let mut host = Host::new(Kernel::new(&yard()?));
    let mut peers: Roster = [None, None, None, None];
    let mut stats = Stats::default();
    println!(
        "mode={} host_pid={} 127.0.0.1:{} four clients, warmup={WARM} ticks, seed={SEED:016x}, RSS order host,2,3,4,5",
        if hour { "hour" } else { "smoke" },
        std::process::id(),
        lobby.port()?
    );
    for (i, p) in peers.iter_mut().enumerate() {
        let player = i as u32 + 2;
        let peer = Peer::spawn(&mut host, &lobby, player)?;
        println!("start seat={player} pid={}", peer.id());
        *p = Some(peer);
    }
    for _ in 0..WARM {
        step(&mut host, &mut peers, terminal)?;
        stats.observe(&mut host, &mut peers);
    }
    let initial = stats.sample(&mut host, &mut peers, 0.)?;
    let mut final_rss = 0;
    let mut change = churn(0);
    let start = Instant::now();
    let mut last = start;
    let mut previous_end = 0;
    for n in 1..=budget {
        if hour {
            let due = Duration::from_secs_f64(n as f64 / HZ as f64);
            if let Some(wait) = due.checked_sub(start.elapsed()) {
                thread::sleep(wait);
            }
        }
        let tick = WARM + n;
        if tick == change.back {
            let seat = change.slot as u32 + 2;
            let guest = Peer::spawn(&mut host, &lobby, seat)?;
            println!(
                "return tick={tick} seat={seat} pid={} absent={}",
                guest.id(),
                tick - 1 - previous_end
            );
            assert!(peers[change.slot].replace(guest).is_none());
            stats.rejoins += 1;
            change = churn(stats.rejoins);
        }
        step(&mut host, &mut peers, terminal)?;
        stats.observe(&mut host, &mut peers);
        if tick == change.out {
            let peer = peers[change.slot].take().unwrap();
            let seat = peer.player;
            let pid = peer.id();
            peer.close(&mut host, change.action)?;
            println!(
                "{} tick={tick} seat={seat} pid={pid} remaining={:?}",
                change.action,
                host.players()
            );
            assert_eq!(host.players().len(), 3);
            if change.action == "cut" {
                stats.cuts += 1;
            } else {
                stats.leaves += 1;
            }
            previous_end = tick;
        }
        let now = Instant::now();
        let gap = now.duration_since(last);
        stats.stalled_ms = stats.stalled_ms.max(gap.as_secs_f64() * 1000.);
        assert!(
            gap < Duration::from_secs(2),
            "no progress for {gap:?} at tick {tick}"
        );
        last = now;
        if n.is_multiple_of(MINUTE) {
            final_rss = stats.sample(&mut host, &mut peers, start.elapsed().as_secs_f64())?;
        }
    }
    let elapsed = start.elapsed().as_secs_f64();
    if hour {
        assert!((3600.0..3605.0).contains(&elapsed));
    }
    let hash = host.world().state_hash();
    println!(
        "measured seconds={elapsed:.6} ticks={budget} all_four={} guest_inputs={} leave={} cut={} returns={} max_gap_ms={:.3} start_KiB={initial} end_KiB={final_rss} peak_sample_KiB={}",
        stats.full,
        stats.inputs,
        stats.leaves,
        stats.cuts,
        stats.rejoins,
        stats.stalled_ms,
        stats.peak_rss
    );
    assert_eq!(stats.rejoins, 3 * minutes);
    assert_eq!(stats.leaves, stats.cuts);
    assert!(stats.full * 10 >= 9 * budget);
    assert_eq!(stats.inputs, 3 * budget + stats.full);
    for peer in peers.into_iter().flatten() {
        let p = peer.player;
        peer.close(&mut host, "end")?;
        println!(
            "seat={p} confirmed final tick={terminal} hash={hash:016x} outcome=complete and event sequence"
        );
    }
    assert!(host.players().is_empty());
    assert_eq!(host.tick(), terminal);
    std::io::stdout().flush()?;
    // Measure RSS before making this copy. Exact restoration must agree
    // after replaying from zero, including the clock-free terminal edit.
    let mut restored = Kernel::restore(&host.world().snapshot())?;
    assert_eq!(restored.tick(), terminal);
    assert_eq!(restored.state_hash(), hash);
    println!(
        "{} PASS digest={:016x} replay from tick 0 through {terminal} hash={hash:016x}",
        if hour { "HOUR" } else { "SMOKE" },
        stats.digest.finish()
    );
    Ok(())
}

fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    match args.as_slice() {
        [mode] if mode == "--smoke" => session(false),
        [mode] if mode == "--hour" => session(true),
        [mode] if mode == "--activity" => reference(None, true),
        [mode] if mode == "--reference" => reference(None, false),
        [mode, path] if mode == "--reference" => reference(Some(path.as_ref()), false),
        [g, p, s, t] if g == "--guest" => wire::guest(p.parse()?, s.parse()?, t.parse()?),
        _ => Err("expected --hour, --reference [snapshot], --activity or --smoke".into()),
    }
}
