"""Small independent controls for the review soundtrack, including a real cue trace."""
from array import array
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

import review_audio as audio


class Sound(unittest.TestCase):
    def test_timing_interpolation_overlap_and_bounds(self):
        with tempfile.TemporaryDirectory(dir=audio.ROOT / "target") as tmp:
            game = Path(tmp)
            (game / "game.world").write_text("sound.tone test.wav\nsound.back reverse.wav\n")
            for name, sign in (("test", 1), ("reverse", -1)):
                with wave.open(str(game / (name + ".wav")), "wb") as w:
                    w.setnchannels(1)
                    w.setsampwidth(2)
                    w.setframerate(24000)
                    w.writeframes(b"".join((sign*v).to_bytes(2, "little", signed=True)
                                            for v in (24000, 0, -18000)))
            one = audio.mix(game, [(0, "tone")], 3)
            self.assertEqual(len(one), 2400)
            self.assertFalse(any(one[:800]) or any(one[806:]))
            self.assertEqual(list(one[800:806]), [24000, 12000, 0, -9000, -18000, -9000])
            two = audio.mix(game, [(1, "tone")] * 2, 3)
            self.assertEqual(list(two[1600:1606]), [32767, 24000, 0, -18000, -32768, -18000])
            self.assertFalse(any(audio.mix(game, [(1, "tone"), (1, "back")], 3)))
            for tick in (-1, 2):
                with self.assertRaises(AssertionError):
                    audio.mix(game, [(tick, "tone")], 3)
            self.assertEqual(audio.similarity(one, one), 1)
            self.assertEqual(audio.similarity(one, array("h", (-x for x in one))), -1)
            self.assertEqual(audio.similarity(one, two), 0)
            with self.assertRaises(ValueError):
                audio.similarity(one, [0]*len(one))
            with self.assertRaises(ValueError):
                audio.similarity(one, one[:-1])

    def test_changed_cue_or_terminal_hash_rejected_before_encoding(self):
        room = audio.HERE / "strict/06"
        n = json.loads((room / "score.json").read_text())["observed"]["won"]["ticks"] + 30
        program = Path(audio.os.environ.get("ENG", audio.ENG)).resolve()
        correct = audio.sp.check_output([program, "live", "game.world", "--rules", "rules", "--inputs", "win.log"],
                                        cwd=room / "game", text=True, input=f"step {n}\nquit\n", timeout=90)
        first = audio.SOUND.search(correct)
        self.assertIsNotNone(first)
        changed = correct.replace(first[0], f"sound {int(first[1])+1} {first[2]}", 1)
        damaged = correct.rstrip()[:-1] + "!\n"
        with tempfile.TemporaryDirectory(dir=audio.ROOT / "target") as tmp, patch.object(audio, "ROOT", Path(tmp)):
            take = Path(tmp) / "target/night4/author-films/strict/06"
            take.mkdir(parents=True)
            for log in (changed, damaged):
                self.assertNotEqual(log, correct)
                (take / "output.txt").write_text(log)
                with self.assertRaises(AssertionError):
                    audio.render(room, Path(tmp))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    unittest.main()
