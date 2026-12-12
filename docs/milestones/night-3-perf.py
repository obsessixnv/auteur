"""Run from repository root after cargo build --locked --workspace.

python3 docs/milestones/night-3-perf.py > target/profile.txt
Pass case names to measure a subset. Timing and replay checks live in eng.
"""
from pathlib import Path
import os
import subprocess
import sys

ENG = os.getenv("ENG", "target/debug/eng")
CASES = {
    # (path, ticks, input log, rules)
    "chaos": ("scenes/m1_chaos.scene", 600, "scenes/m1_inputs_a.log", None),
    "sway": ("scenes/m1_chaos.scene", 600, "scenes/m1_inputs_a.log", "scenes/m3_rules"),
    "handle": ("scenes/m4_handle.world", 600, None, None),
    "reach": ("scenes/m4_reach.world", 600, None, None),
    "peers": ("scenes/m5_peers.scene", 900, "scenes/m5_holds.log", None),
    "local": ("scenes/local.world", 600, "scenes/local_pair.log", "scenes/local_rules"),
    "models": ("scenes/models.world", 600, None, None),
    "recipes": ("scenes/recipes.world", 600, None, None),
    "stand": ("scenes/stand.world", 600, None, None),
    "chimes": ("scenes/sound/game.world", 600, None, "scenes/sound/rules"),
}
for game, ticks, log in [
    ("chase", 420, "win"), ("grid", 400, "solve"), ("topple", 400, "strong"),
    ("menu", 300, "pointer"), ("skywire", 1080, "duet"),
    ("hoist", 300, "duet"), ("crossfade", 260, "solve"),
    ("echo", 420, "perfect"), ("sift", 480, "harvest"),
]:
    base = f"games/{game}"
    CASES[game] = (f"{base}/game.world", ticks, f"{base}/{log}.log", f"{base}/rules")


def measure(name):
    world, ticks, inputs, rules = CASES[name]
    command = [ENG, "profile", world, "--ticks", str(ticks), "--frames", "60"]
    if inputs:
        command += ["--inputs", inputs]
    if rules:
        command += ["--rules", rules]
    print(f"\n{name}\n$ {' '.join(command)}", flush=True)
    raw = subprocess.check_output(command, text=True)
    print(raw.rstrip(), flush=True)
    rows = [s.split() for s in raw.splitlines() if s]
    def first(head):
        return next(row for row in rows if row[0] == head)
    rate, draw = first("simulation"), first("render")
    assert float(rate[rate.index("median") + 1]) > 0 and float(draw[4]) > 0
    assert first("profile")[-1] == str(ticks)
    order = [(s[1].split("/")[-1], float(s[2])) for s in rows if s[0] == "system"]
    assert order == sorted(order, key=lambda x: -x[1]) and len(order) >= 3
    return (name, first("bodies")[1], ticks, rate[rate.index("median") + 1], draw[4], draw[6],
            *(f"{system} {us:.2f}" for system, us in order[:3])), order


if __name__ == "__main__":
    default = list(CASES)
    for size in (500, 2000, 5000):
        CASES[str(size)] = (f"target/scale/{size}.scene", 600, None, None)
    CASES["walk"] = ("target/walk/walk.world", 1260, None, "scenes/walk/rules")
    table = []
    total, spent = 0, {}
    for case in sys.argv[1:] or default:
        row, timers = measure(case)
        table.append(row)
        total += row[2]
        for key, us in timers:
            spent[key] = spent.get(key, 0) + us * row[2]
    print("\n| Case | Bodies | Ticks | Ticks/s | Mean ms | p95 ms | 1st µs | 2nd µs | 3rd µs |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |")
    for row in table:
        print("|", " | ".join(map(str, row)), "|")
    print(f"\nSlowest over {total} ticks")
    for key in sorted(spent, key=spent.get, reverse=True)[:3]:
        print(f"{key} {spent[key] / total:.3f} us/tick")
