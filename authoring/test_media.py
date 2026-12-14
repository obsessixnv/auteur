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
            data["other_input_sha256"]=data["input_sha256"]
            file.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,"second recording"):
                read_notes(game,file)
