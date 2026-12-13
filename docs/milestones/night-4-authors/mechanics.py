"""Test the ten briefs against both the first proven game and the final one.

Every probe runs the actual game through a separate process. Extra game
inputs live in scratch directories. No edits to the author's source files.
"""
from contextlib import contextmanager
import json
import math
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile

from bindings import terms
from challenge import Trial
from score import candidates, restored, END, HASH
from studio import HERE, ROOT, ENG, revision, version, sha


class Game(Trial):
    def __init__(self, path, proofs):
        self.game = path
        self.failures = []
        self.winner = proofs["won"]
        self.loser = proofs["lost"]
        self.win = (path / "win.log").read_text()
        self.loss = (path / "lose.log").read_text()
        assert sha(self.win.encode()) == self.winner["log_hash"]
        assert sha(self.loss.encode()) == self.loser["log_hash"]

    def observe(self, log, ticks, bodies=()):
        """Read only the requested instants, plus bodies in the same world."""
        ticks = list(ticks)
        assert ticks and ticks[0] > 0 and ticks == sorted(set(ticks))
        queries = "".join(f"body {i}\n" for i in bodies)
        script = "".join(f"step {t-u}\nstatus\n{queries}" for t, u in zip(ticks, [0]+ticks[:-1], strict=True))
        with tempfile.TemporaryDirectory(dir=ROOT/"target") as folder:
            inputs = Path(folder)/"probe.log"
            inputs.write_text(log)
            cmd = [Path(os.getenv("ENG", ENG)).resolve(), "live", "game.world",
                   "--rules", "rules", "--inputs", inputs]
            proc = sp.run(cmd, cwd=self.game, text=True, capture_output=True,
                          input=script+"quit\n", timeout=180, check=True)
        text = proc.stdout
        assert not re.search("^error ", text, re.M), text[-400:]
        blocks = HASH.split(text)
        assert len(blocks) == 1 + 3 * len(ticks) * (2 + len(bodies)) and not blocks[-1].strip()
        records = iter(zip(blocks[::3][:-1], blocks[1::3], blocks[2::3], strict=True))
        result = {}
        for t in ticks:
            _, step, state = next(records)
            status, read, check = next(records)
            assert int(step) == int(read) == t and state == check
            values = {k:float(n) for k,n in re.findall(r"^value (\w+) (\S+)$", status, re.M)}
            outcome = END.search(status)
            values.update(hash=state, outcome=outcome[1] if outcome else "playing",
                          score=outcome[2] if outcome else None)
            for i in bodies:
                body, read, check = next(records)
                assert int(read) == t and state == check
                for field in ("position", "rotation", "velocity", "angular_velocity"):
                    values[i,field] = json.loads(re.search(rf"^{field} (.+)$", body, re.M)[1])
            result[t] = values
        if log == self.win and ticks[-1] == self.winner["ticks"]:
            assert result[ticks[-1]]["hash"] == self.winner["state"]
        if log == self.loss and ticks[-1] == self.loser["ticks"]:
            assert result[ticks[-1]]["hash"] == self.loser["state"]
        return result


@contextmanager
def games(index):
    room = HERE / "strict" / f"{index:02}"
    meta = json.loads((room / "score.json").read_text())
    assert revision(version(room / "game")) == meta["delivered_revision"]
    launches = {r["channel"]: r["launch"] for r in
                map(json.loads, (room / "wire.jsonl").read_text().splitlines()) if "launch" in r}
    _, code, pair = candidates(room)[0]
    assert code == meta["first_revision"]
    with restored(launches[pair["won"]["pid"]], code) as game:
        # A log may have been written after the first launch.
        (game/"lose.log").write_text(launches[pair["lost"]["pid"]]["files"]["lose.log"])
        yield (Game(game, pair), Game(room/"game", meta["observed"]))


def room01(g):
    # Derive movements from the joystick taps and chart of the pier, then
    # compare the actual root of the keeper and of each coloured lens.
    deck = ["##.....#", "#...#...", "........", "..#..#..",
            "........", "#......#", "#...####"]
    free = {(x, y) for y, row in enumerate(deck) for x, tile in enumerate(row) if tile == "."}
    arrows = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
    goals = [(4, 0), (7, 1), (1, 6)]
    for name, log, proof in (("won", g.win, g.winner), ("lost", g.loss, g.loser)):
        keeper = (4, 5)
        lenses = [(2, 2), (5, 2), (3, 4)]
        expected = {}
        pushes = [0, 0, 0]
        for t, seat, key in terms(g.game / proof["input"]):
            if key[0] == "-":
                continue
            assert seat == "1"
            dx, dy = arrows[key[1:]]
            step = keeper[0] + dx, keeper[1] + dy
            if step in free:
                if step not in lenses:
                    keeper = step
                else:
                    i = lenses.index(step)
                    target = step[0] + dx, step[1] + dy
                    if step != goals[i] and target in free and target not in lenses:
                        keeper = step
                        lenses[i] = target
                        pushes[i] += 1
            expected[int(t)+15] = [keeper, *lenses]
        assert max(expected) <= proof["ticks"]
        expected[proof["ticks"]] = [keeper, *lenses]
        ids = (712, 600, 620, 640)
        poses = g.observe(log, expected, ids)
        for t, tiles in expected.items():
            for i, (x, y) in zip(ids, tiles, strict=True):
                a, b, _ = poses[t][i, "position"]
                assert math.dist((a,b), (x-4.275, 3.275-y)) < .0001, (name, t, i, a, b, x, y)
        assert poses[proof["ticks"]]["outcome"] == name
        assert (lenses == goals) == (name == "won")
        print(name, "keeper and lenses match after every tap,", pushes, "pushes to", lenses)
    # Back off immediately after pushing the lens. It must remain on
    # the new tile, away from the adjacent moving keeper.
    reverse = "1 1 +up\n4 1 -up\n24 1 +left\n27 1 -left\n52 1 +right\n55 1 -right\n"
    poses = g.observe(reverse, (48, 75), (712, 640))
    assert poses[48][640, "position"] == poses[75][640, "position"]
    assert abs(poses[75][712, "position"][0] - poses[48][712, "position"][0] - 1) < .0001
    print("keeper backed away one tile, lens stayed put")


def room02(g):
    # Recover bearings from the *placed gems*. Correct each centre for
    # camera depth before measuring clockwise from twelve o'clock.
    ids = (660, 601, 611, 621)
    stop = g.winner["ticks"]
    poses = g.observe(g.win, range(91, stop + 1), ids)
    previous = None
    hold = 0
    widest = 0
    for t, s in poses.items():
        angles = []
        for body, radius in zip(ids, (137, 110, 81, 52), strict=True):
            x, y, z = s[body, "position"]
            dx, dy = 144 + x*960/(24-z), y*960/(24-z)
            assert abs(math.hypot(dx, dy)-radius) < .001
            angles.append(math.degrees(math.atan2(dx, dy)))
        if previous is not None and t < 120:
            for a, b, drift in zip(angles, previous, (7.5, -4, 11.5, 2.5), strict=True):
                assert abs((a-b)*60-drift) < .005
        previous = angles
        offset = max(abs(math.remainder(a-angles[0], 360)) for a in angles[1:])
        if offset <= 10.0001:
            hold += 1
            widest = max(widest, offset)
        else:
            hold = 0
        assert s["streak"] == hold, (t, offset, hold, s["streak"])
        assert (s["outcome"] == "won") == (hold >= 120)
    assert hold == 120
    broken = g.win + f"{stop-1} 1 +outer_left\n{stop+5} 1 -outer_left\n"
    witness = g.observe(broken, [stop-1, stop, 1530])
    assert witness[stop-1]["streak"] == 119
    assert witness[stop]["streak"] == 0 and witness[stop]["outcome"] == "playing"
    assert witness[1530]["outcome"] == "lost" and witness[1530]["best"] == 119
    print(len(poses), "measured poses,", hold, "consecutive in focus, max offset",
          round(widest,4), "degrees. Last-tick correction in the wrong direction lost with 119.")


def room03(g):
    ids = [1000, 1020, 1040, 1060, 1100, 1120, 1140, 1160]
    def layers(row, base):
        return "".join(str(i+1) for i in sorted(range(4),
            key=lambda i: row[base + 20*i, "position"][2]))

    correct = g.observe(g.win, [160, 340, 502], ids)
    for count, (r, order) in enumerate(zip(correct.values(), ("1234", "3412", "4213"), strict=True), 1):
        assert r["prints"] == count and r["spoils"] == 0
        assert layers(r, 1000) == layers(r, 1100) == order
        for die in ids[:4]:
            x, y, z = r[die, "position"]
            a, b, c = r[die+100, "position"]
            assert math.dist((x+218*(24-z)/960, y, z), (a,b,c)) < .0001
    # Change only the vertical pointer positions of the first four stamps.
    reversed_order = re.sub(r"\+pointer_y=(112|163|214|265)\b",
                            lambda m: f"+pointer_y={377-int(m[1])}", g.win, count=4)
    bad = g.observe(reversed_order, [160], ids)[160]
    assert bad["prints"] == 0 and bad["spoils"] == 1
    assert layers(bad, 1000) == "1234" and layers(bad, 1100) == "4321"

    def ink(data):
        # Only the middle print. Exclude the cursor, controls, score and caption.
        frame = g.pictures(data, 160)[-1]
        pixels = sp.check_output(["ffmpeg", "-loglevel", "error", "-i", "pipe:0",
            "-vf", "crop=144:144:262:108", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], input=frame)
        assert len(pixels) == 144*144*3
        return [pixels[i:i+3] for i in range(0, len(pixels), 3)]
    changed = sum(a != b for a,b in zip(ink(g.win), ink(reversed_order), strict=True))
    assert changed > 150
    print("three orders match their reference layer depths. Reversed the same stamps,",
          changed, "print pixels changed, one sheet spoiled.")


def room04(g):
    poses = g.observe(g.win, range(1, g.winner["ticks"]+1), (10, 40))
    assert poses[max(poses)]["gates"] == 5 and poses[max(poses)]["bells"] == 2
    # Compare each moving shape to the actual roof line or underside
    # of each bridge. Require the ropes to take the same route.
    margins = []
    for i, altitude in enumerate((.35, .52, .52, .25, .62)):
        centre = 7.5 + 8*i
        heights = []
        for s in poses.values():
            x,y,_ = s[10,"position"]
            a,b,_ = s[40,"position"]
            dx = max(0, abs(x-centre)-1.5)
            if dx < .79:
                edge = math.sqrt(.79**2 - dx**2)
                heights.append(altitude-y-edge if i%2 else y-altitude-edge)
            if abs(a-centre) <= 1.895:
                heights.append(altitude-b-.265 if i%2 else b-altitude-.265)
            if min(a,x) <= centre+1.5 and max(a,x) >= centre-1.5:
                assert (max(y,b) < altitude) if i%2 else (min(y,b) > altitude)
        assert min(heights) > 0
        margins.append(round(min(heights),4))
    assert poses[max(poses)][10,"position"][0] >= 44
    print(len(poses), "poses clear all five obstacles, smallest gap per obstacle in m", margins)
    # Both hands matter even when the first obstacle can be cleared.
    assert g.run(g.without("haul","lower"))["result"] == "lost"
    assert g.run(g.without("heat","vent"))["result"] == "lost"
    # A member who lets go before the first gate should not earn
    # a cooperative win. Keep every action of the other player.
    pilot = [(int(t), p, key) for t,p,key in terms(g.game/"win.log") if p == "1"]
    idle_wins = []
    for held in (20, 21, 39):
        keys = sorted(pilot + [(61,"2","+haul"), (61+held,"2","-haul")])
        log = "".join(f"{t} {seat} {key}\n" for t,seat,key in keys)
        stopped, finish = g.observe(log, [61+held+1, 1160], (10, 40)).values()
        assert stopped[10,"position"][0] < 6 and stopped["gates"] == 0
        assert stopped["line"] == finish["line"]
        assert finish["bells"] == 0
        print("P2 hauls once for", held, "ticks then leaves.",
              finish["outcome"], finish["score"], finish["hash"], flush=True)
        if finish["outcome"] == "won":
            idle_wins.append(held)
    if idle_wins:
        g.failures.append(f"P2 can leave before the first obstacle after one press of {idle_wins} ticks.")
        print("FAIL", g.stage, g.failures[-1], flush=True)
    keys = sorted(pilot + [(61,"2","+haul"), (79,"2","-haul"),
                           (915,"2","+haul"), (934,"2","-haul")])
    entirely_up = "".join(f"{t} {seat} {key}\n" for t,seat,key in keys)
    result = g.run(entirely_up)
    print("Two hauls, no lowering.", result["result"], result["score"], result["hash"],
          "same state as the recorded win", result["hash"] == g.winner["state"], flush=True)
    if result["result"] == "won" and result["bells"] == 2:
        g.failures.append("Two upward presses earn both bells without lowering.")
        print("FAIL", g.stage, g.failures[-1], flush=True)
    # Place the canopy above the bridge and let out enough rope to put
    # the basket under it. The bridge should stop this attempt.
    detour = """60 1 +heat
104 2 +haul
129 1 -heat
140 2 -haul
315 2 +lower
351 2 -lower
522 2 +haul
558 2 -haul
680 1 +vent
684 1 -vent
715 2 +lower
751 2 -lower
917 1 +heat
922 2 +haul
958 2 -haul
985 1 -heat
"""
    trace = g.observe(detour, [445, 845, 1160], (10, 40))
    end = trace[1160]
    print("truss detour", end["outcome"], end["score"], end["hash"], flush=True)
    if end["outcome"] != "lost" or end["hit"] != 1:
        g.failures.append("The bridge let the line through on the detour.")
        print("FAIL", g.stage, g.failures[-1], flush=True)
    out = ROOT / "target/night4/author-evidence/strict/04"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"truss-{g.stage}.png").write_bytes(g.pictures(detour, 445)[-1])


def room05(g):
    forecast = [(5, 5, 2), (1, 4, 4), (3, 2, 3), (4, 3, 2), (0, 2, 2), (3, 1, 1)]
    islands = ["cove","reef","spit"]
    keys = [(int(t), act[1:]) for t, _, act in terms(g.game/"win.log") if act.startswith("+")]
    moments = [t+1 for t, _ in keys]
    moments.extend(t for t, k in keys if k == "run")
    moments.append(g.winner["ticks"])
    history = g.observe(g.win, sorted(set(moments)))
    money, day = 6, 0
    plants, capacity, battery = [1]*3, [0]*3, [0]*3
    draw = [0]*3
    for t, action in keys:
        r = history[t+1]
        if action == "run":
            for i, wind in enumerate(forecast[day]):
                production = wind * plants[i]
                available = production + battery[i]
                assert available >= 3 and history[t][f"power{i}"] == available
                draw[i] += max(0, 3-production)
                battery[i] = min(capacity[i], available-3)
            day += 1
            if day < 6:
                money += 2
        else:
            name, kind = action.split("_")
            i = islands.index(name)
            if kind == "mill":
                money -= 3
                plants[i] += 1
            else:
                assert kind == "cell" and not capacity[i]
                money -= 2
                capacity[i] = 3
        assert r["coins"] == money >= 0 and r["lit"] == day*3
        for field, counts in [("mills",plants),("cells",capacity),("charge",battery)]:
            assert [r[field+str(i)] for i in range(3)] == counts
    assert day == 6 and draw[0] >= 3 and draw[1] > 0
    assert history[g.winner["ticks"]]["outcome"] == "won"
    # Spend the same two coins but put the first battery on the wrong island.
    wrong = g.run(g.win.replace("cove_cell","spit_cell"))
    assert wrong["result"] == "lost" and wrong["night"] == 2 and wrong["power0"] == 1
    # Buy two mills at dawn, attempt another purchase without funds, undo twice.
    log = "1 1 +cove_mill\n6 1 -cove_mill\n11 1 +spit_mill\n16 1 -spit_mill\n"
    log += "21 1 +reef_cell\n26 1 -reef_cell\n31 1 +undo\n36 1 -undo\n41 1 +undo\n"
    checks = g.observe(log, [22, 32, 42])
    assert checks[22]["coins"] == checks[22]["cells1"] == 0
    assert checks[32]["coins"] == checks[42]["coins"] == 6
    print(day, "nights balanced, stored power consumed", draw, "coins remaining", money,
          "misplaced cell failed on night 2. Overspending and double refunds denied.")


def room06(g):
    voices = ("drum","wood","bell","pipe")
    keys = [(int(t), act) for t, _, act in terms(g.game/"win.log")]
    strikes = [(t, key[1:]) for t,key in keys if key[0] == "+" and key[1:] in voices]
    assert len(strikes) == 32 and {v for _, v in strikes} == set(voices)
    # Locate the next note in the pressed lane on the last picture
    # before the press consumes it. Project the markers at their depth.
    markers = [1000 + lane*30 for lane in range(4)]
    poses = g.observe(g.win, [t for t, _ in strikes], markers)
    distance = []
    for t, voice in strikes:
        lane = voices.index(voice)
        x,y,z = poses[t][markers[lane],"position"]
        expected = 260 + lane*102
        assert abs(320 + 960*x/(24-z) - expected) < .001
        pace = 1.4 if t < 768 else 1.85
        error = abs(180 - 960*y/(24-z) + pace - 208)
        assert error <= 14.001
        distance.append(error)
    play = sp.check_output([Path(os.getenv("ENG", ENG)).resolve(), "live", "game.world", "--rules", "rules",
                            "--inputs", "win.log"], text=True, cwd=g.game, input="step 1202\nquit\n", timeout=60)
    cues = [(int(t), k) for t,k in re.findall(r"^sound (\d+) (\w+)$", play, re.M)]
    assert [(t,k) for t,k in cues if k in voices] == strikes
    assert [t for t,k in cues if k == "tick"] == list(range(120,768,36)) + list(range(768,1200,24))
    assert cues[-1] == (1200, "bow")
    chord = "120 1 +conduct\n124 1 -conduct\n192 1 +drum +wood +bell +pipe\n"
    late = "".join(f"{t+18 if t>=192 else t} 1 {key}\n" for t,key in keys)
    for route in [chord, late]:
        s = g.run(route)
        assert s["result"] == "lost" and s["misses"] == 4 and s["hits"] < 2
    print("32 approaching notes within", round(max(distance), 3),
          "px. Sound matches every strike. 100 and 150 BPM. Held chord and 300 ms delay lost.")
    # Press the first drum and wood 11 ticks after the centre of
    # each timing window. The original wood is already two ticks
    # late. Preserve both key durations and the remaining 30 strikes.
    delays = {192:203, 197:208, 230:239, 235:244}
    assert [t for t,_ in keys if t in delays] == list(delays)
    log = "".join(f"{delays.get(t,t)} 1 {key}\n" for t,key in keys)
    before, first, second, end = g.observe(log, [203,204,240,1202]).values()
    assert before["misses"] == 0 and before["hits"] == 0
    misses = [int(s["misses"]) for s in (first,second)]
    print("Two notes each 11 ticks late. Misses", misses, "ending", end["outcome"],
          end["score"], end["hash"], flush=True)
    if misses != [1,2] or end["outcome"] != "won" or end["hits"] != 30 or end["misses"] != 2:
        g.failures.append("Two late notes must cost exactly two misses.")
        print("FAIL", g.stage, g.failures[-1], flush=True)


def room07(g):
    # Read each mounted cell from a different body. Compare the union,
    # multiplicities, rotations and offsets to the empty arch.
    panes = [["xxx",".x."], ["xx.",".xx"], ["xxx","x.."], ["xx","x."], ["xx","xx"]]
    arch = {(x,y) for x in range(5) for y in range(5) if y >= abs(2-x)}
    ids = [[3000+i*100+j*10 for j in range("".join(p).count("x"))] for i,p in enumerate(panes)]
    r = g.observe(g.win, [g.winner["ticks"]], sum(ids,[]))[g.winner["ticks"]]
    taken = set()
    for i, mask in enumerate(panes):
        for turn in range(int(r[f"turn{i}"])):
            mask = list(zip(*mask[::-1], strict=True))
        predicted = {(x+r[f"x{i}"],y+r[f"y{i}"]) for y,row in enumerate(mask)
                     for x,c in enumerate(row) if c=="x"}
        cells = set()
        for body in ids[i]:
            a,b,z = r[body,"position"]
            u,v = (320+960*a/(24-z)-74)/46,(180-960*b/(24-z)-71)/46
            point = (round(u),round(v))
            assert math.dist((u,v),point) < .001 and point not in taken
            taken.add(point)
            cells.add(point)
        assert cells == predicted
    assert taken == arch and len(arch) == 19 and r["moves"] == 2
    overlap = ("20 1 +fit\n25 1 -fit\n40 1 +five\n45 1 -five\n"
               "60 1 +fit\n65 1 -fit\n")
    illegal = g.observe(overlap,[38,61])
    assert illegal[61]["notice"] == 3 and illegal[61]["moves"] == 10
    assert illegal[61]["filled"] == illegal[38]["filled"] == 4
    outside = g.run("20 1 +up\n24 1 -up\n40 1 +up\n44 1 -up\n60 1 +fit\n",61)
    assert outside["filled"] == 0 and outside["notice"] == 2
    print("19 distinct projected cells, every rotation matches, arch complete, 2 moves left.",
          "Overlap and off-frame placements rejected.")


def room08(g):
    # Reconstruct each trip on the belt from launch, recipe and catch.
    sent = []
    caught = []
    incoming = None
    for t, seat, key in terms(g.game/"win.log"):
        if key.startswith("-"):
            continue
        if seat == "2":
            caught.append((int(t), key[1:]))
        elif key == "+send":
            sent.append((int(t), incoming))
        else:
            incoming = key[1:]
    assert len(sent) == len(caught) == 6
    tickets = {"sunset":{"tomato","leek"}, "garden":{"leek","onion"}, "blush":{"onion","tomato"}}
    veg = ["tomato","leek","onion"]
    moments = {g.winner["ticks"]}
    for (a,kind),(b,pot) in zip(sent,caught,strict=True):
        moments.update([a, a+1, b, b+1, b+18, b+19])
    trays = [1320 + i*20 for i in range(6)]
    history = g.observe(g.win, sorted(moments), trays)
    served = 0
    for j, ((a, kind), (b, pot)) in enumerate(zip(sent, caught, strict=True)):
        assert history[a]["cut"] == 48
        assert history[a+1]["sent"] == j+1
        assert kind in tickets[pot]
        tickets[pot].remove(kind)
        served += not tickets[pot]
        dest = 150 + 1.5*(b-a-1)
        assert 390 <= dest <= 510
        row = history[b]
        visible = []
        for i, tray in enumerate(trays):
            x, _, z = row[tray,"position"]
            u = 320+960*x/(24-z)
            if 390 <= u <= 510:
                visible.append((u, int(row[f"item{i}"])))
        x, item = max(visible)
        assert math.isclose(x, dest, abs_tol=.001) and veg[item-1] == kind
        assert history[b+1]["transfer"] == item and history[b+18]["mixed"] == j
        assert history[b+19]["mixed"] == j+1 and history[b+19]["served"] == served
    assert served == 3 and not any(tickets.values())
    mistake = g.run(g.win.replace("sunset","garden",2),1800)
    assert mistake["result"] == "lost" and mistake["wrong"] == 1
    short = g.run(g.win.replace("157 1 -tomato","152 1 -tomato",1),171)
    assert short["cut"] == 47 and short["sent"] == 0
    for interrupted in [g.without("send"), g.without("sunset","garden","blush")]:
        result = g.run(interrupted, 1800)
        assert result["result"] == "lost" and result["served"] == 0
    print("six 48-tick preps, six moving tray catches, three exact recipes. A 47-tick portion stayed put.",
          "Wrong pot lost. Interrupting either cook served zero.")
    # Let both cooks help with the first recipe, then remove the
    # future actions of either cook at a point with all keys up.
    for missing in ("1","2"):
        log = "".join(f"{t} {p} {key}\n" for t,p,key in terms(g.game/"win.log")
                      if int(t) < 669 or p != missing)
        early, late = g.observe(log, [678, 1800]).values()
        print("Cook", missing, "stops after the first recipe.",
              int(early["served"]), "served at tick 678,", late["outcome"], late["score"], late["hash"])
        assert early["served"] == 1 and early["outcome"] == "playing"
        assert late["outcome"] == "lost" and late["served"] < 3


def room09(g):
    from collections import Counter
    from itertools import product

    def clue(a, b):
        right = sum(x == y for x, y in zip(a, b, strict=True))
        return right, sum((Counter(a) & Counter(b)).values()) - right

    def visible(record, body):
        x, y, z = record[body, "position"]
        return abs(x*960/(24-z)) < 320 and abs(y*960/(24-z)) < 180

    guesses = ["ABCD", "DEFA", "CCBA", "BCAA", "BACA"]
    candidates = ["".join(w) for w in product("ABCDEF", repeat=4)]
    turns = [81, 171, 261, 351, 441]
    visible_parts = (2000, 2200, *range(2400, 2448), *range(3312, 3364))
    records = g.observe(g.win, [29, 59, *turns], visible_parts)
    assert records[29]["left"] == 6 and records[29]["warning"] > 0
    assert records[59]["length"] == 2 and records[59]["draft"] == 1
    counts = []
    for row, (t, word) in enumerate(zip(turns, guesses, strict=True)):
        r = records[t]
        number = sum("ABCDEF".index(ch)*6**i for i,ch in enumerate(reversed(word)))
        assert r[f"guess{row}"] == number and r["left"] == 5-row
        # Decode the physical lamps rather than taking the rule's word for it.
        lamps = tuple(sum(visible(r, 2400+8*row+4*bank+j) for j in range(4)) for bank in range(2))
        assert lamps == (r[f"exact{row}"], r[f"moved{row}"]) == clue(guesses[-1], word)
        assert not visible(r, 2200) and not any(visible(r, i) for i in range(3312, 3364))
        assert visible(r, 2000) == (row < 4)
        assert r["outcome"] == ("playing" if row < 4 else "won")
        candidates = [s for s in candidates if clue(s, word) == lamps]
        counts.append(len(candidates))
        if row == 3:
            assert len(candidates) == 1 and candidates[0] == guesses[4]
    assert counts == [132, 10, 2, 1, 1]
    near = g.observe(g.loss, [441, 530, 531], visible_parts)
    assert near[441]["left"] == 1 and near[530]["outcome"] == "playing"
    assert not visible(near[530], 2200) and visible(near[531], 2200) and visible(near[531], 2000)
    assert near[531]["outcome"] == "lost" and near[531]["left"] == 0
    assert any(visible(near[531], i) for i in range(3312, 3364))
    last = g.loss.replace("514 1 +f", "514 1 +a").replace("515 1 -f", "515 1 -a")
    check = g.run(last, 531)
    assert check["result"] == "won" and check["score"] == "1"
    def type_guess(word, start):
        return "".join(f"{u} 1 +{key}\n{u+1} 1 -{key}\n"
                       for u, key in zip(range(start,start+15,3), [*word, "test"], strict=True))
    assert g.run(g.loss + type_guess("baca", 550), 570)["result"] == "lost"
    repeated = g.run(type_guess("aaaa", 2), 16)
    assert (repeated["exact0"], repeated["moved0"]) == (2, 0)
    reset = g.run(g.win + "460 1 +next\n461 1 -next\n" + type_guess("baca", 470), 490)
    assert reset["vault"] == 10 and reset["left"] == 5 and reset["result"] == "playing"
    print("Vault. 1296 possibilities reduced by visible lamps to", counts,
          "three wrong-place clues tested, AAAA scored 2+0, turn six won or lost by one letter,",
          "turn seven refused, previous answer fails on reset.", flush=True)


def room10(g):
    ids = (100, 110, 120)
    names = ("lit_left", "lit_high", "lit_right")
    shapes = {int(i):s.split() for i,s in re.findall(r"^(\d+)\.shape (.*)$",
                                                      (g.game/"game.world").read_text(), re.M)}
    radius = float(shapes[10][1])

    def xy(row, i):
        return row[i,"position"][:2]

    def distance(p, a, b):
        ux, uy = b[0]-a[0], b[1]-a[1]
        q = ((p[0]-a[0])*ux+(p[1]-a[1])*uy)/(ux*ux+uy*uy)
        t = min(1,max(0,q))
        return math.dist(p, [a[0]+t*ux, a[1]+t*uy])

    records = g.observe(g.win, range(1, g.winner["ticks"]+1),
                        (10, *ids, 42, 43, 52, 53, 105, 115, 125))
    strikes, flips = [], []
    for t, r in records.items():
        prev = records.get(t-1, r)
        flags = [r[k] for k in names]
        assert all(v in (0,1) for v in flags)
        assert r["bells"] == sum(flags) and r["drains"] == 0
        assert r["outcome"] == ("won" if t == g.winner["ticks"] else "playing")
        here, before = xy(r,10), xy(prev,10)
        # One picture is separated from the last by at most one frame of
        # travel. Bound the observed gap using the measured approach speed.
        if r["stage"] == 3 and prev["stage"] == 3:
            assert math.dist(here, before) < radius
        for key, i in zip(names,ids,strict=True):
            on = r[key] == 1
            assert (math.dist(xy(r,i+5),xy(r,i)) < .001) == on
            if prev[key] != r[key]:
                gap = math.dist(before, xy(r,i)) - radius - float(shapes[i][1])
                assert on and -.001 < gap <= math.hypot(prev["vx"], prev["vy"])/60 + .001
                x,y = xy(r,i)
                assert (here[0]-x)*r["vx"] + (here[1]-y)*r["vy"] > 0
                strikes.append((t,key,round(gap,3)))
        # The second flipper overtakes a ball already rising from a
        # bounce. Require relative closing motion and an energy gain.
        if r["stage"] == 3 and r["vy"] - prev["vy"] > 7 and r["vy"] > 7:
            close = []
            for side, bat in [("left",40), ("right",50)]:
                if r[side] <= prev[side]:
                    continue
                gap = distance(before,xy(r,bat+3),xy(r,bat+2)) - radius - float(shapes[bat][2])/2
                if gap < math.hypot(prev["vx"],prev["vy"])/60 + .001:
                    prior = distance(before,xy(prev,bat+3),xy(prev,bat+2)) - radius - float(shapes[bat][2])/2
                    assert prior >= -.001 and gap + prev["vy"] / 80 < prior
                    assert gap + prev["vy"] / 80 < 0
                    assert math.hypot(r["vx"],r["vy"]) > math.hypot(prev["vx"],prev["vy"])
                    assert xy(r,bat+2)[1] > xy(prev,bat+2)[1]
                    close.append(side)
            assert len(close) == 1
            flips.append((t,close[0]))
    assert [s for _,s,_ in strikes] == ["lit_high","lit_right","lit_left"]
    assert [f for _,f in flips] == ["right","left"]
    assert strikes[0][0] < flips[0][0] < strikes[1][0] < flips[1][0] < strikes[2][0]
    drains = [395,715,1135]
    failed = g.observe(g.loss, [u for t in drains for u in (t-1,t)], (10,210,211,212))
    for k,t in enumerate(drains):
        a,b = failed[t-1],failed[t]
        # A drained ball is immediately hidden. Advance the last visible
        # state through one frame of free fall beneath the two flippers.
        x, y = xy(a, 10)
        dy = a["vy"]
        assert y >= a["drain_y"] and dy < 0 and abs(x) < .3
        for _ in range(3):
            dy -= a["gravity"]/240
            x += a["vx"]/240
            y += dy/240
        assert y < a["drain_y"] and abs(x) < .3
        assert abs(xy(b,10)[0]) > 10 and b["stage"] == 0 and b["vy"] == 0
        assert a["balls"] == 3-k and b["balls"] == 2-k and b["drains"] == k+1
        assert b["bells"] == a["bells"] == 2 and a["outcome"] == "playing"
        assert sum(xy(b,i)[1] < 5 for i in (210,211,212)) == b["balls"]
        assert b["outcome"] == ("lost" if k==2 else "playing")
    no_bats = "".join(f"{t} 1 +launch\n{t+2} 1 -launch\n" for t in (60,660,1260))
    launched = g.run(no_bats, 1900)
    assert launched["result"] == "lost" and launched["drains"] == 3 and launched["bells"] == 1
    for side in ("left","right"):
        assert g.run(g.without(side), 480)["result"] != "won"
    print("Bells. Three close approaches (tick, bell, gap in m)", strikes,
          "rising flippers", flips, "drains", drains,
          "removing either stroke blocks the win, three passive launches lose 1.", flush=True)


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    failed = []
    checked = 0
    for number in sys.argv[1:] or range(1,11):
        n = int(number)
        with games(n) as versions:
            for label, game in zip(("first", "submitted"), versions, strict=True):
                game.stage = label
                print(f"{n:02} {label}", flush=True)
                globals()[f"room{n:02}"](game)
                if game.failures:
                    failed.append((n, label, game.failures))
                checked += 1
    print(checked, "revisions checked,", len(failed), "failed", failed)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
