"""Check the material cue bank and an authored replacement through the headless mixer."""
import argparse
from array import array
from math import sqrt
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import wave

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from authoring import impact

RULE = """
rule("sample", w => {
  if (w.tick % 80 !== 0) return;
  const i = w.tick / 80;
  const point = {x: i%2 ? 2 : -2, y: 1, z: 0};
  if (i < 8) {
    const material = ["flesh","plate","mail","steel","wood","stone","water","leather"][i];
    const kind = ["hit","block","parry","hit","wall","wall","wall","hit"][i];
    const options = i === 7 ? {sounds: {blood: "custom"}} : impactSounds();
    emitImpact(w, {material, kind, point, damage: 1, speed: 12,
      normal: {x:0,y:0,z:1}, direction: {x:1,y:0,z:-1}}, options);
  }
  if (i === 8) impactSteps(w,point);
  if (i === 9) impactSteps(w,undefined,point);
  if (i === 10) impactSteps(w,undefined,undefined,point);
});
"""
STEP = 800 * 2
CLIPS = ["blood", "block", "parry", "hotmetal", "wood", "chips", "water",
         "custom", "step", "step", "swing"]


def read(path, channels):
    with wave.open(str(path), "rb") as f:
        assert (f.getframerate(), f.getnchannels(), f.getsampwidth()) == (48000, channels, 2)
        pcm = array("h", f.readframes(f.getnframes()))
    if sys.byteorder != "little":
        pcm.byteswap()
    return pcm


def rms(samples):
    return sqrt(sum(s*s for s in samples) / len(samples)) / 32768


def check(eng, folder):
    rows = impact.sounds(folder)
    files = sorted((folder / "impacts").glob("*.wav"))
    assert len(files) == len(rows.splitlines()) == 27
    assert len({file.read_bytes() for file in files}) == 27
    for path in files:
        sound = read(path, 1)
        assert 12000 <= len(sound) <= 62000
        assert 0.145 < rms(sound[:4320]) < 0.24
        assert abs(sound[-1]) <= 1 and max(map(abs, sound)) <= 26900
    try:
        impact.sounds(folder)
    except FileExistsError:
        pass
    else:
        raise AssertionError("an existing sound bank was overwritten")
    # Independent author-owned PCM, about 90 ms of a rectangular pulse.
    with wave.open(str(folder / "custom.wav"), "wb") as target:
        target.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
        target.writeframes((b"\x00\x18"*80 + b"\x00\xe8"*80)*27)
    source = ROOT / "authoring" / "impact" / "impact.ts"
    shutil.copyfile(source, folder / "rules" / "impact.ts")
    (folder / "rules" / "probe.ts").write_text(RULE)
    (folder / "scene.world").write_text(
        "1.view 40\n1.position 0 1 4\n1.target 0 1 0\n"
        + rows + "sound.custom custom.wav\nworld.complete\n")
    (folder / "game.levels").write_text("levels 1\nlevel scene scene.world\nlevels.complete\n")
    command = [eng, "run", "scene.world", "--rules", "rules", "--levels", "game.levels",
               "--ticks", "880", "--hashes", "hashes"]

    def replay(*args):
        return subprocess.check_output(command + list(args), cwd=folder, timeout=60, text=True)

    trace = replay("--mix", "full", "--without", "custom")
    evidence = (folder / "hashes").read_bytes()
    assert replay("--soundtrack", "again") == trace
    assert (folder / "hashes").read_bytes() == evidence
    samples = read(folder / "full" / "timeline.wav", 2)
    assert len(samples) == 881 * STEP
    assert samples == read(folder / "again" / "timeline.wav", 2)
    assert max(map(abs, samples)) < 32767
    muted = read(folder / "full" / "without" / "timeline.wav", 2)
    assert not any(samples[:STEP])
    calls = re.findall(r"sound (\d+) (\w+) at ", trace)
    assert len(calls) == len(CLIPS), calls
    for i, (clip, (when, name)) in enumerate(zip(CLIPS, calls)):
        assert int(when) == 80*i + 1
        assert name == "custom" if clip == "custom" else name.startswith(f"impact_{clip}_")
        start = int(when) * STEP
        at = samples[start:start + 6*STEP]
        left, right = rms(at[::2]), rms(at[1::2])
        assert min(left, right) > .015, (name, left, right)
        assert (max(left, right)/min(left, right)) > 1.4
        assert (right > left) == bool(i%2)
        if clip == "custom":
            assert not any(muted[start:start + 6*STEP])
        else:
            assert muted[start:start + 6*STEP] == at
        print(f"{when:>3} {name:23} left {left:.4f} right {right:.4f}")
    print(f"{len(files)} distinct 48 kHz mono cues, {len(calls)} positional onsets, "
          "two identical stereo mixes and one isolated custom override")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("eng", type=Path)
    parser.add_argument("--scratch", type=Path, default=ROOT / "target")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch) as out:
        check(args.eng.resolve(), Path(out))
