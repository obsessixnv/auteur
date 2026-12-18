"""Pin a scene, change one thing, and ask which authored object made the difference."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from .art_direction import art_direction, process
from .art_direction.brief import validate
from .art_direction.buffer import decode, minimum_density
from .art_direction.metrics import inclusion
from .cli import operate
from .project import ROOT, Project, create, digest, inventory, read, save, write_json


FIXTURE = ROOT/"scenes/composition"
SQUARE = (FIXTURE/"turn.world").read_text()


def brief():
    return read(FIXTURE/"turn.json")


class ArtSet:
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.game = self.root/"the quay"
        create(self.game, "empty")
        self.world = self.game/"scene.world"
        self.world.write_text(SQUARE)
        self.file = self.game/"art-direction.json"
        self.data = brief()
        self.shot = self.data["views"][0]
        self.limits = self.shot["checks"]["crate"]
        spec = read(self.game/"auteur.json")
        spec["cases"]["smoke"]["ticks"] = 6
        write_json(self.game/"auteur.json",spec)

    def report(self, **args):
        write_json(self.file,self.data)
        return operate(self.game,"art",case="smoke",**args)

    def panel(self, offset):
        art = self.game/"art"
        art.mkdir(exist_ok=True)
        for name in ("gable.gltf", "gable.recipe", "inks.png", "normal.png", "matte.png"):
            shutil.copyfile(ROOT/"scenes/look/stylised/models"/name,art/name)
        self.world.write_text(SQUARE.split("1.body")[0]+f"""1.body static
1.shape ball .001
1.collision off
1.position 2 0 -3.50
1.model art/gable.gltf
2.body static
2.shape ball .001
2.collision off
2.position 2 0 {offset}
2.model art/gable.gltf
world.complete
""")


class Art(ArtSet,unittest.TestCase):
    def test_occluded_landmark_identifies_the_blocker_and_saved_version(self):
        write_json(self.file,self.data)
        before = inventory(self.game)
        cmd = [ROOT/"auteur","art",self.game,"--case","smoke","--out",self.root/"study"]
        check = subprocess.run(cmd,capture_output=True,timeout=60)
        self.assertEqual(check.returncode,1,check.stderr)
        failed = json.loads(check.stdout)
        self.assertFalse(failed["passed"])
        self.assertEqual(failed["verified_states"],4)
        shot = failed["views"][0]
        self.assertEqual(shot["camera"]["target"]["line"],3)
        issue, = shot["subjects"]["crate"]["findings"]
        self.assertEqual(issue["reason"],"occluded")
        self.assertEqual(issue["surface"]["definition"],dict(file="scene.world",line=8,key="2.shape"))
        self.assertEqual(inventory(self.game),before)
        self.assertEqual(read(self.root/"study/report.json"),failed)
        self.assertTrue((self.root/"study/index.html").is_file())
        self.assertFalse(list((self.root/"study").glob("*.png")))
        save(Project(self.game),"before")
        self.world.write_text(SQUARE.replace("2.position -1 1 0","2.position -1 1 4"))
        passed = operate(self.game,"art",case="smoke",view="brief")
        self.assertTrue(passed["passed"])
        self.assertEqual(passed["views"][0]["subjects"]["crate"]["measured"]["visible_pct"],100)
        self.assertNotEqual(passed["stamp"]["source"],failed["stamp"]["source"])
        args = dict(case="smoke",baseline="before",view="brief")
        request = dict(id=1,jsonrpc="2.0",method="tools/call",params=dict(name="art",arguments=args))
        raw = subprocess.run([ROOT/"auteur","mcp",self.game],text=True,timeout=60,
                             input=json.dumps(request)+"\n",check=True,capture_output=True)
        result = json.loads(raw.stdout)["result"]
        self.assertFalse(result.get("isError"),result)
        prior = json.loads(result["content"][0]["text"])
        self.assertEqual(prior["stamp"],failed["stamp"])
        self.assertEqual(prior["views"][0]["subjects"]["crate"]["findings"],[issue])
        self.assertNotIn("brief",prior)

    def test_change_the_actual_uv_chart_and_remove_the_second_copy_to_repair_the_shot(self):
        import base64
        import struct
        self.panel(3.50)
        self.data["subjects"]["crate"]["ids"]="1:2"
        self.shot["checks"]["crate"] = dict(min_colour_texels=.5,min_normal_texels=.005,
                                           min_textured_pct=100,max_copies=1)
        item = self.report()["views"][0]["subjects"]["crate"]
        self.assertEqual(item["measured"]["copies"],2)
        self.assertEqual({row["id"] for row in item["repeated"]},{"1","2"})
        self.assertEqual({row["check"] for row in item["findings"]},
                         {"min_colour_texels","min_normal_texels","max_copies"})
        self.assertEqual(item["lowest_density"]["asset"],"art/gable.gltf")
        self.assertEqual(item["lowest_density"]["texels"],item["measured"]["colour_texels"])
        # The gable uses just a small triangle in the source atlas. Rechart the
        # six UV components without changing the lens, renderer or thresholds.
        self.panel(23.)
        path = self.game/"art/gable.gltf"
        asset = read(path)
        key = asset["buffers"][0]
        prefix, encoded = key["uri"].split(",",1)
        data = bytearray(base64.b64decode(encoded))
        for vertex,uv in enumerate(((0.,0.),(1.,0.),(.5,1.))):
            struct.pack_into("<ff",data,32*vertex+24,*uv)
        key["uri"] = prefix+","+base64.b64encode(data).decode("ascii")
        write_json(path,asset)
        item = self.report()["views"][0]["subjects"]["crate"]
        self.assertTrue(item["passed"],item["findings"])
        self.assertEqual(item["measured"]["copies"],1)
        self.assertEqual(item["repeated"],[])

    def test_missing_colour_cutaway_and_opaque_rectangles_do_not_forge_evidence(self):
        self.world.write_text(SQUARE.replace("2.position -1 1 0","2.position -1 1 4"))
        self.limits.update(min_edge_luma=0,min_colour_texels=0,max_bright_pct=100)
        item = self.report()["views"][0]["subjects"]["crate"]
        self.assertEqual(len(item["findings"]),3)
        self.assertTrue(all(f["reason"]=="no_measurement" for f in item["findings"]))
        self.shot["exclude"]=[[.3,.3,.7,.7]]
        item = self.report()["views"][0]["subjects"]["crate"]
        self.assertEqual(item["findings"][0]["reason"],"excluded")
        self.data["subjects"]["crate"]["ids"]="888,912:916"
        item = self.report()["views"][0]["subjects"]["crate"]
        self.assertEqual(item["findings"][0]["reason"],"no_drawn_owner")
        self.shot["exclude"]=[[0,0,.5,1],[.5,0,1,1]]
        failed = self.root/"failed"
        write_json(self.file,self.data)
        with self.assertRaisesRegex(ValueError,"removed every sample"):
            art_direction(Project(self.game),"smoke",out=failed)
        self.assertFalse(failed.exists())

    def test_an_explicit_tick_zero_export_is_local_and_inert(self):
        self.shot["tick"]=0
        self.shot["read"]="</script><script>window.injected=true</script>"
        write_json(self.file,self.data)
        folder = self.root/"study"
        with self.assertRaisesRegex(ValueError,"outside the project"):
            art_direction(Project(self.game),"smoke",out=self.game/"subdir")
        report = art_direction(Project(self.game),"smoke",out=folder)
        self.assertEqual(report["verified_states"],1)
        self.assertEqual(report["stamp"]["brief"],digest(self.file))
        html = (folder/"index.html").read_text()
        self.assertNotIn(self.shot["read"],html)
        self.assertIn(r"\u003c/script>",html)
        self.assertNotIn("/*DATA*/",html)
        with self.assertRaisesRegex(ValueError,"new folder"):
            art_direction(Project(self.game),"smoke",out=folder)

    def test_a_wrong_state_truncated_map_extra_bytes_or_mismatched_subject_are_rejected(self):
        write_json(self.file,self.data)
        game = Project(self.game)
        folder = self.root/"native"
        game.run("survey",["--pictures","3","--size","320x180","--subjects","1","--out",folder],
                 capture_output=True,timeout=60)
        hashes = [line.split()[1] for line in (folder/"states.log").read_text().splitlines()]
        spans = validate(self.data,6)
        rows,_ = process(game,self.data,spans,folder,hashes)
        self.assertFalse(rows[0]["passed"])
        raw = (folder/"tick_000003.survey").read_bytes()
        for corrupt in (raw[:20],raw[:-1],raw+b"x",b"X"+raw[1:],raw[:-32]+b"\xff"*32):
            with self.assertRaises(ValueError):
                decode(corrupt)
        for actual,trace in (([[(2,2)]],hashes),(spans,hashes[:-1]+["bogus"])):
            with self.assertRaisesRegex(ValueError,"diverged"):
                process(game,self.data,actual,folder,trace)
        self.shot["level"]="elsewhere"
        with self.assertRaisesRegex(ValueError,"Unexpected level"):
            process(game,self.data,spans,folder,hashes)


class Interpretation(unittest.TestCase):
    def test_density_is_a_directional_lower_bound_in_texels_per_delivery_pixel(self):
        self.assertEqual(minimum_density(1/16,0,0,1/256,128,64),.25)
        self.assertEqual(minimum_density(0,1/256,-1/16,0,128,64),.25)
        self.assertEqual(minimum_density(.5,.2,1.,.4,512,512),0)
        self.assertAlmostEqual(minimum_density(1e12,0,0,1e-8,512,512),512e-8)
        self.assertAlmostEqual(minimum_density(1,0,1,1,1,1),(5**.5-1)/2)

    def test_invalid_timing_ranges_budgets_and_contradictions_are_refused(self):
        for field,value in (("step",0),("step",2),("step",21),("format",True),("render","auto"),
                            ("step",1.0),("size",[8192,4096]),("size",[4096,2048]),
                            ("size",[1,0]),("views",[]),("unknown",2),("intent","  ")):
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):
                validate({**brief(),field:value},6)
        for key,value in (("tick",-1),("tick",7),("tick",True),("focus","nave"),
                          ("exclude",[[1,0,1,1]]),("exclude",[[0,0,1,.1]]*9)):
            data=brief()
            data["views"][0][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                validate(data,6)
        for key,value in (("max_copies",0),("max_copies",1.2),("min_samples",False),
                          ("max_area_pct",.25),("min_coverage",10),("max_dark_pct",101),
                          ("min_normal_texels",float("nan")),("centre",[0,.8,.5,.5])):
            data=brief()
            data["views"][0]["checks"]["crate"][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                validate(data,6)
        for ids in ("", "1:0", "7/9", str(1<<64), " ", "2:4,9,", "5,"*256+"5"):
            data=brief()
            data["subjects"]["crate"]["ids"]=ids
            with self.subTest(ids=ids),self.assertRaises(ValueError):
                validate(data,6)
        data=brief()
        data["views"]*=2
        with self.assertRaises(ValueError):
            validate(data,6)
        self.assertEqual(validate(brief(),6),[[(1,1)]])

    def test_the_final_partial_cell_uses_the_last_real_pixel(self):
        grid = dict(width=7,height=5,step=3,columns=3,rows=2)
        self.assertEqual(list(inclusion(grid,[[6/7,0,1,1]])),[1,1,0,1,1,0])
