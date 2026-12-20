"""Bound the survey workload and keep a partial camera set out of the result."""

from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import survey_views


class SurveyViews(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.cameras = {i:f"lens_{i}" for i in range(1,15)}
        self.calls = []
        self.faces = []
        self.failure = ""
        self.missing = None
        self.different = None
        p = patch("authoring.architecture.compare.subprocess.run", side_effect=self.survey)
        p.start()
        self.addCleanup(p.stop)

    def survey(self, command, **options):
        def option(key):
            return command[command.index("--"+key)+1]
        dest = Path(option("out"))
        many = "--views" in command
        ids = list(map(int, option("views" if many else "view").split(",")))
        self.calls.append(ids)
        self.faces.append(option("faces") if "--faces" in command else None)
        if self.failure and many:
            if self.failure == "partial":
                dest.mkdir()
                return subprocess.CompletedProcess(command, 1, stderr="eng: unknown option --views")
            return subprocess.CompletedProcess(command, 1, stderr=self.failure)
        dest.mkdir()
        (dest/"states.log").write_bytes(b"other" if self.different in ids else b"same")
        for i in ids:
            folder = dest/f"view_{i}" if many else dest
            folder.mkdir(exist_ok=True)
            (folder/"tick_000000.png").write_text(str(i))
            if i != self.missing:
                (folder/"tick_000000.survey").write_text(str(i))
        return subprocess.CompletedProcess(command, 0)

    def draw(self):
        survey_views(self.root/"castle.world", self.root, self.cameras, engine="eng")

    def test_six_lenses_per_load_and_original_names(self):
        self.draw()
        self.assertEqual(self.calls, [list(range(1,7)),list(range(7,13)),[13,14]])
        for i, leaf in self.cameras.items():
            self.assertEqual((self.root/leaf/"states.log").read_bytes(), b"same")
            self.assertEqual((self.root/leaf/"tick_000000.png").read_text(), str(i))
        with self.assertRaises(FileExistsError):
            self.draw()
        self.assertEqual(len(self.calls),3)
        self.assertEqual(self.faces, [None]*3)

    def test_faces_are_opt_in_and_survive_single_view_fallback(self):
        self.failure = "eng: unknown option --views"
        survey_views(self.root/"castle.world", self.root, {1:"door",2:"gate"}, engine="eng", faces=True)
        self.assertEqual(self.calls, [[1,2], [1], [2]])
        self.assertEqual(self.faces, ["on"]*3)

    def test_old_survey_runs_individual_views_after_one_rejection(self):
        self.failure = "eng: unknown option --views"
        self.draw()
        self.assertEqual(self.calls[1:], [[i] for i in self.cameras])

    def test_reject_incomplete_or_unrelated_failure(self):
        for fault in ("partial", "device lost"):
            self.failure = fault
            with self.assertRaises(ValueError):
                self.draw()
            self.assertEqual(len(self.calls),1)
            self.calls.clear()
            self.assertFalse(list(self.root.iterdir()))

    def test_bad_output_in_final_group_publishes_nothing(self):
        self.missing = 13
        with self.assertRaisesRegex(ValueError, "missing survey"):
            self.draw()
        self.assertFalse(list(self.root.iterdir()))
        self.missing = None
        self.different = 14
        with self.assertRaisesRegex(ValueError, "simulation state"):
            self.draw()
        self.assertFalse(list(self.root.iterdir()))

    def test_reject_aliases_and_paths_outside_the_set(self):
        for cameras in ({}, {1:""}, {1:"."}, {1:".."}, {1:"../north"},
                        {1:"/east"}, {1:"top",2:"top"}, {False:"top"}):
            self.cameras = cameras
            with self.assertRaises(ValueError):
                self.draw()
        self.assertFalse(self.calls)
