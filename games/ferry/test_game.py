"""A balance change, a bad forecast, a revised tip and two playable rescues."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CLI = HERE.parents[1]/"auteur"


class LastFerry(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def project(self,key,*options):
        dest = self.root/key
        subprocess.run([sys.executable,"-B",HERE/"make.py",dest,*options],check=True,timeout=150)
        return dest

    def cli(self,game,action,*args,status=0):
        proc = subprocess.run([CLI,action,game,*args],text=True,capture_output=True,timeout=240)
        self.assertEqual(proc.returncode,status,proc.stderr+proc.stdout[:900])
        return json.loads(proc.stdout)

    def test_six_crossings(self):
        game = self.project("last ferry")
        batch = self.cli(game,"batch","--jobs","2")
        cases = {r["case"]:r for r in batch["reports"]}
        self.assertEqual(len(cases),8)
        for key,score,safe,blocked in [
                ("west",425,4,0),("stairs",400,4,0),("east",300,3,1),("detour",300,3,2),
                ("trapped",100,1,0),("mistake",425,4,1),("pointer",400,4,0),("retry",400,4,0)]:
            report = cases[key]
            self.assertEqual(report["result"],"won" if safe==4 else "lost")
            self.assertEqual(report["score"],score)
            self.assertEqual(report["peaks"]["safe"],safe)
            self.assertEqual(report["peaks"]["blocked"],blocked)
            self.assertEqual(report["peaks"]["silent"],0)
        self.assertEqual(cases["trapped"]["peaks"]["turn"],3)
        self.assertEqual(cases["west"]["peaks"]["used_stairs"],0)
        self.assertIn("exit bay reset bay"," ".join(cases["retry"]["events"]))
        for key in ("shortcut","rescue","warning"):
            self.assertTrue(self.cli(game,"tool","tides."+key)["passed"])
        self.assertTrue(self.cli(game,"tool","tides.shortcut","--case","pointer")["passed"])
        self.assertFalse(self.cli(game,"tool","tides.shortcut","--case","west",status=1)["passed"])

    def test_earlier_tide(self):
        game = self.project("forecast","--draft")
        self.cli(game,"save","evening")
        world = game/"scene.world"
        world.write_text(world.read_text().replace("value.tide 4","value.tide 2"))
        report = self.cli(game,"overlay","tides.homes","--baseline","evening","--at","223")
        self.assertEqual((report["previous_result"],report["result"]),("won","lost"))
        self.assertEqual(report["current"]["states"]["ada"],"Cut off")
        self.assertEqual(report["before"]["states"]["ada"],"Open")
        for road in ["quay","flats","stairs"]:
            self.assertEqual(report["current"]["states"][road],"Open")
        first = report["first_difference"]
        self.assertEqual((first["stranded"],first["flats"],first["quay"]),(223,335,447))
        current = {r["picture"]:r for r in report["history"]["rows"]}
        prior = {r["picture"]:r for r in report["previous_history"]["rows"]}
        self.assertIn("Ada can wait",current[18]["panel"]["message"])
        site = current[18]["panel_sources"]["message"]
        self.assertEqual(site,dict(source_key="text:bay:warning",file="bay.strings",line=2))
        match = self.cli(game,"find","east FIRST. Ada")["matches"][0]
        self.assertEqual(match["key"],site["source_key"])
        self.assertEqual(match["definitions"][0]["text"],current[18]["panel"]["message"])
        self.assertIn("gong",current[447]["sounds"])
        self.assertEqual(prior[559]["states"],{"ada":"Following","flats":"Cut off"})
        miss = self.cli(game,"tool","tides.warning",status=1)
        self.assertEqual([r["passed"] for r in miss["checks"]],[False,True,True])
        self.assertEqual(miss["checks"][0]["pictures"],[335])
        source = self.cli(game,"source","sound:gong")["source"]
        proposal = self.root/"proposal.json"
        proposal.write_text(json.dumps(dict(source=source,edits=[
            dict(file="extensions/tides/tides.ts",before="if(turn===3) {",after="if(turn===tide-1) {"),
            dict(file="bay.strings",before="Go east first. Ada can wait.",after="Go west to Ada first.")])))
        trial = self.cli(game,"rehearse",proposal,"--cases","east,stairs",
                         "--checks","tides.warning,tides.shortcut",status=1)
        self.assertEqual(trial["failed"],["east"])
        self.assertEqual([r["verdict"] for r in trial["cases"]],["still_failing","stable"])
        self.assertEqual([r["verdict"] for r in trial["checks"]],["repaired","repaired"])
        self.assertEqual(trial["cases"][0]["presentation"],dict(dialogue_text=18,sounds=223))
        self.assertEqual(self.cli(game,"source","sound:gong")["source"],source)
        self.cli(game,"save","early")
        fixed = self.project("new forecast")
        for file in ("extensions/tides/tides.ts","bay.strings","auteur.json"):
            (game/file).write_bytes((fixed/file).read_bytes())
        updated = self.cli(game,"overlay","tides.homes","--baseline","early","--at","18")
        self.assertEqual(updated["first_difference"],{"panel":18,"warning":223,"sounds":223})
        self.assertIn("low ground",updated["current"]["panel"]["message"])
        self.assertEqual(updated["result"],"lost")
        alarm = self.cli(game,"tool","tides.warning")
        self.assertEqual(alarm["checks"][1]["pictures"],[223])
