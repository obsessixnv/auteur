"""Absolute cuts through ongoing sound, event rows and transitions."""
from io import BytesIO
from pathlib import Path
import tempfile
import unittest

from .journey_reel import filmed_outcome, final_values, frames, input_source, read_states, selection
from .project import Project, create
from .soundcheck import BLOCK, pcm


class CampaignCuts(unittest.TestCase):
    def test_case_duration_comes_from_the_manifest(self):
        with tempfile.TemporaryDirectory() as work:
            create(Path(work)/"game","switchback")
            game = Project(Path(work)/"game")
            spec = game.cases["win"]
            path = game.local(spec["inputs"])
            data = b"# played with a misleading header: 1 ticks\n"
            path.write_bytes(data)
            self.assertGreater(spec["ticks"],1)
            self.assertEqual(input_source(game,None,"win"),(path,spec["ticks"],data,data))
            self.assertEqual(input_source(game,path,None)[1],1)
            path.write_bytes(b"")
            self.assertEqual(input_source(game,None,"win"),(path,spec["ticks"],b"",b""))
            for args in [(path,"win"),(None,None),(None,"lost-case")]:
                with self.assertRaises(ValueError):
                    input_source(game,*args)
            spec["stage"] = game.first
            with self.assertRaisesRegex(ValueError,"isolated stage"):
                input_source(game,None,"win")

    def test_case_outcome_uses_the_declared_order_and_a_complete_tail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("check","film"):
                (root/name).mkdir()
            spec = dict(expect="amber", outcomes=["red","blue","amber"])
            end = dict(ticks=6, hash="a"*16, result="unfinished", score=None)
            def result(stills=False):
                return filmed_outcome(root, spec, end, stills=stills)
            self.assertEqual(result(), dict(case_result=None, outcome_source="unavailable"))
            data = "6\t"+"a"*16+"\t2\nblue\nred\n"
            film = root/"film/final.tsv"
            check = root/"check/final.tsv"
            film.write_bytes(data.encode())
            self.assertEqual(result(True), dict(case_result="red", outcome_source="value"))
            with self.assertRaisesRegex(ValueError,"changed during filming"):
                result()
            check.write_bytes(data.replace("blue","amber").encode())
            with self.assertRaisesRegex(ValueError,"changed during filming"):
                result()
            check.write_bytes(data.encode())
            self.assertEqual(result()["case_result"], "red")
            spec["outcomes"] = ["amber"]
            self.assertEqual(result(), dict(case_result="unfinished", outcome_source="none"))
            end.update(result="lost", score=0)
            spec["outcomes"] = ["red"]
            self.assertEqual(result(), dict(case_result="lost", outcome_source="report"))
            for bad in (data[:-1], data.replace("blue","red"), data.replace("blue","white"),
                        data.replace("2","3"), data[1:],data.replace("a","d"),data+"z\n"):
                film.write_bytes(bad.encode())
                with self.assertRaises(ValueError,msg=bad):
                    final_values(film, end)

    def test_strict_cut_boundaries(self):
        chosen,shots = selection("0:0,35999:36000,216000:216000",216000)
        self.assertEqual(chosen,[0,35999,36000,216000])
        self.assertEqual(shots[-1],dict(start=216000,end=216000,offset=3))
        self.assertEqual(len(selection("1:36000",36000)[0]),36000)
        for text in ["","1:",":1","1:1,","1: 1","1:+2","2:1","2:3,3:5","1:2,0:0","0:36000",
                     "36001:36001",",".join(f"{n}:{n}" for n in range(65))]:
            with self.assertRaises(ValueError,msg=text):
                selection(text,36000)

    def test_pixels_cannot_spoof_cues_or_status(self):
        payload = b"rgba 6 1\n\x00\r\n"
        one = f"rgba 5 {len(payload)}\n".encode()+payload
        two = one.replace(b" 5 ",b" 9 ",1)
        log,video = BytesIO(),BytesIO()
        pixels = frames(BytesIO(b"sound x\n"+one+b"exit z\n"+two+b"ok tick\n"),video,log,
                        [5,9],len(payload))
        self.assertEqual(pixels[0],pixels[1])
        self.assertEqual(log.getvalue(),b"sound x\nexit z\nok tick\n")
        self.assertEqual(video.getvalue(),payload*2)
        for bad in [b"",one,one+two[:-1],two+one,one+one,one+two+two,one+two+b"tail",
                    b"rgba 5 999999999\n",b"x"*65537+b"\n"+one+two]:
            with self.assertRaises(ValueError):
                frames(BytesIO(bad),BytesIO(),BytesIO(),[5,9],len(payload))

    def test_cuts_preserve_a_note_started_in_the_gap_and_every_unfilmed_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            create(root/"game","switchback")
            game = Project(root/"game")
            case = game.cases["win"]
            ticks = case["ticks"]
            args = ["--inputs",game.local(case["inputs"]),"--ticks",str(ticks)]
            def play(tag,opts):
                return game.run("run",args+["--hashes",root/(tag+".states"),"--mix",root/tag,*opts],
                                capture_output=True,timeout=120).stdout
            full = play("reference",[])
            cuts = "0:0,200:207,212:222"
            self.assertEqual(full,play("sparse",["--cuts",cuts]))
            self.assertEqual((root/"reference.states").read_bytes(),(root/"sparse.states").read_bytes())
            chosen,_ = selection(cuts,ticks)
            entire = pcm(root/"reference/timeline.wav",(ticks+1)*BLOCK)
            audio = pcm(root/"sparse/timeline.wav",len(chosen)*BLOCK)
            self.assertTrue(any(audio))
            self.assertFalse(any(audio[:9*2*BLOCK]))
            for picture,tick in enumerate(chosen):
                self.assertEqual(audio[picture*2*BLOCK:(picture+1)*2*BLOCK],
                                 entire[tick*2*BLOCK:(tick+1)*2*BLOCK])
            path = root/"sparse.states"
            end = dict(hash=path.read_text().splitlines()[-1].split()[-1])
            wrong = read_states(path,ticks,end,None)
            wrong[208] = "wrong"
            with self.assertRaisesRegex(ValueError,"tick 208"):
                read_states(path,ticks,end,wrong)

    def test_last_cut_can_follow_the_regular_film_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            create(root/"game","empty")
            game = Project(root/"game")
            game.run("run",["--ticks","36002","--mix",root/"last","--hashes",root/"states",
                            "--cuts","36001:36001"],capture_output=True,timeout=120)
            rows = (root/"last/timeline.tsv").read_text().splitlines()
            self.assertEqual(len(rows),2)
            self.assertEqual(rows[1].split("\t")[:2],["0","36001"])
            self.assertEqual(len((root/"states").read_text().splitlines()),36003)
            self.assertFalse(any(pcm(root/"last/timeline.wav",BLOCK)))
