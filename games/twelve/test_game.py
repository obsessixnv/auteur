"""Generate and validate the story using only the public authoring interface."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"auteur"


class LineTwelve(unittest.TestCase):
    def test_combinations(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)/"Line Twelve"
            subprocess.run([sys.executable,"-B",HERE/"make.py",folder],check=True)
            out=Path(work)/"trials"
            def run(args,*extra,case="midnight",status=0):
                p=subprocess.run([CLI,"alternatives",folder,"--case",case,"--answers",args,*extra],
                                 capture_output=True,text=True,timeout=140)
                self.assertEqual(p.returncode,status,p.stderr+p.stdout[:900])
                return json.loads(p.stdout) if p.stdout else None
            report=run("9,10,11","--out",out)
            self.assertEqual(report,json.loads((out/"report.json").read_text()))
            rows=report["trials"]
            self.assertEqual([r["score"] for r in rows],[0,0,0,0,100,100,300,250])
            self.assertEqual(sum(r["control"] for r in rows),1)
            self.assertEqual((out/rows[6]["file"]).read_bytes(),(folder/"takes/midnight.log").read_bytes())
            self.assertEqual(rows[7]["first_state"],1870)
            self.assertEqual(rows[7]["first_cue"]["after"]["cue"],"solo")
            self.assertEqual(rows[7]["first_cue"]["after"]["picture"],1871)
            for args in ("0","9,9","9,8","12","1","1,2,3,4,5,6"):
                run(args,status=2)
            run("3",case="pointer",status=2)
            run("9","--out",folder/"bad",status=2)
            req=dict(jsonrpc="2.0",id=1,method="tools/call",
                     params=dict(name="alternatives",arguments=dict(case="midnight",answers="11")))
            p=subprocess.run([CLI,"mcp",folder],input=json.dumps(req)+"\n",check=True,capture_output=True,
                             text=True,timeout=100)
            result=json.loads(json.loads(p.stdout)["result"]["content"][0]["text"])
            self.assertEqual(result["trials"][1]["hash"],rows[7]["hash"])
            # Authored destinations agree but a new rule overrides the departure.
            rule=folder/"rules/main.ts"
            rule.write_text(rule.read_text().replace('const done=', 'if (!wire && w.value("line")===1) w.set("back",1);\n  const done='))
            divergent=run("9",status=1)
            self.assertEqual(divergent["trials"][0]["mismatch"]["ordinal"],10)
            self.assertTrue(divergent["trials"][1]["followed"])

    def test_choice_proposals(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            game=root/"Line Twelve"
            subprocess.run([sys.executable,"-B",HERE/"make.py",game],check=True)
            before={p.relative_to(game):p.read_bytes() for p in game.rglob("*") if p.is_file()}
            proposals=root/"proposals"
            subprocess.run([sys.executable,"-B",HERE/"choices.py",game,proposals],check=True)
            def witness(name,case,controls,tick,keep):
                out=root/name
                def run(*cmd):
                    return json.loads(subprocess.check_output([CLI,*cmd],text=True,timeout=120))
                report=run("challenge",game,controls,"--case",case,"--proposal",proposals/(name+".json"),
                           "--start",tick,"--end",tick,"--jobs","1","--out",out,"--keep",keep)
                self.assertEqual(report["differences"],[int(keep)])
                trial=run("compare",out/"game","earlier","--case","choice-"+keep)
                self.assertFalse(trial["after"]["passed"])
                return trial
            words=witness("words","empty","1:ok,1:down,1:up","110","1")
            self.assertEqual(words["different_states"],0)
            self.assertEqual(words["first_presentation"]["dialogue_text"]["picture"],221)
            ending=witness("ending","midnight","1:down,1:up,1:ok","1678","2")
            self.assertEqual(ending["first"],1701)
            self.assertEqual([ending[k]["score"] for k in ("before","after")],[100,225])
            self.assertEqual(before,{p.relative_to(game):p.read_bytes() for p in game.rglob("*") if p.is_file()})

    def test_midnight(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)/"Line Twelve"
            subprocess.run([sys.executable,"-B",HERE/"make.py",folder],check=True)
            def run(action,*args,status=0):
                p=subprocess.run([CLI,action,folder,*args],capture_output=True,text=True,timeout=140)
                self.assertEqual(p.returncode,status,p.stderr+p.stdout[:900])
                return json.loads(p.stdout)
            results={r["case"]:r for r in run("batch")["reports"]}
            self.assertEqual({k:r["score"] for k,r in results.items()},
                {"midnight":300,"empty":0,"stairs":100,"quiet":250,"return":300,"pointer":300})
            self.assertEqual(len([s for s in results["return"]["events"] if s.startswith("exit ")]),3)
            coverage=run("branches","--limit","100")
            self.assertEqual(coverage["covered"],21)
            self.assertEqual(coverage["unseen"],0)
            self.assertEqual(sum(r["answers"] for r in coverage["cases"]),51)
            partial=run("branches","--cases","midnight",status=1)
            self.assertGreater(partial["unseen"],0)
            arrival=run("tool","dispatch.arrival")
            self.assertTrue(arrival["passed"])
            self.assertEqual(arrival["checks"][0]["observed"],15)
            empty=run("tool","dispatch.arrival","--case","empty",status=1)
            self.assertEqual(empty["checks"][0]["observed"],0)
            self.assertTrue(run("tool","dispatch.duet")["passed"])
            self.assertFalse(run("tool","dispatch.duet","--case","pointer",status=1)["passed"])
            for key in results:
                self.assertTrue(run("tool","dispatch.readable","--case",key)["passed"])
            answers=run("trace","--event","answer","--case","midnight")
            self.assertEqual(answers["matches"],11)
            self.assertIn("horn",answers["pictures"][5]["panel"]["message"])
            self.assertEqual(answers["pictures"][7]["level"],"points")
            self.assertTrue(answers["pictures"][7]["answer"].startswith("wire:"))
            self.assertEqual([s["name"] for s in answers["pictures"][-1]["sounds"]],["-","chorus"])

            run("save","opening")
            words=folder/"wire.strings"
            words.write_text(words.read_text().replace("Sound the horn in its place.","Two high bells will sound instead."))
            diff=run("compare","opening","--case","midnight")
            self.assertEqual(diff["different_states"],0)
            change=diff["first_presentation"]["dialogue_text"]
            self.assertEqual(change["picture"],1021)
            self.assertIn("horn",change["before"]["message"])
            self.assertIn("bells",change["after"]["message"])
            # Changing a line outside the chosen path has no visible effect on this recording.
            words.write_text(words.read_text().replace("Two high bells will sound instead.","Sound the horn in its place.")
                             .replace("Two strokes","Three strokes"))
            unseen=run("compare","opening","--case","pointer")
            self.assertEqual(unseen["first_presentation"],{})


if __name__=="__main__":
    unittest.main()
