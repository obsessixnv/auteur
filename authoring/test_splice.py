"""Splice two native input streams, preserving the original case and its guards."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .project import ROOT, Project, create, digest, inventory, read, write_json
from .splice import splice
from .templates import extension
from .trace import recorded


class Splice(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root=Path(work.name)/"two riders"
        self.out=root.parent/"edited take"
        create(root,"empty")
        (root/"play.keys").write_text("e grip\na lean\ns brace\nenter grip 2\n")
        world=root/"scene.world"
        world.write_text(world.read_text().replace("world.complete","value.together 0\nworld.complete"))
        (root/"rules/main.ts").write_text("""rule("ride",w=>{
  if(w.player(1).held("grip") && w.player(2).held("grip"))
    w.set("together",w.value("together")+1);
});""")
        (root/"takes/smoke.log").write_text(
            "0 1 +grip +lean=300\n1 2 +grip\n5 1 +lean=400\n6 2 -grip\n8 1 -grip -lean\n")
        (root/"takes/visitor.log").write_text(
            "0 1 +grip +lean=300\n1 2 +grip\n2 1 -grip +lean=-250\n2 2 -grip\n"
            "4 1 +brace\n5 1 -brace +lean=-500\n")
        check=dict(case="smoke",description="Hold together for five ticks",
                   checks=[dict(value="together",reduce="last",min=5)])
        extension(root,"ride","Riders","",tools={"grips":check})
        data=read(root/"auteur.json")
        data["extensions"]["ride"]=1
        views=root/"takes/smoke.views.json"
        write_json(views,dict(ticks=10,inputs=digest(root/"takes/smoke.log"),
                              actions=[dict(action="hold",ticks=10,picture=10,png="a"*64)]))
        data["cases"]["smoke"].update(ticks=10,checks={"ride.grips":"Keep both riders aboard"},
                                      observations=dict(file="takes/"+views.name,sha256=digest(views)))
        data["cases"]["visitor"]=dict(inputs="takes/visitor.log",ticks=7,expect="unfinished")
        write_json(root/"auteur.json",data)
        self.game=Project(root)

    def test_one_seat_restores_held_controls_and_preserves_checks(self):
        root=self.game.root
        files=inventory(root)
        args=dict(case="smoke",other="visitor",start=3,end=5,player="1")
        cmd=[ROOT/"auteur","splice",root,"--case","smoke","--other","visitor",
             "--start","3","--end","5","--player","1","--out",self.out]
        result=json.loads(subprocess.check_output(cmd,text=True,timeout=60))
        self.assertEqual(result["verified_ticks"],10)
        edit=result["edit"]
        # The donor differs at input 2, before the splice. Only pictures 0–2 match.
        expected=dict(other="visitor",other_inputs=files["takes/visitor.log"],player="1",
                      start=3,end=5,changed_ticks=3,changed_players=[1],matched_other_states=3,
                      first_changed_input=3,last_changed_input=5,resume_tick=6)
        self.assertEqual({k:edit[k] for k in expected},expected)
        revised=Project(self.out)
        name=result["other_case"]
        self.assertEqual(set(revised.cases)-set(self.game.cases),{name})
        self.assertEqual(revised.cases["smoke"],self.game.cases["smoke"])
        spec=revised.cases[name]
        self.assertNotIn("observations",spec)
        self.assertEqual(spec["checks"],self.game.cases["smoke"]["checks"])
        # Enter a held analogue action. The original rider changed lean at
        # tick 5 while absent, so resume at 400. Seat 2 must release at 6.
        take=revised.local(spec["inputs"])
        self.assertEqual(digest(take),result["alternate_inputs"])
        self.assertEqual(take.read_text(),
            "0 1 +grip=1\n0 1 +lean=300\n1 2 +grip=1\n3 1 -grip\n3 1 +lean=-250\n"
            "4 1 +brace=1\n5 1 -brace\n5 1 +lean=-500\n6 1 +grip=1\n6 1 +lean=400\n"
            "6 2 -grip\n8 1 -grip\n8 1 -lean\n")
        pair=result["comparison"]
        self.assertEqual(pair["first"],4)
        for side,passed,ticks in [("before",True,5),("after",False,2)]:
            self.assertEqual(pair[side]["passed"],passed)
            guard,=pair[side]["required"]
            self.assertEqual(guard["checks"][0]["observed"],ticks)

        calls=[dict(id=1,method="tools/list")]
        for i,params in enumerate([args,dict(args,out=str(self.out.parent/"forbidden"))],2):
            calls.append(dict(id=i,method="tools/call",params=dict(name="splice",arguments=params)))
        response=subprocess.check_output([ROOT/"auteur","mcp",root],text=True,timeout=60,
            input="".join(json.dumps(call)+"\n" for call in calls))
        listing,answer,rejected=[json.loads(line)["result"] for line in response.splitlines()]
        schema=next(tool["inputSchema"] for tool in listing["tools"] if tool["name"]=="splice")
        self.assertNotIn("out",schema["properties"])
        self.assertTrue(rejected["isError"])
        self.assertFalse((self.out.parent/"forbidden").exists())
        remote=json.loads(answer["content"][0]["text"])
        for field in ("edit","verified_ticks","original_inputs","alternate_inputs"):
            self.assertEqual(remote[field],result[field])
        self.assertEqual(remote["comparison"]["after"]["required"],pair["after"]["required"])
        self.assertEqual(inventory(root),files)

    def test_shorter_take_and_exact_control(self):
        row=splice(self.game,"smoke","visitor",out=self.out)
        edit=row["edit"]
        self.assertEqual((edit["player"],edit["start"],edit["end"],edit["resume_tick"]),("all",0,6,7))
        self.assertEqual((edit["changed_ticks"],edit["first_changed_input"],edit["last_changed_input"]),(5,2,6))
        self.assertEqual(edit["changed_players"],[1,2])
        self.assertEqual(edit["matched_other_states"],8)
        self.assertEqual(row["verified_ticks"],10)
        revised=Project(self.out)
        take=revised.local(revised.cases[row["other_case"]]["inputs"]).read_text()
        self.assertIn("2 2 -grip\n",take)
        self.assertTrue(take.endswith("7 1 +grip=1\n7 1 +lean=400\n8 1 -grip\n8 1 -lean\n"))
        same=splice(self.game,"smoke","visitor",end=1)
        self.assertEqual(same["edit"]["changed_ticks"],0)
        self.assertEqual(same["edit"]["changed_players"],[])
        self.assertIsNone(same["edit"]["first_changed_input"])
        self.assertIsNone(same["edit"]["last_changed_input"])
        self.assertIsNone(same["comparison"]["first"])
        self.assertEqual(same["comparison"]["different_states"],0)

    def test_exact_export_and_another_splice_in_the_same_interval(self):
        root=self.game.root
        data=read(root/"auteur.json")
        # Already in the exported format. review-takes refuses byte-identical logs.
        (root/"takes/short.log").write_text("0 1 +grip=1\n0 1 +lean=300\n1 2 +grip=1\n")
        data["cases"]["short"]=dict(inputs="takes/short.log",ticks=2,expect="unfinished")
        write_json(root/"auteur.json",data)
        first=splice(Project(root),"short","visitor",out=self.out)
        self.assertEqual(first["original_inputs"],first["alternate_inputs"])
        self.assertIsNone(first.get("review"))
        self.assertIsNone(first["edit"]["resume_tick"])

        # Reverse the pair in the exported project. Both default to ticks 0–1.
        another=root.parent/"another"
        second=splice(Project(self.out),"visitor","short",out=another)
        self.assertEqual(second["other_case"],first["other_case"]+"-2")
        final=Project(another)
        for report in (first,second):
            spec=final.cases[report["other_case"]]
            self.assertEqual(digest(final.local(spec["inputs"])),report["alternate_inputs"])

    def test_donor_controls_after_divergence_come_from_the_take(self):
        with recorded(self.game,"visitor"):
            pass
        # A trace and its adjacent checksum can agree while the actual input
        # differs. The shared prefix ends before this edited sample.
        cache=self.game.root/".auteur/observations"
        trace=cache/"visitor.tsv"
        meta=cache/"visitor.json"
        rows=trace.read_text().splitlines()
        fields=rows[6].split("\t")
        self.assertEqual(fields[0],"5")
        fields[rows[0].split("\t").index("raw")]="1:lean=-999"
        rows[6]="\t".join(fields)
        trace.write_text("\n".join(rows)+"\n")
        write_json(meta,dict(read(meta),sha256=digest(trace)))

        report=splice(self.game,"smoke","visitor",start=4,end=4,player="1",out=self.out)
        self.assertEqual(report["edit"]["matched_other_states"],3)
        revised=Project(self.out)
        take=revised.local(revised.cases[report["other_case"]]["inputs"]).read_text()
        self.assertIn("4 1 +brace=1\n4 1 -grip\n4 1 +lean=-250\n",take)
        self.assertNotIn("-999",take)

    def test_review_includes_late_input_even_if_state_never_changes(self):
        root=self.game.root
        data=read(root/"auteur.json")
        for key in ("smoke","visitor"):
            data["cases"][key]["ticks"]=130
        data["cases"]["smoke"].pop("observations")
        # A late tap with no effect falls outside a radius-100 review at picture 1.
        original=(root/"takes/smoke.log").read_text()
        (root/"takes/visitor.log").write_text(original+"120 1 +brace\n121 1 -brace\n")
        write_json(root/"auteur.json",data)
        report=splice(Project(root),"smoke","visitor",start=0,out=self.out)
        self.assertIsNone(report["comparison"]["first"])
        self.assertEqual(report["edit"]["first_changed_input"],120)
        args=report["review"].split()
        self.assertEqual(args[args.index("--at")+1],"121")

    def test_invalid_requests_never_export(self):
        root=self.game.root
        (root/"second.world").write_bytes((root/"scene.world").read_bytes())
        (root/"game.levels").write_text("levels 1\nlevel scene scene.world\nlevel second second.world\nlevels.complete\n")
        (root/"second.levels").write_text("levels 1\nlevel second second.world\nlevels.complete\n")
        data=read(root/"auteur.json")
        data["cases"]["elsewhere"]=dict(data["cases"]["visitor"],stage="second")
        write_json(root/"auteur.json",data)
        game=Project(root)
        for bad in [dict(other="smoke"),dict(other="elsewhere"),dict(start=-1),dict(end=7),
                    dict(start=True),dict(start=4,end=3),dict(player="0"),dict(player="5")]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                splice(game,"smoke",out=self.out,**({"other":"visitor"}|bad))
            self.assertFalse(self.out.exists())
