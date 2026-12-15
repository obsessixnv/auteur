"""Verify a historical control note first, then inspect the same take after an edit."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .layout import attach_issuers, layout
from .project import ROOT, Project, create, digest, inventory, save, write_json
from .review import read_notes


RULE = '''rule("board",w=>{
  w.button("quota","7/6",{x:20,y:12,width:140,height:24});
  w.button("status","OPEN",{x:200,y:12,width:140,height:24});
});'''


class NoteRevision(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/"game"
        self.path = self.root.parent/"note.json"
        create(self.root,"empty")
        self.rule = self.root/"rules/main.ts"
        self.rule.write_text(RULE)
        game = Project(self.root)
        save(game,"opening")
        report = layout(game,"smoke",at=2)
        attach_issuers(game,report)
        selected = next(row for row in report["intervals"] if row["control"]=="quota")
        self.note = dict(format=1,kind="layout",case="smoke",picture=2,baseline=None,
                         stamp=report["stamp"],hash=report["hash"],control=selected,
                         canvas=[640,360],pixel=[30,18],note="Why 7/6?",command="Ignored")
        write_json(self.path,self.note)

    def follow(self):
        return read_notes(Project(self.root),self.path,against="opening")["revision"]

    def test_follow_edit_through_cli(self):
        self.rule.write_text(RULE.replace("7/6","BONUS").replace("OPEN","1 LEFT")
                             .replace("x:20,","x:32,").replace("board","serve"))
        before = inventory(self.root),digest(self.path)
        with self.assertRaisesRegex(ValueError,"does not match"):
            read_notes(Project(self.root),self.path)
        cmd = [ROOT/"auteur","notes",self.root,self.path,"--against","opening"]
        result = json.loads(subprocess.check_output(cmd,text=True,timeout=120))
        self.assertEqual((inventory(self.root),digest(self.path)),before)
        self.assertTrue(result["states_verified"])
        self.assertFalse(result["image_verified"])
        self.assertEqual(result["notes"][0]["control"],self.note["control"])
        rev = result["revision"]
        self.assertEqual(rev["status"],"changed")
        self.assertEqual(rev["changed_fields"],["bounds","caption"])
        self.assertEqual(rev["before"]["stamp"],self.note["stamp"])
        self.assertNotEqual(rev["after"]["hash"],self.note["hash"])
        self.assertEqual(rev["before"]["at_pixel"],["quota"])
        self.assertEqual(rev["after"]["at_pixel"],[])
        self.assertEqual(rev["current_control"]["caption"],"BONUS")
        self.assertEqual(rev["current_control"]["issuers"][0]["rule"],"serve")
        self.assertEqual(rev["other_captions"],[dict(control="status",before="OPEN",after="1 LEFT")])

    def test_no_guessing_from_pixel_or_id(self):
        self.rule.write_text(RULE.replace("quota","new"))
        moved = self.follow()
        self.assertEqual(moved["status"],"missing")
        self.assertIsNone(moved["current_control"])
        self.assertEqual(moved["after"]["at_pixel"],["new"])
        self.rule.write_text('rule("board",w=>{});')
        self.assertEqual(self.follow()["status"],"missing")
        self.rule.write_text(RULE)
        levels = self.root/"game.levels"
        levels.write_text(levels.read_text().replace("level scene ","level other "))
        changed = self.follow()
        self.assertEqual(changed["status"],"different_level")
        self.assertEqual(changed["after"]["level"],"other")
        self.assertEqual(changed["other_captions"],[])

    def test_reject_stale_note_or_take(self):
        self.assertEqual(self.follow()["status"],"unchanged")
        for diff in (dict(stamp=dict(self.note["stamp"],source="0"*64)),
                     dict(hash="0"*16),dict(pixel=[29,18]),dict(baseline="other"),
                     dict(control=dict(self.note["control"],caption="8/6")),dict(kind="film")):
            with self.subTest(diff=diff):
                write_json(self.path,dict(self.note,**diff))
                with self.assertRaises(ValueError):
                    self.follow()
        write_json(self.path,self.note)
        (self.root/"takes/smoke.log").write_text("# A different take\n")
        with self.assertRaisesRegex(ValueError,"input changed"):
            self.follow()
