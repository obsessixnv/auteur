"""Opt-in native player transport tests. Requires a working PBR renderer."""
from base64 import b64decode
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .player import Player, import_playtest
from .project import ROOT, Project, create, digest, inventory, read, write_json


class Participant(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.game = Path(temp.name)/"my game"
        self.out = self.game.parent/"participant"
        create(self.game,"empty")
        (self.game/"rules/main.ts").write_text("""
rule("hidden_rule", w => {
  if(w.button("secret_name","GO",{x:400,y:220,width:90,height:30})) w.report("won",12);
});
""")
        (self.game/".auteur").mkdir()
        (self.game/".auteur/progress.save").write_bytes(b"untouched")

    def test_player_transport(self):
        original = inventory(self.game)
        def call(name,**kwargs):
            return ("tools/call",dict(name=name,arguments=kwargs))
        messages = [
            ("initialize",{}),("tools/list",{}),call("inspect"),call("wait",ticks=True),
            call("click",x=960,y=46,ticks=4),call("wait",ticks=2),
            call("click",x=635,y=350,ticks=5),call("wait",ticks=1),call("finish"),call("wait",ticks=1)]
        stdin = "".join(json.dumps(dict(id=i,jsonrpc="2.0",method=method,params=p))+"\n"
                        for i,(method,p) in enumerate(messages))
        proc = subprocess.run([ROOT/"auteur","player-mcp",self.game,self.out,"--ticks","7"],
                              text=True,input=stdin,capture_output=True,timeout=140)
        self.assertEqual(proc.returncode,0,proc.stderr)
        rows = [json.loads(row)["result"] for row in proc.stdout.splitlines()]
        self.assertEqual(rows[0]["serverInfo"]["name"],"auteur-player")
        self.assertEqual([s["name"] for s in rows[1]["tools"]],["wait","click","finish"])
        for i in [2,3,4,7,9]:
            self.assertTrue(rows[i]["isError"])
        for i,tick in [(5,2),(6,7)]:
            text,image = rows[i]["content"]
            self.assertIn(f"Picture {tick}.",text["text"])
            self.assertEqual(image["mimeType"],"image/png")
            actual = (self.out/f"tick_{tick:06}.png").read_bytes()
            self.assertEqual(b64decode(image["data"]),actual)
            self.assertEqual(int.from_bytes(actual[16:20],"big"),960)
            self.assertEqual(int.from_bytes(actual[20:24],"big"),540)
        report = read(self.out/"report.json")
        page = (self.out/"index.html").read_text()
        payload = page.split('id="record">',1)[1].split('</script>',1)[0]
        self.assertEqual(json.loads(payload),report)
        self.assertEqual(report["states"],8)
        self.assertEqual(report["outcome"],"outcome won 12")
        self.assertEqual(report["inputs"],digest(self.out/"take.log"))
        self.assertEqual(report["hashes"],digest(self.out/"hashes"))
        self.assertEqual(report["actions"][1]["png"],digest(self.out/"tick_000007.png"))
        for private in [report["source"],report["engine"],"secret_name","hidden_rule","outcome won",str(self.game)]:
            self.assertNotIn(private,proc.stdout)
        copied = self.game.parent/"participation"
        added = import_playtest(Project(self.game),self.out,copied,"visitor","won",after=7)
        self.assertTrue(added["passed"])
        self.assertEqual(added["observed_states"],8)
        self.assertEqual(added["result"]["ticks"],14)
        self.assertEqual(added["additional_ticks"],7)
        self.assertEqual(Project(copied).cases["visitor"]["expect"],"won")
        self.assertEqual(digest(copied/"takes/visitor.log"),report["inputs"])
        self.assertEqual(inventory(copied),inventory(copied/".auteur/versions/base/game"))
        self.assertFalse((copied/".auteur/progress.save").exists())
        failed = self.game.parent/"failed"
        for name,after in [("smoke",0),("visitor",601),("../bad",0)]:
            with self.assertRaises(ValueError):
                import_playtest(Project(self.game),self.out,failed,name,"won",after)
        record = self.out/"hashes"
        rows = record.read_text().splitlines()
        rows[3] = "3 0000000000000000"
        record.write_text("\n".join(rows)+"\n")
        with self.assertRaisesRegex(ValueError,"hashes changed"):
            import_playtest(Project(self.game),self.out,failed,"visitor","won")
        write_json(self.out/"report.json",dict(report,hashes=digest(record)))
        with self.assertRaisesRegex(ValueError,"reproduce"):
            import_playtest(Project(self.game),self.out,failed,"visitor","won")
        self.assertFalse(failed.exists())
        self.assertEqual(original,inventory(self.game))
        self.assertEqual((self.game/".auteur/progress.save").read_bytes(),b"untouched")

    def test_invalid_or_abandoned_trial(self):
        for out,ticks in [(self.game/"session",5),(self.out,0),(self.out,36001),(self.game.parent,8)]:
            with self.assertRaises(ValueError):
                Player(self.game,out,ticks)
        player = Player(self.game,self.out,600)
        try:
            for name,args in [("finish",{}),("wait",dict(ticks=601)),("click",dict(x=0,y=0,ticks=2)),
                              ("wait",dict(ticks=1,extra=3)),("check",dict(case="smoke"))]:
                with self.assertRaises(ValueError):
                    player.call(name,args)
            self.assertIsNone(player.process)
            player.call("wait",dict(ticks=1))
        finally:
            player.close()
        self.assertFalse(self.out.exists())

    def test_change_during_trial(self):
        player = Player(self.game,self.out,600)
        self.addCleanup(player.close)
        player.call("wait",dict(ticks=2))
        (self.game/"PLAY.md").write_text("New revision")
        with self.assertRaisesRegex(ValueError,"could not be verified"):
            player.call("finish",{})
        self.assertFalse(self.out.exists())
