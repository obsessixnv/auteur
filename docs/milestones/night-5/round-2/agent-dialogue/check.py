"""Reproduce the missing dialogue, then test both agent interfaces and every PNG.

Run from the repository root. Set ENG for a different build. All game files,
queue entries, comparisons and compiler outputs belong to disposable projects.
"""
import argparse
import base64
from contextlib import contextmanager
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import re
import subprocess as sp
import tempfile
import threading

ENG = Path(os.environ.get("ENG", "target/debug/eng")).resolve()
SCRATCH = Path("target/night5-codex/r2-dialogue").resolve()
SEEDS = range(85301, 85321)
COMMON = ["--rules", "rules", "--inputs", "answers.log", "--dialogue", "ticket.dialogue"]


def check(ok, *why):
    if not ok:
        raise ValueError(*why)


def command(p, *args, stdin="", budget=30, reject=None):
    run = sp.run([ENG, *args], input=stdin, env=dict(os.environ, TMPDIR=str(p)),
                 cwd=p, capture_output=True, text=True, timeout=budget)
    check((run.returncode == 0 if reject is None else
           run.returncode == 1 and reject in run.stderr), args, run.stderr[-512:])
    return run.stdout


def fixture(p, seed):
    rng = random.Random(seed)
    (p / ".git").mkdir()
    (p / "rules").mkdir()
    start, player = seed % 4, rng.randrange(1, 5)
    neighbour = player % 4 + 1
    route = 1 + seed % 3
    loop = seed % 5 in (0, 3)
    pan = rng.randrange(3, 73)
    old = f"""world.gravity 0 -9.81 0
1.body static
1.shape box 6 .1 4
1.position 0 -.05 0
2.body dynamic
2.shape ball .2
2.driven .035
2.position {rng.uniform(-1, 1)} {rng.uniform(1, 1.65)} 0
2.colour .94 .17 .07
3.body static
3.shape box .3 .4 .5
3.position 1.4 .2 -.4
20.view 42
20.position -2 1.9 5
20.target 0 .75 0
value.route 0
value.price 0
value.bonus {seed}
value.sample 0
value.traffic 0
value.change 0
world.complete
"""
    after = old.replace(f"bonus {seed}", f"bonus {seed + 12}").replace(".94 .17 .07", ".12 .46 .92")
    for name, text in [("game", old), ("after", after)]:
        (p / f"{name}.world").write_text(text)
        (p / f"{name}.director").write_text("30.intent touch 1 3\n30.tolerance .001\n")
    (p / "rules/watch.ts").write_text(f"""rule("see", w => {{
    const node = w.value("dialogue_node");
    w.set("sample", node * 10 + w.value("dialogue_focus"));
    w.set("traffic", w.value("traffic") + w.player({player}).value("x") + w.player({neighbour}).value("pan"));
    if (node === 0 && !w.outcome) w.report("won", w.value("bonus") + w.value("price"));
}});
""")
    (p / "ticket.dialogue").write_text(f"""dialogue 1
start {start} {player} gate
node cash clerk check
choice buy end
choice again gate route 0 price 0 change 1
node gate clerk ask
choice yes cash route 1 price 10
choice no cash route 2 price 13
choice other cash route 3 price 21
dialogue.complete
""")
    (p / "ticket.strings").write_text(f"""clerk Steward {seed}
ask Where are you going?
check Buy this ticket?
yes Hills
no Pastures
other Lake
buy Pay
again Change destination
""")
    (p / "cs.strings").write_text(f"""clerk Průvodčí {seed}
ask Kudy dál?
check Koupíte lístek?
yes Hory
no Louky
other Jezero
buy Zaplatit
again Změnit cíl
""")
    (p / "partial.strings").write_text((p / "cs.strings").read_text().split("again ")[0])
    # Player x must stay captured after closure until release. A separate
    # input stream must reach the rule on every single tick.
    events = [(0, neighbour, f"+pan={pan}"), (start, player, "+x=9")]
    if start:
        events.extend([(0, player, "+ok"), (start, player, "-ok")])

    def click(t, count, row):
        x, y = rng.randrange(66, 574), 308 - 28 * (count - row) + rng.randrange(25)
        events.extend([(t, player, f"+pointer_inside +pointer_x={x} +pointer_y={y} +pointer_click"),
                       (t + 1, player, "-pointer_click")])

    if loop:
        click(start + 1, 3, 1 + route % 3)
        click(start + 3, 2, 2)
    choose = start + (5 if loop else 1)
    if seed % 2:
        click(choose, 3, route)
    else:
        if route > 1:
            arrow = "up" if route == 3 else "down"
            events.extend([(choose, player, "+" + arrow), (choose + 1, player, "-" + arrow)])
        choose += 2
        events.extend([(choose, player, "+ok"), (choose + 2, player, "-ok")])
    pay = choose + 3
    events.extend([(pay, player, "+ok"), (pay + 2, player, "-ok -x")])
    (p / "answers.log").write_text("".join(f"{t} {n} {a}\n" for t, n, a in sorted(events)))
    return start, player, route, choose, pay, pan, loop


def expected(p, seed, spec, args, world, pictures=False):
    start, player, route, choose, pay, pan, loop = spec
    stop = pay + 3
    draw = ["--out", world] if pictures else []
    command(p, "film" if pictures else "run", world + ".world", *args, "--ticks", str(stop),
            "--trace", world + ".tsv", "--hashes", world + ".txt", *draw, budget=180 if pictures else 30)
    rows = list(csv.DictReader((p / (world + ".tsv")).read_text().splitlines(), delimiter="\t"))
    check(len(rows) == stop + 1, seed, "length")
    for t, row in enumerate(rows):
        values = {k: int(v) for k, v in (pair.split("=") for pair in row["values"].split())}
        intermediate = loop and start + 1 < t <= start + 3
        trip = (1 + route % 3 if intermediate else route if t > choose else 0)
        node = -1 if t < start else 0 if t > pay else 1 if trip else 2
        highlighted = seed % 2 == 0 and choose - 2 < t <= choose
        focus = (route if highlighted else 1) if node > 0 else 0
        # A delayed opening occurs after the rule, on picture 'start'.
        sample = 0 if t == 0 else -10 if t == start else node * 10 + focus
        want = dict(dialogue_node=node, dialogue_focus=focus, price=[0, 10, 13, 21][trip],
                    route=trip, sample=sample, traffic=t * pan, change=int(loop and t > start + 3),
                    bonus=seed + (12 if world == "after" else 0))
        check(int(row["tick"]) == t and values == want, seed, t, values, want)
    return [r["hash"] for r in rows]


def digest(trace):
    return sha256("".join(trace).encode()).hexdigest()


def compare_original(seed, trace):
    records = Path(__file__).with_name("before.txt").read_text().splitlines()
    original = next(row for row in records if row.startswith(f"{seed} "))
    check(digest(trace) in original, seed, "different states from original playback")


@contextmanager
def session(p, mode, args):
    child = sp.Popen([ENG, mode, "game.world", *args], stdin=sp.PIPE, stdout=sp.PIPE,
                     cwd=p, text=True, env=dict(os.environ, TMPDIR=str(p)))
    timer = threading.Timer(180, child.kill)
    timer.start()
    try:
        index = 0

        def rpc(method, **params):
            nonlocal index
            index += 1
            q = dict(jsonrpc="2.0", method=method, params=params)
            if not method.startswith("notifications/"):
                q["id"] = index
            print(json.dumps(q), file=child.stdin, flush=True)
            if "id" in q:
                r = json.loads(child.stdout.readline())
                check(r["id"] == index and "result" in r, r)
                return r["result"]

        if mode == "mcp":
            rpc("initialize", protocolVersion="2025-06-18", capabilities={},
                clientInfo=dict(name="dialogue", version="1"))
            rpc("notifications/initialized")

        def call(name, reject=None, **args):
            if mode == "mcp":
                reply = rpc("tools/call", name=name, arguments=args)
                check(reply["isError"] == (reject is not None), name, reply["content"][0]["text"][-200:])
                text = reply["content"][0]["text"]
            else:
                print(name, *(json.dumps(v) if isinstance(v, dict) else v for v in args.values()),
                      file=child.stdin, flush=True)
                lines = []
                while True:
                    line = child.stdout.readline()
                    check(line, mode, name, "unexpected exit")
                    lines.append(line.rstrip("\n"))
                    if line.startswith(("ok ", "error ")):
                        break
                text = "\n".join(lines)
            last = text.splitlines()[-1]
            check(last.startswith("ok ") if reject is None else
                  last.startswith("error ") and reject in last, mode, name, last)
            return text

        yield call
        child.stdin.close()
        check(not child.stdout.read().strip() and child.wait(timeout=15) == 0, mode, "process exit")
    finally:
        timer.cancel()
        if child.poll() is None:
            child.kill()
        child.wait()


def baseline(p, seed, spec, args):
    truth = expected(p, seed, spec, args, "game")
    reply = command(p, "live", "game.world", "--rules", "rules", "--inputs", "answers.log", stdin="step 1\n")
    check('no value "dialogue_node"' in reply, reply)
    for mode in ("live", "mcp"):
        command(p, mode, "game.world", *args, reject="unknown option --dialogue")
    print(seed, "run", truth[-1], "trace", digest(truth),
          "live missing dialogue_node, live and MCP refused --dialogue", flush=True)
    return len(truth)


def status(hashes, tick):
    return f"ok tick {tick} hash {hashes[tick]}"


def agent(p, seed, spec, args):
    truth = expected(p, seed, spec, args, "game")
    compare_original(seed, truth)
    other = expected(p, seed, spec, args, "after")
    start, _, _, choose, pay, _, _ = spec
    stop = len(truth) - 1
    game, rules = p / "game.world", p / "rules/watch.ts"
    old, source = game.read_text(), rules.read_text()
    candidate = (p / "after.world").read_text()
    for mode in ("live", "mcp"):
        command(p, mode, "game.world", "--strings", "cs.strings", reject="--strings needs --dialogue")
        command(p, mode, "game.world", *COMMON, "--strings", "partial.strings", reject="missing string")
        with session(p, mode, args) as call:
            opening = call("status")
            check(opening.endswith(status(truth, 0)), seed, mode, opening)
            check(call("notes") == status(truth, 0), mode, "note read changed world")
            call("snapshot", file="before.snapshot")
            # Invalid updates must be rejected by sync and both-sided review.
            for bad, why in [
                (candidate.replace("world.complete", "value.dialogue_node 999\nworld.complete"), "reserved"),
                (candidate.replace("world.complete", "value.dialogue_focus 0\nworld.complete"), "reserved"),
                (candidate.replace("value.change 0\n", ""), "no value `change`"),
            ]:
                game.write_text(bad)
                call("sync", reject=why)
                call("review", ticks=1, reject=why)
                check(call("status") == opening and game.read_text() == bad, mode, "bad sync or review")
            # A failed rule on the answer tick must restore the answer, previous
            # ticks of this command, the pending world edit and the old rules.
            game.write_text(candidate)
            for op, fault, message in [
                ("step", 'w.value("missing")', "missing"),
                ("judge", 'w.set("dialogue_node", 900)', "rules cannot change"),
            ]:
                rules.write_text('rule("failed", w => { if (w.value("route") > 0) ' + fault + '; });\n')
                call(op, reject=message, ticks=choose + 1)
                check(call("status") == opening, seed, mode, "rule failure changed world")
                call("snapshot", file="failed.snapshot")
                check((p / "before.snapshot").read_bytes() == (p / "failed.snapshot").read_bytes(),
                      mode, "snapshot changed on failure")
            rules.write_text(source)
            game.write_text(old)
            check(call("sync") == status(truth, 0), seed, mode, "old rules or world lost")
            # Compare a queued trial crossing the branch with a direct replay.
            proposal = dict(ticks=stop, options=[
                dict(name="credit", set={"value.bonus": str(seed + 12)}),
                dict(name="debit", set={"value.bonus": str(seed - 9)})])
            result = call("queue", proposal=proposal)
            path = Path(re.search(r"^file (.+)$", result, re.M).group(1))
            filed = json.loads(path.read_text())
            check(filed["before"]["hash"] == truth[-1] and
                  filed["options"][0]["result"]["hash"] == other[-1] and
                  call("status") == opening, seed, mode, "queued answers")
            # An open session must not reinterpret a cursor after a disk edit.
            graph = p / "ticket.dialogue"
            script = graph.read_text()
            graph.write_text("invalid replacement\n")
            for t in range(1, stop + 1):
                op = "judge" if t in (choose + 1, pay + 1) else "step"
                result = call(op, ticks=1)
                check(result.endswith(status(truth, t)), seed, mode, t, result)
                if t in (start + 1, choose + 1, stop):
                    check(call("status").endswith(status(truth, t)), mode, t, "read changed game")
                if t == choose:
                    game.write_text(candidate)
                    check(call("sync").endswith(status(other, t)), seed, mode, "sync lost cursor")
                    game.write_text(old)
                    check(call("sync").endswith(status(truth, t)), seed, mode, "undo lost cursor")
            graph.write_text(script)
            check("outcome won " in call("status"), seed, mode, "missing outcome")
    check(not (p / "review/choices").exists() and not (p / "review/records").exists(), "unexpected decision")
    print(seed, "player", spec[1], "route", spec[2], "states", len(truth), truth[-1], other[-1],
          "live MCP sync rollback queue pass", flush=True)
    return len(truth)


def page_data(path, hashes, expected_frames):
    html = path.read_text()
    page = json.loads(html.split("const DATA = ", 1)[1].split(";\n", 1)[0])
    check(page["changes"] and len(page["sides"]) == 2, "missing comparison")
    for side, expected_hash, frames in zip(page["sides"], hashes, expected_frames, strict=True):
        pictures = [base64.b64decode(blob.removeprefix("data:image/png;base64,"), validate=True)
                    for blob in side["pictures"]]
        check(side["hash"] == expected_hash and pictures == frames, path, side["name"], "hash or picture mismatch")


def films(p, seed, spec, args):
    start, _, _, choose, pay, _, _ = spec
    mode = "pbr" if seed % 4 < 2 else "judge"
    args = [*args, "--render", mode]
    old = expected(p, seed, spec, args, "game", pictures=True)
    compare_original(seed, old)
    new = expected(p, seed, spec, args, "after", pictures=True)
    stop = len(old) - 1
    hashes = [old[-1], new[-1]]

    def frames(folder):
        shots = [f.read_bytes() for f in sorted((p / folder).glob("tick_*.png"))]
        check(len(shots) == stop + 1, seed, folder, len(shots))
        return shots

    pair = [frames("game"), frames("after")]
    check(hashes[0] != hashes[1] and pair[0] != pair[1], seed, "indistinguishable versions")
    language = [] if "--strings" in args else ["--strings", "cs.strings"]
    command(p, "film", "game.world", *COMMON, *language, "--render", mode, "--ticks", str(stop),
            "--out", "translated", "--hashes", "translated.txt", budget=180)
    check((p / "game.txt").read_bytes() == (p / "translated.txt").read_bytes(), "changed game")
    differences = [t for t, (a, b) in enumerate(zip(pair[0], frames("translated"), strict=True)) if a != b]
    check(differences == list(range(start, pay + 1)), seed, "missing or stale panels", differences)
    command(p, "review", "game.world", "after.world", *args, "--ticks", str(stop), "--every", "1",
            "--out", "review.html", budget=180)
    page_data(p / "review.html", hashes, pair)
    game = p / "game.world"
    for interface in ("live", "mcp"):
        with session(p, interface, args) as call:
            # Leave the cursor in the middle of a question while both copies
            # for the comparison must start at zero and show different worlds.
            check(call("step", ticks=start).endswith(status(old, start)), seed, interface, "prefix")
            before = call("status")
            original = game.read_bytes()
            game.write_bytes((p / "after.world").read_bytes())
            text = call("review", ticks=stop)
            page = Path(re.search(r"^page (.+)$", text, re.M).group(1))
            page_data(page, hashes, pair)
            check(text.endswith(status(old, start)) and call("status") == before and
                  game.read_bytes() == (p / "after.world").read_bytes(), seed, interface, "review mutated world")
            game.write_bytes(original)
            movie = call("film", ticks=stop - start)
            got = [Path(s).read_bytes() for s in movie.splitlines() if s.endswith(".png")]
            check(got == pair[0][start + 1:] and movie.endswith(status(old, stop)), seed, interface, "film")
    check(not (p / "review").exists(), seed, "agent left a decision or note")
    print(seed, mode, "visible", len(differences), "review pairs", len(old), "live and MCP", stop - start,
          "hashes", *hashes, "digest", sha256(b"".join(pair[0])).hexdigest()[:16], flush=True)
    return len(differences), len(old), stop - start


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["before", "agent", "films"])
    parser.add_argument("--seed", type=int, choices=SEEDS)
    options = parser.parse_args()
    SCRATCH.mkdir(parents=True, exist_ok=True)
    trials = []
    for seed in SEEDS if options.seed is None else [options.seed]:
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            p = Path(tmp)
            spec = fixture(p, seed)
            args = COMMON + (["--strings", "cs.strings"] if seed % 3 else [])
            trial = {"before": baseline, "agent": agent, "films": films}[options.phase]
            trials.append(trial(p, seed, spec, args))
    if options.phase == "films":
        visible, pairs, each = map(sum, zip(*trials))
        print(len(trials), "games,", visible, "translated panels,", pairs, "pairs per review interface,",
              each, "individual PNGs per agent film interface")
    else:
        print(options.phase, len(trials), "games,", sum(trials), "states including opening pictures")


if __name__ == "__main__":
    main()
