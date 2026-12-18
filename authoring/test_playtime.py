"""Measure public campaign evidence without drawing or opening a window."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from .journey import LIMIT
from .player import Player
from .playtime import definitions, measure, playtime
from .project import ROOT, Project, create, digest, inventory, write_json
from .trace import fingerprint


PHASES = "mode:0=menu,1=play,2=forced_wait,3=idle"


class Ledger(unittest.TestCase):
    def test_strict_authored_key(self):
        self.assertEqual(definitions(PHASES)[1][2], "forced_wait")
        for bad in ["", "mode", "a.b:1=play", "a:1=play,1=menu", "a:1=", "a:01=play", "a:0=unclassified",
                    "a:1.5=play", "a:65536=menu", "a:"+",".join(f"{n}=menu" for n in range(17))]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                definitions(bad)

    def test_unknown_codes_and_first_partial_visit(self):
        rows = [(0,"a",0,0,{}), (1,"a",1,None,{}), (2,"a",2,3.5,{"1:x":2}),
                (3,"a",3,1,{"1:x":3}), (4,"a",0,1,{"2:tilt":-4}), (5,"a",1,2,{"2:tilt":-4})]
        report = measure(rows, 1, *definitions(PHASES), 1)
        self.assertEqual(report["ticks"], 4)
        self.assertEqual(report["definition"]["missing_ticks"], 1)
        self.assertEqual(report["definition"]["unmapped_ticks"], 1)
        self.assertEqual(report["raw"]["nonzero_ticks"], 4)
        self.assertEqual(report["raw"]["longest_constant_nonzero"], dict(start=3, stop=5, ticks=2))
        self.assertEqual(report["levels"]["a"]["phase_ticks"], dict(play=2, unclassified=2))
        self.assertEqual(report["phases"]["play"]["longest"]["ticks"], 1)
        self.assertEqual(report["visits"][0]["start"], 1)
        self.assertEqual(report["visits_omitted"], 1)

    def test_hour_of_restarts_has_bounded_examples_and_no_inferred_idle(self):
        rows = ((i,"start",0,None,{}) for i in range(LIMIT+1))
        report = measure(rows, 0, *definitions(None), 2)
        self.assertEqual(report["seconds"], 3600)
        self.assertEqual(report["visits_omitted"], LIMIT-2)
        self.assertEqual(report["levels"]["start"]["visits"], LIMIT)
        self.assertEqual(report["raw"]["longest_neutral"]["ticks"], LIMIT)
        self.assertEqual(list(report["phases"]), ["unclassified"])
        self.assertLess(len(json.dumps(report)), 2000)


@unittest.skipUnless(os.name == "posix" and Path("/dev/fd").is_dir(), "Needs a streaming trace pipe")
class NativePlaytime(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.path = self.root/"sample game"
        create(self.path, "empty")
        world = self.path/"scene.world"
        view = world.read_text()
        world.write_text("value.mode 0\nvalue.leave 0\nvalue.room 1\n"+view)
        (self.path/"hall.world").write_text("value.mode 2\nvalue.again 0\nvalue.room 2\n"+view)
        (self.path/"game.levels").write_text("levels 1\nlevel scene scene.world\nlevel hall hall.world\n"
                                             "exit scene leave hall\nexit hall again hall\nlevels.complete\n")
        (self.path/"play.keys").write_text("w sprint\n")
        (self.path/"rules/main.ts").write_text('''rule("local_test", w=>{
            if(w.value("room") === 1) {
                if(w.tick === 1) w.set("mode",1);
                if(w.tick === 2) w.set("leave",1);
            } else {
                if(w.tick === 0) w.set("mode",3);
                if(w.tick === 2) w.set("again",1);
            }
        });
''')
        self.game = Project(self.path)
        self.take, self.hashes = self.root/"native.log", self.root/"hashes"

    def record(self, ticks):
        self.take.write_text(f"# played with a private title: {ticks} ticks\n1 1 +sprint\n6 1 -sprint\n")
        self.game.run("run", ["--inputs", self.take, "--ticks", str(ticks), "--hashes", self.hashes],
                      timeout=60, capture_output=True)

    def test_exit_step_belongs_to_old_room_and_terminal_picture_is_free(self):
        self.record(9)
        before = inventory(self.path)
        command = [ROOT/"auteur", "playtime", self.path, "--recording", self.take, "--hashes", self.hashes,
                   "--phases", PHASES, "--limit", "2"]
        proc = subprocess.run(command, capture_output=True, timeout=60, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["matched_states"], 10)
        self.assertEqual(report["stamp"]["states"], digest(self.hashes))
        self.assertEqual(report["seconds"], .15)
        self.assertEqual(report["levels"]["scene"]["ticks"], 3)
        self.assertEqual(report["levels"]["hall"]["visits"], 2)
        self.assertEqual(report["visits_omitted"], 1)
        self.assertEqual(report["visits"][1]["start"], 3)
        self.assertEqual(report["visits"][1]["stop"], 6)
        self.assertEqual(report["raw"]["longest_constant_nonzero"], dict(start=1,stop=6,ticks=5))
        self.assertEqual(report["raw"]["neutral_ticks"], 4)
        self.assertEqual({k:v["ticks"] for k,v in report["phases"].items()},
                         dict(menu=2, play=1, forced_wait=2, idle=4))
        self.assertEqual(report["phases"]["play"]["nonzero_ticks"], 1)
        self.assertEqual(report["phases"]["idle"]["nonzero_ticks"], 2)
        self.assertEqual(report["phases"]["forced_wait"]["neutral_ticks"], 1)
        self.assertEqual(before, inventory(self.path))
        self.assertFalse((self.path/".auteur/observations").exists())
        for hidden in ["local_test", "sprint", "room", "private title"]:
            self.assertNotIn(hidden, proc.stdout)

    def test_headerless_player_log_and_handoff(self):
        folder = self.root/"out"
        player = Player(self.path, folder, 12, keyboard=True, case="smoke", at=2, watch="mode")
        self.addCleanup(player.close)
        player.call("observe", {})
        player.call("hold", dict(keys=["w"], ticks=3))
        player.call("hold", dict(keys=["w"], ticks=2))
        player.call("wait", dict(ticks=2))
        player.call("finish", {})
        report = playtime(self.game, playtest=folder, phases=PHASES)
        self.assertEqual((report["matched_states"], report["start"], report["ticks"]), (10,2,7))
        self.assertEqual(report["raw"]["longest_constant_nonzero"], dict(start=2,stop=7,ticks=5))
        self.assertEqual(report["levels"]["scene"]["ticks"], 1)
        self.assertNotIn("menu", report["phases"])
        self.assertTrue(report["player"]["instrumented"])
        (folder/"take.log").write_text("")
        with self.assertRaisesRegex(ValueError, "changed"):
            playtime(self.game, playtest=folder)

    def test_journey_header_and_metadata_without_requiring_pictures(self):
        # Use the real native log and state format with a fixture observation report.
        folder = self.root/"journey"
        folder.mkdir()
        self.take, self.hashes = folder/"take.log", folder/"hashes"
        self.record(9)
        report = dict(journey=True, ticks=9, states=10, source=fingerprint(inventory(self.path)),
                      engine=digest(self.game.engine), inputs=digest(self.take), hashes=digest(self.hashes),
                      actions=[dict(action="wait", ticks=1, picture=1, png="a"*64),
                               dict(action="hold", ticks=5, picture=6, png="b"*64),
                               dict(action="wait", ticks=3, picture=9, png="c"*64)])
        write_json(folder/"report.json", report)
        measured = playtime(self.game, playtest=folder, phases="absent:0=play", start=4)
        self.assertTrue(measured["player"]["journey"])
        self.assertEqual(measured["matched_states"], 10)
        self.assertEqual(measured["definition"]["missing_ticks"], 5)
        self.assertEqual(measured["phases"]["unclassified"]["ticks"], 5)
        self.assertEqual(measured["visits"][0]["start"], 4)
        self.assertEqual(measured["visits"][1]["visit"], 2)
        write_json(folder/"report.json", dict(report, source="0"*64))
        with self.assertRaisesRegex(ValueError, "project or engine"):
            playtime(self.game, playtest=folder)

    def test_refuse_corrupt_prefix_even_if_excluded_and_quit_early(self):
        self.record(600)
        lines = self.hashes.read_text().splitlines()
        lines[0] = "0 0123456789abcdef"
        self.hashes.write_text("\n".join(lines)+"\n")
        with self.assertRaisesRegex(ValueError, "mismatch at tick 0"):
            playtime(self.game, recording=self.take, hashes=self.hashes, start=599)
        self.hashes.write_text("\n".join(lines[:-1])+"\n")
        with self.assertRaisesRegex(ValueError, "state at tick 600"):
            playtime(self.game, recording=self.take, hashes=self.hashes)
        with self.assertRaisesRegex(ValueError, "--hashes"):
            playtime(self.game, recording=self.take)

    def test_case_is_not_claimed_as_a_matched_recording(self):
        report = playtime(self.game, case="smoke", limit=1)
        self.assertEqual(report["matched_states"], 0)
        self.assertEqual(report["raw"]["neutral_ticks"], 60)
        self.assertEqual(report["phases"]["unclassified"]["ticks"], 60)
