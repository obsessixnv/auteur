"""Public sparse pictures. Requires a native render adapter."""
from base64 import b64decode
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from .project import ROOT, Project, create, digest, inventory, read, save
from .screens import screens, selection


class Pictures(unittest.TestCase):
    def test_selection(self):
        self.assertEqual(selection("0,5,21,88,301,36000"),[0,5,21,88,301,36000])
        for bad in ["","1,0","7,7","1,02,2","12,","1,2,3,4,5,6,7","-2","2..5","2 5","100000","1\n2"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                selection(bad)

    def test_native_pictures(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            game = folder/"source"
            create(game,"switchback")
            project = Project(game)
            save(project,"old")
            shutil.copyfile(game/"sounds/stamp.wav",game/"sounds/bell.wav")
            original = inventory(game)
            with self.assertRaisesRegex(ValueError,"outside"):
                screens(project,"win","0",out=game/"output")
            out = folder/"pictures"
            with self.assertRaisesRegex(ValueError,"exceeds"):
                screens(project,"win","1801",out=out)
            self.assertFalse(out.exists())
            reply = subprocess.check_output([ROOT/"auteur","screens",game,"0,208,508",
                "--case","win","--out",out],text=True,timeout=140)
            report = read(out/"report.json")
            self.assertEqual(json.loads(reply),report)
            pictures = report["pictures"]
            self.assertEqual(report["verified_states"],509)
            self.assertEqual([x["picture"] for x in pictures],[0,208,508])
            self.assertIsNone(pictures[0]["input_tick"])
            self.assertEqual(pictures[0]["raw_state"]["held_since_tick"],{})
            self.assertEqual(pictures[1]["raw_state"]["held_since_tick"],{"1:up":51})
            self.assertEqual(pictures[1]["raw_state"]["pressed"],[])
            self.assertEqual(pictures[2]["raw_state"]["held_since_tick"],{})
            self.assertEqual(pictures[1]["sounds"][0]["name"],"bell")
            self.assertEqual(len(list(out.iterdir())),4)
            self.assertNotIn("margin_thresholds",report)
            params = dict(name="screens",arguments=dict(pictures="0,208,508",case="win",edge="left"))
            request = dict(id=1,jsonrpc="2.0",method="tools/call",params=params)
            lines = subprocess.check_output([ROOT/"auteur","mcp",game],
                input=json.dumps(request)+"\n",text=True,timeout=140)
            info,*images = json.loads(lines)["result"]["content"]
            from .margins import margins
            annotated=json.loads(info["text"])
            self.assertEqual(annotated.pop("margin_thresholds")["edge"],"left")
            for frame in annotated["pictures"]:
                self.assertEqual(frame.pop("margins"),margins((out/frame["file"]).read_bytes(),"left"))
            self.assertEqual(annotated,report)
            for meta,image in zip(pictures,images,strict=True):
                path = out/meta["file"]
                self.assertEqual(meta["sha256"],digest(path))
                self.assertEqual((image["type"],image["mimeType"]),("image","image/png"))
                self.assertEqual(b64decode(image["data"],validate=True),path.read_bytes())
            with self.assertRaisesRegex(ValueError,"new folder"):
                screens(project,"win","0",out=out)
            before = screens(project,"win","208",baseline="old")
            self.assertNotEqual(before["stamp"]["source"],report["stamp"]["source"])
            self.assertEqual(before["pictures"],pictures[1:2])
            self.assertEqual(before["images"],images[1:2])
            self.assertEqual(inventory(game),original)
