"""Opt-in real-render checks. Requires a working native renderer and ffmpeg."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from .project import Project, create, save
from .review import read_notes, review
from .soundcheck import soundcheck


class RenderedEvidence(unittest.TestCase):
    def test_case_values_in_an_unfilmed_tail_match_the_check(self):
        from .evidence import check
        from .journey_reel import journey_reel, journey_stills
        from .project import write_json
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            create(root/"game","empty")
            game = Project(root/"game")
            world = game.root/"scene.world"
            world.write_text("value.first 0\nvalue.second 0\n"+world.read_text())
            (game.root/"rules/main.ts").write_text(
                'rule("late", w => { if (w.tick === 59) { w.set("first",1); w.set("second",1) } })\n')
            game.cases["smoke"].update(outcomes=["second","first"],expect="first")
            write_json(game.root/"auteur.json",game.data)
            game = Project(game.root)
            original = check(game,"smoke")
            self.assertFalse(original["passed"])
            self.assertEqual(original["result"],"second")
            for capture, ticks, name in [(journey_reel,"0:1","movie"),(journey_stills,"0,1","photos")]:
                report = capture(game,None,ticks,root/name,case="smoke",size="320x180")
                self.assertEqual(report["case_result"],original["result"])
                self.assertEqual(report["outcome_source"],"value")
                self.assertEqual(report["expected"],"first")
                self.assertEqual(report["end"]["hash"],original["hash"])
                self.assertEqual(report["end"]["result"],"unfinished")
                self.assertNotIn("passed",report)

    def test_journey_reel_keeps_exact_pixels_across_a_gap(self):
        from hashlib import sha256
        from .project import ROOT, inventory, read
        from .journey_reel import journey_reel
        with tempfile.TemporaryDirectory() as work:
            path = Path(work)
            create(path/"game","switchback")
            game = Project(path/"game")
            case = game.cases["win"]
            original = inventory(game.root)
            take = path/"play.log"
            take.write_text(f"# played with a private filename: {case['ticks']} ticks\n"+
                            game.local(case["inputs"]).read_text())
            expected = path/"play.hashes"
            game.run("run",["--inputs",take,"--hashes",expected,"--ticks",str(case["ticks"]),
                            "--pictures","0,207,212","--render","pbr","--size","320x180",
                            "--out",path/"still"],capture_output=True,timeout=120)
            out = path/"sample"
            result = subprocess.run([ROOT/"auteur","journey-reel",game.root,"--recording",take,
                "--hashes",expected,"--cuts","0:0,206:207,212:214","--out",out,"--size","320x180"],
                check=True,capture_output=True,text=True,timeout=180)
            self.assertNotIn("private filename",result.stdout)
            report = json.loads(result.stdout)
            self.assertEqual(read(out/"journey-reel.json"),report)
            self.assertEqual(report["pictures"],6)
            self.assertEqual(report["states"],case["ticks"]+1)
            rows = (out/"frames.tsv").read_text().splitlines()[1:]
            self.assertEqual([int(row.split("\t")[1]) for row in rows],[0,206,207,212,213,214])
            for index in (0,2,3):
                row = rows[index].split("\t")
                png = path/"still"/f"tick_{int(row[1]):06}.png"
                raw = subprocess.check_output(["ffmpeg","-v","error","-nostdin","-i",png,
                                               "-f","rawvideo","-pix_fmt","rgba","pipe:1"],timeout=30)
                self.assertEqual(sha256(raw).hexdigest(),row[-2])
            # The same case needs neither a fabricated duration header nor a
            # separate window session. Verify identical source samples and pixels.
            via_case = path/"case"
            command = [ROOT/"auteur","journey-reel",game.root,"--case","win",
                       "--hashes",expected,"--cuts","0:0,206:207,212:214",
                       "--out",via_case,"--size","320x180"]
            output = subprocess.run(command,check=True,capture_output=True,text=True,timeout=180)
            resolved = json.loads(output.stdout)
            self.assertEqual(resolved["case"],"win")
            self.assertEqual(resolved["expected"],case["expect"])
            self.assertEqual(resolved["case_result"],resolved["end"]["result"])
            self.assertEqual(resolved["outcome_source"],"report")
            self.assertNotIn("case_result",report)
            self.assertEqual(resolved["inputs"],sha256(game.local(case["inputs"]).read_bytes()).hexdigest())
            for key in ["shots","ticks","states_sha256","end","events_sha256"]:
                self.assertEqual(resolved[key],report[key],key)
            for file in ("frames.tsv","timeline.wav"):
                self.assertEqual((via_case/file).read_bytes(),(out/file).read_bytes(),file)
            bad = expected.read_text().splitlines()
            bad[-1] = f"{case['ticks']} {int(bad[-1].split()[1],16)^1:016x}"
            expected.write_text("\n".join(bad)+"\n")
            with self.assertRaisesRegex(ValueError,"Recorded state differs"):
                journey_reel(game,take,"0:0",path/"wrong",hashes=expected,size="320x180")
            self.assertFalse((path/"wrong").exists())
            with self.assertRaisesRegex(ValueError,"Recorded state differs"):
                journey_reel(game,None,"0:0",path/"wrong",case="win",hashes=expected,size="320x180")
            self.assertFalse((path/"wrong").exists())
            self.assertEqual(inventory(game.root),original)

    def test_compare_inputs(self):
        from .project import digest, read
        from .replay_diff import replay_diff
        from .test_replay_diff import fixture
        with tempfile.TemporaryDirectory() as work:
            path = Path(work)
            game = fixture(path/"same clock")
            out = path/"comparison"
            report = replay_diff(game,"smoke","save",before=2,after=6,values="wheels",out=out)
            self.assertEqual(read(out/"report.json"),report)
            self.assertEqual(report["pictures"],9)
            self.assertEqual(report["videos"],{f:digest(out/f) for f in ("pair.mp4","pair-b.mp4")})
            for side in ("left","right"):
                self.assertEqual(report[side]["reel_sha256"],digest(out/side/"report.json"))
                self.assertTrue((out/side/"index.html").is_file())
            text = (out/"index.html").read_text()
            self.assertNotIn("<script>window.injected",text)
            self.assertIn('id="scrub"',text)
            self.assertNotIn("__REPLAY__",text)

    def test_asset_only_change(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            create(folder/"game","switchback")
            game = Project(folder/"game")
            save(game,"original")
            shutil.copyfile(game.root/"sounds/stamp.wav",game.root/"sounds/bell.wav")
            out = folder/"review"
            result = review(game,"original","win",out,208,5,"320x180")
            self.assertEqual(result["changed_files"],["sounds/bell.wav"])
            self.assertEqual(result["different_states"],0)
            self.assertEqual(result["different_images"],0)
            self.assertEqual(result["first_sound_picture"],208)
            self.assertEqual(result["pictures"],11)
            for tag,baseline in (("before","original"),("after",None)):
                check = soundcheck(game,"win",203,213,baseline=baseline,out=folder/tag)
                self.assertEqual(check["verified_states"],11)
                self.assertEqual((folder/tag/"full.wav").read_bytes(),(out/tag/"timeline.wav").read_bytes())
            probe = subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",
                                             out/"comparison.mp4"],text=True)
            video,before,after = json.loads(probe)["streams"]
            self.assertEqual((video["width"],video["height"],int(video["nb_frames"])),(640,180,11))
            self.assertEqual([s["tags"]["handler_name"] for s in (before,after)],["Before","After"])
            self.assertEqual(before["duration"],after["duration"])
            page = (out/"index.html").read_text()
            info = json.loads(page.split('id="data">',1)[1].split('</script>',1)[0])
            self.assertEqual(len(info["samples"]),11)
            sample = info["samples"][5]
            self.assertTrue(sample["audio"])
            self.assertFalse(sample["image"])
            self.assertEqual(sample["tick"],208)
            self.assertEqual(sample["after"]["sounds"],["bell"])
            notes = dict(format=1, **{k:result[k] for k in (
                "source","previous","engine","input_sha256","case","baseline")})
            note = dict(text="Compare this chime",picture=208,before=sample["before"]["hash"],
                        after=sample["after"]["hash"],point=dict(tick=208,side="before",x=.5,y=.7))
            notes["notes"]=[note]
            file = folder/"notes.json"
            file.write_text(json.dumps(notes))
            self.assertTrue(read_notes(game,file)["states_verified"])
            note["picture"]=209
            file.write_text(json.dumps(notes))
            with self.assertRaisesRegex(ValueError,"coordinates"):
                read_notes(game,file)
            note["point"]["tick"]=209
            file.write_text(json.dumps(notes))
            with self.assertRaisesRegex(ValueError,"Recorded state"):
                read_notes(game,file)
            (game.root/"PLAY.md").write_text("Edited after review")
            with self.assertRaisesRegex(ValueError,"working files"):
                read_notes(game,file)
            with self.assertRaisesRegex(ValueError,"new folder"):
                review(game,"original","win",out,208,5,"320x180")

    def test_reel(self):
        from .reel import reel
        from .project import digest
        from unittest.mock import patch
        import wave
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            create(folder/"game","switchback")
            game = Project(folder/"game")
            shots = [dict(case="win",start=207,end=213),dict(case="win",start=208,end=208)]
            out = folder/"export"
            # End the first chunk on a bell. Start the next in its decay.
            with patch("authoring.reel.CHUNK",2):
                result = reel(game,shots,out,"320x180")
            self.assertEqual((result["pictures"],result["chunks"]),(8,5))
            self.assertEqual([s["offset"] for s in result["shots"]],[0,7])
            table = [line.split("\t") for line in (out/"frames.tsv").read_text().splitlines()[1:]]
            self.assertEqual([int(row[0]) for row in table],list(range(8)))
            self.assertEqual([int(row[3]) for row in table],list(range(207,214))+[208])
            self.assertEqual(table[1][3:],table[-1][3:])
            self.assertEqual(json.loads((out/"shots.json").read_text()),shots)
            html = (out/"index.html").read_text()
            embedded = html.split('id="report">',1)[1].split('</script>',1)[0]
            self.assertEqual(json.loads(embedded),result)
            self.assertFalse(any(out.rglob("*.png")))
            for name,info in result["files"].items():
                self.assertEqual(digest(out/name),info["sha256"])
            def samples(path):
                with wave.open(str(path),"rb") as wav:
                    return wav.readframes(wav.getnframes())
            soundcheck(game,"win",207,213,out=folder/"sound")
            original = samples(folder/"sound/full.wav")
            self.assertEqual(samples(out/"timeline.wav"),original+original[3200:6400])
            with self.assertRaisesRegex(ValueError,"new folder"):
                reel(game,shots,out)
            with patch("authoring.reel.mux",side_effect=ValueError("broken encode")):
                with self.assertRaisesRegex(ValueError,"broken encode"):
                    reel(game,shots[-1:],folder/"bad","320x180")
            self.assertFalse((folder/"bad").exists())

    def test_reel_note_sound_edit(self):
        import hashlib
        import wave
        from .project import digest, write_json
        from .reel import reel
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)
            create(folder/"game","switchback")
            game=Project(folder/"game")
            save(game,"original")
            film=folder/"film"
            report=reel(game,[dict(case="win",start=207,end=209)],film,"320x180")
            self.assertFalse(any(film.rglob("*.png")))
            path=folder/"note.json"
            note=dict(kind="reel",format=1,frame=1,shot=1,picture=208,case="win",text="Compare the bell",
                      source=report["source"],engine=report["engine"],receipt=digest(film/"report.json"))
            write_json(path,note)
            shutil.copyfile(game.root/"sounds/stamp.wav",game.root/"sounds/bell.wav")
            out=folder/"review"
            result=read_notes(game,path,reel=film,against="original",media=out)
            revision=result["revision"]
            self.assertTrue(revision["pixels_checked"])
            self.assertTrue(revision["audio_checked"])
            media=revision["media"]
            self.assertEqual((media["picture"],media["page"]),(208,"index.html"))
            self.assertFalse(media["image_changed"])
            self.assertTrue(media["sound_changed"])
            page=(out/"index.html").read_text()
            info=json.loads(page.split('id="data">',1)[1].split('</script>',1)[0])
            self.assertEqual(info["review"],json.loads((out/"review.json").read_text()))
            self.assertEqual(info["review"]["pictures"],1)
            sample,=info["samples"]
            self.assertEqual(sample["tick"],208)
            self.assertFalse(sample["image"])
            self.assertTrue(sample["audio"])
            table=film/"frames.tsv"
            rows=table.read_bytes().splitlines(keepends=True)
            proof=rows[2].split()[-1]
            for side in ("before","after"):
                self.assertEqual(digest(out/side/"tick_000208.png").encode(),proof)
                self.assertTrue((out/side/"timeline.wav").is_file())

            # Reseal each change so only the fresh render disproves the pin.
            def reject(reason):
                for name in ("frames.tsv","timeline.wav"):
                    report["files"][name]["sha256"]=digest(film/name)
                write_json(film/"report.json",report)
                write_json(path,dict(note,receipt=digest(film/"report.json")))
                rejected=folder/"rejected"
                with self.assertRaisesRegex(ValueError,reason):
                    read_notes(game,path,reel=film,against="original",media=rejected)
                self.assertFalse(rejected.exists())

            original=rows[2]
            rows[2]=rows[2].replace(proof,b"0"*64)
            table.write_bytes(b"".join(rows))
            reject("Original PNG differs")
            rows[2]=original
            table.write_bytes(b"".join(rows))

            track=film/"timeline.wav"
            with wave.open(str(track),"rb") as wav:
                params=wav.getparams()
                pcm=bytearray(wav.readframes(wav.getnframes()))
            pcm[3200]^=1  # First left sample in reel frame 1.
            with wave.open(str(track),"wb") as wav:
                wav.setparams(params)
                wav.writeframes(pcm)
            report["shots"][0]["pcm_sha256"]=hashlib.sha256(pcm).hexdigest()
            reject("Original audio differs")

    def test_recut(self):
        from .reel import reel
        from .project import ROOT, digest, write_json
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)
            create(folder/"game","switchback")
            game=Project(folder/"game")
            original=folder/"original"
            size="320x180"
            shots=[dict(case="win",start=207,end=213),dict(case="fail",start=0,end=1)]
            reel(game,shots,original,size,keep_frames=True)
            edit=[dict(case="fail",start=1,end=1),dict(case="win",start=208,end=212),
                  dict(case="win",start=208,end=208)]
            normal=folder/"normal"
            reel(game,edit,normal,size)
            write_json(folder/"edit.json",edit)
            output=folder/"edited"
            command=[ROOT/"auteur","reel",game.root,folder/"edit.json",output,"--size",size,"--reuse",original]
            report=json.loads(subprocess.check_output(command,text=True,timeout=90))
            self.assertEqual(report["chunks"],0)
            self.assertEqual(report["reused_report"],digest(original/"report.json"))
            for key in ("timeline.wav","frames.tsv"):
                self.assertEqual(digest(normal/key),digest(output/key))
            self.assertFalse((output/"frames").exists())
            bad=folder/"rejected"
            with patch("authoring.reel.render_part",side_effect=AssertionError("rendered during recut")):
                with self.assertRaisesRegex(ValueError,"width"):
                    reel(game,edit,bad,"640x360",reuse=original)
                with self.assertRaisesRegex(ValueError,"does not contain"):
                    reel(game,[dict(case="win",start=206,end=208)],bad,size,reuse=original)
                for key in ("timeline.wav","frames.tsv","frames/000001.png"):
                    path=original/key
                    data=path.read_bytes()
                    path.write_bytes(data+b"changed")
                    with self.assertRaisesRegex(ValueError,"changed"):
                        reel(game,edit,bad,size,reuse=original)
                    path.write_bytes(data)
                    self.assertFalse(bad.exists())
                (game.root/"PLAY.md").write_text("different revision")
                with self.assertRaisesRegex(ValueError,"source changed"):
                    reel(game,edit,bad,size,reuse=original)

    def test_two_recordings(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            create(folder/"game","switchback")
            game=Project(folder/"game")
            (game.root/"takes/fail.log").write_text("51 1 +left\n")
            out = folder/"review"
            with self.assertRaisesRegex(ValueError,"distinct"):
                review(game,None,"win",out,52,2,"320x180",other_case="win")
            result=review(game,None,"win",out,52,2,"320x180",other_case="fail")
            self.assertEqual(result["first_input"],51)
            self.assertEqual(result["different_inputs"],3)
            self.assertEqual(result["changed_files"],[])
            page=(out/"index.html").read_text()
            info=json.loads(page.split('id="data">',1)[1].split('</script>',1)[0])
            sample=info["samples"][2]
            self.assertNotEqual(sample["before"]["raw"],sample["after"]["raw"])
            self.assertEqual(sample["tick"],52)
            data=dict(result,format=1,notes=[dict(text="Look at the steering",picture=52,
                      before=sample["before"]["hash"],after=sample["after"]["hash"])])
            file=folder/"notes.json"
            file.write_text(json.dumps(data))
            reply=read_notes(game,file)
            self.assertTrue(reply["states_verified"])
            self.assertEqual(reply["notes"][0]["before_raw"],"1:up")
            self.assertEqual(reply["notes"][0]["raw"],"1:left")
            detail=read_notes(game,file,context=True)["notes"][0]["context"]
            self.assertEqual(detail["before"]["decision"]["raw"],"1:up")
            self.assertEqual(detail["after"]["decision"]["raw"],"1:left")
            data["other_input_sha256"]=data["input_sha256"]
            file.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,"second recording"):
                read_notes(game,file)
