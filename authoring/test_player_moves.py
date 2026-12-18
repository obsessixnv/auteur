"""Visual budgets and recording checks without a renderer or a native executable."""
from functools import partial
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from . import cli, evidence, observations
from .player import Player, import_playtest
from .project import Project, create, digest, inventory, read, write_json


class VisualBudget(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.game, self.out = self.root/"game", self.root/"visit"
        create(self.game,"empty")
        engine = self.root/"engine"
        engine.write_bytes(b"fixture")
        self.enterContext(patch("authoring.player.Project",partial(Project,engine=engine)))

    def connect(self,p):
        """Stand in for native wait, finish and replay. Use the real recording files."""
        self.addCleanup(p.close)
        p.process = Mock()
        p.process.wait.return_value = 0
        p.copy = p.game
        p.files, p.engine = inventory(self.game), digest(p.game.engine)
        p.work = self.root/"evidence"
        p.work.mkdir()
        def picture(tick):
            (p.work/f"tick_{tick:06}.png").write_bytes(b"\x89PNG\r\n\x1a\n"+str(tick).encode())
        def hashes(n):
            return "".join(f"{i} {i:016x}\n" for i in range(n+1))
        def send(command):
            if command=="finish":
                (p.work/"take.log").write_text("# No input\n")
                (p.work/"hashes").write_text(hashes(p.now))
                return f"done {p.now}"
            action,n = command.split()
            self.assertEqual(action,"wait")
            tick = p.now+int(n)
            picture(tick)
            return f"picture {tick}"
        def replay(action,args,**options):
            self.assertEqual(action,"run")
            args[args.index("--hashes")+1].write_text(hashes(int(args[args.index("--ticks")+1])))
            return Mock(stdout="outcome won 1")
        p.send, p.copy.run = send, replay
        if p.case is not None:
            picture(p.first)
        return p

    def test_long_visual_visit_through_launch_finish_and_import(self):
        args = cli.parser().parse_args(["player-mcp",str(self.game),str(self.out),
                                        "--moves","337","--ticks","24000"])
        def play(path,p):
            self.connect(p)
            for n in [65]*336+[88]:
                reply = p.call("wait",dict(ticks=n))
            self.assertIn("0 moves remaining",reply[0]["text"])
            with self.assertRaisesRegex(ValueError,"Action budget"):
                p.call("wait",dict(ticks=1))
            self.assertEqual(p.now,21928)
            p.call("finish",{})
        with patch.object(cli,"serve",play):
            cli.execute(args)
        report = read(self.out/"report.json")
        self.assertEqual((report["move_limit"],report["states"]),(337,21929))
        dest = self.root/"imported"
        game = Project(self.game,engine=self.root/"engine")
        def promote():
            return import_playtest(game,self.out,dest,"visit","won")
        states = [f"{i:016x}" for i in range(21929)]
        with patch.object(evidence,"replay",return_value=(dict(passed=True),states,None)) as replay:
            for invalid in [dict(report,move_limit=336),dict(report,instrumented={}),
                            {k:v for k,v in report.items() if k!="move_limit"}]:
                write_json(self.out/"report.json",invalid)
                with self.assertRaises(ValueError):
                    promote()
                self.assertFalse(dest.exists())
            replay.assert_not_called()
            write_json(self.out/"report.json",report)
            states[-1] = "bad"
            with self.assertRaisesRegex(ValueError,"reproduce"):
                promote()
            self.assertFalse(dest.exists())
            states[-1] = f"{21928:016x}"
            self.assertEqual(promote()["move_limit"],337)
        self.assertEqual(read(dest/".auteur/playtest.json")["move_limit"],337)
        views = read(dest/"takes/visit.views.json")
        self.assertEqual(views["move_limit"],337)
        observations.validate(views)
        self.assertEqual(len(views["actions"]),337)
        (self.out/"tick_021928.png").write_bytes(b"edited")
        with self.assertRaisesRegex(ValueError,"21928 changed"):
            import_playtest(game,self.out,self.root/"changed","visit","won")

    def test_default_and_legacy_reports(self):
        p = self.connect(Player(self.game,self.out,36000))
        for _ in range(120):
            p.call("wait",dict(ticks=1))
        with self.assertRaisesRegex(ValueError,"Action budget"):
            p.call("wait",dict(ticks=1))
        p.call("finish",{})
        report = read(self.out/"report.json")
        self.assertNotIn("move_limit",report)
        observations.validate(report)
        steps = [dict(action="wait",ticks=1,picture=i,png="0"*64) for i in range(1,601)]
        with self.assertRaisesRegex(ValueError,"count"):
            observations.validate(dict(report,ticks=121,actions=steps[:121]))
        observations.validate(dict(report,ticks=600,actions=steps,move_limit=600))
        for invalid in [None,True,0,-1,601,120.0,"120"]:
            with self.assertRaises(ValueError):
                observations.validate(dict(report,move_limit=invalid))

    def test_journey_records_a_full_half_hour_with_a_checked_duration(self):
        from .journey import LIMIT, states
        from .recording import parse_recording
        args = cli.parser().parse_args(["player-mcp",str(self.game),str(self.out),
                                        "--journey","--moves","1800","--ticks","108000"])
        def play(path,p):
            self.connect(p)
            for _ in range(1800):
                reply = p.call("wait",dict(ticks=60))
            self.assertIn("0 moves remaining",reply[0]["text"])
            p.call("finish",{})
        with patch.object(cli,"serve",play):
            cli.execute(args)
        report = read(self.out/"report.json")
        self.assertIs(report["journey"],True)
        self.assertEqual((report["move_limit"],report["states"]),(1800,108001))
        observations.validate(report)
        take = self.out/"take.log"
        self.assertEqual(report["inputs"],digest(take))
        self.assertEqual(report["hashes"],digest(self.out/"hashes"))
        ticks,data = parse_recording(take.read_bytes(),limit=LIMIT)
        self.assertEqual(ticks,108000)
        self.assertEqual(data,take.read_bytes())
        with (self.out/"hashes").open("rb") as stream:
            self.assertEqual(sum(1 for _ in states(stream,ticks,"recorded")),ticks+1)
        with self.assertRaisesRegex(ValueError,"verify-journey"):
            import_playtest(Project(self.game,engine=self.root/"engine"),
                            self.out,self.root/"overlong","long","won")
        self.assertFalse((self.root/"overlong").exists())

    def test_journey_is_opt_in_and_does_not_extend_sound_or_trace_limits(self):
        def launch(ticks=216000,**options):
            return Player(self.game,self.out,ticks,journey=True,**options)
        self.assertEqual(launch().move_limit,120)
        self.assertEqual(launch(moves=1800).limit,216000)
        for kwargs in [dict(ticks=216001),dict(ticks=0),dict(moves=1801),
                       dict(ticks=36000,audio=True),dict(watch="score")]:
            with self.assertRaises(ValueError):
                launch(**kwargs)
        with self.assertRaises(ValueError):
            Player(self.game,self.out,36001)
        with self.assertRaises(ValueError):
            observations.validate(dict(actions=[],journey=1))

    def test_bounds_and_state_only(self):
        def launch(ticks=36000,**options):
            return Player(self.game,self.out,ticks,**options)
        self.assertEqual(launch(moves=1).move_limit,1)
        self.assertEqual(launch(moves=600).move_limit,600)
        self.assertEqual(launch(watch="score").move_limit,36001)
        for invalid in [0,-1,601,"2",2.5,True]:
            with self.assertRaises(ValueError):
                launch(moves=invalid)
        for options in [dict(watch="score",moves=600),dict(case="smoke",at=0,moves=1),
                        dict(audio=True,moves=600),dict(ticks=36001,moves=600)]:
            with self.assertRaises(ValueError):
                launch(**options)
        self.assertFalse(self.out.exists())

    def test_handoff_charges_observe_and_rejects_an_overlong_move(self):
        p = self.connect(Player(self.game,self.out,20,case="smoke",at=10,moves=2))
        self.assertIn("10 ticks and 1 move",p.call("observe",{})[0]["text"])
        with self.assertRaisesRegex(ValueError,"ticks left"):
            p.call("wait",dict(ticks=11))
        with self.assertRaisesRegex(ValueError,"observe"):
            p.call("observe",{})
        self.assertIn("0 moves remaining",p.call("wait",dict(ticks=1))[0]["text"])
        with self.assertRaisesRegex(ValueError,"Action budget"):
            p.call("wait",dict(ticks=1))
        self.assertEqual(p.now,11)
