"""Mutations on the two original proof channels from Last Light."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from openings import audit, read
from score import candidates
from studio import HERE, ROOT
from timing import earliest


class Transcript(unittest.TestCase):
    def setUp(self):
        self.home = HERE / "strict/01"
        tickets = read(self.home / "attempts.jsonl")[:2]
        self.pids = [r["channel"] for r in tickets]
        self.rows = [r for r in read(self.home / "wire.jsonl") if r["channel"] in self.pids]
        self.pid = self.pids[0]
        tmp = tempfile.TemporaryDirectory(dir=ROOT / "target")
        self.addCleanup(tmp.cleanup)
        self.room = Path(tmp.name)
        self.write("attempts.jsonl", tickets)
        self.write("wire.jsonl", self.rows)
        self.assertTrue(audit(self.room, True)[0])
        self.assertTrue(candidates(self.room))
        self.assertEqual(earliest(self.rows)[1], candidates(self.room)[0][1])

    def write(self, name, rows):
        (self.room / name).write_text("".join(json.dumps(r)+"\n" for r in rows))

    def deny(self, rows):
        self.write("wire.jsonl", rows)
        self.assertFalse(audit(self.room, True)[0])
        self.assertFalse(candidates(self.room))
        with self.assertRaises(ValueError):
            earliest(rows)

    def test_stripped(self):
        self.deny([r for r in self.rows if r["channel"] != self.pid or
                   "reply" not in r or json.loads(r["reply"])["id"] == 15])

    def test_missing_one_reply(self):
        for i, row in enumerate(self.rows):
            if "reply" in row:
                with self.subTest(line=i+1):
                    self.deny(self.rows[:i] + self.rows[i+1:])

    def test_steps_and_replies(self):
        def changed(field, number, change):
            rows = deepcopy(self.rows)
            [row] = [r for r in rows if r["channel"] == self.pid and field in r and
                     json.loads(r[field]).get("id") == number]
            data = json.loads(row[field])
            change(data)
            row[field] = json.dumps(data)
            self.deny(rows)
        for t in (1, 396, 0, -1, 395.0, True):
            with self.subTest(ticks=t):
                changed("request", 13, lambda q: q["params"]["arguments"].update(ticks=t))
        changed("request", 16, lambda q: q["params"]["arguments"].update(ticks=2))
        changed("request", 16, lambda q: q["params"].update(name="sync"))
        changed("reply", 14, lambda r: r.update(id=15))
        changed("reply", 17, lambda r: r["result"].update(isError=True))
        changed("reply", 14, lambda r: r["result"]["content"][0].update(
            text="ok tick 897 hash 0123456789abcdef"))
        changed("reply", 13, lambda r: r["result"]["content"][0].update(
            text="ok tick 896 hash 0123456789abcdef0"))
        changed("reply", 10, lambda r: r.update(error={"message":"failed"}))

    def test_post_outcome_edit(self):
        rows = deepcopy(self.rows)
        i = next(i for i,r in enumerate(rows) if r["channel"] == self.pid and "exit" in r)
        rows.insert(i, dict(channel=self.pid, ns=rows[i]["ns"]-1, edit={"files":{}}))
        self.deny(rows)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    unittest.main()
