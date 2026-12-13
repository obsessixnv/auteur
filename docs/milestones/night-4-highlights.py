"""Replay the three duration attacks and reuse a highlight folder with no sound."""
from pathlib import Path
import subprocess as sp
import tempfile
import wave

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT / "docs/milestones/night-4-authors/new/09/game"
ENG = ROOT / "target/debug/eng"


def test(folder):
    source = folder / "session.log"
    cut = folder / "cut"
    log = (GAME / "win.log").read_text()

    def run(n, commands, seconds, *options):
        source.write_text(f"# played with `eng play game.world`: {n} ticks\n" + commands)
        return sp.run([ENG, "highlight", "game.world", "--rules", "rules", "--inputs", source,
                       "--out", cut, "--size", "160x90", "--seconds", str(seconds), *options],
                      cwd=GAME, text=True, capture_output=True, timeout=120)

    for recorded, requested, seconds in [(1799,1800,30), (291,351,5)]:
        result = run(recorded, log, seconds, "--include", "result", "--ticks", str(requested))
        assert result.returncode and "exceeds the recorded duration" in result.stderr, result.stderr
        assert not cut.exists()
        print(result.stderr.strip())
    restart = log.replace("291 1 -pointer_click", "291 1 -pointer_click +retry\n292 1 -retry")
    result = run(351, restart, 5, "--include", "result")
    assert result.returncode and "same result and score" in result.stderr, result.stderr
    assert not cut.exists()
    print(result.stderr.strip())
    result = run(351, log, 5, "--include", "result")
    assert result.returncode == 0 and "result won 3 at tick 291" in result.stdout, result.stderr
    track = cut / "soundtrack.wav"
    with wave.open(str(track), "rb") as wav:
        assert wav.getnframes() == 240000 and wav.getframerate() == 48000
    print("351 ticks including 60 after win accepted,", track.stat().st_size, "audio bytes")
    result = run(60, "", 1)
    assert result.returncode == 0 and not track.exists(), result.stderr
    assert "60 frames, view " in (cut / "highlight.txt").read_text()
    video = cut / "film.mp4"
    if video.exists():
        streams = sp.check_output(["ffprobe", "-v", "error", "-show_entries",
                                   "stream=codec_type,nb_frames", "-of", "csv=p=0", video], text=True)
        assert streams.strip() == "video,60", streams
        print("silent replacement in same folder, 60 pictures in MP4, no audio stream or WAV")
    else:
        print("silent replacement in same folder, no WAV, MP4 unavailable")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    with tempfile.TemporaryDirectory(dir=ROOT / "target") as temp:
        test(Path(temp))
