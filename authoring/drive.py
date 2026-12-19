"""Author an input recording from a local policy, on the real engine and rules.

The engine holds one headless campaign open (`eng player --render state`).
Before each decision a separate Python process receives the watched state
and names the controls to hold. The launcher binds those names to keys of a
generated table, so the game's own play.keys does not limit them. The
resulting log is an ordinary recording, replayed once more before it is kept.
"""
from contextlib import ExitStack
import json
import os
from pathlib import Path
from queue import Empty, Queue
import re
import subprocess
import sys
import tempfile
from threading import Thread
import time

from . import telemetry
from .project import Project, digest, require


LIMIT = 36_000
MOVE = 600
HELD = 12
INT = 2**31-1
START_TIMEOUT = 120
REPLAY_TIMEOUT = 300
CONTROL = re.compile(r"(?:([1-4]):)?([a-z_][a-z_0-9]{0,62})(?:=(-?[0-9]{1,10}))?")
AXES = ("mouse_dx","mouse_dy")
# The policy's own prints go to stderr. Its replies use the original stdout.
RUNNER = r"""
import json, runpy, sys
reply, sys.stdout = sys.stdout, sys.stderr
module = runpy.run_path(sys.argv[1])
policy = module.get("policy")
if not callable(policy):
    sys.exit("The policy file must define policy(state)")
print(json.dumps(dict(actions=list(module.get("ACTIONS", ())))), file=reply, flush=True)
for line in sys.stdin:
    print(json.dumps(policy(json.loads(line))), file=reply, flush=True)
"""


class Lines:
    """One child process answering a line with a line, within a time limit."""
    def __init__(self, session, cmd, **options):
        self.process = session.enter_context(subprocess.Popen(
            cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, **options))
        session.callback(self.stop)
        self.inbox = Queue()
        def listen(stream=self.process.stdout, inbox=self.inbox):
            for line in stream:
                inbox.put(line.rstrip("\r\n"))
            inbox.put(None)
        Thread(target=listen, daemon=True).start()

    def stop(self):
        if self.process.poll() is None:
            self.process.kill()

    def read(self, timeout):
        """None means the process closed its output. Raises Empty when too slow."""
        return self.inbox.get(timeout=timeout)

    def ask(self, line, timeout):
        try:
            self.process.stdin.write(line+"\n")
            self.process.stdin.flush()
        except OSError:
            return None
        return self.read(timeout)


def selection(watch):
    """With no list the policy sees every named value and no bodies."""
    if watch is None:
        return None
    keys = watch.split(",")
    require(1 <= len(keys) <= 64 and len(set(keys)) == len(keys) and
            all(re.fullmatch(r"[a-z_][a-z_0-9]{0,62}|body:(?:0|[1-9][0-9]{0,19})", k) for k in keys),
            "Choose 1–64 distinct values or dynamic bodies, e.g. --watch speed,body:2")
    return keys


def observe(row, keys, tick):
    if keys is None:
        keys = [pair.split("=", 1)[0] for pair in dict(zip(telemetry.FIELDS, row))["values"].split()]
    state = telemetry.decode(row, keys, tick)
    return dict(tick=state.pop("picture"), **state)


def controls(reply, known, tick):
    """Player, action and nonzero value for each control held next."""
    require(isinstance(reply, list) and all(isinstance(word, str) for word in reply),
            f"Tick {tick}: the policy must return a list of controls such as [\"jump\", \"2:steer=-40\"] "
            f"or None to stop, not {json.dumps(reply)[:120]}")
    held = {}
    for word in reply:
        match = CONTROL.fullmatch(word)
        require(match, f"Tick {tick}: {word!r} is not ACTION, ACTION=WHOLE_NUMBER or PLAYER:ACTION")
        player, action, value = int(match[1] or 1), match[2], int(match[3] or 1)
        require(action in known, f"Tick {tick}: no rule or key reads the action {action!r}. Known actions: "
                f"{', '.join(sorted(known)) or 'none'}. For a name the rules assemble while running, add "
                "ACTIONS = [...] to the policy file")
        require(abs(value) <= INT, f"Tick {tick}: {word!r} exceeds a signed 32-bit value")
        require((player, action) not in held, f"Tick {tick}: {action!r} appears twice for player {player}")
        held[player, action] = value
    return {key: value for key, value in held.items() if value}


class Engine:
    """A persistent headless campaign with a key table that grows on demand."""
    def __init__(self, game, ticks, work, known):
        self.game, self.ticks, self.work = game, ticks, work
        # Bind the indexed player 1 actions first, so most games never restart.
        self.keys = {(1, action, 1): f"k{i}" for i, action in enumerate(sorted(known))}
        self.axes = []
        self.sent = []
        self.restarts = -1
        self.session = ExitStack()
        self.row = None
        self.start()

    def close(self):
        self.session.close()

    def table(self):
        seat = lambda player: "" if player == 1 else f" {player}"
        rows = [f"{key} {action}{'' if value == 1 else f'={value}'}{seat(player)}"
                for (player, action, value), key in self.keys.items()]
        rows += [f"{AXES[i]} {action}{seat(player)}" for i, (player, action) in enumerate(self.axes)]
        return "".join(row+"\n" for row in rows)

    def start(self):
        """Replay every earlier move after a new binding. The states must not change."""
        self.session.close()
        self.session = ExitStack()
        self.restarts += 1
        out = self.work/f"session{self.restarts}"
        table = self.work/f"session{self.restarts}.keys"
        table.write_text(self.table())
        cmd = self.session.enter_context(self.game.command("player"))
        cmd += ["--render", "state", "--out", out, "--ticks", str(self.ticks), "--keys", table]
        self.errors = self.session.enter_context(tempfile.TemporaryFile("w+"))
        self.lines = Lines(self.session, cmd, cwd=self.game.root, env=self.game.environment(),
                           stderr=self.errors)
        self.out, self.now = out, 0
        self.expect("ready 0", self.read(START_TIMEOUT))
        self.samples = self.session.enter_context((out/"samples.tsv").open())
        telemetry.start(self.samples)
        before, self.row = self.row, telemetry.fields(self.samples)
        for line, ticks in self.sent:
            self.send(line, ticks)
        require(before is None or before == self.row, "The engine did not repeat the driven states")

    def read(self, timeout):
        try:
            return self.lines.read(timeout)
        except Empty:
            raise TimeoutError(f"The engine did not answer within {timeout} seconds at tick {self.now}") from None

    def expect(self, wanted, reply):
        if reply != wanted:
            self.lines.stop()
            self.lines.process.wait()
            self.errors.seek(0)
            raise ValueError(f"The engine stopped at tick {self.now}. {self.errors.read()[-800:].strip()}")

    def send(self, line, ticks):
        try:
            self.lines.process.stdin.write(line+"\n")
            self.lines.process.stdin.flush()
        except OSError:
            pass
        self.expect(f"picture {self.now+ticks}", self.read(START_TIMEOUT))
        self.now += ticks
        self.row = telemetry.fields(self.samples)

    def hold(self, held, ticks):
        """Hold exactly these controls for the next ticks."""
        fresh = False
        for (player, action), value in held.items():
            if (player, action, value) in self.keys or (player, action) in self.axes:
                continue
            # A relative axis carries any whole number per tick. Two exist.
            if value != 1 and len(self.axes) < len(AXES) and abs(value)*MOVE <= INT:
                self.axes.append((player, action))
            else:
                self.keys[player, action, value] = f"k{len(self.keys)}"
            fresh = True
        if fresh:
            self.start()
        delta, keys = [0, 0], []
        for (player, action), value in held.items():
            if (player, action, value) in self.keys:
                keys.append(self.keys[player, action, value])
            else:
                delta[self.axes.index((player, action))] = value*ticks
        require(len(keys) <= HELD, f"Tick {self.now}: at most {HELD} digital controls can be held together")
        if any(delta):
            line = " ".join(["mouse", str(ticks), str(delta[0]), str(delta[1]), "0", *keys])
        else:
            line = " ".join(["hold", str(ticks), *keys]) if keys else f"wait {ticks}"
        self.send(line, ticks)
        self.sent.append((line, ticks))

    def finish(self):
        self.expect(f"done {self.now}", self.lines.ask("finish", START_TIMEOUT))
        require(self.lines.process.wait(timeout=30) == 0, "The engine did not close cleanly")
        return (self.out/"take.log").read_bytes(), (self.out/"hashes").read_text()


def known_actions(game, declared):
    from .index import Index
    require(isinstance(declared, list) and all(isinstance(k, str) and CONTROL.fullmatch(k) and
                                               k == CONTROL.fullmatch(k)[2] for k in declared),
            "ACTIONS in the policy file must list plain action names")
    indexed = {key.removeprefix("action:") for key in Index(game).nodes if key.startswith("action:")}
    return {key for key in indexed if CONTROL.fullmatch(key) and "=" not in key and ":" not in key} | set(declared)


def drive(game, policy, ticks, out=None, *, watch=None, every=1, timeout=5.0):
    """Returns a report. Writes the recording only after an independent replay agrees."""
    require(type(ticks) is int and 1 <= ticks <= LIMIT, f"Use 1–{LIMIT} ticks")
    require(type(every) is int and 1 <= every <= MOVE, f"Decide every 1–{MOVE} ticks")
    require(isinstance(timeout, (int, float)) and 0 < timeout <= 600, "Use a policy timeout of up to 600 seconds")
    policy = Path(policy).absolute()
    require(policy.is_file(), f"Missing policy file {policy}")
    keys = selection(watch)
    if out is not None:
        out = Path(out).absolute()
        require(not out.exists() and not out.is_symlink() and out.parent.is_dir(),
                f"Choose a new --out file in an existing folder, not {out}")
    with ExitStack() as session:
        work = Path(session.enter_context(tempfile.TemporaryDirectory()))
        complaints = session.enter_context(tempfile.TemporaryFile("w+"))
        # A fixed hash seed keeps set and dictionary order the same on every run.
        author = Lines(session, [sys.executable, "-B", "-c", RUNNER, str(policy)], cwd=game.root,
                       stderr=complaints, env=dict(os.environ, PYTHONHASHSEED="0"))

        def answer(reply, tick):
            if reply is None:
                author.stop()
                author.process.wait()
                complaints.seek(0)
                raise ValueError(f"The policy failed at tick {tick}.\n{complaints.read()[-2000:].strip()}")
            try:
                return json.loads(reply)
            except ValueError:
                raise ValueError(f"The policy wrote to the reply stream at tick {tick}: {reply[:120]}") from None

        def consult(line, tick):
            try:
                return answer(author.ask(line, timeout) if line else author.read(timeout), tick)
            except Empty:
                raise TimeoutError(f"The policy took more than {timeout:g} seconds at tick {tick}") from None

        known = known_actions(game, consult(None, 0)["actions"])
        began = time.monotonic()
        engine = Engine(game, ticks, work, known)
        session.callback(engine.close)
        decisions, used = 0, set()
        while engine.now < ticks:
            state = observe(engine.row, keys, engine.now)
            state["remaining"] = ticks-engine.now
            reply = consult(json.dumps(state, allow_nan=False), engine.now)
            if reply is None:
                break
            held = controls(reply, known, engine.now)
            used.update(held)
            engine.hold(held, min(every, ticks-engine.now))
            decisions += 1
        require(engine.now, "The policy stopped before the first tick")
        final = observe(engine.row, keys, engine.now)
        record, states = engine.finish()
        driven = time.monotonic()-began
        header = f"# driven by {policy.name} sha256 {digest(policy)} every {every}\n".encode()
        take = work/"take.log"
        take.write_bytes(header+record)
        began = time.monotonic()
        replay = game.run("run", ["--inputs", take, "--ticks", str(engine.now), "--hashes", work/"replay"],
                          capture_output=True, text=True, timeout=REPLAY_TIMEOUT)
        require((work/"replay").read_text() == states, "The recording does not replay to the driven states")
        outcome = next((line.split()[1:] for line in replay.stdout.splitlines() if line.startswith("outcome ")), [])
        report = dict(ticks=engine.now, states=engine.now+1, hash=final["hash"], stage=final["stage"],
                      result=outcome[0] if outcome else "unfinished", decisions=decisions,
                      controls=sorted(f"{player}:{action}" for player, action in used),
                      restarts=engine.restarts, inputs=digest(take),
                      hashes=digest(work/"replay"), replayed=True,
                      seconds=dict(drive=round(driven, 2), replay=round(time.monotonic()-began, 2)),
                      ticks_per_second=round(engine.now/driven))
        if len(outcome) > 1:
            report["score"] = int(outcome[1])
        complaints.seek(0)
        sys.stderr.write(complaints.read())
        if out is not None:
            with out.open("xb") as file:
                file.write(take.read_bytes())
            report["out"] = str(out)
            if out.resolve().is_relative_to(game.root.resolve()):
                report["case"] = dict(inputs=out.resolve().relative_to(game.root.resolve()).as_posix(),
                                      ticks=engine.now, expect=report["result"])
    return report
