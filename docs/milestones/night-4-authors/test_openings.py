"""Use a real two-launch pair and try changing the order or losing a preview."""
import json
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import time
import unittest

from openings import audit, read
from score import candidates, replay_earliest
from studio import HERE, ROOT, ROOMS, ENG

ORIGINAL = HERE / "repeat/10"
STUDIO = HERE / "studio.py"


def write(path, lines):
    path.write_text("".join(json.dumps(line) + "\n" for line in lines))


class Openings(unittest.TestCase):
    def test_require_the_first_two(self):
        rows = read(ORIGINAL / "wire.jsonl")
        tickets = []
        for r in rows:
            if "launch" in r:
                name = r["launch"]["input"]
                tickets.append(dict(channel=r["channel"], ns=r["ns"] - 1, in_game=True,
                                    args=[name] if name else []))
        with tempfile.TemporaryDirectory(dir=ROOT / "target") as tmp:
            room = Path(tmp)
            tape = room / "wire.jsonl"
            issued = room / "attempts.jsonl"
            write(tape, rows)
            write(issued, tickets)
            self.assertTrue(audit(room, True)[0])
            self.assertEqual(audit(room, True)[3], [1, 2])
            extra = dict(channel=1, ns=1, in_game=True, args=[])
            # Appending at the end cannot hide an earlier timestamp.
            write(issued, tickets + [extra])
            self.assertFalse(audit(room, True)[0])
            for arg in (None, "preview.log", "win.log"):
                preview = dict(rows[0]["launch"], input=arg)
                write(tape, [dict(channel=1, ns=2, launch=preview),
                             dict(channel=1, ns=3, exit=0)] + rows)
                write(issued, [dict(extra, args=[arg] if arg else [])] + tickets)
                self.assertFalse(audit(room, True)[0])
                write(issued, tickets)
                with self.assertRaises(AssertionError):
                    audit(room, True)
            write(tape, rows)
            for damaged in (tickets[1:], tickets + tickets[:1],
                            [dict(tickets[0], args=[])] + tickets[1:],
                            [dict(tickets[0], ns=tickets[1]["ns"])] + tickets[1:],
                            [dict(tickets[0], in_game=False)] + tickets[1:]):
                write(issued, damaged)
                with self.assertRaises(AssertionError):
                    audit(room, True)
            write(issued, tickets)
            first = tickets[0]["channel"]
            end = next(i for i, r in enumerate(rows) if r["channel"] == first and "exit" in r)
            # Even a correct early outcome followed by a hot edit, fork or
            # failed tool call cannot earn this stricter result.
            for event in (dict(edit={}), dict(timeout=1),
                          dict(request=json.dumps(dict(method="tools/call", params=dict(name="fork"), id=99))),
                          dict(reply=json.dumps(dict(error={"message": "failed"})))):
                row = dict(channel=first, ns=rows[end]["ns"]-1, **event)
                write(tape, rows[:end] + [row] + rows[end:])
                self.assertFalse(audit(room, True)[0])
            write(tape, [dict(r, exit=1) if r.get("channel")==first and "exit" in r else r for r in rows])
            self.assertFalse(audit(room, True)[0])

    def test_real_launcher_records_startup_errors(self):
        ROOMS.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOMS) as tmp:
            home = Path(tmp) / "01"
            game = home / "game"
            game.mkdir(parents=True)
            name = home.relative_to(ROOMS).as_posix()
            (home / ".run").write_text(json.dumps(dict(room=name, started_ns=time.monotonic_ns())))
            command = [sys.executable, "-B", STUDIO, "record", name]
            requests = [
                dict(id=1, method="initialize", params=dict(protocolVersion="2025-06-18", capabilities={},
                                                          clientInfo=dict(name="fixture", version="1"))),
                dict(method="notifications/initialized"),
                dict(id=2, method="tools/call", params=dict(name="step", arguments=dict(ticks=600))),
            ]
            message = "".join(json.dumps(dict(jsonrpc="2.0", **r)) + "\n" for r in requests)

            def invoke(folder, args):
                return sp.run(command + args, cwd=folder, input=message, text=True,
                              capture_output=True, timeout=60)
            for cwd, args in [(home, []), (game, ["bad"]), (game, [])]:
                self.assertNotEqual(invoke(cwd, args).returncode, 0)
            shutil.copytree(ORIGINAL / "game", game, dirs_exist_ok=True)
            for log, answer in [("win.log", "won"), ("lose.log", "lost")]:
                child = invoke(game, [log])
                self.assertEqual(child.returncode, 0, child.stderr)
                self.assertIn("outcome " + answer, child.stdout)
            shutil.copyfile(home / ".wire", home / "wire.jsonl")
            shutil.copyfile(home / ".attempts", home / "attempts.jsonl")
            ok, n, early, positions = audit(home, True)
            self.assertEqual((ok, n, positions), (False, 5, [4, 5]))
            self.assertEqual(early, ["launcher/error"] * 2)
            replay_earliest(home, candidates(home)[0], ENG)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    unittest.main()
