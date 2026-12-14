"""Retry failed film and branch commands halfway through a recorded choice."""
from pathlib import Path
import tempfile

from check import COMMON, SCRATCH, SEEDS, check, expected, fixture, session, status


def trial(p, seed):
    spec = fixture(p, seed)
    _, _, _, choose, pay, _, _ = spec
    held = choose + 1
    # In alternating cases fork at the same tick as a scheduled cold
    # rebuild. Both starts then have the same physics as the reference.
    fork = seed % 2 == 0
    epoch = held if fork else 1 + seed % 6
    args = [*COMMON, "--epoch", str(epoch)]
    hashes = expected(p, seed, spec, args, "game")
    stop = len(hashes) - 1
    game, rules = p / "game.world", p / "rules/watch.ts"
    old, source = game.read_text(), rules.read_text()
    for mode in ("live", "mcp"):
        with session(p, mode, args) as call:
            check(call("step", ticks=held).endswith(status(hashes, held)), seed, mode, "prefix")
            if fork:
                check(call("fork") == status(hashes, held), seed, mode, "fork")
            before = call("status")
            call("snapshot", file="prior.snapshot")

            def unchanged():
                check(call("status") == before, seed, mode, "failed command changed state")
                call("snapshot", file="retry.snapshot")
                check((p / "prior.snapshot").read_bytes() == (p / "retry.snapshot").read_bytes(),
                      seed, mode, "failed command changed history")

            # The edit is well formed. Only film requires a view.
            game.write_text("".join(s for s in old.splitlines(True) if not s.startswith("20.")))
            call("film", reject="no view", ticks=1)
            unchanged()
            # Start on a held answer. Reject a rule writing the cursor
            # on closure and check that all original edges still work.
            game.write_text((p / "after.world").read_text())
            rules.write_text('rule("oops", w => { if (!w.value("dialogue_node")) w.set("dialogue_focus", 99); });\n')
            call("judge", reject="rules cannot change", ticks=pay + 1 - held)
            unchanged()
            rules.write_text(source)
            game.write_text(old)
            check(call("sync") == status(hashes, held), seed, mode, "source state drift")
            for t in range(held + 1, stop + 1):
                check(call("step", ticks=1).endswith(status(hashes, t)), seed, mode, t)
    print(seed, "epoch", epoch, "held at", held, "fork", fork, "retry", stop - held,
          "live MCP", hashes[-1], flush=True)
    return stop - held


if __name__ == "__main__":
    SCRATCH.mkdir(parents=True, exist_ok=True)
    retries = []
    for seed in SEEDS:
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            retries.append(trial(Path(tmp), seed))
    print(len(retries), "games,", 4 * len(retries), "failed commands recovered,",
          sum(retries), "states after retry per interface")
