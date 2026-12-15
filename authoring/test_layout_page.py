"""Export and re-open a note on a verified game control under a native renderer."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .layout import inspect_layout
from .project import ROOT, Project, create, digest, read, save, write_json
from .review import read_notes


class LayoutPage(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            game = folder/"game"
            out = folder/"screen"
            create(game,"empty")
            source = game/"rules/main.ts"
            source.write_text('rule("price",w=>{w.button("pay","</script>",{x:20,y:12,width:140,height:24});});')
            project = Project(game)
            save(project,"start")
            source.write_text('rule("price",w=>{});')
            with self.assertRaisesRegex(ValueError,"outside"):
                inspect_layout(project,"smoke",game/"out",at=2)
            with self.assertRaisesRegex(ValueError,"--at"):
                inspect_layout(project,"smoke",out)
            result = subprocess.check_output([ROOT/"auteur","layout",game,"--case","smoke",
                "--at","2","--baseline","start","--out",out],text=True,timeout=140)
            report = read(out/"report.json")
            self.assertEqual(json.loads(result),report)
            self.assertEqual(report["image_sha256"],digest(out/"picture.png"))
            self.assertIn(r"\u003c/script>",(out/"index.html").read_text())
            self.assertNotIn("__DATA__",(out/"index.html").read_text())
            selection, = report["intervals"]
            self.assertEqual(selection["caption"],"</script>")
            issuer, = selection["issuers"]
            self.assertEqual(issuer["rule"],"price")
            self.assertEqual(issuer["definitions"][0]["file"],"rules/main.ts")
            data = dict(format=1,kind="layout",case="smoke",picture=2,baseline="start",body=None,
                        stamp=report["stamp"],hash=report["hash"],image_sha256=report["image_sha256"],
                        canvas=[640,360],pixel=[30,18],control=selection,note="Make this clearer")
            path = folder/"comment.json"
            write_json(path,data)
            checked = json.loads(subprocess.check_output([ROOT/"auteur","notes",game,path],text=True,timeout=90))
            self.assertTrue(checked["states_verified"])
            self.assertFalse(checked["image_verified"])
            self.assertEqual(checked["notes"][0]["control"],selection)
            for change in (dict(note=" "),dict(pixel=[29,18]),dict(hash="0"*16),dict(baseline=None),
                           dict(control=dict(selection,issuers=[])),dict(stamp=dict(report["stamp"],source=""))):
                with self.subTest(change=change):
                    write_json(path,dict(data,**change))
                    with self.assertRaises(ValueError):
                        read_notes(project,path)
