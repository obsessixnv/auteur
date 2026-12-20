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
    def test_journey_stills_match_native_pixels_across_levels(self):
        from hashlib import sha256
        from .margins import _scanlines
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            create(root/"game","switchback")
            game = Project(root/"game")
            original = inventory(game.root)
            case = game.cases["win"]
            take,hashes = root/"take.log",root/"hashes"
            take.write_text(f"# played with a private filename: {case['ticks']} ticks\n"+
                            game.local(case["inputs"]).read_text())
            game.run("run",["--inputs",take,"--hashes",hashes,"--ticks",str(case["ticks"]),
                            "--pictures","0,208,508,1800","--render","pbr","--size","960x540",
                            "--out",root/"native"],capture_output=True,timeout=120)
            states = [line.split()[1] for line in hashes.read_text().splitlines()]
            chosen = [0,207,208,507,508,1060,1061,1706,1800]
            command = [ROOT/"auteur","journey-stills",game.root,"--size","960x540","--hashes",hashes,
                       "--pictures",",".join(map(str,chosen))]
            def export(name,*args):
                out = root/name
                result = subprocess.run(command+["--out",out,*args],text=True,capture_output=True,timeout=180)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertNotIn("private filename",result.stdout)
                report = json.loads(result.stdout)
                self.assertEqual(report,read(out/"report.json"))
                self.assertEqual(len(list(out.iterdir())),1+len(chosen))
                self.assertEqual(report["states_sha256"],digest(hashes))
                self.assertEqual(report["states"],case["ticks"]+1)
                self.assertEqual(report["matched_states"],len(states))
                self.assertEqual(report["pictures"],len(chosen))
                self.assertEqual([row["tick"] for row in report["stills"]],chosen)
                return report
            named = export("named","--case","win")
            recorded = export("recorded","--recording",take)
            self.assertEqual(named["case"],"win")
            self.assertEqual(named["expected"],named["end"]["result"])
            self.assertEqual(named["case_result"],named["expected"])
            self.assertEqual(named["outcome_source"],"report")
            self.assertNotIn("case_result",recorded)
            self.assertEqual(named["stills"],recorded["stills"])
            self.assertEqual([row["tick"] for row in named["stills"] if not row["local"]],[0,508,1061])
            for row in named["stills"]:
                self.assertEqual(row["hash"],states[row["tick"]])
                file = root/"named"/row["file"]
                self.assertEqual(row["png_sha256"],digest(file))
                raw = b"".join(_scanlines(file.read_bytes(),960))
                self.assertEqual(sha256(raw).hexdigest(),row["rgba_sha256"])
                native = root/"native"/row["file"]
                if row["tick"] in (0,208,508,1800):
                    reference = b"".join(_scanlines(native.read_bytes(),960))
                    self.assertEqual(sha256(reference).hexdigest(),row["rgba_sha256"])
            self.assertEqual(inventory(game.root),original)

    def test_selection(self):
        self.assertEqual(selection("0,5,21,88,301,36000"),[0,5,21,88,301,36000])
        self.assertEqual(selection("300,10,150"),[10,150,300])
        self.assertEqual(selection("1,0"),[0,1])
        for bad in ["","7,7","300,10,300","1,02,2","12,","1,2,3,4,5,6,7","-2","2..5","2 5","100000","1\n2"]:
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
            for bad in ["960","960x","0x540","960X540","960x540x2","4000x4000"," 960x540"]:
                with self.subTest(size=bad), self.assertRaisesRegex(ValueError,"960x540|3840×2160"):
                    screens(project,"win","0",size=bad,out=out)
            with self.assertRaisesRegex(ValueError,"default size 960x540"):
                screens(project,"win","0",size="480x270",edge="left",out=out)
            self.assertFalse(out.exists())
            reply = subprocess.check_output([ROOT/"auteur","screens",game,"0,208,508",
                "--case","win","--out",out],text=True,timeout=140)
            report = read(out/"report.json")
            self.assertEqual(json.loads(reply),report)
            pictures = report["pictures"]
            self.assertEqual(report["verified_states"],509)
            self.assertEqual((report["width"],report["height"],report["baseline"]),(960,540,None))
            self.assertEqual(report["drawn"],"working files")
            small = folder/"small"
            reply = subprocess.check_output([ROOT/"auteur","screens",game,"508,0","--case","win",
                "--size","480x270","--out",small],text=True,timeout=140)
            sized = json.loads(reply)
            self.assertEqual((sized["width"],sized["height"],sized["drawn"]),(480,270,"working files"))
            self.assertEqual([x["picture"] for x in sized["pictures"]],[0,508])
            self.assertEqual([x["hash"] for x in sized["pictures"]],[pictures[0]["hash"],pictures[2]["hash"]])
            for frame in sized["pictures"]:
                png = (small/frame["file"]).read_bytes()
                self.assertEqual((int.from_bytes(png[16:20],"big"),int.from_bytes(png[20:24],"big")),(480,270))
            explicit = screens(project,"win","208",size="960x540")
            self.assertEqual(explicit["pictures"],pictures[1:2])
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
            self.assertEqual((before["baseline"],before["drawn"]),("old","saved revision old"))
            self.assertNotEqual(before["stamp"]["source"],report["stamp"]["source"])
            self.assertEqual(before["pictures"],pictures[1:2])
            self.assertEqual(before["images"],images[1:2])
            self.assertEqual(inventory(game),original)
