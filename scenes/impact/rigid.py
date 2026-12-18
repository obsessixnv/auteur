"""Reproduce the moving rigid receiver study using the combat workshop's original props."""
import argparse
import io
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from scenes.combat import suit

WORLD = """world.sun -.74 .62 .35 1 .829 .639 9600
world.ambient .652 .766 .949 346
world.skylight .582
world.particles impacts
value.mark 0
1.view 33
1.position 0 1 1.32
1.target 0 1 0
5.body static
5.shape box 6 6 .1
5.position 0 1 -1.3
5.colour .073 .086 .095
5.roughness .89
11.body static
11.shape ball .013
11.collision off
11.model combat/blade.gltf
11.position -.476 .47 0
22.body static
22.shape ball .013
22.collision off
22.model combat/helm.gltf
22.position 0 1 0
22.rotation 0 1 0 0
33.body static
33.shape ball .013
33.collision off
33.model combat/helm.gltf
33.position 0 1 0
33.rotation 0 1 0 0
world.complete
"""


def build(out):
    out.mkdir(parents=True)
    art = out / "combat"
    art.mkdir()
    subprocess.run(["node", HERE.parent / "combat/maps.mjs", art, "512"], check=True, timeout=90)
    suit.blade(0, .244, 1.162).write(art, "blade", "Turning sword")
    suit.helm(0).write(art, "helm", "Swept fluted sallet with brass comb")
    (out / "scene.world").write_text(WORLD)
    (out / "game.levels").write_text(
        "levels 1\nlevel scene scene.world\ncheckpoint scene mark\nlevels.complete\n")


def check(eng, folder):
    base = [eng, "run", "scene.world", "--levels", "game.levels", "--rules", HERE / "rigid",
            "--size", "960x540", "--render", "pbr"]
    ticks = [1, 13, 53, 66, 91, 123]

    def run(name, *args, duration=126):
        return subprocess.check_output(
            base + ["--ticks", str(duration), "--hashes", name + ".hash", *args],
            cwd=folder, timeout=90)

    earned = run("take", "--pictures", ",".join(map(str, ticks)), "--out", "take",
                 "--progress", "progress.save")
    assert b"checkpoint mark tick 53 local 53" in earned
    replay = (folder / "take.hash").read_bytes().splitlines()
    assert len(replay) == 127
    resumed = run("resume", "--pictures", "53,66,91,123", "--out", "resume",
                  "--progress", "progress.save", duration=73)
    assert b"resumed scene tick 53 local 53" in resumed
    assert (folder / "resume.hash").read_bytes().splitlines() == replay[53:]
    for t in ticks[2:]:
        name = f"tick_{t:06}.png"
        assert (folder / "resume" / name).read_bytes() == (folder / "take" / name).read_bytes()

    def cuts(name, mode, selection=ticks):
        segments = ",".join(f"{n}:{n}" for n in selection)
        data = io.BytesIO(run(name, "--cuts", segments, "--mix", name, "--stream", "rgba",
                              "--blood", mode))
        frames = {}
        while line := data.readline():
            if line.startswith(b"rgba "):
                _, when, size = line.split()
                assert int(size) == 960*540*4
                frame = data.read(int(size))
                assert len(frame) == int(size)
                frames[int(when)] = frame
        assert list(frames) == selection
        assert (folder / (name + ".hash")).read_bytes().splitlines() == replay
        return frames

    full, small, bare = [cuts(mode, mode) for mode in ("full", "reduced", "off")]
    assert full[123] == cuts("cold", "full", [123])[123]
    assert full[1] == small[1] == bare[1]
    assert full[123] != small[123] == bare[123]

    def changes(frame, tick):
        counts = [0, 0, 0]
        for i, (a, b) in enumerate(zip(frame[tick], bare[tick])):
            if abs(a - b) > 10:
                counts[(i // 4 % 960) // 320] += 1
        return counts

    before, after = changes(full, 13), changes(full, 123)
    assert before[0] > 100 and before[1] > 100 and before[2] == 0, before
    assert after[0] > 100 and after[1] == 0 and after[2] > 100, after
    assert 0 < sum(changes(small, 13))*3 < sum(before)
    print("127 states per cut, 74 restored states, four matching PNGs and one cold cut.")
    print(f"Changed channels in left, centre and right thirds at 13 and 123: {before}, {after}")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--check", type=Path, help="draw and verify via this eng executable")
    args = parser.parse_args()
    build(args.out)
    if args.check:
        check(args.check.resolve(), args.out)
