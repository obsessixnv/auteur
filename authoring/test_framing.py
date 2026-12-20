"""Run the same visual checks through the local command, MCP and a native log."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from .cli import operate
from .project import ROOT, Project, create, digest, inventory, read, save, write_json


WORLD = """20.view 47
20.position -2 1 0
20.target 2 1 0
value.film 0
1.body static
1.shape ball .001
1.position 2 0 0
2.body static
2.shape ball .001
2.position 0 0 0
2.collision off
2.model art/gable.gltf
world.complete
"""


class Framing(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.game = self.root/"test road"
        create(self.game, "empty")
        self.world = self.game/"scene.world"
        self.world.write_text(WORLD)
        art = self.game/"art"
        art.mkdir(exist_ok=True)
        for name in ("gable.gltf", "gable.recipe", "inks.png", "normal.png", "matte.png"):
            shutil.copyfile(ROOT/"scenes/look/stylised/models"/name, art/name)
        spec = read(self.game/"auteur.json")
        spec["cases"]["smoke"]["ticks"] = 6
        write_json(self.game/"auteur.json", spec)

    def test_strict_limit_names_owner_and_mcp_sees_the_saved_scene(self):
        before = inventory(self.game)
        cmd = [ROOT/"auteur", "framing", self.game, "--case", "smoke", "--target", "body:1@0,1,0"]
        check = subprocess.run(cmd, capture_output=True, timeout=40)
        self.assertEqual(check.returncode, 1, check.stderr)
        failed = json.loads(check.stdout)
        self.assertFalse(failed["passed"])
        self.assertEqual(failed["blocked"], 7)
        self.assertEqual(failed["first"]["blocked"]["owner"], 2)
        source = failed["obstacles"][0]["authored"]
        self.assertEqual(source["fields"]["model"], dict(line=12, value="art/gable.gltf"))
        self.assertEqual(inventory(self.game), before)
        save(Project(self.game), "before")
        self.world.write_text(WORLD.replace("2.position 0 0 0", "2.position 20 0 0"))
        current = operate(self.game, "framing", case="smoke", target="body:1@0,1,0", only="2:2")
        self.assertTrue(current["passed"])
        self.assertEqual(current["blocked"], 0)
        args = dict(case="smoke", start=1, end=4, max_blocked=4, baseline="before", when_zero="film",
                    max_pitch_deg=0, max_turn_deg=0, max_blur_px=0, lens_height=900,
                    also="body:1@0,1,2.4")
        call = dict(id=1, jsonrpc="2.0", method="tools/call", params=dict(name="framing", arguments=args))
        raw = subprocess.run([ROOT/"auteur", "mcp", self.game], text=True, timeout=45,
                             input=json.dumps(call)+"\n", check=True, capture_output=True)
        result = json.loads(raw.stdout)["result"]
        self.assertFalse(result.get("isError"), result)
        report = json.loads(result["content"][0]["text"])
        self.assertEqual(report["stamp"], failed["stamp"])
        self.assertEqual((report["matched"], report["blocked"], report["passed"]), (4, 4, True))
        self.assertEqual(report["largest_turn"]["degrees"], 0)
        self.assertEqual(report["steepest_pitch"]["degrees"], 0)
        self.assertEqual((report["optics"]["samples"],report["optics"]["open"]), (4,0))
        self.assertTrue(report["primary_passed"])
        self.assertEqual(report["also"][0]["optics"]["samples"], 4)

    def test_multiple_subjects_match_independent_replays_and_fail_separately(self):
        opts = dict(case="smoke", start=1, end=4, max_step_mm=0, lens_height=900)
        # The first point sits between the eye and the gable. The second
        # is beyond it, and the third is above the field of view.
        targets = ["body:1@-3,1,0", "body:1@0,1,0", "body:1@0,8,2"]
        report = operate(self.game, "framing", target=targets[0], also="  ".join(targets[1:]), **opts)
        self.assertFalse(report["passed"])
        self.assertTrue(report["primary_passed"])
        self.assertEqual(report["frames"], 4)
        blocked, outside = report["also"]
        self.assertEqual([x["target"] for x in report["also"]], targets[1:])
        self.assertEqual((blocked["blocked"], blocked["first"]["blocked"]["owner"]), (4, 2))
        self.assertEqual((outside["outside"], outside["optics"]["samples"]), (4, 0))
        for item in report["also"]:
            solo = operate(self.game, "framing", target=item["target"], **opts)
            self.assertEqual(item, {k: solo[k] for k in item})
        ok = operate(self.game, "framing", target=targets[0], also=targets[1], max_blocked=4, **opts)
        self.assertTrue(ok["passed"] and ok["also"][0]["passed"])
        # A visible target has no usable occlusion evidence when the only
        # mesh in the world is its own. Another subject cannot lend it coverage.
        empty = operate(self.game, "framing", target=targets[0], also="body:2@0,1,0", **opts)
        self.assertTrue(empty["primary_passed"])
        self.assertFalse(empty["passed"] or empty["also"][0]["coverage"])
        for extra in ("", " ", "body:1 "*6):
            with self.assertRaisesRegex(ValueError, "additional subjects"):
                operate(self.game, "framing", target=targets[0], also=extra, **opts)

    def test_strict_grid_detects_a_missing_margin_even_with_a_clear_centre(self):
        # Shift the target laterally. The centre stays clear while the
        # outer three samples cross the right edge of the frame.
        opts = dict(case="smoke", only="2:2", start=2, end=3)
        ok = operate(self.game, "framing", target="body:1@-3,1,0", min_clear_rays=15, **opts)
        self.assertTrue(ok["passed"])
        self.assertEqual(ok["clearance"]["worst"]["clear"], 15)
        self.assertEqual(ok["clearance"]["under"], 0)
        opts["target"] = "body:1@-3,1,.6"
        loose = operate(self.game, "framing", **opts)
        self.assertTrue(loose["passed"])
        self.assertEqual(loose["hits"], 0)
        self.assertNotIn("clearance", loose)
        edge = operate(self.game, "framing", min_clear_rays=15, **opts)
        self.assertFalse(edge["passed"])
        self.assertEqual((edge["blocked"], edge["outside"]), (0, 0))
        self.assertEqual(edge["clearance"]["under"], 2)
        worst = edge["clearance"]["worst"]
        self.assertEqual((worst["tick"], worst["hits"]), (2, 0))
        self.assertEqual(worst["clear"] + worst["outside"], 15)
        self.assertEqual(worst["outside"], 3)
        self.assertEqual(edge["first"]["clearance"], worst)
        self.assertTrue(operate(self.game, "framing", min_clear_rays=worst["clear"], **opts)["passed"])
        for n in (0, 16):
            with self.assertRaisesRegex(ValueError, "clear rays"):
                operate(self.game, "framing", min_clear_rays=n, **opts)

    def test_secondary_grid_rejects_occlusion_even_when_blocked_centres_are_allowed(self):
        opts = dict(case="smoke", target="body:1@-3,1,0", also="body:1@0,1,0",
                    max_blocked=7, min_clear_rays=15)
        result = operate(self.game, "framing", **opts)
        self.assertTrue(result["primary_passed"])
        self.assertFalse(result["passed"])
        other, = result["also"]
        self.assertEqual(other["clearance"]["under"], 7)
        worst = other["clearance"]["worst"]
        self.assertEqual(worst["outside"], 0)
        self.assertGreater(worst["hits"], 0)
        self.assertEqual(worst["hits"] + worst["clear"], 15)
        call = dict(id=1, jsonrpc="2.0", method="tools/call", params=dict(name="framing", arguments=opts))
        proc = subprocess.run([ROOT/"auteur", "mcp", self.game], text=True, timeout=45,
                              input=json.dumps(call)+"\n", check=True, capture_output=True)
        reply = json.loads(proc.stdout)["result"]
        self.assertFalse(reply.get("isError"), reply)
        report = json.loads(reply["content"][0]["text"])
        self.assertFalse(report["passed"])
        self.assertEqual(report["also"][0]["clearance"], other["clearance"])

    def test_moving_pivot_clears_a_weighted_obstruction(self):
        ribbon = ROOT/"scenes/pennant"
        for name in ("ribbon.gltf", "ribbon.recipe"):
            shutil.copyfile(ribbon/name, self.game/"art"/name)
        source = (ribbon/"ribbon.world").read_text().replace("ribbon.gltf", "art/ribbon.gltf")
        self.world.write_text(source.replace("world.complete", """1.body static
1.shape ball .001
1.position 0 0 -1
1.collision off
world.complete"""))
        (self.game/"rules"/"main.ts").write_text("""
        rule("lift", w => {
            if (w.tick === 2) w.body(11)!.place(1, 1.6, 0)
        })
        """)
        summary = operate(self.game, "framing", case="smoke", only="10:10",
                          target="body:1", also="body:11", max_blocked=3)
        self.assertTrue(summary["primary_passed"])
        self.assertEqual((summary["frames"], summary["blocked"]), (7, 3))
        obstruction = summary["obstacles"][0]
        self.assertEqual(obstruction["owner"], 10)
        self.assertEqual(obstruction["authored"]["fields"]["deform"],
                         dict(line=5, value="art/ribbon.gltf 11"))
        self.assertFalse(summary["also"][0]["coverage"])
        self.assertFalse(summary["passed"])

    def test_blur_even_when_the_aim_and_every_ray_are_correct(self):
        self.world.write_text("world.focus rack iris\nvalue.rack 4\nvalue.iris 48\n"+WORLD)
        (self.game/"rules"/"main.ts").write_text("""
        rule("portrait",w=>{
            const t=w.tick+1
            w.set("rack",t===3?1.2:4)
            w.set("film",t===3?1:0)
            w.set("iris",t>4?0:48)
        })
        """)
        q = dict(case="smoke",reach_mm=500,max_blur_px=1,target="body:1@0,1,0")
        report = operate(self.game, "framing", **q)
        self.assertFalse(report["passed"])
        self.assertEqual((report["blocked"], report["outside"]), (0,0))
        optical = report["optics"]
        self.assertEqual((optical["samples"], optical["over"], optical["open"]), (7,1,5))
        self.assertEqual(optical["height_px"],1080)
        self.assertEqual(report["first"]["blur"],optical["worst"])
        self.assertEqual(optical["worst"]["tick"],3)
        self.assertEqual(optical["worst"]["depth_m"],4)
        self.assertGreater(optical["worst"]["blur_px"],8)
        clear = operate(self.game, "framing", **q, lens_height=720, when_zero="film")
        self.assertTrue(clear["passed"])
        self.assertEqual((clear["optics"]["samples"],clear["optics"]["open"]), (6,4))
        self.assertEqual(clear["optics"]["worst"]["blur_px"],0)
        for key, bound in (("lens_height",0),("lens_height",16385),("max_blur_px",23),("max_blur_px",-1)):
            with self.assertRaisesRegex(ValueError,"pixels"):
                operate(self.game, "framing", case="smoke", **{key:bound})

    def test_pitch_and_turn_find_a_bad_angle_even_when_the_eye_stays_still(self):
        (self.game/"rules"/"main.ts").write_text("""
        rule("cut",w=>{
            const t=w.tick+1
            w.view(20)!.look({x:-2,y:1,z:0},{x:-2,y:t<3?-2:3,z:0})
            w.set("film",t===3?1:0)
        })
        """)
        # Every target is straight ahead of the lens and clear of the gable.
        q = dict(case="smoke", reach_mm=500, max_step_mm=0)
        fail = operate(self.game, "framing", **q, max_pitch_deg=89, max_turn_deg=90)
        self.assertFalse(fail["passed"])
        self.assertEqual((fail["blocked"], fail["outside"], fail["over_pitch"], fail["over_turn"]),
                         (0, 0, 6, 1))
        self.assertEqual(fail["first"]["pitch"]["tick"], 1)
        self.assertEqual(fail["steepest_pitch"]["degrees"], -90)
        self.assertEqual(fail["first"]["turn"]["tick"], 3)
        self.assertEqual(fail["largest_turn"]["degrees"], 180)
        self.assertEqual(fail["largest_step"]["millimetres"], 0)
        active = operate(self.game, "framing", **q, max_pitch_deg=90, max_turn_deg=90, when_zero="film")
        self.assertTrue(active["passed"])
        self.assertEqual(active["largest_turn"]["degrees"], 90)
        self.assertEqual(active["skipped"], 1)
        single = dict(case="smoke", start=1, end=1)
        with self.assertRaisesRegex(ValueError, "adjacent views"):
            operate(self.game, "framing", **single, max_turn_deg=180)
        for key, bound in (("max_turn_deg", 181), ("max_pitch_deg", 91), ("max_pitch_deg", -1)):
            with self.assertRaisesRegex(ValueError, "degrees"):
                operate(self.game, "framing", **single, **{key:bound})

    def test_coverage_outside_frame_and_changed_reference(self):
        data = read(self.game/"auteur.json")
        data["cases"]["smoke"]["stage"] = "scene"
        write_json(self.game/"auteur.json", data)
        (self.game/"scene.levels").write_bytes((self.game/"game.levels").read_bytes())
        q = dict(case="smoke", start=1, end=3)
        missing = operate(self.game, "framing", **q, only="90:99")
        self.assertFalse(missing["passed"] or missing["coverage"])
        lost = operate(self.game, "framing", **q, target="body:1@0,100,0")
        self.assertEqual((lost["outside"], lost["passed"]), (3, False))
        found = operate(self.game, "framing", **q, reach_mm=1000, max_step_mm=0)
        self.assertTrue(found["passed"])
        folder = self.game/".auteur"/"observations"
        table, meta = folder/"smoke.tsv", folder/"smoke.json"
        lines = table.read_text().splitlines()
        field = lines[0].split("\t").index("hash")
        row = lines[3].split("\t")
        row[field] = "0123456789abcdef"
        lines[3] = "\t".join(row)
        table.write_text("\n".join(lines)+"\n")
        write_json(meta, dict(read(meta), sha256=digest(table)))
        with self.assertRaisesRegex(ValueError, "diverged at tick 2"):
            operate(self.game, "framing", **q)
        row = lines[2].split("\t")
        # A camera edit alone leaves the state hash intact.
        original = lines[2]
        row[lines[0].split("\t").index("view")] = "20 -2 1 0 2 1 0 83"
        table.write_text(table.read_text().replace(original, "\t".join(row)))
        write_json(meta, dict(read(meta), sha256=digest(table)))
        with self.assertRaisesRegex(ValueError, "camera diverged at tick 1"):
            operate(self.game, "framing", **q)

    def test_long_form_recording_requires_all_hashes_including_skipped_ticks(self):
        code = 'rule("titles",w=>w.set("film", w.tick<3 ? 1 : 0));\n'
        (self.game/"rules"/"main.ts").write_text(code)
        game = Project(self.game)
        recording = self.root/"take.log"
        recording.write_text("# played with Auteur: 6 ticks\n")
        hashes = self.root/"states"
        game.run("run", ["--ticks", "6", "--hashes", hashes], capture_output=True, timeout=35)
        cmd = [ROOT/"auteur", "framing", self.game, "--recording", recording, "--hashes", hashes,
               "--when-zero", "film", "--max-blocked", "4", "--max-pitch-deg", "0", "--max-turn-deg", "0"]
        report = subprocess.run(cmd, check=True, capture_output=True, timeout=35)
        d = json.loads(report.stdout)
        self.assertEqual((d["matched"], d["frames"], d["skipped"], d["blocked"]), (7, 4, 3, 4))
        window = cmd + ["--start","3","--end","5","--max-blur-px","0","--also","body:1@0,1,2.4"]
        limited = subprocess.run(window, check=True, capture_output=True, timeout=35)
        d = json.loads(limited.stdout)
        self.assertEqual((d["start"],d["end"],d["matched"],d["frames"],d["skipped"]),(3,5,7,2,5))
        self.assertEqual(d["optics"]["samples"],2)
        self.assertEqual(d["also"][0]["optics"]["samples"], 2)
        self.assertEqual(d["first"]["blocked"]["tick"],4)
        grid = subprocess.run(window + ["--min-clear-rays", "15"], capture_output=True, timeout=35)
        self.assertEqual(grid.returncode, 1, grid.stderr)
        strict = json.loads(grid.stdout)
        self.assertFalse(strict["passed"])
        self.assertEqual(strict["matched"], 7)
        self.assertEqual(strict["clearance"]["under"], 2)
        self.assertEqual(strict["first"]["clearance"]["tick"], 4)
        invalid = subprocess.run(cmd+["--start","5","--end","3"], capture_output=True,timeout=35)
        self.assertNotEqual(invalid.returncode,0)
        self.assertIn(b"interval exceeds the recording",invalid.stderr)
        lines = hashes.read_text().splitlines()
        original = lines.copy()
        lines[6] = "6 0000000000000000"
        hashes.write_text("\n".join(lines)+"\n")
        tail = subprocess.run(window, capture_output=True, timeout=35)
        self.assertNotEqual(tail.returncode,0)
        self.assertIn(b"diverged at tick 6",tail.stderr)
        lines = original
        lines[1] = "1 0000000000000000"
        hashes.write_text("\n".join(lines)+"\n")
        bad = subprocess.run(cmd, capture_output=True, timeout=35)
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn(b"diverged at tick 1", bad.stderr)
        head = subprocess.run(window, capture_output=True, timeout=35)
        self.assertNotEqual(head.returncode,0)
        self.assertIn(b"diverged at tick 1",head.stderr)
