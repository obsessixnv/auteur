"""A failed command must preserve the judge's 30-tick settling interval."""
import argparse
from pathlib import Path
import tempfile

from check import COMMON, SCRATCH, SEEDS, check, fixture, session


def trial(p, seed, before):
    _, _, _, choose, _, _, _ = fixture(p, seed)
    at = (0, choose, choose + 1, 29, 30)[seed % 5]
    game = p / "game.world"
    original = game.read_text()
    lost = 0
    proposal = dict(ticks=1, options=[
        dict(name="credit", set={"value.bonus": str(seed + 12)}),
        dict(name="debit", set={"value.bonus": str(seed - 9)})])
    for mode in ("live", "mcp"):
        with session(p, mode, COMMON) as call:
            check("measured at 1 of 1 ticks" in call("judge", ticks=0), seed, "control")
            call("fork")
            # The first queued tick must be subject to exactly the same
            # settling window as judge, even on a separate trial copy.
            if before:
                check("2 passing options" in call("queue", proposal=proposal), seed, "original queue")
            else:
                call("queue", proposal=proposal, reject="nothing filed")
            call("step", ticks=at)
            first = call("judge", ticks=0)
            check("no evidence" in first, seed, mode, "measured too early")
            status = call("status")
            game.write_text("".join(s for s in original.splitlines(True) if not s.startswith("20.")))
            call("film", reject="no view", ticks=1)
            game.write_text(original)
            check(call("status") == status, seed, mode, "changed state")
            again = call("judge", ticks=0)
            if again != first:
                check("measured at 1 of 1 ticks" in again, seed, mode, "unexpected mismatch", again)
                lost += 1
            else:
                call("step", ticks=30 - at)
                check("no evidence" in call("judge", ticks=0), seed, "tick 30")
                check("2 passing options" in call("queue", proposal=proposal), seed, "queue after settling")
                check("measured at 1 of 1 ticks" in call("judge", ticks=1), seed, "tick 31")
    print(seed, "fork at zero, failure at", at, "lost", lost, "of 2 intervals", flush=True)
    return lost


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", action="store_true", help="reproduce the first implementation's error")
    args = parser.parse_args()
    SCRATCH.mkdir(parents=True, exist_ok=True)
    total = 0
    for seed in SEEDS:
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            total += trial(Path(tmp), seed, args.before)
    print(len(SEEDS), "games,", total, "of", 2 * len(SEEDS), "settling intervals lost")
    print(2 * len(SEEDS), "early filings" if args.before else "early refusals and later successful filings")
    check(total == (2 * len(SEEDS) if args.before else 0), "settling interval count", total)
