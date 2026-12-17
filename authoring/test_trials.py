"""A missing command on a pinned engine is different from a failed trial."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock

from .evidence import prepare_trials


class Batch(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        self.takes = []
        for i in range(2):
            folder = self.work / str(i)
            folder.mkdir()
            take = folder / "take.log"
            take.write_text(f"{i} 1 +left\n")
            self.takes.append(take)
        self.game = Mock(cases={"case": {"ticks": 20}}, required={})

    def run_batch(self):
        return prepare_trials(self.game, "case", self.work, self.takes, jobs=1)

    def test_legacy_usage_is_the_only_fallback(self):
        self.game.run.side_effect = subprocess.CalledProcessError(
            1, "eng", stderr="eng: usage:\n  eng run a.world\n")
        self.assertEqual(self.run_batch(), {})
        self.game.run.assert_called_once()
        self.assertFalse((self.work / "recordings").exists())

    def test_failed_checks_do_not_trigger_a_second_run(self):
        self.game.run.side_effect = subprocess.CalledProcessError(
            1, "eng", stderr="eng: trial 1: assertion failed")
        with self.assertRaisesRegex(subprocess.CalledProcessError, "eng"):
            self.run_batch()
        self.game.run.assert_called_once()

    def test_partial_output_never_falls_back_to_another_engine(self):
        (self.work / "recordings").mkdir()
        self.game.run.side_effect = subprocess.CalledProcessError(
            1, "eng", stderr="eng: usage:\n  eng run a.world\n")
        with self.assertRaises(subprocess.CalledProcessError):
            self.run_batch()

    def test_incomplete_timings_do_not_certify_an_experiment(self):
        self.game.run.return_value.stdout = "trial 0 1.0\n"
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.run_batch()

    def test_invalid_times_and_order_are_rejected(self):
        for i, bad in enumerate(("trial 1 1", "trial 0 -1", "trial 0 inf", "trial 0 nan")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                work = self.work / f"bad{i}"
                work.mkdir()
                self.game.run.return_value.stdout = f"{bad}\ntrial 1 1\n"
                prepare_trials(self.game, "case", work, self.takes, 2)
