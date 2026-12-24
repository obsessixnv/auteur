"""Blind listening tests using supplied files. Apply only constant gain."""

import json
import math
import secrets
import subprocess
import tempfile
from pathlib import Path

from core import project

from .keep import need, write


def measure(path):
    # Pad the measurement only, so even sub-400 ms effects have an integration block.
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-nostdin",
        "-i",
        str(path),
        "-vn",
        "-af",
        "apad=pad_dur=0.5,loudnorm=print_format=json",
        "-f",
        "null",
        "-",
    ]
    log = subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=True).stderr
    data = json.loads(log[log.rindex("{") : log.rindex("}") + 1])
    loudness, peak = float(data["input_i"]), float(data["input_tp"])
    need(math.isfinite(loudness) and math.isfinite(peak), f"Unmeasurable audio in {path}")
    return dict(lufs=loudness, true_peak_db=peak)


def build(output, files):
    need(2 <= len(files) <= 8, "Select two to eight local candidates")
    need(not output.exists(), "Choose a new audition directory")
    items = [project.fingerprint(f) for f in files]
    need(len({i["sha256"] for i in items}) == len(items), "Duplicate candidate bytes")
    secrets.SystemRandom().shuffle(items)
    for item in items:
        item.update(measure(project.local(item["path"])))
    target = min(-20, *(i["lufs"] - i["true_peak_db"] - 2 for i in items))
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "test"
        stage.mkdir()
        players = []
        for i, item in enumerate(items):
            letter = chr(65 + i)
            item["choice"] = letter
            gain = target - item["lufs"]
            cmd = [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-i",
                str(project.local(item["path"])),
                "-map_metadata",
                "-1",
                "-vn",
                "-af",
                f"volume={gain}dB",
                "-ar",
                "48000",
                "-c:a",
                "pcm_s24le",
                str(stage / f"{letter}.wav"),
            ]
            subprocess.run(cmd, check=True, timeout=120)
            item["output"] = measure(stage / f"{letter}.wav")
            need(
                item["output"]["true_peak_db"] < 0 and abs(item["output"]["lufs"] - target) <= 0.5,
                "Could not match levels safely",
            )
            players.append(f'<p>{letter} <audio controls src="{letter}.wav"></audio></p>')
        write(stage / "reveal.json", items)
        (stage / "index.html").write_text(
            """<!doctype html><meta charset=utf-8><title>Auteur · Listen</title>
<style>body{background:#121519;color:#eee;max-width:640px;margin:8vh auto;font:18px system-ui;padding:20px}
p{color:#ff9456;display:flex;align-items:center;gap:20px}audio{width:90%}a{color:#a7e4dc}</style>
<h1>Which take belongs in the scene?</h1>Listen at the same volume. Note your choice, what feels convincing and what gives it away.
"""
            + "".join(players)
            + """<a href="reveal.json">Reveal sources after choosing</a>
<script>for(const a of document.querySelectorAll('audio'))a.onplay=()=>{for(const other of document.querySelectorAll('audio'))if(other!==a)other.pause()}</script>""",
            encoding="utf-8",
        )
        stage.rename(output)
    return output / "index.html"
