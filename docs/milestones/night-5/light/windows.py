"""Twenty actual local games in mixed render modes, each replayed in a PBR window.

Run from the repository root with a built eng and the local Linux display.
Choose a fresh path under target. ENG can select the binary.

    python3 -B docs/milestones/night-5/light/windows.py target/lighting-windows

Each pulse lists the press tick, release tick and signed X input.
Both streams must cross their lane. Each muted window takes at most
40 seconds, with a shared deadline for host and guest. Headless checks
have 20 seconds each. The 57 rows include the starting pose. A fixed
camera cut makes full traces available in play and run. The two
network windows expose only their final poses, outcomes and hashes.
This checks simulation agreement. The separate film checks measure
pixels. The harness never captures the desktop.
"""
import ast
import hashlib
import os
from pathlib import Path
import random
import re
import select
import subprocess as sp
import sys
import time

ENG = Path(os.environ.get("ENG", "target/debug/eng"))
WORLD = Path("scenes/local.world")
RULES = Path("scenes/local_rules")
TICKS = 56
SEEDS = range(57931, 57951)
WINDOW = ["--pad", "off", "--audio", "off", "--size", "320x180"]


def check(ok, *data):
    if not ok:
        raise ValueError(*data)


def generate(folder, seed):
    folder.mkdir()
    # Suppress incidental keys and supply fixed pointer coordinates with
    # both streams so a cursor crossing a window cannot change the trace.
    (folder/"empty.keys").write_text("# Log input only\n")
    (folder/"static.timeline").write_text("timeline 1\ncut 0 50\ntimeline.complete\n")
    rng = random.Random(seed)
    pulses = []
    for side, sign in [("host", 1), ("guest", -1)]:
        start = rng.randint(2,7)
        stop = start + rng.randint(13,20)
        value = sign * rng.randint(4,6)
        pulses.append((start, stop, value))
        (folder/f"{side}.log").write_text(
            "0 1 +pointer_inside +pointer_x=320 +pointer_y=180\n"
            f"{start} 1 +x={value}\n{stop} 1 -x\n")
    # Two distinct pulse timings can produce the same stop. Vary the
    # lanes as well and require twenty distinct starting and final poses.
    lines = []
    for line in WORLD.read_text().splitlines():
        if line.startswith(("11.position ", "12.position ")):
            key, x, y, z = line.split()
            line = f"{key} {x} {y} {float(z)+rng.randrange(-150,151)/1000:.3f}"
        lines.append(line)
    (folder/"game.world").write_text("\n".join(lines)+"\n")
    return tuple(pulses)


def launch(folder, side, mode, args):
    with (folder/f"{side}.err").open("w") as err:
        return sp.Popen([ENG, *args, *WINDOW, "--keys", folder/"empty.keys", "--render", mode],
                        text=True, stdout=sp.PIPE, stderr=err, stdin=sp.DEVNULL)


def read(folder, side, proc, deadline):
    out, _ = proc.communicate(timeout=max(.01,deadline-time.monotonic()))
    (folder/f"{side}.out").write_text(out)
    check(proc.returncode == 0, side, out, (folder/f"{side}.err").read_text()[-600:])
    check(re.findall("^outcome .*", out, re.M)==["outcome won 2"], side, out)
    prefix = "from host " if side=="guest" else ""
    hashes = re.findall(rf"^ok tick {TICKS} {prefix}hash ([0-9a-f]{{16}})$", out, re.M)
    check(len(hashes)==1, side, out)
    return hashes[0], out


def windows(folder, host, guest):
    started = time.monotonic()
    processes = {}
    try:
        h = launch(folder, "host", host, ["host", folder/"game.world", "--rules", RULES, "--port", "0",
                   "--players", "2", "--for", str(TICKS), "--inputs", folder/"host.log",
                   "--record", folder/"both.log"])
        processes["host"] = h
        check(select.select([h.stdout], [], [], 20)[0], "host never opened")
        line = h.stdout.readline().strip()
        address = re.fullmatch(r"listening 127\.0\.0\.1:(\d+)", line)
        check(address, line, (folder/"host.err").read_text()[-600:])
        processes["guest"] = launch(folder, "guest", guest, ["join", "--port", address[1],
                                             "--inputs", folder/"guest.log"])
        host_result = read(folder, "host", h, started+40)
        guest_result = read(folder, "guest", processes["guest"], started+40)
        check("local player 2 of 2" in (folder/"guest.err").read_text(), "missing guest")
        check(host_result[0]==guest_result[0], "different final hashes", host_result, guest_result)
        positions = []
        for _, out in (host_result, guest_result):
            found = re.findall(r"^player (\d+) body (\d+) position (.*)$", out, re.M)
            check([(p,b) for p,b,_ in found]==[("1","11"),("2","12")], out)
            positions.append([ast.literal_eval(v) for _,_,v in found])
        check(positions[0]==positions[1], "different final positions", positions)
        processes["solo"] = launch(folder, "solo", "pbr", ["play", folder/"game.world", "--rules", RULES,
                  "--inputs", folder/"both.log", "--for", str(TICKS), "--record", folder/"solo.log",
                  "--timeline", folder/"static.timeline", "--trace", folder/"solo.tsv"])
        solo, _ = read(folder, "solo", processes["solo"], time.monotonic()+40)
        check(solo==host_result[0], "play hash", solo, host_result)
        return solo, positions[0]
    finally:
        for proc in processes.values():
            if proc.poll() is None:
                proc.kill()
            proc.wait()


def replay(folder, pulses, digest, positions):
    log = (folder/"both.log").read_text().splitlines()[1:]
    check(log == (folder/"solo.log").read_text().splitlines()[1:], "solo recording changed")
    for seat,(start,stop,value) in enumerate(pulses,1):
        steps = [(int(t),word) for row in log for t,p,*terms in [row.split()]
                 if int(p)==seat for word in terms if word.startswith(("+x","-x"))]
        check(steps==[(start,f"+x={value}"),(stop,"-x")], "wrong axis", seat, steps)
    sp.run([ENG, "run", folder/"game.world", "--rules", RULES, "--inputs", folder/"both.log",
            "--timeline", folder/"static.timeline", "--trace", folder/"headless.tsv",
            "--ticks", str(TICKS), "--hashes", folder/"hashes"], check=True, timeout=20)
    data = (folder/"headless.tsv").read_bytes()
    check(data == (folder/"solo.tsv").read_bytes(), "play and run differ")
    rows = [line.split("\t") for line in data.decode().splitlines()[1:]]
    check([int(r[0]) for r in rows]==list(range(TICKS+1)), "short trace")
    check((folder/"hashes").read_text().splitlines()==[" ".join(r[:2]) for r in rows], "trace mismatch")
    check(rows[-1][1]==digest, "wrong final replay", digest, rows[-1])
    end = rows[-1][-1].split()
    check([end[0],end[8]]==["11","12"] and
          [list(map(float,end[i:i+3])) for i in [1,9]]==positions, "position mismatch")
    check(positions[0][0]>=0>=positions[1][0], "missed finish", positions)
    # Remove just one player's acceleration. That ball must remain at its
    # start and its partner must still reach the exact same finish.
    controls = []
    for seat in (1,2):
        missing = folder/f"missing-{seat}.log"
        missing.write_text("".join(row+"\n" for row in log
                           if row.split()[1]!=str(seat) or " +x=" not in row and " -x" not in row))
        run = sp.run([ENG, "live", folder/"game.world", "--rules", RULES, "--inputs", missing],
                     input=f"step {TICKS}\nstatus\nbody 11\nbody 12\nquit\n",
                     text=True, stdout=sp.PIPE, check=True, timeout=20)
        (folder/f"missing-{seat}.out").write_text(run.stdout)
        located = [ast.literal_eval(x) for x in re.findall("^position (.*)",run.stdout,re.M)]
        hashes = set(re.findall(rf"^ok tick {TICKS} hash ([0-9a-f]{{16}})$",run.stdout,re.M))
        check("outcome " not in run.stdout and len(hashes)==1, "false win", seat, run.stdout)
        check(located[seat-1][0]==(-2 if seat==1 else 2) and
              located[2-seat]==positions[2-seat], "missing driver", seat, located)
        controls.extend(hashes)
    check(len(set([digest,*controls]))==3, "missing influence", digest, controls)
    return hashlib.sha256(data).hexdigest(), rows[0][1], controls


def score_ticks(root):
    # The rule reads each pose before stepping physics. Predict the first
    # win from the two recorded crossing ticks and verify it independently.
    wins = []
    for seed in SEEDS:
        folder = root/str(seed)
        rows = [r.split("\t") for r in (folder/"headless.tsv").read_text().splitlines()[1:]]
        poses = [row[-1].split() for row in rows]
        crossed = next(i for i,pose in enumerate(poses) if float(pose[1])>=0>=float(pose[9]))
        winner = crossed + 1
        check(0 < crossed < winner < TICKS, seed, "invalid win tick")
        run = sp.run([ENG, "live", folder/"game.world", "--rules", RULES, "--inputs", folder/"both.log"],
                     input=f"step {crossed}\nstep 1\nstep {TICKS-winner}\nquit\n",
                     text=True, stdout=sp.PIPE, check=True, timeout=20)
        expected = [f"ok tick {crossed} hash {rows[crossed][1]}",
                    "outcome won 2", f"ok tick {winner} hash {rows[winner][1]}",
                    "outcome won 2", f"ok tick {TICKS} hash {rows[-1][1]}"]
        check(run.stdout.splitlines()==expected, seed, "wrong first win", run.stdout)
        wins.append(winner)
    print("Headless live wins one tick after the second crossing. First win ticks in seed order", *wins)


def main(root):
    root = root.resolve()
    check(root.is_relative_to(Path("target").resolve()), "choose a folder below target")
    root.mkdir(parents=True,exist_ok=False)
    os.environ.setdefault("ALSA_CONFIG_PATH", str(root/"alsa.conf"))
    (root/"alsa.conf").write_text("pcm.!default { type null }\n")
    all_inputs, starts, finals = set(), set(), set()
    print("seed host guest host-pulse guest-pulse final-x outcome start-hash hash no-host no-guest trace-sha256")
    for seed in SEEDS:
        folder = root/str(seed)
        try:
            pulses = generate(folder, seed)
            a,b = ("pbr","judge") if seed%2 else ("judge","pbr")
            digest, positions = windows(folder,a,b)
            trace, initial, controls = replay(folder,pulses,digest,positions)
            check(pulses not in all_inputs and initial not in starts and digest not in finals, "duplicate case", pulses, digest)
            all_inputs.add(pulses)
            starts.add(initial)
            finals.add(digest)
            print(seed,a,b,*pulses,[p[0] for p in positions],"won 2",initial,digest,*controls,trace,flush=True)
        except Exception as exc:
            print("FAILED",seed,repr(exc),"after",len(finals),"successes",flush=True)
            raise
    print(len(finals),"distinct games. Host, guest, solo and replay agree.",
          len(finals)*(TICKS+1),"states and input rows match. Both missing drivers tested in every game.")


if __name__=="__main__":
    main(Path(sys.argv[1]))
    score_ticks(Path(sys.argv[1]))
