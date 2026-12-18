"""A fresh native checkpoint after additive edits, and evidence that must block one."""
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from . import reearn as replay, upgrade
from .checkpoint import run_slot
from .delivery import build, shipped
from .project import Project, ROOT, create, digest, inventory, read, save


class Reearn(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        source = self.root/"current game"
        self.out = self.root/"new player"
        create(source,"empty")
        self.levels = source/"game.levels"
        self.levels.write_text("""levels 1
level road scene.world
level port port.world
carry cargo
checkpoint road stamp
exit road sail port
checkpoint port stamp
levels.complete
""")
        self.worlds = [source/"scene.world",source/"port.world"]
        for n,world in enumerate(self.worlds):
            world.write_text(f"""1.view 48
1.position 0 4 8
1.target 0 0 0
2.body dynamic
2.position 0 1 0
2.shape ball 0.3
value.stage {n}
value.cargo 0
value.reserve 0
value.stamp 0
value.sail 0
world.complete
""")
        self.rules = source/"rules/main.ts"
        self.rules.write_text('''rule("main",w=>{
  if (!w.value("stage")) {
    if (w.tick===0) { w.set("stamp",1); w.set("cargo",7); }
    if (w.tick===1) w.set("sail",1);
  } else {
    if (w.tick<3) w.report("playing",15);
    if (w.tick===1) w.set("stamp",1);
    if (w.tick===3 && w.player(1).held("go")) w.report("won",w.value("cargo"));
  }
});
''')
        self.take = self.root/"take.log"
        self.take.write_text("0 1 +go +private_word\n1 2 +grip=-2\n3 2 -grip\n")
        self.game = Project(source)
        save(self.game,"old")
        self.slot = source/".auteur/progress.save"
        run_slot(self.game,self.root,"prefix",4,self.take,self.slot)
        self.raw = self.slot.read_bytes()
        self.assertIn(b"event checkpoint stamp",self.raw)

    def cli(self,*args,code=0,command="reearn-save"):
        proc = subprocess.run([ROOT/"auteur",command,self.game.root,self.slot,*args],
                              capture_output=True,text=True,timeout=100)
        self.assertEqual(proc.returncode,code,proc.stdout+proc.stderr)
        self.assertNotIn("private_word",proc.stdout+proc.stderr)
        return proc.stderr if code==2 else json.loads(proc.stdout)

    def additions(self):
        for path in self.worlds:
            path.write_text("3.body static\n3.position 9 9 9\n3.shape ball .2\n3.collision off\n"
                            "value.new_flag 0\n"+path.read_text())
        self.rules.write_text(self.rules.read_text().replace('if (w.tick<3)', 'w.set("new_flag",1); if (w.tick<3)'))

    def test_strict_check_still_refuses_and_new_game_can_continue(self):
        self.additions()
        files = inventory(self.game.root,skip=())
        args = ["--baseline","old"]
        strict = self.cli(*args,"--out",self.out,code=1,command="upgrade-save")
        self.assertFalse(strict["passed"])
        self.assertFalse(self.out.exists())
        preview = self.cli(*args)
        self.assertTrue(preview["passed"],preview)
        self.assertEqual(preview["first"]["picture"],0)
        self.assertIsNone(preview["difference"])
        self.assertEqual(preview["prior_value_samples"],25)
        self.assertEqual(preview["prior_events"],3)
        self.assertEqual(preview["checkpoint"]["added_names"],["new_flag"])
        self.assertEqual(preview["score_coverage"],"every picture")
        self.assertFalse(self.out.exists())
        result = self.cli(*args,"--previous-engine",self.game.engine,"--out",self.out)
        self.assertEqual(result,preview)
        self.assertEqual(read(self.out/".auteur/reearn.json"),result)
        self.assertEqual(files,inventory(self.game.root,skip=()))
        self.assertEqual(inventory(self.game.root),inventory(self.out))
        self.assertEqual(self.raw,self.slot.read_bytes())
        current = Project(self.out)
        earned = self.out/".auteur/progress.save"
        self.assertEqual(result["save"],digest(earned))
        self.assertNotEqual(earned.read_bytes(),self.raw)
        control = run_slot(current,self.root,"fresh",6,self.take,self.root/"fresh.save")
        held = self.root/"held"
        held.write_text("0 1 +go +private_word\n")
        self.assertEqual(run_slot(current,self.root,"resumed",2,held,earned),control[4:])
        self.assertIn(b"event won",earned.read_bytes())
        with self.assertRaises(subprocess.CalledProcessError) as old:
            run_slot(current,self.root,"direct",0,held,self.slot)
        self.assertIn("different game or revision",old.exception.stderr)
        self.assertEqual(self.raw,self.slot.read_bytes())

    def package(self, name):
        build(self.game,self.root/name,"320x180",capture_output=True,timeout=80)
        return next(p for p in (self.root/name).glob("*/game*") if p.is_file())

    def test_package_exit_and_changed_score(self):
        runner = self.package("build")
        args = ["--from-build",runner]
        self.slot = runner.parent/"progress.save"
        shipped(runner,self.root,2,self.take,"old",self.slot)
        self.additions()
        original = inventory(runner.parent,skip=())
        result = self.cli(*args)
        self.assertEqual(result["picture"],2)
        self.assertEqual(result["checkpoint"]["event"],"exit road sail port")
        self.assertEqual(result["score_coverage"],"checkpoint only")
        self.assertIn("intermediate outcomes and scores",result["excluded"])
        self.assertIn("static poses",result["excluded"])
        self.assertEqual(inventory(runner.parent,skip=()),original)
        self.slot.unlink()
        shipped(runner,self.root,4,self.take,"new",self.slot)
        original = inventory(runner.parent,skip=())
        self.rules.write_text(self.rules.read_text().replace('"playing",15','"playing",16'))
        result = self.cli(*args,"--out",self.out,code=1)
        self.assertTrue(result["same_checkpoint"])
        self.assertEqual(result["difference"],dict(picture=4,column="score"))
        self.assertEqual(result["reopened"],dict(previous=True,current=False))
        self.assertEqual(inventory(runner.parent,skip=()),original)
        self.assertFalse(self.out.exists())

    def test_earlier_event_and_missing_target_even_with_identical_hashes(self):
        text = self.levels.read_text()
        for stage,tick in (("road",1),("port",4)):
            with self.subTest(stage=stage):
                self.levels.write_text(text.replace(f"checkpoint {stage} stamp\n",""))
                result = self.cli("--baseline","old","--out",self.out,code=1)
                self.assertEqual(result["same_checkpoint"],stage=="road")
                self.assertIsNone(result["first"])
                self.assertEqual(result["difference"],dict(picture=tick,column="event"))
                self.assertIsNone(result["save"])
                self.assertFalse(self.out.exists())
                self.assertEqual(self.raw,self.slot.read_bytes())

    def test_refuse_old_field_changes_including_a_transient_difference(self):
        self.additions()
        text = self.rules.read_text()
        world = self.worlds[1].read_text()
        for change,tick in (('w.set("reserve", w.tick===0 ? 1 : 0);',3),
                            ('if (w.tick===1) w.set("reserve", 5);',4),("",2)):
            with self.subTest(change=change):
                self.rules.write_text(text.replace('w.set("new_flag"',change+'w.set("new_flag"'))
                if not change:
                    self.worlds[1].write_text(world.replace("value.reserve 0\n",""))
                result = self.cli("--baseline","old","--out",self.out,code=1)
                self.assertTrue(result["same_checkpoint"])
                self.assertEqual(result["difference"],dict(picture=tick,column="values",
                                                          name="reserve",missing=not change))
                self.assertFalse(self.out.exists())

    def test_no_publication_on_stale_input_or_live_change(self):
        args = ["--baseline","old","--out",self.out]
        self.slot.write_bytes(self.raw.replace(b"state ",b"state 0"))
        self.assertIn("exact save",self.cli(*args,code=2))
        self.slot.write_bytes(self.raw.replace(b"+private_word",b"+private_word="))
        self.assertIn("replay failed",self.cli(*args,code=2))
        self.slot.write_bytes(self.raw)
        self.assertIn("new directory",self.cli(*args[:-1],self.game.root/"new",code=2))
        self.assertIn("new directory",self.cli(*args[:-1],self.root,code=2))
        verify = upgrade.verify_load
        def change(*params):
            verify(*params)
            if params[-1]=="current-load":
                self.slot.write_bytes(self.raw+b"edit")
        with patch.object(upgrade,"verify_load",change),self.assertRaisesRegex(ValueError,"changed|complete"):
            replay.reearn(self.game,self.slot,baseline="old",out=self.out)
        self.assertEqual(self.slot.read_bytes(),self.raw+b"edit")
        self.assertFalse(self.out.exists())


    def test_edit_to_pose_or_brief_score_change(self):
        world = self.worlds[0]
        source = world.read_text()
        world.write_text(source.replace("2.position 0","2.position 1"))
        args = ["--baseline","old","--out",self.out]
        self.assertEqual(self.cli(*args,code=1)["difference"],dict(picture=0,column="bodies"))
        world.write_text(source)
        self.rules.write_text(self.rules.read_text().replace('"playing",15','"playing",w.tick===0 ? 9 : 15'))
        result = self.cli(*args,code=1)
        self.assertEqual(result["difference"],dict(picture=3,column="outcome"))
        self.assertEqual(result["checkpoint"]["previous_hash"],result["checkpoint"]["current_hash"])
        self.assertFalse(self.out.exists())

    def test_native_trace_must_agree_with_every_numbered_state(self):
        observe = replay.trace_output
        @contextmanager
        def damaged(path,run):
            with observe(path,run) as stream:
                yield stream
            states = path.with_suffix(".states")
            records = states.read_text().splitlines()
            records[1] = "1 0000000000000000"
            states.write_text("\n".join(records)+"\n")
        with patch.object(replay,"trace_output",damaged),self.assertRaisesRegex(ValueError,"disagree"):
            replay.reearn(self.game,self.slot,baseline="old",out=self.out)
        self.assertFalse(self.out.exists())
        self.assertEqual(self.slot.read_bytes(),self.raw)

    def test_only_a_nonterminal_earned_checkpoint_is_eligible(self):
        won = self.root/"won.save"
        run_slot(self.game,self.root,"done",6,self.take,won)
        self.assertIn(b"event won",won.read_bytes())
        self.slot = won
        self.assertIn("checkpoint or exit",self.cli("--baseline","old","--out",self.out,code=2))
        self.assertFalse(self.out.exists())

    def test_export_only_the_trusted_target_games_own_save(self):
        previous = self.package("previous")
        self.slot = previous.parent/"progress.save"
        shipped(previous,self.root,4,self.take,"old",self.slot)
        self.additions()
        target = self.package("revised")
        (target.parent/"progress.save").write_bytes(b"existing player")
        args = ["--from-build",previous,"--to-build",target]
        folders = (previous.parent,self.game.root,target.parent)
        before = [inventory(folder,skip=()) for folder in folders]
        self.assertIn("--to-build",self.cli(*args,code=2,command="upgrade-save"))
        for path in (previous.parent/"new",target.parent/"new"):
            self.assertIn("new directory",self.cli(*args,"--out",path,code=2))
        preview = self.cli(*args)
        self.assertFalse(self.out.exists())
        report = self.cli(*args,"--out",self.out)
        self.assertEqual(preview,report)
        self.assertEqual({p.name for p in self.out.iterdir()},{"progress.save","reearn.json"})
        self.assertEqual(read(self.out/"reearn.json"),report)
        self.assertTrue(report["target"]["reopened"])
        self.assertEqual(report["target"]["states"],5)
        self.assertIsNone(report["target"]["first"])
        self.assertTrue(report["target"]["same_record"])
        self.assertIn("state",report["target"]["columns"])
        self.assertEqual(report["target"]["binary"],digest(target))
        progress = self.out/"progress.save"
        self.assertEqual(digest(progress),report["save"])
        own = self.root/"own.save"
        shipped(target,self.root,4,self.take,"earned",own)
        self.assertEqual(progress.read_bytes(),own.read_bytes())
        held = self.root/"held"
        held.write_text("0 1 +go +private_word\n")
        expected,_ = shipped(target,self.root,6,self.take,"full")
        resumed,_ = shipped(target,self.root,2,held,"restored",progress)
        self.assertEqual(resumed,expected[4:])
        self.assertIn(b"event won",progress.read_bytes())
        self.assertIn("new directory",self.cli(*args,"--out",self.out,code=2))
        self.assertEqual(before,[inventory(folder,skip=()) for folder in folders])

    def test_target_refuses_an_earlier_event_or_hash_change_with_the_same_earned_record(self):
        self.additions()
        for path,old,new,column,tick in (
                (self.levels,"checkpoint road stamp\n","","event",1),
                (self.worlds[0],"3.position 9 9 9","3.position 9 9 8","hash",0)):
            with self.subTest(column=column):
                text = path.read_text()
                path.write_text(text.replace(old,new))
                stale = self.package(column)
                path.write_text(text)
                result = self.cli("--baseline","old","--to-build",stale,"--out",self.out,code=1)
                self.assertEqual(result["difference"],dict(phase="target",picture=tick,column=column))
                self.assertTrue(result["reopened"]["current"])
                self.assertTrue(result["target"]["same_record"])
                self.assertFalse(result["target"]["reopened"])
                self.assertEqual(result["target"]["first"] is None,column=="event")
                self.assertIsNone(result["save"])
                self.assertFalse(self.out.exists())

    def test_changing_target_during_export_blocks_publication(self):
        self.additions()
        target = self.package("revised")
        write = replay.write_json
        def intervening_update(path,report):
            write(path,report)
            (target.parent/"data/extra").write_bytes(b"changed")
        with patch.object(replay,"write_json",intervening_update),self.assertRaisesRegex(ValueError,"changed"):
            replay.reearn(self.game,self.slot,baseline="old",to_build=target,out=self.out)
        self.assertEqual(self.slot.read_bytes(),self.raw)
        self.assertFalse(self.out.exists())


    def test_bad_source_cannot_export_even_when_given_a_target(self):
        target = self.package("target")
        self.rules.write_text(self.rules.read_text().replace('w.set("cargo",7)','w.set("cargo",8)'))
        result = self.cli("--baseline","old","--to-build",target,"--out",self.out,code=1)
        self.assertEqual(result["difference"]["name"],"cargo")
        self.assertIsNone(result["target"])
        self.assertIsNone(result["save"])
        self.assertFalse(self.out.exists())
