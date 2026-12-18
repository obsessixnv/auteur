"""Consecutive one-shot onsets, channel commands and recording identity."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from .cue_check import cue_check, runs, selection
from .project import ROOT, Project, create, digest, inventory


def rows(parts, resets=()):
    local = 0
    for t, raw in enumerate(parts):
        if t in resets:
            local = 0
        yield t, "scene", local, dict(probe=t), raw
        local += 1


class CueRuns(unittest.TestCase):
    def test_duplicates_do_not_inflate_duration(self):
        report = runs(rows(["", "a a", "a", "a a", "", "a a a a a"]), 0, None, 3, 5)
        self.assertEqual((report["starts"], report["starts_in_runs"]), (10, 5))
        self.assertEqual(report["longest"], [dict(sound="a", level="scene", first_picture=1,
            first={"probe": 1}, first_output=[], starts=5, pictures=3, last_picture=3,
            last={"probe": 3}, last_output=[])])

    def test_level_reset_and_start_cut_the_streak(self):
        report = runs(rows(["a"]*7, (4,)), 1, "a", 3, 5)
        self.assertEqual(report["starts"], 5)
        self.assertEqual(report["runs"], 1)
        self.assertEqual(report["longest"][0]["first_picture"], 4)

    def test_channels_zero_gain_and_gaps_are_separate(self):
        raw = "[sound 2 wind ambience 890] [sound 2 song music 800] [sound 2 - music 0]"
        quiet = "[sound 3 bell at 4 -5 6 0]"
        report = runs(rows(["", "bell", raw, "bell", quiet, "bell"]), 0, None, 2, 1)
        self.assertEqual((report["runs"], report["starts"]), (0, 3))
        self.assertEqual((report["ignored_channel_updates"],report["ignored_zero_gain"]), (3,1))

    def test_sort_and_limit_are_independent_of_name_order(self):
        report = runs(rows(["", "c b a", "a b c", "", "z", "z", "z", "", "d d", "d"]),
                      0, None, 2, 3)
        self.assertEqual((report["runs"],report["omitted"]), (5,2))
        self.assertEqual([r["sound"] for r in report["longest"]], ["z","d","a"])

    def test_query_bounds(self):
        for args in [("A",None,2,1), (None,"x,",2,1), ("a","x,x",2,1),
                     (None, ",".join("x"+str(i) for i in range(25)), 2, 1),
                     (None,None,1,1), (None,None,3601,1), (None,None,False,1),
                     (None,None,2,0), (None,None,2,True), (None,None,2,33)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                selection(*args)


class NativeCues(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.game = self.root/"empty game"
        create(self.game,"empty")
        (self.game/"sounds").mkdir(exist_ok=True)
        shutil.copy(ROOT/"scenes/story/switchback/sounds/bell.wav",self.game/"sounds/bell.wav")
        world = self.game/"scene.world"
        world.write_text("sound.ring sounds/bell.wav\nvalue.probe 0\n"+world.read_text())
        (self.game/"rules/main.ts").write_text("""
        rule("bell", w => {
            w.set("probe", w.tick + 1)
            if (w.tick<4) w.soundAt("ring",{x:w.tick, y:0, z:-2}, 0.8)
            if (w.tick===1) w.sound("ring")
            if (w.tick<6) w.music("ring",0.15)
        })
        """)
        self.take = self.root/"take.log"
        self.take.write_text("# played with Auteur: 10 ticks\n0 1 +up\n1 1 -up\n")
        self.hashes = self.root/"states"
        self.project = Project(self.game)
        self.project.run("run",["--inputs",self.take,"--ticks","10","--hashes",self.hashes],
                         capture_output=True,timeout=60)
        self.options = dict(watch="probe",recording=self.take,hashes=self.hashes)

    def test_cli_matches_all_pictures_and_tracks_moving_source(self):
        before = inventory(self.game)
        cmd = [ROOT/"auteur","cue-check",self.game,"--sound","ring","--watch","probe",
               "--recording",self.take,"--hashes",self.hashes]
        proc = subprocess.run(cmd,text=True,capture_output=True,timeout=60)
        self.assertEqual(proc.returncode,0,proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["matched_states"],11)
        self.assertEqual(report["stamp"]["states"],digest(self.hashes))
        self.assertEqual(report["ignored_channel_updates"],6)
        self.assertEqual(report["runs"],1)
        run, = report["longest"]
        self.assertEqual((run["first_picture"],run["last_picture"],run["starts"]),(1,4,5))
        self.assertEqual(run["first_output"],["at","0","0","-2000","800"])
        self.assertEqual(run["last_output"],["at","3000","0","-2000","800"])
        self.assertEqual((run["first"],run["last"]),({"probe":1},{"probe":4}))
        self.assertEqual(inventory(self.game),before)

    def test_damage_after_last_sound_is_rejected(self):
        raw = self.hashes.read_text()
        self.hashes.write_text(raw[:raw.rindex(" ")+1]+"0000000000000000\n")
        with self.assertRaisesRegex(ValueError,"tick 10"):
            cue_check(self.project,**self.options)

    def test_spooled_legacy_path_and_stream_agree(self):
        first = cue_check(self.project,**self.options)
        old_run, is_dir = self.project.run, Path.is_dir
        def pinned(action, args, *rest, **kwargs):
            if "--watch" in args:
                raise subprocess.CalledProcessError(1,args,
                    stderr="eng: --watch cannot be combined with --details or --physics\n")
            return old_run(action,args,*rest,**kwargs)
        with patch.object(self.project,"run",pinned), \
             patch.object(Path,"is_dir",lambda p: False if str(p)=="/dev/fd" else is_dir(p)):
            self.assertEqual(cue_check(self.project,**self.options),first)
