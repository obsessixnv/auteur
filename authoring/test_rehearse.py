"""Public proposal API and isolation checks."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from . import evidence
from .project import ROOT, Project, create, inventory, read, write_json
from .rehearse import rehearse
from .templates import extension
from .trace import fingerprint


class Rehearsal(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.game = self.root/"game"
        create(self.game,"empty")
        (self.game/".auteur").mkdir()
        (self.game/".auteur/progress.save").write_bytes(b"progress")
        self.edit = dict(file="rules/main.ts",before="// One tick at 60 Hz.",after='w.report("won", 7);')
        self.out = self.root/"proposal game"
        self.path = self.root/"proposal.json"

    def propose(self,*edits):
        return dict(source=fingerprint(inventory(self.game)),edits=list(edits))

    def files(self):
        return {p.relative_to(self.game):p.read_bytes() for p in self.game.rglob("*") if p.is_file()}

    def call(self,action,*args,code=0,stdin=None):
        reply = subprocess.run([ROOT/"auteur",action,self.game,*args],input=stdin,text=True,
                               timeout=90,capture_output=True)
        self.assertEqual(reply.returncode,code,reply.stderr)
        return json.loads(reply.stdout)

    def test_trial(self):
        config = read(self.game/"auteur.json")
        case = config["cases"]["smoke"]
        for label in ("won","lost"):
            config["cases"][label]=dict(case,expect=label)
        write_json(self.game/"auteur.json",config)
        original = self.files()
        proposal = self.propose(self.edit)
        write_json(self.path,proposal)
        result = self.call("rehearse",self.path,"--out",self.out,code=1)
        self.assertEqual(result.pop("project"),str(self.out))
        self.assertEqual(read(self.out/".auteur/rehearsal.json"),result)
        self.assertEqual(read(self.out/".auteur/proposal.json"),proposal)
        self.assertEqual(result["failed"],["smoke","lost"])
        self.assertNotIn("next_test",result)
        self.assertEqual([r["verdict"] for r in result["cases"]],["regressed","repaired","still_failing"])
        self.assertEqual(result["cases"][1]["after"]["score"],7)
        self.assertEqual(result["changed_files"],[self.edit["file"]])
        self.assertFalse((self.out/".auteur/progress.save").exists())
        self.assertEqual(inventory(self.out/".auteur/versions/base/game"),inventory(self.game))
        def mcp(**args):
            req=dict(id=1,method="tools/call",params=dict(name="rehearse",arguments=args))
            return self.call("mcp",stdin=json.dumps(req)+"\n")["result"]
        self.assertTrue(mcp(proposal=proposal,out=str(self.root/"elsewhere"))["isError"])
        self.assertTrue(mcp(proposal=str(self.path))["isError"])
        self.assertEqual(json.loads(mcp(proposal=proposal)["content"][0]["text"]),result)
        self.assertEqual(self.files(),original)

    def test_reject(self):
        project = Project(self.game)
        original = self.files()
        for change in (dict(file="auteur.json"),dict(file="takes/smoke.log"),dict(file="rules/../rules/main.ts"),
                       dict(before=""),dict(before="unknown"),dict(before=" "),dict(before=self.edit["after"]),
                       dict(after=self.edit["before"]),dict(after=5),dict(extra=""),dict(after="x"*4097)):
            with self.subTest(change=list(change)), self.assertRaises(ValueError):
                rehearse(project,self.propose(dict(self.edit,**change)),out=self.out)
        for args in (dict(checks="absent"),dict(cases="nope"),dict(out=self.game/"new")):
            with self.assertRaises(ValueError):
                rehearse(project,self.propose(self.edit),**args)
        for proposal in (self.propose(),self.propose(self.edit,dict(self.edit,before="One tick")),
                         self.propose(*([self.edit]*9)),dict(self.propose(self.edit),source="stale")):
            with self.assertRaises(ValueError):
                rehearse(project,proposal,out=self.out)
        self.assertFalse(self.out.exists())
        self.assertEqual(self.files(),original)

    def test_failed_compilation(self):
        original = self.files()
        proposal = self.propose(dict(self.edit,after="w.nonexistent();"))
        result = rehearse(Project(self.game),proposal,out=self.out)
        self.assertFalse(result["passed"])
        self.assertEqual(result["cases"][0]["verdict"],"error")
        self.assertIn("nonexistent",result["cases"][0]["error"])
        self.assertFalse(self.out.exists())
        self.assertEqual(self.files(),original)

    def test_stable_replacements_against_original(self):
        (self.game/"play.keys").write_text("a red\ns blue\nd red\n")
        one = dict(self.edit,after="// main")
        two = dict(self.edit,before="main",after="different_name")
        report = rehearse(Project(self.game),self.propose(one,two),out=self.out)
        self.assertTrue(report["passed"])
        self.assertEqual(report["cases"][0]["verdict"],"stable")
        self.assertIn("// main",(self.out/one["file"]).read_text())
        self.assertEqual(report["next_test"]["controls"],["1:blue","1:red"])
        self.assertIn("challenge",report["next_test"]["suggestion"])

    def add_checks(self):
        def tool(event,case="smoke"):
            return dict(description=event,case=case,stage="scene",visit="last",
                        checks=[dict(event=event,min=1)])
        extension(self.game,"score","Check the outcome and interface","", tools={
            "win":tool("won"), "visible":tool("control"), "other":tool("won","short")})
        config = read(self.game/"auteur.json")
        config["extensions"]["score"]=1
        config["cases"]["short"]=dict(config["cases"]["smoke"],ticks=2)
        write_json(self.game/"auteur.json",config)

    def test_requirements_follow_the_recording(self):
        self.add_checks()
        manifest = self.game/"auteur.json"
        data = read(manifest)
        for key in ("smoke","short"):
            data["cases"][key]["checks"]={"score.visible":"Show the flag during "+key}
        write_json(manifest,data)
        original = self.files()
        proposal = self.propose(dict(self.edit,after='w.button("flag","OK",{x:5,y:5,width:90,height:30});'))
        with patch.object(evidence,"replay",wraps=evidence.replay) as runs:
            result = rehearse(Project(self.game),proposal,jobs=1)
        self.assertEqual(len(runs.call_args_list),4)
        self.assertTrue(result["passed"])
        self.assertEqual(result["checks"],[])
        self.assertEqual(result["untested"],[])
        for route in result["cases"]:
            self.assertEqual(route["verdict"],"repaired")
            self.assertEqual(route["before"]["result"],"unfinished")
            before, = route["before"]["required"]
            after, = route["after"]["required"]
            self.assertEqual(before["tool"],"score.visible")
            self.assertEqual(before["reason"],"Show the flag during "+route["case"])
            self.assertFalse(before["passed"])
            self.assertTrue(after["passed"])
            self.assertEqual(after["checks"][0]["observed"],data["cases"][route["case"]]["ticks"])
        req=dict(id=1,method="tools/call",params=dict(name="rehearse",arguments=dict(
                 proposal=proposal,cases="short",jobs=1)))
        response = self.call("mcp",stdin=json.dumps(req)+"\n")["result"]
        partial = json.loads(response["content"][0]["text"])
        self.assertEqual(partial["untested"],["smoke"])
        self.assertEqual(partial["cases"],result["cases"][1:])
        self.assertEqual(self.files(),original)

    def test_baseline_requirement_coverage(self):
        from .project import save, version
        from .trials import batch
        self.add_checks()
        manifest = self.game/"auteur.json"
        data = read(manifest)
        cases = data["cases"]
        cases["short"]["checks"] = {"score.visible":"Show the flag"}
        cases["shelved"] = dict(cases["short"])
        write_json(manifest,data)
        save(Project(self.game),"clean")

        # Only the tool's default case has changed length.
        cases["smoke"]["ticks"] += 1
        write_json(manifest,data)
        old, files = version(self.game,"clean")
        evidence.shared_case(old,files,Project(self.game),"short","clean")
        cases["smoke"]["ticks"] -= 1

        del cases["shelved"]
        del cases["short"]["checks"]
        write_json(manifest,data)
        candidate = Project(self.game)
        for pattern in ("*", "sh*", "smoke, shel*"):
            with self.assertRaisesRegex(ValueError,"Required baseline case shelved"):
                batch(candidate,pattern,jobs=1,baseline="clean")
        filtered = batch(candidate,"smoke",jobs=1,baseline="clean")
        self.assertTrue(filtered["passed"])
        self.assertEqual(filtered["untested"],["short","shelved"])

    def test_invalid_or_changed_requirements(self):
        from .project import save
        from .trials import batch
        self.add_checks()
        manifest = self.game/"auteur.json"
        data = read(manifest)
        for checks in [[],{"score.typo":"Display"}, {"score.visible":None},{"score.visible":" "},
                       {"score.visible":"x"*321}]:
            data["cases"]["smoke"]["checks"]=checks
            write_json(manifest,data)
            with self.assertRaises(ValueError):
                Project(self.game)
        data["cases"]["smoke"]["checks"]={"score.visible":"Show the flag"}
        write_json(manifest,data)
        save(Project(self.game),"clean")
        path = self.game/"extensions/score/extension.json"
        ext = read(path)
        ext["tools"]["visible"]["checks"][0]["min"]=0
        write_json(path,ext)
        with self.assertRaisesRegex(ValueError,"Required tool definition changed"):
            batch(Project(self.game),"smoke",baseline="clean")

    def test_share_only_matching_private_replays(self):
        self.add_checks()
        original = self.files()
        proposal = self.propose(dict(self.edit,after=(
            'w.report("won",7); w.button("flag","OK",{x:5,y:5,width:90,height:30});')))
        checks = "score.visible,score.other,score.win"
        with patch.object(evidence,"replay",wraps=evidence.replay) as runs:
            result = rehearse(Project(self.game),proposal,"smoke",checks,out=self.out)
        self.assertEqual([call.args[1] for call in runs.call_args_list],["smoke","smoke","short","short"])
        self.assertTrue(all(call.kwargs["details"] for call in runs.call_args_list))
        self.assertEqual([c["check"] for c in result["checks"]],checks.split(","))
        self.assertEqual(result["failed"],["smoke"])
        self.assertEqual([c["verdict"] for c in result["checks"]],["repaired"]*3)
        visible = result["checks"][0]
        self.assertEqual(visible["after"]["observations"][0]["pictures"],list(range(1,9)))
        self.assertFalse((self.out/".auteur/observations").exists())
        self.assertEqual(self.files(),original)

    def test_detail_error_does_not_invalidate_route(self):
        self.add_checks()
        replay = evidence.replay
        def fail_details(*args,**kwargs):
            if kwargs.get("details"):
                raise ValueError("unavailable detail")
            return replay(*args,**kwargs)
        proposal = self.propose(dict(self.edit,after="// untouched"))
        with patch.object(evidence,"replay",side_effect=fail_details):
            result = rehearse(Project(self.game),proposal,"smoke","score.win",out=self.out)
        self.assertEqual(result["cases"][0]["verdict"],"stable")
        self.assertEqual(result["failed"],["score.win"])
        self.assertEqual(result["checks"][0]["error"],"unavailable detail")
        self.assertFalse(self.out.exists())
