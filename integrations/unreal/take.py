#!/usr/bin/env python3
"""Start a clean standalone Unreal play session with a keyboard tape."""

import json
import os
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path

from . import provenance
from .observation import (
    HZ,
    capture,
    compile_keys,
    digest,
    require,
    save_json,
    tape,
    trace,
)


def editor():
    root = os.environ.get("UE_ROOT")
    if root:
        path = Path(root).expanduser() / "Engine/Binaries/Linux/UnrealEditor"
        require(
            path.is_file() and os.access(path, os.X_OK),
            "UE_ROOT must contain Engine/Binaries/Linux/UnrealEditor",
        )
        return path.resolve()
    path = shutil.which("UnrealEditor")
    require(path, "Set UE_ROOT to your Unreal Engine folder or add UnrealEditor to PATH")
    return Path(path).resolve()


def options(p):
    p.add_argument("--scenario", default="normal", help="Named test setup from Auteur/plan.json")
    p.add_argument("--by", default="builder", help="Builder name for independent reviews")
    p.add_argument("keys", type=Path, help="Text file with tick and button changes")
    p.add_argument("output", type=Path, help="New take directory")
    p.add_argument("--ticks", type=int, required=True, help="Total time in 60Hz input samples")
    p.add_argument("--frames", help="START:STOP[:STEP] in ticks. Omit for a trace only.")
    p.add_argument("--size", choices=["960x540", "1280x720", "1920x1080"], default="1280x720")
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--keep-raw", action="store_true", help="Leave exact BGRA data in the take")
    p.add_argument(
        "--depth",
        action="store_true",
        help="Measure solid surface depth at marked anchors on captured frames",
    )
    p.add_argument(
        "--audio",
        action="store_true",
        help="Capture the Unreal offline stereo mix, including the gameplay cues",
    )
    p.add_argument(
        "--null", action="store_true", help="A trace without rendering. No screen evidence."
    )


def record(cmd, path, seconds, env):
    with path.open("xb") as log:
        proc = subprocess.Popen(
            cmd, stderr=subprocess.STDOUT, stdout=log, env=env, start_new_session=True
        )
        try:
            rc = proc.wait(timeout=seconds)
        except BaseException:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
                try:
                    proc.wait(12)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()
            raise
    require(rc == 0, f"Unreal returned {rc}. Check {path}")


def encode(raw, out, dims, frames):
    length = len(frames)
    w, h = dims
    require(raw.stat().st_size == w * h * 4 * length, "Truncated or oversized raw framebuffer")
    clip = out / "take.mp4"
    run = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pixel_format",
        "bgra",
        "-video_size",
        f"{w}x{h}",
        "-framerate",
        f"{HZ}/{frames.step}",
        "-i",
        str(raw),
        "-frames:v",
        str(length),
        "-an",
        "-vcodec",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "veryfast",
        "-crf",
        "15",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(clip),
    ]
    subprocess.run(run, check=True, timeout=180)
    count = int(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=nb_frames",
                "-of",
                "csv=p=0",
                str(clip),
            ],
            text=True,
            timeout=15,
        )
    )
    require(count == length, "Encoded frame count mismatch")
    return clip


def collect_mix(work, out, ticks):
    """Retain the complete stereo master and audit the simulation clock."""
    path = work / "mix.f32"
    info = work / "mix.info"
    require(
        path.is_file() and info.is_file(), "No offline master. Build the audio-capable observer."
    )
    rate, channels, total = map(int, info.read_text().split())
    require(rate == 48000 and channels == 2, "Expected a 48 kHz stereo mix")
    require(
        total % channels == 0 and 4 * total == path.stat().st_size, "Unexpected master buffer size"
    )
    expected = ticks * (rate // HZ)
    frames = total // channels
    # The Unreal mixer renders whole 160-sample blocks and may round up once.
    require(
        abs(frames - expected) <= 160,
        f"Audio clock drifted: {frames} samples for {expected} expected",
    )
    import math

    peak = 0.0
    with path.open("rb") as src:
        while chunk := src.read(256 * 1024):
            samples = memoryview(chunk).cast("f")
            require(all(map(math.isfinite, samples)), "Non-finite audio")
            peak = max(peak, abs(min(samples)), abs(max(samples)))
    summary = dict(
        rate=rate,
        channels=channels,
        frames=frames,
        expected=expected,
        peak=round(peak, 6),
        padding=frames - expected,
    )
    target = out / "mix.wav"
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-n",
        "-f",
        "f32le",
        "-ar",
        str(rate),
        "-ac",
        str(channels),
        "-i",
        str(path),
        "-af",
        f"apad=whole_len={expected},atrim=end_sample={expected}",
        "-c:a",
        "pcm_f32le",
        str(target),
    ]
    subprocess.run(cmd, check=True, timeout=140)
    return summary


def add_sound(clip, mix, frames):
    """Align the gameplay recording to the actual sampled video, retaining all original ticks in the WAV."""
    target = clip.with_name("audition.mp4")
    start = frames.start * (48000 // HZ)
    end = (frames.start + len(frames) * frames.step) * (48000 // HZ)
    run = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-n",
        "-i",
        str(clip),
        "-i",
        str(mix),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-af",
        f"atrim=start_sample={start}:end_sample={end},asetpts=PTS-STARTPTS",
        "-c:a",
        "aac",
        "-b:a",
        "224k",
        "-movflags",
        "+faststart",
        str(target),
    ]
    subprocess.run(run, check=True, timeout=140)
    result = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,duration,nb_frames",
            "-of",
            "json",
            str(target),
        ],
        text=True,
        timeout=15,
    )
    streams = {s["codec_type"]: s for s in json.loads(result)["streams"]}
    require("audio" in streams and "video" in streams, "Missing video or audio")
    require(int(streams["video"]["nb_frames"]) == len(frames), "Audio mux lost video frames")
    v = float(streams["video"]["duration"])
    a = float(streams["audio"]["duration"])
    require(abs(a - v) < 0.03 + frames.step / HZ, "Audio and picture do not finish together")
    target.replace(clip)


def run(a, host):
    out = a.output.resolve()
    text = a.keys.read_text()
    frames = capture(a.frames, a.ticks)
    native = tape(text, a.ticks, frames)
    require(a.timeout > 0 and a.timeout <= 1200, "Timeout outside 1–1200 s")
    require(not a.depth or frames, "--depth requires --frames")
    require(not (a.null and frames), "No screenshots with null RHI")
    require(not out.exists(), "Choose a new take directory")
    require(a.by.strip(), "Supply the builder name")
    scenario, env = provenance.setup(a.scenario)
    build = provenance.build(host)
    engine = editor()
    require(
        not (frames or a.audio) or (shutil.which("ffmpeg") and shutil.which("ffprobe")),
        "Install FFmpeg first",
    )
    w, h = map(int, a.size.split("x"))
    out.mkdir(parents=True)
    (out / "keys.txt").write_text(text)
    (out / "tape.txt").write_text(native)
    byte_count = 4 * w * h * len(frames)
    if a.depth:
        byte_count += (320 * 180 * 4 + 4) * len(frames) + 8
    scratch = Path("/dev/shm")
    fast = (
        scratch.is_dir()
        and os.access(scratch, os.W_OK)
        and byte_count + 1500 * 1024**2 < shutil.disk_usage(scratch).free
    )
    scratch = scratch if fast else out
    require(
        shutil.disk_usage(scratch).free > byte_count + 128 * 1024**2,
        "Insufficient room for raw frame buffer",
    )
    with tempfile.TemporaryDirectory(prefix="ue-take-", dir=scratch) as root:
        work = Path(root)
        (work / "tape.txt").write_text(native)
        cmd = [
            str(engine),
            str(host),
            "-game",
            "-Unattended",
            "-NoSplash",
            "-NoSound",
            "-NoLiveCoding",
            "-NoP4",
            "-NoVSync",
            "-NoScreenMessages",
            "-NoLogTimes",
            "-stdout",
            "-NoLoadingScreen",
            "-ForceRes",
            "-windowed",
            "-NullRHI" if a.null else "-RenderOffscreen",
            f"-ResX={w}",
            f"-ResY={h}",
            f"-AuteurReviewDir={work}",
            "-ExecCmds=r.ScreenPercentage 100",
        ]
        if a.depth:
            cmd.append("-AuteurReviewDepth")
        if a.audio:
            cmd.remove("-NoSound")
            cmd.extend(
                [
                    "-EnableSound",
                    "-AuteurReviewAudio",
                    "-DeterministicAudio",
                    "-AudioCallbackBufferFrameSize=160",
                ]
            )
        start = time.monotonic()
        record(cmd, out / "unreal.log", a.timeout, env)
        elapsed = time.monotonic() - start
        require(
            (work / "trace.tsv").is_file(), f"Observer did not finish. Check {out / 'unreal.log'}"
        )
        shutil.copyfile(work / "trace.tsv", out / "trace.tsv")
        rows, dims = trace(out / "trace.tsv", a.ticks, frames, compile_keys(text, a.ticks))
        depth = None
        if a.depth:
            from .sight import witnesses

            depth = witnesses(work / "depth.f32", rows, frames, dims)
        with (out / "samples.jsonl").open("w") as stream:
            for row in rows:
                stream.write(json.dumps(row, allow_nan=False, separators=(",", ":")) + "\n")
        items = ["keys.txt", "trace.tsv", "samples.jsonl", "tape.txt"]
        sound = None
        if a.audio:
            sound = collect_mix(work, out, a.ticks)
            items.append("mix.wav")
        if frames:
            require(dims == (w, h), f"Requested {w}x{h}, observed {dims}")
            raw = work / "pixels.bgra"
            items.append(encode(raw, out, dims, frames).name)
            if a.audio:
                add_sound(out / "take.mp4", out / "mix.wav", frames)
            if a.keep_raw:
                shutil.move(raw, out / "pixels.bgra")
                items.append("pixels.bgra")
                if a.depth:
                    shutil.move(work / "depth.f32", out / "depth.f32")
                    items.append("depth.f32")
        evidence = dict(
            format=1,
            builder=a.by.strip(),
            scenario=scenario,
            build=build,
            runtime=provenance.diagnostics(out / "unreal.log"),
            hz=HZ,
            steps=a.ticks,
            frames=list(frames),
            size=dims,
            rendered=not a.null,
            seconds=round(elapsed, 3),
            files={k: digest(out / k) for k in items},
        )
        if depth:
            evidence["depth"] = depth
        if sound:
            evidence["audio"] = sound
        save_json(out / "receipt.json", evidence)
    print(f"{a.ticks} samples · {len(frames)} images · {elapsed:.2f} s in Unreal")
    print(out / "samples.jsonl")
    if frames:
        print(out / "take.mp4")
