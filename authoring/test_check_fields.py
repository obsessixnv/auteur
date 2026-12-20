"""A summary may omit private poses but must reproduce every requested check."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from . import evidence
from .project import Project, create, read, write_json
from .templates import extension


class CheckFields(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)
        root = self.work/"game"
        create(root,"empty")
        world = root/"scene.world"
        world.write_text("value.stroke 0\nvalue.turn 0\nvalue.closed 0\nvalue.private 17\n" +
                         "".join(f"value.bar_{i} {i}\n" for i in range(24)) + world.read_text())
        (root/"rules/main.ts").write_text("""rule("count",w=>{
  w.button("narrow","Use the brass key",{x:10,y:15,width:32,height:20})
  if (w.tick===1 || w.tick===5) {
    w.set("turn",w.value("turn")+1)
    w.set("stroke",w.value("stroke")+2)
  }
  if (w.tick===6) w.set("closed",1)
})""")
        cfg = read(root/"auteur.json")
        cfg["extensions"] = dict(door=1)
        cfg["cases"]["smoke"].update(
            ticks=8, expect="closed", outcomes=["closed"],
            measure=[f"bar_{i}" for i in range(23)]+["closed"],
            checks={"door.lock":"Observe both turns"})
        write_json(root/"auteur.json",cfg)
        checks = [dict(value="bar_23",reduce="last",min=23),
                  dict(event="value:stroke",on_increase="turn"),
                  dict(event="clipped:narrow",min=2)]
        tool = dict(description="Both turns move the bolt",case="smoke",checks=checks,
                    stage="scene",visit="last")
        extension(root,"door","Door","",tools=dict(lock=tool))
        self.game = Project(root)

    def test_projection_preserves_implicit_values_samples_and_failure(self):
        game = self.game
        for passed in (True,False):
            if not passed:
                game.required["smoke"]["door.lock"]["checks"][0]["min"] = 24
            samples = []
            for short in (False,True):
                work = self.work/f"trial-{passed}-{short}"
                work.mkdir()
                report, hashes, cues = evidence.replay(game,"smoke",work,for_delivery=short)
                report.pop("seconds")
                self.assertEqual(report["passed"],passed,report)
                self.assertEqual(report["required"][0]["checks"][1]["observed"],2)
                samples.append((report,hashes,cues))
                trace = (work/"trace").read_text()
                self.assertEqual("bodies" in trace.splitlines()[0],not short)
                self.assertEqual("private=17" in trace,not short)
                for key in ("turn=2","stroke=4","bar_23=23"):
                    self.assertIn(key,trace)
            self.assertEqual(*samples)
            direct = evidence.check(game,"smoke")
            direct.pop("seconds")
            self.assertEqual(direct,report)

    def test_limit_and_spatial_fallback(self):
        names = [f"field{i}" for i in range(64)]
        self.assertEqual(evidence.check_fields({"measure":names},[]),",".join(names))
        self.assertIsNone(evidence.check_fields({"measure":names+["another"]},[]))
        for check in [dict(covered=3),dict(event="overlap:label"),dict(body=1,delta="y"),
                      dict(event="future"),dict(value="a,b")]:
            self.assertIsNone(evidence.check_fields({},[{"checks":[check]}]),check)
        self.assertEqual(evidence.check_fields({},[{"checks":[dict(event="contact:1:2")]}]),"-")

    def test_fallback_keeps_the_required_interface_and_rejects_partial_traces(self):
        original = self.game.run
        def reject(action,args,*rest,**kwargs):
            if "--watch" in args:
                if partial:
                    Path(args[args.index("--trace")+1]).write_text("interrupted")
                raise subprocess.CalledProcessError(1,args,stderr=(
                    "eng: use --watch alone or with --details events and omit --physics\n"))
            self.assertIn("interface",args)
            return original(action,args,*rest,**kwargs)
        for partial in (False,True):
            with patch.object(self.game,"run",side_effect=reject) as run:
                if partial:
                    with self.assertRaises(subprocess.CalledProcessError):
                        evidence.check(self.game,"smoke")
                    self.assertEqual(run.call_count,1)
                else:
                    self.assertTrue(evidence.check(self.game,"smoke")["passed"])
                    self.assertEqual(run.call_count,2)
