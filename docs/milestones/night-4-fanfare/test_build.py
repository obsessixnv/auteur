"""Use portable archive names, then check the three films' results on this host."""
import json
from pathlib import Path, PureWindowsPath
import tempfile
import unittest

from build import ROOT, SOURCE, build
from routes import CHECKS, Flight
from score import replay
from studio import ENG, HERE as AUTHORS, revision, version


class Course(unittest.TestCase):
    def test_windows_checkout(self):
        # Expose Windows paths even when running from a Linux checkout.
        game = SOURCE / "game"

        class WindowsFile(type(game)):
            def relative_to(self, root):
                return PureWindowsPath(super().relative_to(root))

        class Checkout(type(game)):
            def rglob(self, pattern):
                return (WindowsFile(p) for p in super().rglob(pattern))

        for batch in ("first", "repeat", "new", "strict"):
            for i in range(1, 11):
                room = AUTHORS / batch / f"{i:02}"
                with self.subTest(room=room):
                    windows = version(Checkout(room / "game"))
                    meta = json.loads((room / "score.json").read_text())
                    self.assertEqual(revision(windows), meta["delivered_revision"])
                    self.assertEqual(windows, version(room / "game"))
        self.assertIn("rules/parade.ts", version(Checkout(game)))

    def test_local_endings(self):
        game = build()
        routes = Flight(game).routes()
        with tempfile.TemporaryDirectory(dir=ROOT/"target") as folder:
            for name, ticks, answer, score, state in CHECKS:
                with self.subTest(name=name):
                    path = Path(folder) / (name+".log")
                    path.write_bytes(routes[name].encode())
                    actual = replay(game, {"input": path, "ticks": ticks}, ENG)
                    self.assertEqual(actual, (answer, score, ticks, state))
                    print(name, *actual)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    unittest.main()
