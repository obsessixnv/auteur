"""Test the handoff commands for every carry lesson move without opening a window."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from authoring.project import create, inventory, read, write_json
from starters.clocktower import lesson, practice


class Practice(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root=Path(temp.name)
        self.game=root/"a different project"
        self.capture=root/"my attempt"
        create(self.game,"empty")
        self.take=self.game/"takes/alternate.log"
        self.take.write_bytes(lesson.TAKE.read_bytes())
        manifest=read(self.game/"auteur.json")
        manifest["cases"]["four-keys"]=dict(inputs="takes/alternate.log",ticks=11017,expect="won")
        write_json(self.game/"auteur.json",manifest)
        (self.game/"play.keys").write_text("w forward\na left\ns back\nd right\ne grab\ne fire\ng hoist\n"
                                         "up forward 2\nleft left 2\ndown back 2\nright right 2\n"
                                         "enter grab 2\nenter fire 2\npad_south grab 2\n")

    def test_exact_input_and_live_chords(self):
        before=inventory(self.game)
        ticks=[1799,1978,2244,2420,2684,3124,3388,3770]
        amber=["1:hoist","1:grab","1:grab,1:forward","1:grab,1:left","1:grab,1:forward",
               "1:grab,1:right","1:grab,1:forward","1:grab"]
        for seat,player in (("amber","1"),("red","2"),("both","all")):
            for i,(tick,first) in enumerate(zip(ticks,amber,strict=True),1):
                red=first.replace("1:","2:") if i!=1 else ""
                wait={"amber":first,"red":red,"both":",".join(filter(None,[first,red]))}[seat]
                args=[str(self.game),"--seat",seat,"--stop",str(i),"--capture",str(self.capture)]
                with self.subTest(seat=seat,stop=i), redirect_stderr(StringIO()) as info, \
                     patch.object(practice.subprocess,"call",return_value=0) as run:
                    self.assertEqual(practice.main(args),0)
                    run.assert_called_once()
                    command,=run.call_args.args
                    self.assertEqual(command[2:4],["takeover",str(self.game)])
                    options=dict(zip(command[4::2],command[5::2],strict=True))
                    expected={"--at":str(tick),"--player":player,"--size":"960x540",
                              "--capture":str(self.capture),"--case":"four-keys"}
                    if wait:
                        expected["--wait-for"]=wait
                    self.assertEqual(options,expected)
                    if i==8:
                        self.assertIn("RELEASE ALL KEYS",info.getvalue())
        self.assertEqual(inventory(self.game),before)
        self.assertFalse(self.capture.exists())

    def test_list_does_not_play_and_explains_offsets(self):
        with patch.object(practice.subprocess,"call") as run,redirect_stdout(StringIO()) as text:
            self.assertEqual(practice.main([str(self.game),"--list","--seat","red"]),0)
            run.assert_not_called()
        rows=text.getvalue().splitlines()
        self.assertEqual(len(rows),8)
        self.assertIn("no keys",rows[0])
        self.assertRegex(rows[3],r"Left.*frame 802.*picture 2421.*tick 2420.*Enter \+ Left")
        self.assertRegex(rows[-1],r"Lower.*frame 2182.*picture 3801.*tick 3770.*Enter")

    def test_optional_flags_and_failed_capture(self):
        args=[str(self.game),"--stop","2","--capture",str(self.capture),"--audio","off","--for","60"]
        with patch.object(practice.subprocess,"call",return_value=2) as run,redirect_stderr(StringIO()):
            self.assertEqual(practice.main(args),2)
        command,=run.call_args.args
        self.assertEqual(command[command.index("--player")+1],"all")
        self.assertEqual(command[-4:],["--for","60","--audio","off"])

    def test_refuse_drift_or_missing_destination(self):
        args=[str(self.game),"--stop","2"]
        with patch.object(practice.subprocess,"call") as run,redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit):
                practice.main(args)
            self.take.write_bytes(lesson.TAKE.read_bytes()+b"# changed\n")
            with self.assertRaises(SystemExit):
                practice.main(args+["--capture",str(self.capture)])
            run.assert_not_called()
