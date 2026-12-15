"""Reel takeovers use native input ticks and exact matches for digital controls."""
from pathlib import Path
import tempfile
import unittest

from .handoff import handoff, hints, keyboard, opening_inputs
from .project import Project, create
from .reel import plan


class Handoff(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        create(self.root/"game","empty")
        self.game=Project(self.root/"game")
        self.keys=self.game.local("play.keys")
        self.keys.write_text("e grip\ne fire\nenter grip 2\npad_south grip 2\nw forward\nup forward 2\n")
        self.log=self.game.local("takes/smoke.log")

    def test_only_equivalent_bindings(self):
        with self.keys.open("a") as out:
            out.write("space fire\na left\nleft left\nq move=-30\nk mixed\nk extra 2\n"
                      "f pointer_down\nx text_0\ny pad\ny axis=50\n")
        players,hands=keyboard(self.keys)
        self.assertEqual(players,[1,2])
        self.assertEqual(hints(hands,"1:grip 1:fire 2:grip"),
                         [[1,"fire","E"],[1,"grip","E"],[2,"grip","ENTER"]])
        self.assertEqual(hints(hands,"1:fire 1:pointer_down 1:text_0=107"),[[1,"fire","SPACE"]])
        self.assertEqual(hints(hands,"1:left"),[[1,"left","A"]])
        for bad in ["1:grip","1:move=-30","1:forward=10","1:pad","1:mixed","0 0 0","1:text_0"]:
            self.assertEqual(hints(hands,bad),[])
        self.assertEqual(hints(hands,"1:grip 2:forward"),[[2,"forward","UP"]])

    def test_next_input_after_a_cut_including_the_final_picture(self):
        self.log.write_text("0 1 +forward\n2 1 -forward\n2 2 +grip\n4 2 -grip\n")
        hashes=self.root/"states"
        self.game.run("run",["--inputs",self.log,"--ticks","60","--hashes",hashes],
                      capture_output=True,text=True,timeout=30)
        states={int(n):h for n,h in (s.split() for s in hashes.read_text().splitlines())}
        shots=[dict(case="smoke",start=a,end=b) for a,b in [(2,4),(1,2),(2,2),(60,60)]]
        report=plan(self.game,shots,"320x180")
        table=self.root/"frames.tsv"
        rows=["frame\tcase\tpicture\tstate"]
        for n,t in enumerate([2,3,4,1,2,2,60]):
            rows.append(f"{n}\tsmoke\t{t}\t{states[t]}")
        table.write_text("\n".join(rows)+"\n")
        data=handoff(self.game,report,table)
        grip=[[2,"grip","ENTER"]]
        self.assertEqual(data,dict(players=[1,2],changes=[
            [0,grip],[2,[]],[3,[[1,"forward","W"]]],[4,grip],[6,[]]]))
        _,hands=keyboard(self.keys)
        self.assertEqual(opening_inputs(self.game,"smoke",{60:states[60]},hands),{})
        with self.assertRaisesRegex(ValueError,"differs at smoke picture 2"):
            opening_inputs(self.game,"smoke",{2:"wrong"},hands)
        table.write_text("\n".join(rows[:-2]+[rows[-2]+"x",rows[-1]])+"\n")
        with self.assertRaisesRegex(ValueError,"Conflicting states"):
            handoff(self.game,report,table)
