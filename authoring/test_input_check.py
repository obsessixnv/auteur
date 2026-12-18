"""Raw edges and statement of what changed, independent of gameplay semantics."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from .input_check import follow, input_check, selection
from .project import ROOT, Project, create, digest, inventory


def rows(spec, resets=()):
    local = 0
    for i, (held, value) in enumerate(spec):
        if i in resets:
            local = 0
        buttons = {"1:use": held} if held else {}
        data = {"v": value, "extra": i} if value is not None else {}
        yield i, "deck", local, data, buttons
        local += 1


class Responses(unittest.TestCase):
    def run_case(self, spec, *, resets=(), window=3, goal=None, first=0, limit=3):
        return follow(rows(spec, resets), first, "1:use", "v", goal, window, limit)

    def test_press_at_zero_uses_the_resulting_picture_and_holding_is_not_a_repeat(self):
        r = self.run_case([(0,0), (1,0), (8,0), (-1,1), (0,1), (1,2)])
        self.assertEqual(r["presses"], 2)
        self.assertEqual(r["counts"], {"observed":2})
        self.assertEqual(r["response_ticks"], {1:1, 3:1})
        sample = r["examples"]["observed"][0]
        self.assertEqual((sample["input_tick"],sample["last_picture"]), (0,3))
        self.assertEqual(sample["first_changes"]["v"], {"picture":3,"value":1})
        self.assertEqual(sample["first_changes"]["extra"], {"picture":1,"value":1})

    def test_same_level_revisit_does_not_count_the_reset(self):
        r = self.run_case([(0,0), (1,0), (1,1), (1,2)],resets=(2,))
        self.assertEqual(r["counts"], {"level_change":1})

    def test_first_target_already_hit_and_missing_are_distinct(self):
        r = self.run_case([(0,1), (1,1), (0,0), (1,None), (0,0), (1,2), (0,1)],goal=1)
        self.assertEqual(r["counts"], {"already_at_target":1,"missing":1,"observed":1})
        self.assertEqual(r["response_ticks"], {2:1})

    def test_superseded_request_cannot_claim_the_same_transition(self):
        r = self.run_case([(0,0), (1,0), (0,0), (1,2), (0,2), (1,2)])
        self.assertEqual(r["counts"], {"superseded":1,"observed":1,"recording_end":1})
        self.assertEqual(r["examples"]["other"][0]["last_picture"], 2)
        self.assertEqual(r["response_ticks"], {1:1})

    def test_skip_prefix_never_converts_held_input_to_a_new_press(self):
        r = self.run_case([(0,0), (1,1), (1,2), (1,3), (0,4)],first=1)
        self.assertEqual(r["presses"], 0)

    def test_counts_survive_a_small_example_budget(self):
        r = self.run_case([(0,0)]+[(1,0),(0,0)]*480,window=2,limit=1)
        self.assertEqual(r["counts"], {"expired":480})
        self.assertEqual(r["examples_omitted"]["other"], 479)

    def test_invalid_queries(self):
        for i,bad in [(0,"1"), (1,0), (1,False), (2,"a=NaN"), (2,"a=0=0"),
                      (3,"a,,b"), (3,"v,v"), (3,",".join(f"n{i}" for i in range(24))),
                      (4,0), (4,3601), (5,0), (5,33)]:
            parts=["use",1,"mode=1","hp",3,6]
            parts[i]=bad
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                selection(*parts)


class NativeChecks(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)
        self.game=self.root/"empty game"
        create(self.game,"empty")
        world=self.game/"scene.world"
        world.write_text("value.retired 0\nvalue.table 1\n"+world.read_text())
        (self.game/"rules/main.ts").write_text("""
        rule("bell", w => {
            if(w.tick===2) w.set("retired",1)
            if(w.player(2).pressed("lift")) w.set("table",2)
        })
        """)
        self.take=self.root/"play.log"
        self.take.write_text("# played with Auteur: 10 ticks\n0 2 +lift\n4 2 -lift\n5 2 +lift\n6 2 -lift\n")
        self.hashes=self.root/"hashes"
        self.project=Project(self.game)
        self.project.run("run",["--inputs",self.take,"--ticks","10","--hashes",self.hashes],
                         capture_output=True,timeout=60)
        self.args=dict(button="lift",player=2,expect="retired=1",watch="table",within=3,
                       recording=self.take,hashes=self.hashes)

    def test_reports_one_delayed_and_one_already_reached_from_the_cli(self):
        before=inventory(self.game)
        cmd=[ROOT/"auteur","input-check",self.game,"--button","lift","--player","2",
             "--expect","retired=1","--within","3","--watch","table",
             "--recording",self.take,"--hashes",self.hashes]
        proc=subprocess.run(cmd,text=True,capture_output=True,timeout=60)
        self.assertEqual(proc.returncode,0,proc.stderr)
        check=json.loads(proc.stdout)
        self.assertEqual(check["matched_states"],11)
        self.assertEqual(check["stamp"]["states"],digest(self.hashes))
        self.assertEqual(check["counts"],{"observed":1,"already_at_target":1})
        self.assertEqual(check["response_ticks"],{"3":1})
        self.assertEqual(check["examples"]["observed"][0]["first"]["table"],2)
        self.assertEqual(inventory(self.game),before)

    def test_rejects_a_difference_after_the_final_press(self):
        raw=self.hashes.read_text()
        self.hashes.write_text(raw[:raw.rindex(" ")+1]+"0000000000000000\n")
        with self.assertRaisesRegex(ValueError,"tick 10"):
            input_check(self.project,**self.args)

    def test_file_fallback_matches_inherited_pipe(self):
        expected=input_check(self.project,**self.args)
        is_dir=Path.is_dir
        with patch.object(Path,"is_dir",lambda p: False if str(p)=="/dev/fd" else is_dir(p)):
            self.assertEqual(input_check(self.project,**self.args),expected)
