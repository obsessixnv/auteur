"""A miniature reel map backed by real headless states. No video decoder or window."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from . import cli
from .jump import resolve
from .project import ROOT, Project, create, digest, inventory, write_json
from .reel import plan
from .trace import fingerprint


class Jump(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root=Path(work.name)
        create(root/"game","empty")
        self.game=game=Project(root/"game")
        self.reel=folder=root/"my cut"
        folder.mkdir()
        shots=[dict(case="smoke",start=1,end=2),dict(case="smoke",start=0,end=1),
               dict(case="smoke",start=60,end=60)]
        write_json(folder/"shots.json",shots)
        self.report=report=plan(game,shots,"320x180")
        report.update(source=fingerprint(inventory(game.root)),engine=digest(game.engine))
        game.run("run",["--inputs",game.root/"takes/smoke.log","--ticks","60","--hashes",root/"hashes"],
                 capture_output=True,text=True,timeout=30)
        states=dict(line.split() for line in (root/"hashes").read_text().splitlines())
        rows=["frame\tshot\tcase\tpicture\tstate\tpng_sha256"]
        for n,(shot,tick) in enumerate([(1,1),(1,2),(2,0),(2,1),(3,60)]):
            rows.append(f"{n}\t{shot}\tsmoke\t{tick}\t{states[str(tick)]}\t{'a'*64}")
        (folder/"frames.tsv").write_text("\n".join(rows)+"\n")
        for name in ("film.mp4","timeline.wav"):
            (folder/name).write_bytes(b"fixture")
        self.seal()

    def seal(self):
        self.report["files"]={name:dict(bytes=(self.reel/name).stat().st_size,sha256=digest(self.reel/name))
                              for name in ("film.mp4","timeline.wav","frames.tsv")}
        write_json(self.reel/"report.json",self.report)

    def test_seek_and_launch(self):
        cmd=["jump",self.game.root,self.reel,"--frame","2"]
        result=json.loads(subprocess.check_output([ROOT/"auteur",*cmd],text=True,timeout=30))
        self.assertEqual((result["shot"],result["picture"],result["takeover_tick"]),(2,0,0))
        self.assertEqual(result["receipt"],digest(self.reel/"report.json"))
        record=self.reel.parent/"new.log"
        def play(n):
            args=[*cmd[:-1],str(n),"--play","--record",record]
            cli.execute(cli.parser().parse_args(list(map(str,args))))
        with patch.object(cli,"takeover") as takeover:
            play(3)
            self.assertEqual(takeover.call_args.args[1:],("smoke","all",1,record,"320x180",None,None))
            with self.assertRaisesRegex(ValueError,"Final picture"):
                play(4)
            self.assertEqual(takeover.call_count,1)

    def test_reject_stale_project_and_changed_movie(self):
        with patch.object(self.game,"run",side_effect=AssertionError("unexpected replay")):
            for n in (-1,5,True):
                with self.assertRaisesRegex(ValueError,"Choose reel frame"):
                    resolve(self.game,self.reel,n)
            for path,reason in ((self.game.root/"rules/main.ts","source"),(self.game.root/"takes/smoke.log","recording"),
                                (self.reel/"film.mp4","film.mp4"),(self.reel/"frames.tsv","frames.tsv")):
                data=path.read_bytes()
                path.write_bytes(data+b" ")
                with self.assertRaisesRegex(ValueError,reason):
                    resolve(self.game,self.reel,0)
                path.write_bytes(data)

    def test_frame_state_needs_replay(self):
        table=self.reel/"frames.tsv"
        table.write_text(table.read_text().replace(table.read_text().splitlines()[1].split("\t")[4],"f"*16))
        self.seal()
        with self.assertRaisesRegex(ValueError,"Replay differs"):
            resolve(self.game,self.reel,0)

    def test_pinned_comment(self):
        from .review import read_notes
        path=self.reel.parent/"comment.json"
        note=dict(kind="reel",format=1,frame=2,shot=2,picture=0,case="smoke",text="Hold this cut",
                  source=self.report["source"],engine=self.report["engine"],receipt=digest(self.reel/"report.json"))
        write_json(path,note)
        output=json.loads(subprocess.check_output([ROOT/"auteur","notes",self.game.root,path,"--reel",self.reel],
                                                  text=True,timeout=30))
        self.assertEqual((output["text"],output["takeover_tick"],output["shot"]),("Hold this cut",0,2))
        with self.assertRaisesRegex(ValueError,"--reel"):
            read_notes(self.game,path)
        with self.assertRaisesRegex(ValueError,"--against"):
            read_notes(self.game,path,reel=self.reel,against="old")
        for change in (dict(shot=1),dict(picture=1),dict(picture=False),dict(text=" "),dict(case="other"),
                       dict(receipt="wrong"),dict(text="a"*2001),dict(source="previous")):
            with self.subTest(change=change),self.assertRaises(ValueError):
                write_json(path,dict(note,**change))
                read_notes(self.game,path,reel=self.reel)
