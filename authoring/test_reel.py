"""Plan edits against recorded pictures without requiring a graphics device."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .project import ROOT, Project, create, digest, write_json
from .reel import page, plan


class Shots(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        create(self.folder/"game","switchback")
        self.game = Project(self.folder/"game")
        self.shot = dict(case="win",start=0,end=20)

    def test_dry_run(self):
        path = self.folder/"shots.json"
        out = self.folder/"edit"
        write_json(path,[self.shot,dict(self.shot,start=4,end=4)])
        report = json.loads(subprocess.check_output([ROOT/"auteur","reel",self.game.root,path,out,
                                                     "--dry-run"],text=True,timeout=30))
        self.assertEqual((report["pictures"],report["chunks"]),(22,2))
        self.assertEqual(report["shots"][1]["offset"],21)
        self.assertEqual(report["shots"][0]["inputs"],digest(self.game.local(self.game.cases["win"]["inputs"])))
        self.assertFalse(out.exists())

    def test_retained_batches(self):
        self.game.cases["win"]["ticks"]=36000
        full=[dict(self.shot,end=7394)]
        self.assertEqual(plan(self.game,full,"1280x720")["chunks"],25)
        self.assertEqual(plan(self.game,full,"1280x720",keep_frames=True)["chunks"],1)
        self.assertEqual(plan(self.game,full,"3840x2160",keep_frames=True)["chunks"],8)
        longest=[dict(self.shot,end=35999)]
        self.assertEqual(plan(self.game,longest,"320x180",keep_frames=True)["chunks"],4)

    def test_play_from_reel(self):
        ticks = self.game.cases["win"]["ticks"]
        ending = dict(self.shot,start=ticks-1,end=ticks)
        report = plan(self.game,[ending,self.shot],"320x180")
        self.assertEqual([(s["offset"],s["last_playable"]) for s in report["shots"]],
                         [(0,ticks-1),(2,ticks-1)])
        report.update(title="</script><script>unexpected()</script>",source="source",engine="engine")
        page(self.folder,report)
        html = (self.folder/"index.html").read_text()
        payload = html.split('id="report">',1)[1].split('</script>',1)[0]
        self.assertEqual(json.loads(payload),report)
        (self.game.root/"play.keys").unlink()
        self.assertIsNone(plan(self.game,[ending],"320x180")["shots"][0]["last_playable"])

    def test_returned_pictures_across_cuts(self):
        from .reel import player_views
        report=plan(self.game,[dict(self.shot,start=4,end=6),dict(self.shot,start=4,end=4)],"320x180")
        report.update(engine="engine")
        path=self.game.root/"takes/win.views.json"
        spec=self.game.cases["win"]
        source=report["shots"][0]["inputs"]
        write_json(path,dict(ticks=6,engine="engine",inputs=source,actions=[
            dict(action="wait",ticks=4,picture=4,png="b"*64),
            dict(action="hold",ticks=2,picture=6,png="c"*64)]))
        spec["observations"]=dict(file="takes/win.views.json",sha256=digest(path))
        (self.folder/"frames.tsv").write_text("frame\tshot\tcase\tpicture\tstate\tpng_sha256\n"+
            "".join(f"{n}\t{1+(n==3)}\twin\t{t}\t{'a'*16}\t{'b'*64}\n"
                    for n,t in enumerate((4,5,6,4))))
        player_views(self.game,self.folder,report)
        a,b=[s["playtest"] for s in report["shots"]]
        self.assertEqual([(v["picture"],v["same_png"]) for v in a["views"]],[(4,True),(6,False)])
        self.assertEqual(b["views"],a["views"][:1])
        self.assertTrue(a["same_engine"] and b["same_inputs"])
        report["shots"][0]["inputs"]="new"
        report["engine"]="different"
        player_views(self.game,self.folder,report)
        self.assertEqual(report["shots"][0]["playtest"],dict(same_engine=False,same_inputs=False,views=[]))
        self.assertFalse(report["shots"][1]["playtest"]["same_engine"])
        path.write_text("{}")
        with self.assertRaisesRegex(ValueError,"Observation file changed"):
            player_views(self.game,self.folder,report)

    def test_invalid_edits(self):
        for change in (dict(start=True),dict(start=-1),dict(end=4.2),dict(start=21),dict(case="missing"),
                       dict(extra=0),dict(end=self.game.cases["win"]["ticks"]+1)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                plan(self.game,[dict(self.shot,**change)],"320x180")
        for size in ("641x360","0x540","3840x2162","foo"):
            with self.assertRaises(ValueError):
                plan(self.game,[self.shot],size)
        for shots in ([],None,[self.shot]*65):
            with self.assertRaises(ValueError):
                plan(self.game,shots,"960x540")
