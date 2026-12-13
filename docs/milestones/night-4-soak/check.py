"""Check the real-hour transcript against a separate run and the seed.

No network calls. Requires the complete transcript, including the cold
restore. Integrity checks on evidence cannot authenticate the machine.
"""
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import re
import sys

HERE = Path(__file__).parent
MASK = (1 << 64) - 1
QUARTET = (2, 3, 4, 5)
MEASURED = 216_000
FINAL = MEASURED + 120
HEX = r"([0-9a-f]{16})"
# Bind the comparison to all 61 independently measured hashes and the
# digest of all ticks, without binding it to one machine's memory use.
REFERENCE = "4e1b2d7702f29c419048d6a50b0dc6eb371fa5a1ca8a68c2697d9c23c1c68f15"

# The current reference was measured again without any host or clients.
# Keep the old recording as a fixed negative control for substitutions.
ACTIVITY = {
    REFERENCE: "bc2168786da084f8abab522f1c5c1ddb3af88aa67962f676bc72aaf7fa371cda",
    "255812b1c5ee142c2d636241b6f4f81413a663504f89c428a5f3a5a2a137665e":
        "70f34c7d10c64f7df0f3e17a57c64406ea4fb6b133a98456a7468adc552a1dbb",
}


def require(condition, evidence):
    if not condition:
        raise ValueError(f"invalid or missing evidence for {evidence}")


def take(lines, pattern):
    row = next(lines, "")
    m = re.fullmatch(pattern, row)
    require(m, f"{pattern!r} in {row!r}")
    return m.groups()


def clock(lines, key):
    stamp, = take(lines, key + r" (\S+Z)")
    return datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")


def expected(index):
    # Reconstruct the departure and absence independently of the log.
    z = (0x5E447A394BEECF81 + (MASK-index)*0x9E3779B97F4A7C15) & MASK
    z = ((z ^ (z >> 30))*0xBF58476D1CE4E5B9) & MASK
    z = ((z ^ (z >> 27))*0x94D049BB133111EB) & MASK
    z ^= z >> 31
    minute, slot = divmod(index, 3)
    tick = 120 + 3600*minute + (9+18*slot)*60 + z % 180
    return 3+(minute+slot) % 3, tick, 59+(z >> 16) % 91


def numbers(s, cast=int):
    return [cast(x) for x in s.split(", ")]


@dataclass(frozen=True)
class Reading:
    rss: list[int]
    contacts: int
    state: str
    gap: float
    kernel_rss: int
    elapsed: float
    activity: str


def read_minute(data, ref, index, joined):
    pattern = (rf"minute={index:02} seconds=([\d.]+) tick=(\d+) rss_KiB=\[([\d, ]+)\] "
               r"sum=(\d+) views=\[([\d, ]+)\] travel_m=\[([\d., ]+)\] contacts=(\d+) hash="
               + HEX + r" max_gap_ms=([\d.]+)")
    elapsed, tick, mem, total, views, trip, events, state, gap = take(data, pattern)
    tick = int(tick)
    require(tick == 120+index*3600, f"minute {index} tick")
    require(index*60 <= float(elapsed) <= index*60+2, f"time at minute {index}")
    require(0 <= float(gap) < 2000, f"progress at minute {index}")
    if index:
        # Even with perfect pacing the largest interval is at least the mean.
        require(float(gap) >= 1000 / 60 - 0.01, f"implausible pacing at minute {index}")
    rss = numbers(mem)
    require(len(rss) == 5 and min(rss) > 0 and sum(rss) == int(total), "five live RSS readings")
    for seat, count in zip(QUARTET, numbers(views), strict=True):
        frames = tick-joined[seat]+1
        # On this ordered, lossless link the first four streams miss
        # three frames while filling the display buffer near tick zero.
        # A late join misses seven. Every later tick must have one view.
        startup = 3 if joined[seat] == 1 else 7
        require(count == frames-startup, f"views delivered to seat {seat} at tick {tick}")
    distance = numbers(trip, float)
    require(len(distance) == 5 and min(distance) >= (5 if index else 0), "five moving balls")
    baseline, kib = take(ref, f"reference tick={tick} hash=" + HEX + r" rss_KiB=(\d+)")
    require(state == baseline and int(kib) > 0, f"reference at tick {tick}")
    if index == 0:
        require(float(gap) == float(elapsed) == max(distance) == 0, "start of measurement")
    activity = f"tick={tick} travel_m=[{trip}] contacts={events}\n"
    return Reading(rss, int(events), state, float(gap), int(kib), float(elapsed), activity)


def verify(text, baseline, *, reference_id=REFERENCE):
    trace = "".join(row.split(" rss_KiB=")[0] + "\n" for row in baseline.splitlines())
    require(sha256(trace.encode()).hexdigest() == reference_id, "independent trace")
    data, ref = iter(text.splitlines()), iter(baseline.splitlines())
    start = clock(data, "start")
    take(data, r"[a-f0-9]{40}")
    take(data, r"[a-f0-9]{64}  target/night4/soak[0-9]*/soak")
    host, port = take(data, r"mode=hour host_pid=([1-9]\d*) 127\.0\.0\.1:(\d+) four clients, "
                      r"warmup=120 ticks, seed=5e447a394beecf81, RSS order host,2,3,4,5")
    require(0 < int(port) < 65536, "loopback port")
    pids = {1: host}
    joined = {p: 1 for p in QUARTET}
    for seat in QUARTET:
        pids[seat], = take(data, rf"start seat={seat} pid=([1-9]\d*)")
    require(len(set(pids.values())) == 5, "distinct initial processes")
    rows = [read_minute(data, ref, 0, joined)]
    missing = 0
    for m in range(60):
        for index in range(3*m, 3*m+3):
            seat, out, length = expected(index)
            action = "cut" if index % 2 else "leave"
            left = [p for p in QUARTET if p != seat]
            take(data, rf"{action} tick={out} seat={seat} pid={pids[seat]} remaining=" + re.escape(str(left)))
            joined[seat] = out+length+1
            new, = take(data, rf"return tick={joined[seat]} seat={seat} pid=([1-9]\d*) absent={length}")
            require(new not in pids.values(), f"fresh occupant at {joined[seat]}")
            pids[seat] = new
            missing += length
        sample = read_minute(data, ref, m+1, joined)
        require(sample.contacts > rows[-1].contacts, f"new contacts at minute {m+1}")
        require(sample.gap >= rows[-1].gap, f"running maximum at minute {m+1}")
        rows.append(sample)

    motion = "".join(row.activity for row in rows)
    require(sha256(motion.encode()).hexdigest() == ACTIVITY.get(reference_id),
            "contact counts and per-ball travel for the entire run")
    count = 4*MEASURED-missing
    four = MEASURED-missing
    require(four >= MEASURED*0.9, "four-client time")
    totals = [sum(row.rss) for row in rows]
    seconds, gap = take(data,
        rf"measured seconds=([\d.]+) ticks={MEASURED} all_four={four} guest_inputs={count} "
        rf"leave=90 cut=90 returns=180 max_gap_ms=([\d.]+) start_KiB={totals[0]} "
        rf"end_KiB={totals[-1]} peak_sample_KiB={max(totals)}")
    require(3600 <= float(seconds) < 3605, "one full hour")
    require(-0.0005 <= float(seconds)-rows[-1].elapsed < 2, "time of final sample")
    require(abs(float(gap)-rows[-1].gap) <= 0.006 and float(gap) < 2000, "largest gap")
    last = rows[-1].state
    for seat in QUARTET:
        take(data, f"seat={seat} confirmed final tick={FINAL} hash={last} outcome=complete and event sequence")
    digest, = take(ref, f"no network, reference guest_inputs={count} digest=" + HEX)
    take(data, f"HOUR PASS digest={digest} replay from tick 0 through {FINAL} hash={last}")
    end = clock(data, "end")
    require((end-start).total_seconds() >= max(3600, int(float(seconds))), "wall interval")
    require(list(data) == [] and list(ref) == [], "end of both files")
    return (f"{seconds} s, {MEASURED} measured ticks, {four} with four clients, {count} guest inputs\n"
            f"90 leaves, 90 cuts, 180 fresh guests, {gap} ms maximum tick gap\n"
            f"61 checkpoints and all-state digest {digest} match the reference, "
            f"{rows[-1].contacts} contacts, final hash {last}\n"
            f"RSS in KiB, {rows[0].rss} to {rows[-1].rss}, sum {totals[0]} to {totals[-1]}\n"
            f"Host growth {rows[-1].rss[0]-rows[0].rss[0]} KiB, "
            f"single kernel growth {rows[-1].kernel_rss-rows[0].kernel_rss} KiB")


if __name__ == "__main__":
    paths = [Path(p) for p in sys.argv[1:]] or [HERE/"hour.txt", HERE/"reference.txt"]
    if len(paths) != 2:
        raise SystemExit("use check.py [HOUR REFERENCE]")
    print(verify(*(p.read_text() for p in paths)))
