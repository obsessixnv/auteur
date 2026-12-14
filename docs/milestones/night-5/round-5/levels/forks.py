"""Take both branches into a shared world, answer, checkpoint and resume.

Give a fresh output directory. Set ENG to select the engine. Each launch
has 30 seconds. Every trace column must survive a new process.
"""
import argparse
import csv
import os
from pathlib import Path
from random import Random
import subprocess

ENG = Path(os.environ.get("ENG", "target/release/eng")).resolve()
SEEDS = range(73901, 73925)

BASE = """7.view 40
7.position 3 2 0
7.target 0 0 0
20.view 60
20.position 0 2 3
20.target 0 0 0
value.points 0
"""

LEVELS = """levels 1
level dock game.world
level west places/branch.world
level east ./places/branch.world
level roof high.world
carry points
exit dock right east
exit dock left west
checkpoint west stamped
checkpoint east stamped
exit west leave roof
exit east leave roof
view east 20
timeline east story/east.timeline
timeline west story/west.timeline
dialogue east story/east.dialogue
dialogue west story/west.dialogue
levels.complete
"""

RULE = """rule("fork", w => {
    if (w.outcome?.result === "won") return;
    if (w.tick === 0) w.report("playing");
    const player = w.player(1);
    if (w.value("stage") === 0) {
        if (player.pressed("east") || player.pressed("west")) {
            w.set("points", player.value("east") + player.value("west"));
            if (player.pressed("east")) w.set("right", 1);
            if (player.pressed("west")) w.set("left", 1);
        }
    } else if (w.value("stage") === 1) {
        if (w.value("bonus") > 0 && w.value("stamped") === 0) {
            w.set("stamped", 1);
            w.set("points", w.value("points") + w.value("bonus"));
            if (w.player(2).pressed("finish")) w.report("won");
        }
        if (player.pressed("go") && w.value("stamped") === 1) w.set("leave", 1);
    } else if (player.pressed("finish")) {
        w.report("won", w.value("points"));
    }
});
"""


def build(game):
    game.mkdir(parents=True)
    for folder in ("places", "story", "rules"):
        (game / folder).mkdir()
    (game / "game.levels").write_text(LEVELS)
    (game / "rules/main.ts").write_text(RULE)
    (game / "game.world").write_text(
        BASE + "value.stage 0\nvalue.left 0\nvalue.right 0\nworld.complete\n"
    )
    (game / "places/branch.world").write_text(
        BASE + "value.stage 1\nvalue.stamped 0\nvalue.bonus 0\nvalue.leave 0\nworld.complete\n"
    )
    (game / "high.world").write_text(BASE + "value.stage 2\nworld.complete\n")
    for side, points in [("east", 17), ("west", 23)]:
        track = game / "story" / side
        track.with_suffix(".dialogue").write_text(
            "dialogue 1\nstart 2 1 ask\nnode ask guide question\n"
            f"choice yes end bonus {points}\ndialogue.complete\n"
        )
        track.with_suffix(".timeline").write_text(
            "timeline 1\nsubtitle 0 2 title\ntimeline.complete\n"
        )
        track.with_suffix(".strings").write_text(
            f"title {side.upper()}\nguide Keeper\nquestion Accept?\nyes Yes\n"
        )


def run(game, key, events, duration, slot=None, reject=None):
    log = game / f"{key}.log"
    log.write_text("".join(f"{at} {seat} {what}\n" for at, seat, what in events))
    hashes = game / f"{key}.hashes"
    trace = game / f"{key}.tsv"
    args = [ENG, "run", game / "game.world", "--levels", game / "game.levels",
            "--rules", game / "rules", "--inputs", log, "--ticks", str(duration),
            "--trace", trace, "--hashes", hashes]
    if slot is not None:
        args.extend(["--progress", slot])
    proc = subprocess.run(args, capture_output=True, timeout=30, text=True)
    if reject is not None:
        assert proc.returncode == 1 and reject in proc.stderr, (key, proc.stderr, proc.stdout)
        assert not hashes.exists(), key
        return
    assert proc.returncode == 0, (key, proc.stderr, proc.stdout)
    with trace.open(newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
    assert len(rows) == duration + 1 and len(rows[0]) == 15, key
    assert [f"{r['tick']} {r['hash']}" for r in rows] == hashes.read_text().splitlines(), key
    return rows, proc.stdout.splitlines()


def route(game, seed):
    rng = Random(seed)
    side, flag, bonus, view = ("east", "right", 17, "20") if seed % 2 else ("west", "left", 23, "7")
    expected = seed + bonus
    # Inputs at step t change the picture at t+1. Every room has already
    # reported "playing" before a rule raises any of its flags.
    depart = rng.randrange(1, 80)
    arrival = depart + 1
    answer = depart + rng.randrange(4, 17)
    stamp = answer + 1
    leave = stamp + rng.randrange(1, 40)
    finish = leave + rng.randrange(2, 61)
    final = finish + rng.randrange(1, 8)
    prefix = [(depart, 1, f"+{side}={seed}"), (arrival, 1, f"-{side}"), (answer, 1, "+ok")]
    end = [(leave, 1, "+go"), (leave + 1, 1, "-go"), (finish, 1, "+finish")]
    rows, out = run(game, f"{seed}-full", prefix + [(stamp, 1, "-ok")] + end, final)
    assert f"outcome won {expected}" in out, (seed, out)
    assert [(i, r["event"]) for i, r in enumerate(rows) if r["event"]] == [
        (arrival, f"exit dock {flag} {side}"), (stamp, "checkpoint stamped"),
        (leave + 1, f"exit {side} leave roof"), (finish + 1, "won")
    ], (seed, out)
    first = rows[arrival]
    assert first["level"] == side and first["local"] == "0", seed
    assert first["subtitle"] == side.upper() and first["view"].split()[0] == view, seed
    assert rows[arrival + 2]["dialogue"] == "ask", seed
    roof = rows[leave + 1]
    assert roof["level"] == "roof" and roof["local"] == "0", seed
    assert f"points={expected}" in roof["values"].split(), seed

    slot = game / f"{seed}.save"
    before, status = run(game, f"{seed}-part", prefix, stamp, slot)
    assert "outcome playing 0" in status, (seed, status)
    assert before == rows[:stamp + 1], (seed, status)
    # The new input log starts with the key up. The full log releases
    # Enter at precisely this boundary, on the step after the answer.
    rest = [(at - stamp, seat, action) for at, seat, action in end]
    after, out = run(game, f"{seed}-rest", rest, final - stamp, slot)
    assert f"resumed {side} tick {stamp} local {stamp - arrival}" in out, (seed, out)
    assert after == rows[stamp:], (seed, out)
    assert f"outcome won {expected}" in out, (seed, out)
    # Two exits on the first world must leave the new profile empty.
    both = game / f"{seed}-both.save"
    run(game, f"{seed}-both", [(depart, 1, "+east +west")], arrival, both,
        f"level dock raised right and left on tick {depart}")
    assert not both.exists(), seed

    # While seat one confirms the reward, seat two issues a win on the
    # very same step. Keep only the earlier arrival. Prove it still opens
    # by completing the route without the conflicting input.
    conflict = game / f"{seed}-win.save"
    run(game, f"{seed}-win", prefix + [(answer, 2, "+finish")], stamp, conflict,
        f"level {side} raised stamped and reported won on tick {answer - arrival}")
    assert f"tick {arrival}" in conflict.read_text().splitlines(), seed
    retry = [(answer - arrival, 1, "+ok"), (stamp - arrival, 1, "-ok")]
    retry.extend((at - arrival, seat, action) for at, seat, action in end)
    recovered, out = run(game, f"{seed}-retry", retry, final - arrival, conflict)
    assert recovered == rows[arrival:] and f"outcome won {expected}" in out, (seed, out)
    assert conflict.read_bytes() == slot.read_bytes(), seed
    print(seed, side, stamp, final, expected, rows[-1]["hash"], flush=True)
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    game = parser.parse_args().out
    build(game)
    print("seed branch checkpoint last_tick score hash")
    states = sum(route(game, seed) for seed in SEEDS)
    print(f"{len(SEEDS)}/{len(SEEDS)} wins and matching restarts, {states} uninterrupted states")
    print(f"{len(SEEDS)} double exits and {len(SEEDS)} conflicting wins refused, all earlier saves replayed")


if __name__ == "__main__":
    main()
