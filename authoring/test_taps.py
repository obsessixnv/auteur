"""Audio peaks can stand in for selected button presses in one interval."""
from array import array
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

from .project import Project, ROOT, create, digest, inventory, read
from .taps import detect, taps


def clip(rate, frames, channels, peaks):
    data = array("h",[0])*(frames*channels)
    for position,channel,value in peaks:
        data[position*channels+channel] = value
    if sys.byteorder=="big":
        data.byteswap()
    file = BytesIO()
    with wave.open(file,"wb") as track:
        track.setparams((channels,2,rate,0,"NONE","uncompressed"))
        track.writeframes(data.tobytes())
    return file.getvalue()


class Taps(unittest.TestCase):
    def test_fractional_block_boundaries(self):
        # At 22050 Hz frame 367 still belongs to input 0 and 368 is in input 1.
        samples = clip(22050,736,2,[(367,0,32767),(368,1,-32768)])
        report = detect(samples,["1:a","2:b"],100,1)
        self.assertEqual(report["ticks"],3)
        self.assertEqual(report["taps"],[dict(control="1:a",offset=0,sample=367,peak=32767),
                                         dict(control="2:b",offset=1,sample=368,peak=32768)])

    def test_attack_and_rearm(self):
        events = [(tick*800,0,peak) for tick,peak in enumerate(
            [9500,11000,15000,23000,20000,0,7600,0,0,15000,0,18000])]
        taps = detect(clip(48000,12*800,1,events),["1:a"],40,2)["taps"]
        self.assertEqual([tap["offset"] for tap in taps],[2,9])

    def test_invalid_audio(self):
        audio = clip(48000,800,1,[])
        for payload,keys,threshold,quiet in [(audio[:-2],["1:a"],40,4),(b"not audio",["1:a"],40,4),
            (audio,["1:a","2:b"],40,4),(audio,["1:a"],0,4),(audio,["1:a"],40,0),
            (clip(4000,10,1,[]),["1:a"],40,4)]:
            with self.assertRaises(ValueError):
                detect(payload,keys,threshold,quiet)

    def test_clip_keeps_the_partner_and_suffix(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            game = folder/"source"
            create(game,"empty")
            (game/"play.keys").write_text("w strike\ne go 2\n")
            (game/"takes/smoke.log").write_text("0 2 +go\n6 1 +strike\n20 1 -strike\n30 2 -go\n")
            audio = folder/"take.wav"
            audio.write_bytes(clip(48000,8*800,1,[(2*800+19,0,-20000)]))
            files = inventory(game)
            args = [ROOT/"auteur","taps",game,audio,"1:strike","--case","smoke","--at","5"]
            preview = json.loads(subprocess.check_output([*args,"--preview"],timeout=20))
            self.assertEqual(preview["taps"][0]["sample"],1619)
            out = folder/"new"
            row = json.loads(subprocess.check_output([*args,"--out",out],timeout=60))
            self.assertEqual(row["edit"]["sha256"],digest(audio))
            self.assertEqual(read(out/".auteur/substitution.json"),row)
            self.assertEqual((row["verified_ticks"],row["edit"]["changed_ticks"]),(60,6))
            self.assertEqual((out/"takes/taps-5.log").read_text(),
                "0 2 +go=1\n7 1 +strike=1\n8 1 -strike\n13 1 +strike=1\n20 1 -strike\n30 2 -go\n")
            self.assertFalse(any(out.rglob("*.wav")))
            self.assertEqual(inventory(game),files)
            with self.assertRaisesRegex(ValueError,"entire clip"):
                taps(Project(game),"smoke",audio,"1:strike",at=54)
            audio.write_bytes(clip(48000,800,1,[(0,0,27000)]))
            with self.assertRaisesRegex(ValueError,"merges"):
                taps(Project(game),"smoke",audio,"1:strike",at=8)
