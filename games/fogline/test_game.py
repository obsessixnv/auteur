"""Check the crossings, then listen to the rendered mix without reading event names."""
from array import array
import cmath
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

HERE = Path(__file__).resolve().parent
CLI = HERE.parents[1] / "auteur"


def bells(path):
    with wave.open(str(path), "rb") as wav:
        if wav.getparams()[:3] != (2, 2, 48000):
            raise ValueError("Expected 48 kHz stereo PCM16")
        samples = array("h", wav.readframes(wav.getnframes()))
    if sys.byteorder != "little":
        samples.byteswap()

    # Each picture lasts 800 stereo frames. Ignore centered chords, softer
    # keystrokes and the first quarter second of a ringing bell's decay.
    last = -15
    for i in range(len(samples)//1600):
        j = i*1600
        left, right = [sum(x*x for x in samples[j+k:j+1600:2]) for k in (0, 1)]
        if i-last < 15 or max(left, right) < max(800*6500**2, 4*min(left, right)):
            continue
        last = i
        # Compare the two fundamentals in a mono downmix over 100 ms.
        segment = samples[j:j+6*1600]
        mono = [a+b for a, b in zip(segment[::2], segment[1::2])]

        def energy(hz):
            step = 2j*cmath.pi*hz/48000
            return abs(sum(x*cmath.exp(t*step) for t, x in enumerate(mono)))

        yield i, "A" if left > right else "D", "A" if energy(293.665) > energy(659.255) else "D"


class Fogline(unittest.TestCase):
    def test_from_empty(self):
        with tempfile.TemporaryDirectory() as work:
            game = Path(work)/"fog line"
            subprocess.run([sys.executable, "-B", HERE/"make.py", game], check=True, timeout=180)

            def run(action, *args):
                return json.loads(subprocess.check_output(
                    [CLI, action, game, *args], text=True, timeout=240))

            data = run("batch", "--jobs", "2")
            self.assertTrue(data["passed"], data["failed"])
            rows = {r["case"]: r for r in data["reports"]}
            clean = {"harbor", "mist", "dusk", "dawn", "again", "captions"}
            self.assertEqual(rows.keys(), clean | {"rescue", "adrift"})
            for name, row in rows.items():
                with self.subTest(case=name):
                    expected = {"rescue": ("won", 250, 1), "adrift": ("lost", 0, 3)}
                    self.assertEqual((row["result"], row["score"], row["peaks"]["wrong"]),
                                     expected.get(name, ("won", 300, 0)))

            mix = Path(work)/"mix"
            report = run("soundcheck", "--case", "harbor", "--start", "0", "--end", "599",
                         "--sound", "low", "--out", mix)
            self.assertEqual(report["full"]["rails"], 0)
            heard = list(bells(mix/"full.wav"))
            self.assertEqual(len(heard), 12)
            self.assertEqual({side for _, side, _ in heard}, {"A", "D"})
            self.assertEqual(list(bells(mix/"without.wav")), [b for b in heard if b[1] == "D"])

            hidden = run("layout", "--case", "harbor", "--query", "score")
            self.assertEqual(hidden["matched_pictures"], 0)
            shown = run("layout", "--case", "captions", "--query", "score")["intervals"]
            self.assertEqual(len(shown), len(heard))
            start = 0
            for length in (3, 4, 5):
                line = ["CALL"]
                for i in range(start, start+length):
                    picture, side, pitch = heard[i]
                    self.assertEqual(side, pitch)
                    line.append(side)
                    self.assertEqual((shown[i]["first"], shown[i]["caption"].split()), (picture, line))
                    self.assertFalse(shown[i]["clipped"] or shown[i]["overlaps"])
                start += length


if __name__ == "__main__":
    unittest.main()
