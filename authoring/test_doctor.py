"""Identify the active engine, including a binary built from different sources."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from .cli import operate
from .doctor import doctor, identify
from .project import ENGINE, ROOT, digest


class Doctor(unittest.TestCase):
    def test_native_version_tracks_compiled_inputs_across_checkouts(self):
        before = identify(ENGINE, ROOT)
        self.assertEqual(before["status"], "current", before)
        self.assertEqual(before["sha256"], digest(ENGINE))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/"copied checkout"
            shutil.copytree(ROOT/"crates", root/"crates")
            for name in ("Cargo.toml", "Cargo.lock", "rust-toolchain.toml", "review/page.html"):
                (root/name).parent.mkdir(exist_ok=True)
                shutil.copyfile(ROOT/name, root/name)
            shader = next((root/"crates/render/src").rglob("*.wgsl"))
            text = shader.read_text()
            shader.write_bytes(text.replace("\n", "\r\n").encode())
            (shader.parent/"notes.txt").write_text("Local notes")
            self.assertEqual(identify(ENGINE, root), before)
            shader.write_text(text+"\n// revision\n")
            changed = identify(ENGINE, root)
            self.assertEqual(changed["status"], "different")
            self.assertEqual(changed["native"], before["native"])
            self.assertNotEqual(changed["checkout"], before["checkout"])
            self.assertEqual(identify(root/"absent", root)["status"], "missing")

    def test_cli_mcp_and_declaration_drift_do_not_mutate_the_game(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = subprocess.check_output([ROOT/"auteur", "doctor"], cwd=root, text=True)
            self.assertEqual(json.loads(out), operate(root, "doctor"))
            self.assertTrue(json.loads(out)["passed"], out)
            api = root/"engine.d.ts"
            api.write_text("// Old declarations\n")
            diagnostic = operate(root, "doctor")
            self.assertFalse(diagnostic["passed"])
            self.assertFalse(diagnostic["declarations_match"])
            self.assertEqual(api.read_text(), "// Old declarations\n")
            self.assertEqual(list(root.iterdir()), [api])

    def test_old_binary_and_compiler_wrapper_remain_selected(self):
        with patch("authoring.doctor._probe", return_value=(None, "eng: usage:")):
            with patch.dict(os.environ, {"AUTEUR_ENGINE": str(ENGINE), "ENG_TSC": str(ROOT/"bad-tsc")}):
                result = doctor()
                self.assertFalse(result["passed"])
                self.assertEqual(result["engine"]["status"], "unidentified")
                self.assertEqual(result["engine"]["selected_by"], "AUTEUR_ENGINE")
                self.assertEqual(result["typescript"]["path"], os.environ["ENG_TSC"])
                self.assertFalse(result["typescript"]["definitions"])
                self.assertEqual(os.environ["AUTEUR_ENGINE"], str(ENGINE))
                self.assertGreaterEqual(len(result["issues"]), 2)
