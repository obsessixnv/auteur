"""Public interface tests. No Unreal Editor, Blender or external services required."""

import json
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "auteur"


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.game = Path(tmp.name) / "Game with spaces"
        self.game.mkdir()
        self.run_cli("init")

    def run_cli(self, *args, code=0, stdin=None):
        p = subprocess.run(
            [sys.executable, str(CLI), "--project", str(self.game), *args],
            capture_output=True,
            text=True,
            input=stdin,
            timeout=15,
        )
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        return p.stdout

    def test_use_complete_brief(self):
        source = self.game / "my idea.md"
        data = "# Příběh\r\n\r\n  Keep this spacing.  ".encode()
        source.write_bytes(data)
        self.run_cli("new-game", "Fresh", "--unreal", "Fresh", "--idea-file", source.name)
        self.assertEqual((self.game / "Fresh/Auteur/brief.md").read_bytes(), data)
        self.assertEqual(source.read_bytes(), data)
        self.assertTrue((self.game / "Fresh/Fresh.uproject").is_file())

    def test_invalid_brief_leaves_no_project(self):
        args = ("new-game", "Fresh", "--idea-file", "idea.txt")
        self.run_cli(*args, code=2)
        for data in (b"  ", b"\xff", b"\x00"):
            (self.game / "idea.txt").write_bytes(data)
            self.run_cli(*args, code=2)
        self.run_cli(*args, "--idea", "short", code=2)
        self.assertFalse((self.game / "Fresh").exists())

    def test_handoff(self):
        brief = self.game / "Auteur/brief.md"
        brief.write_text("A tenser opening")
        self.run_cli("init")
        self.run_cli(
            "handoff", "builder", "reviewer", "Watch the gate", "--evidence", "Auteur/brief.md"
        )
        self.run_cli("handoff", "reviewer", "builder", "Check the timing")
        self.run_cli("handoff", "reviewer", "reviewer", "No", code=2)
        data = json.loads(self.run_cli("context"))
        self.assertEqual(data["brief"], "A tenser opening")
        self.assertEqual(len(data["handoffs"]), 2)
        evidence = data["handoffs"][0]["evidence"][0]
        self.assertEqual(evidence["path"], "Auteur/brief.md")
        self.assertEqual(len(evidence["sha256"]), 64)

    def test_asset_revision(self):
        with wave.open(str(self.game / "bell.wav"), "wb") as w:
            w.setparams((1, 2, 48000, 0, "NONE", ""))
            w.writeframes(bytes(480))
        delivery = self.game / "bell.uasset"
        delivery.write_bytes(b"fixture")
        args = ["asset", "bell.wav", "--delivery", delivery.name, "--rights", "own recording"]
        self.run_cli(*args)
        self.assertEqual(json.loads(self.run_cli("context"))["assets"][0]["audio"]["frames"], 240)
        delivery.write_bytes(b"revision")
        self.assertEqual(json.loads(self.run_cli("audit", code=1))["changed"], ["bell.uasset"])
        self.run_cli(*args)
        self.assertEqual(json.loads(self.run_cli("audit")), dict(assets=1, changed=[]))
        delivery.unlink()
        self.run_cli("audit", code=1)

    def test_plugin_never_clobbers(self):
        self.run_cli("install", code=2)
        (self.game / "First.uproject").write_text("{}")
        self.run_cli("install")
        self.run_cli("install")
        plugin = self.game / "Plugins/Auteur/Auteur.uplugin"
        self.assertEqual(
            json.loads(plugin.read_text())["Modules"][0]["TargetAllowList"], ["Editor"]
        )
        plugin.write_text("local edits")
        self.run_cli("install", code=2)
        self.assertEqual(plugin.read_text(), "local edits")
        (self.game / "Second.uproject").write_text("{}")
        self.run_cli("install", code=2)

    def test_mcp(self):
        outside = self.game.parent / "outside"
        outside.mkdir()
        calls = [
            ("initialize", dict(protocolVersion="2025-03-26")),
            ("tools/list", {}),
            ("tools/call", dict(name="context")),
            ("tools/call", dict(name="inspect", arguments={"take": "../outside"})),
            ("tools/call", dict(name="install")),
            ("ping", {}),
        ]
        lines = [
            json.dumps(dict(jsonrpc="2.0", id=i, method=m, params=params))
            for i, (m, params) in enumerate(calls)
        ]
        lines.insert(1, json.dumps(dict(jsonrpc="2.0", method="notifications/initialized")))
        replies = list(
            map(json.loads, self.run_cli("mcp", stdin="\n".join(lines) + "\n").splitlines())
        )
        self.assertEqual(len(replies), 6)
        self.assertEqual(replies[0]["result"]["protocolVersion"], "2025-03-26")
        self.assertEqual(
            {t["name"] for t in replies[1]["result"]["tools"]},
            {"inspect", "context", "sight", "audit", "motion", "gate"},
        )
        self.assertIn("brief", replies[2]["result"]["content"][0]["text"])
        self.assertTrue(replies[3]["result"]["isError"])
        self.assertIn("inside", replies[3]["result"]["content"][0]["text"])
        self.assertEqual(replies[4]["error"]["code"], -32602)
        self.assertEqual(replies[5]["result"], {})
