"""A new choice can distinguish two rules that pass the very same recording."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .challenge import choices
from .project import ROOT, inventory


class Challenge(unittest.TestCase):
    def test_isolation(self):
        actions=["1:up","1:down"]
        up,down=({k:1} for k in actions)
        samples=[up,up,{},up,down,{},up,up|down,{},{"1:up":2},{},down,{},up]
        def edits(start=0,end=13):
            return list(choices(samples,actions,start,end))
        self.assertEqual(edits(),[
            dict(start=0,duration=2,original="1:up",replacement="1:down"),
            dict(start=11,duration=1,original="1:down",replacement="1:up")])
        self.assertEqual(edits(1,10),[])
        self.assertEqual(edits(0,0),[])
        self.assertEqual(edits(11,11),edits()[1:])

    def test_one_choice(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)/"my game"
            def run(action,*args,status=0,stdin=None):
                proc=subprocess.run([ROOT/"auteur",action,folder,*args],input=stdin,text=True,
                                    capture_output=True,timeout=90)
                self.assertEqual(proc.returncode,status,proc.stderr)
                return proc.stdout
            run("new","--template","empty")
            (folder/"play.keys").write_text("a red\ns blue\nd amber\n")
            inputs=folder/"takes/smoke.log"
            inputs.write_text("4 1 +red\n6 1 -red\n")
            rule=folder/"rules/main.ts"
            rule.write_text("""rule("gate",w=>{
  if(w.player(1).held("amber"))w.button("hint","ONE",{x:5,y:5,width:160,height:25});
});""")
            run("save","base")
            rule.write_text(rule.read_text().replace("ONE","TWO"))
            before=inventory(folder)
            out=folder.parent/"proof"
            args=["1:red,1:blue,1:amber","--baseline","base","--case","smoke"]
            row=json.loads(run("challenge",*args,"--out",out,"--keep","2"))
            self.assertEqual(row["differences"],[2])
            self.assertEqual(row["candidates"],2)
            self.assertEqual(row["untested"],0)
            self.assertEqual(row["trials"][1]["presentation"]["layout"],5)
            self.assertEqual(json.loads((out/"report.json").read_text()),row)
            self.assertEqual((out/"trial-2.log").read_text(),"4 1 +amber=1\n6 1 -amber\n")
            pair=json.loads((out/"trial-2.json").read_text())
            self.assertEqual(pair["preceding_input"],"4 1 +amber=1")
            self.assertEqual(pair["first_presentation"]["layout"]["after"]["hint"]["caption"],"TWO")
            self.assertEqual(row["kept"]["case"],"choice-2")
            kept=out/"game"
            self.assertEqual((kept/"takes/smoke.log").read_bytes(),inputs.read_bytes())
            self.assertEqual((kept/"takes/choice-2.log").read_bytes(),(out/"trial-2.log").read_bytes())
            comparison=json.loads(subprocess.check_output([ROOT/"auteur","compare",kept,"earlier",
                                                          "--case","choice-2"],text=True,timeout=60))
            self.assertEqual(comparison["first_presentation"],pair["first_presentation"])
            self.assertEqual(comparison["different_states"],pair["different_states"])
            self.assertEqual(comparison["changed_files"],["rules/main.ts"])
            for side in ("before","after"):
                self.assertEqual(comparison[side]["hash"],pair[side]["hash"])
            run("challenge",*args,"--keep","1",status=2)
            missing=out.parent/"bad"
            run("challenge",*args,"--keep","3","--out",missing,status=2)
            self.assertFalse(missing.exists())
            query=dict(baseline="base",case="smoke",control=args[0],budget=1)
            req=dict(id=1,method="tools/call",params=dict(name="challenge",arguments=query))
            mcp=json.loads(run("mcp",stdin=json.dumps(req)+"\n"))
            first=json.loads(mcp["result"]["content"][0]["text"])
            self.assertEqual(first["differences"],[])
            self.assertEqual(first["untested"],1)
            self.assertEqual(first["trials"][0]["input_sha256"],row["trials"][0]["input_sha256"])
            for bad in ("1:red","1:red,2:red","1:red,1:green","1:red,1:red"):
                run("challenge",bad,"--baseline","base",status=2)
            run("challenge",*args,"--budget","33",status=2)
            run("challenge",*args,"--out",out,status=2)
            run("challenge",*args,"--out",folder/"out",status=2)
            self.assertEqual(inventory(folder),before)
            # A connected agent can try an edit directly without saving files.
            proposal=dict(source=row["source"],edits=[dict(file="rules/main.ts",before="TWO",after="ONE")])
            query["keep"]=1
            invalid=json.loads(run("mcp",stdin=json.dumps(req)+"\n"))
            self.assertTrue(invalid["result"]["isError"])
            query.pop("keep")
            query.pop("baseline")
            query.update(proposal=proposal,budget=2)
            mcp=json.loads(run("mcp",stdin=json.dumps(req)+"\n"))
            proposed=json.loads(mcp["result"]["content"][0]["text"])
            self.assertEqual(proposed["candidate"],row["previous"])
            self.assertEqual(proposed["differences"],[2])
            self.assertEqual(proposed["trials"][1]["after"],row["trials"][1]["before"])
            self.assertEqual(inventory(folder),before)
            path=out.parent/"edit.json"
            path.write_text(json.dumps(proposal))
            run("challenge",*args,"--proposal",path,status=2)
            run("challenge",args[0],status=2)
            rule.write_text(rule.read_text().replace("amber","red"))
            run("challenge",args[0],"--proposal",path,status=2)
            rejected=out.parent/"different"
            run("challenge",*args,"--out",rejected,status=2)
            self.assertFalse(rejected.exists())
            inputs.write_text("")
            run("challenge",*args,status=2)

    def test_substitute_one_press(self):
        from .cli import operate
        from .project import Project, create, read, version, write_json
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)/"my game"
            out = folder.parent/"new choice"
            create(folder,"empty")
            (folder/"play.keys").write_text("w forward\na left 2\nd right 2\n")
            take = folder/"takes/smoke.log"
            take.write_text("0 1 +forward\n1 2 +left\n6 2 -left\n7 1 -forward\n10 2 +left\n")
            (folder/"rules/main.ts").write_text("""rule("gate",w=>{
  if(w.player(2).held("right"))w.report("won",12);
});""")
            data = read(folder/"auteur.json")
            data["cases"]["smoke"]["require"] = ["never happened"]
            write_json(folder/"auteur.json",data)
            files = inventory(folder)
            args = dict(case="smoke",control="2:left",replacement="2:right",at=4)
            row = operate(folder,"substitute",**args)
            self.assertEqual(row["edit"],dict(start=1,duration=5,original="2:left",replacement="2:right"))
            pair = row["comparison"]
            self.assertEqual((pair["first"],pair["before"]["result"],pair["after"]["score"]),(2,"unfinished",12))
            self.assertFalse(pair["after"]["passed"])
            self.assertEqual(pair["after"]["missing"],["never happened"])
            cmd = [ROOT/"auteur","substitute",folder,"2:left","2:right","--case","smoke","--at","1","--out",out]
            result = json.loads(subprocess.check_output(cmd,text=True,timeout=60))
            self.assertEqual(result["edit"],row["edit"])
            self.assertEqual(result["verified_ticks"],60)
            self.assertEqual(read(out/".auteur/substitution.json"),result)
            old,_ = version(out,"base")
            self.assertEqual(inventory(old.root),inventory(out))
            self.assertEqual((out/"takes/smoke.log").read_bytes(),take.read_bytes())
            spec = Project(out).cases["instead-1"]
            self.assertEqual(spec["require"],["never happened"])
            self.assertEqual((out/spec["inputs"]).read_text(),
                             "0 1 +forward=1\n1 2 +right=1\n6 2 -right\n7 1 -forward\n10 2 +left=1\n")
            for bad in [dict(at=0),dict(at=6),dict(at=10),dict(at=60),dict(replacement="1:forward"),
                        dict(replacement="2:missing"),dict(replacement="2:left")]:
                with self.assertRaises(ValueError):
                    operate(folder,"substitute",**(args|bad))
            self.assertEqual(inventory(folder),files)
