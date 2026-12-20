"""Install a local performance in a copy of the stock greeting."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from authoring.project import ROOT, Project, create, digest, inventory, version
from starters.clocktower.act import rehearse


class Rehearsal(unittest.TestCase):
    def test_wave_in_a_copy(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            game,output = folder/"original",folder/"edited"
            poses = ROOT/"docs/milestones/arm-capture/tracked.json"
            create(game,"bells")
            original = inventory(game)
            report = rehearse(game,poses,"720x960","right",output)
            self.assertEqual(inventory(game),original)
            changed = Project(output/"game")
            self.assertEqual(version(changed.root,"base")[1],original)
            self.assertEqual(report["helper_sha256"],digest(changed.local("rules/arm.ts")))
            self.assertEqual((report["observed"],report["skipped"],report["ticks"]),(81,0,162))
            self.assertNotIn("tracked.json",inventory(changed.root))
            self.assertEqual(changed.cases,Project(game).cases)
            # Compile the actual TS and play past the return to the walking controller.
            result = json.loads(subprocess.check_output([ROOT/"auteur","check",changed.root,
                                                        "--case","duo"],timeout=120))
            self.assertTrue(result["passed"])
            with self.assertRaisesRegex(ValueError,"Custom greeting"):
                rehearse(changed.root,poses,"720x960","right",folder/"again")
            self.assertFalse((folder/"again").exists())
