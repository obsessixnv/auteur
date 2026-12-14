"""Opt-in real-render checks. Requires a working native renderer and ffmpeg."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from .project import Project, create, save
from .review import review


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
            probe = subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",
                                             out/"comparison.mp4"],text=True)
            video,before,after = json.loads(probe)["streams"]
            self.assertEqual((video["width"],video["height"],int(video["nb_frames"])),(640,180,11))
            self.assertEqual([s["tags"]["handler_name"] for s in (before,after)],["Before","After"])
            self.assertEqual(before["duration"],after["duration"])
            with self.assertRaisesRegex(ValueError,"new folder"):
                review(game,"original","win",out,208,5,"320x180")
