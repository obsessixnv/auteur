"""Headless tests for Slipstream, including a one-point Nitro balance edit."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"auteur"


class Slipstream(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)/"alpine cup"
        subprocess.run([sys.executable,"-B",HERE/"make.py",self.root],check=True,timeout=180)

    def cli(self,action,*args,status=0):
        proc=subprocess.run([CLI,action,self.root,*args],text=True,capture_output=True,timeout=240)
        self.assertEqual(proc.returncode,status,proc.stderr+proc.stdout[:900])
        return json.loads(proc.stdout)

    def test_race(self):
        batch=self.cli("batch","--jobs","2")
        cases={row["case"]:row for row in batch["reports"]}
        self.assertEqual(len(cases),8)
        for key,score,passes,tows,stalls,part,uses in [
                ("photo",101,3,1,0,4,1),("cool",104,2,1,0,5,2),
                ("record",109,2,1,0,4,2),("boil",99,1,1,2,4,1),
                ("tie",100,2,1,0,5,0),("pointer",101,3,1,0,4,1),
                ("retry",101,3,1,0,4,1),("rush",101,3,1,0,4,1)]:
            row=cases[key]
            self.assertEqual(row["score"],score,key)
            self.assertEqual(row["result"],"won" if score>100 else "lost",key)
            metrics=["sector","decision","passes","tows","stalls","fitted","uses"]
            self.assertEqual([row["peaks"][field] for field in metrics],
                             [9,10,passes,tows,stalls,part,uses],key)
            self.assertLessEqual(row["peaks"]["heat"],5)
            self.assertTrue(self.cli("tool","motor.readable","--case",key)["passed"])
        self.assertIn("checkpoint ready tick 325"," ".join(cases["photo"]["events"]))
        self.assertIn("exit pass reset pass"," ".join(cases["retry"]["events"]))
        self.assertTrue(self.cli("tool","motor.heat")["passed"])
        self.assertTrue(self.cli("tool","motor.photo")["passed"])
        for case,offset in [("pointer",0),("rush",513)]:
            aligned=self.cli("align","--case","photo","--other",case,"--event","value:decision",
                             "--values","sector,lead,speed,heat,played,lane,fitted,card0,card1,card2,card3")
            self.assertEqual(aligned["before"]["count"],10)
            self.assertTrue(aligned["same_observations"])
            self.assertEqual(aligned["max_tick_offset"],offset)

    def test_sound_timing(self):
        # Retry overtakes once before restarting, then three times on the final run.
        for case,passes in (("photo",3),("rush",3),("retry",4)):
            result=self.cli("tool","motor.sounds","--case",case)
            self.assertEqual([r["observed"] for r in result["checks"]],[1,passes])
        # Reading the stored flag uses the previous leg. Final score is unchanged.
        path=self.root/"extensions/motor/motor.ts"
        path.write_text(path.read_text().replace('slip?"whoosh"', 'w.value("drafted")?"whoosh"'))
        for case,picture in (("photo",325),("rush",154)):
            result=self.cli("tool","motor.sounds","--case",case,status=1)
            wind,chime=result["checks"]
            self.assertEqual(result["result"],"won")
            self.assertTrue(chime["passed"])
            self.assertEqual((wind["samples"],wind["observed"],wind["pictures"]),(1,0,[picture]))
        self.assertFalse(self.cli("tool","motor.photo",status=1)["passed"])

    def test_required_sound_checks(self):
        manifest=self.root/"auteur.json"
        game=json.loads(manifest.read_text())
        reasons={"photo":"Keep the wind on the Tow bonus.",
                 "rush":"Keep the same cue even when the cards come quickly."}
        for case,reason in reasons.items():
            game["cases"][case]["checks"]={"motor.sounds":reason}
        manifest.write_text(json.dumps(game,indent=2)+"\n")

        inspected=self.cli("inspect")["cases"]
        for case,reason in reasons.items():
            self.assertEqual(inspected[case]["checks"],{"motor.sounds":reason})

        def verify(row,picture=None):
            self.assertEqual((row["result"],row["score"]),("won",101))
            self.assertEqual(row["passed"],picture is None)
            required,=row["required"]
            self.assertEqual(required["tool"],"motor.sounds")
            self.assertEqual(required["reason"],reasons[row["case"]])
            self.assertEqual(required["passed"],row["passed"])
            wind,chime=required["checks"]
            self.assertTrue(chime["passed"])
            self.assertEqual(wind["passed"],row["passed"])
            self.assertEqual(wind["pictures"],[] if picture is None else [picture])

        partial=self.cli("batch","--cases","rush","--jobs","1")
        self.assertEqual(partial["untested"],["photo"])
        clean,=partial["reports"]
        verify(clean)

        path=self.root/"extensions/motor/motor.ts"
        original=path.read_text()
        proposal=self.root.parent/"edit.json"
        proposal.write_text(json.dumps(dict(source=partial["source"],edits=[dict(
            file="extensions/motor/motor.ts",before='slip?"whoosh"',after='w.value("drafted")?"whoosh"')])))
        preview=self.cli("rehearse",proposal,"--cases","photo,rush","--jobs","1",status=1)
        self.assertEqual(preview["failed"],["photo","rush"])
        self.assertEqual(preview["checks"],[])
        for route,picture in zip(preview["cases"],(325,154),strict=True):
            self.assertEqual(route["verdict"],"regressed")
            self.assertEqual(route["different_states"],0)
            verify(dict(route["after"],case=route["case"]),picture)
        self.assertEqual(path.read_text(),original)
        path.write_text(original.replace('slip?"whoosh"', 'w.value("drafted")?"whoosh"'))
        late=self.cli("check","--case","rush",status=1)
        verify(late,154)
        self.assertEqual(late["hash"],clean["hash"])

        # The pointer take repeats photo's moves, with no required sound check.
        batch=self.cli("batch","--cases","photo,rush,pointer","--jobs","1",status=1)
        self.assertEqual(batch["untested"],[])
        self.assertCountEqual(batch["failed"],["photo","rush"])
        rows={r["case"]:r for r in batch["reports"]}
        verify(rows["photo"],325)
        verify(rows["rush"],154)
        self.assertTrue(rows["pointer"]["passed"])
        path.write_text(original)
        verify(self.cli("check","--case","photo"))

    def test_nitro(self):
        self.cli("save","launch")
        name="extensions/motor/motor.ts"
        rule=self.root/name
        source=rule.read_text()
        self.assertEqual(source.count("const NITRO = 8;"),1)
        rule.write_text(source.replace("const NITRO = 8;","const NITRO = 7;"))
        report=self.cli("compare","launch","--case","photo")
        self.assertEqual(report["changed_files"],[name])
        self.assertEqual(report["before"]["score"],101)
        self.assertEqual(report["after"]["score"],100)
        self.assertEqual(report["after"]["result"],"lost")
        # The pit preview changes before the car actually uses the new card.
        self.assertEqual(report["first"],326)
        self.assertEqual(report["first_values"],{})
        def align(case):
            return self.cli("align","--case",case,"--baseline","launch","--event","value:decision",
                            "--values","lead,speed,sector,heat,played")
        change=align("photo")["changes"][0]
        self.assertEqual(change["ordinal"],8)
        self.assertEqual(change["before"]["picture"],645)
        self.assertEqual(change["changed"],["lead","speed"])
        self.assertEqual(change["before"]["values"]["speed"],"9")
        self.assertEqual(change["after"]["values"]["speed"],"8")
        self.assertFalse(self.cli("tool","motor.photo",status=1)["passed"])
        ice=align("cool")
        self.assertTrue(ice["same_observations"])
        self.assertEqual(ice["after"]["score"],104)
        fastest=align("record")
        self.assertEqual(fastest["before"]["score"],109)
        self.assertEqual(fastest["after"]["score"],107)
        self.assertEqual(fastest["after"]["result"],"won")


if __name__=="__main__":
    unittest.main()
