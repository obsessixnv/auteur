"""Reproduce the moving silk and optional combat studies in a fresh directory."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from scenes.pennant.make import make


def build(out, bindings):
    make(out)
    world = out / "game.world"
    text = world.read_text().replace("1.view 34", "1.view 15")
    world.write_text("10.stains bind\nvalue.mark 0\n" + text)
    (out / "game.levels").write_text(
        "levels 1\nlevel scene game.world\ncheckpoint scene mark\nlevels.complete\n")
    rules = out / "rules"
    for path in (HERE / "cloth.ts", ROOT / "authoring/combat/motion.ts",
                 ROOT / "authoring/impact/combat/bind.ts"):
        shutil.copyfile(path, rules / path.name)
    subprocess.run([bindings, world, rules / "table.ts"], check=True, timeout=60)


def pressure(out):
    """Matched 0/1/16/64 exact launch cases with the normal startup option."""
    world = (out / "game.world").read_text()
    (out / "stress.world").write_text("world.particles impacts\n" + world)
    (out / "play.keys").write_text("a noop\n")
    (out / "quiet.log").write_text("# Deterministic pressure fixture\n")
    for count in (0, 1, 16, 64):
        rules = out / f"load{count}"
        rules.mkdir()
        for file in ("wind.ts", "bind.ts", "motion.ts", "table.ts"):
            shutil.copyfile(out / "rules" / file, rules / file)
        source = (HERE / "pressure.ts").read_text()
        (rules / "pressure.ts").write_text(f"const transferCount = {count};\n" + source)


def duel(folder, bindings):
    """Keep the real combat rule, sway, spray and sound in both copies."""
    from scenes.wardrobe.make import make as dress

    dress(folder, impact=True, sway=True)
    world = folder / "scene.world"
    original = world.read_text()
    (folder / "bare.world").write_text(original)
    levels = (folder / "game.levels").read_text()
    (folder / "bare.levels").write_text(levels.replace("scene.world", "bare.world"))
    owners = [line.split(".")[0] for line in original.splitlines() if ".deform " in line]
    assert len(owners) == 4
    world.write_text("".join(f"{id}.stains bind\n" for id in owners) + original)
    rules = folder / "rules"
    for name in ("bind.ts", "transfer.ts"):
        shutil.copyfile(ROOT / "authoring/impact/combat" / name, rules / name)
    subprocess.run([bindings, world, rules / "table.ts"], check=True, timeout=60)
    response = rules / "responses.ts"
    text = response.read_text()
    old = "emitImpacts(w, result.contacts, impactSounds())"
    assert text.count(old) == 1
    response.write_text(text.replace(old, """emitCombatImpacts(w, result, {
        ...impactSounds(),
        bind: (w,id,p,n,v,pose) => bindImpact(w,impactBindings,id,p,n,v,pose),
    })"""))


def changed_pixels(a, b):
    """Count pixels with a change above ten levels in any colour channel."""
    from authoring.margins import scanlines

    if a == b:
        return 0
    total = 0
    for left, right in zip(scanlines(a, 1280, 720, 1280), scanlines(b, 1280, 720, 1280), strict=True):
        if left != right:
            total += sum(any(abs(left[i+j] - right[i+j]) > 10 for j in range(3))
                         for i in range(0, len(left), 4))
    return total


def check_duel(eng, folder):
    from scenes.wardrobe.make import retarget

    ticks = [505, 512, 530, 552, 560, 585]
    reference = None
    print("Changed clothing pixels at", *ticks)
    for name, shot in [("shoulder", "shoulder:100"), ("front", "torso:200:38"),
                       ("rear", "torso:200:-108"), ("wide", "duel")]:
        retarget(folder, shot)
        frames = []
        for world, levels, tick, zone in [("scene", "game", 507, 204), ("bare", "bare", 553, 202)]:
            out = f"{name}-{world}"
            result = subprocess.check_output(
                [eng, "run", f"{world}.world", "--levels", f"{levels}.levels", "--rules", "rules",
                 "--ticks", "620", "--requests", str(tick), "--hashes", out + ".hash",
                 "--pictures", ",".join(map(str, ticks)), "--out", out,
                 "--size", "1280x720", "--render", "pbr"], cwd=folder, timeout=180)
            (folder / (out + ".log")).write_bytes(result)
            assert f"request set drill_zone {zone}".encode() in result.splitlines()
            assert f"request effect stain {zone} ".encode() in result
            assert b"request effect pigment " in result and b"request effect stain 116 " in result
            states = (folder / (out + ".hash")).read_bytes().splitlines()
            sounds = [line for line in result.splitlines() if line.startswith(b"sound ")]
            assert len(states) == 621 and sounds
            if reference is None:
                reference = states, sounds
            assert reference == (states, sounds)
            frames.append([(folder / out / f"tick_{t:06}.png").read_bytes() for t in ticks])
        assert frames[0][0] == frames[1][0]
        counts = [changed_pixels(a, b) for a, b in zip(*frames, strict=True)]
        print(name, *counts)
        # The shield and nearer fighter can hide both contacts. Prove each
        # appears on the exposed side and stays visible through the recoil.
        if name == "rear":
            assert min(counts[1:4]) > 100, counts
        if name == "front":
            assert min(counts[4:]) > 500, counts
    print("All 621 states and sound cues matched across eight combat runs.")


def check(eng, folder):
    ticks = [31, 47, 94, 117, 166, 211]
    base = [eng, "run", "game.world", "--levels", "game.levels", "--rules", "rules",
            "--size", "960x540", "--render", "pbr"]

    def run(name, *args, selection=ticks, start=0):
        hashes = name + ".hash"
        result = subprocess.check_output(
            base + ["--ticks", str(215-start), "--hashes", hashes, "--pictures",
                    ",".join(map(str, selection)), "--out", name, *args],
            cwd=folder, timeout=90)
        states = (folder / hashes).read_bytes().splitlines()
        assert len(states) == 216-start
        frames = {t: (folder / name / f"tick_{t:06}.png").read_bytes() for t in selection}
        return result, states, frames

    earned, replay, full = run("take", "--progress", "progress.save")
    assert b"checkpoint mark tick 94 local 94" in earned
    result, restored, pictures = run("resume", "--progress", "progress.save",
                                     selection=ticks[2:], start=94)
    assert b"resumed scene tick 94 local 94" in result
    assert restored == replay[94:]
    assert all(pictures[t] == full[t] for t in ticks[2:])
    # First picture in a new process. No world.particles warmup or previous draw.
    _, cold, late = run("cold", selection=[211])
    assert cold == replay and late[211] == full[211]
    _, reduced, small = run("small", "--blood", "reduced")
    _, off, bare = run("bare", "--blood", "off")
    assert reduced == off == replay
    assert full[31] == small[31] == bare[31]
    assert all(full[t] != bare[t] for t in ticks[1:])
    assert small[47] != bare[47] and small[47] != full[47]
    assert small[211] == bare[211]
    print("216 states per mode, 122 restored states, four matching PNGs and a cold seek.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--bindings", type=Path, required=True, help="stain_bindings executable")
    parser.add_argument("--pressure", action="store_true", help="also build timing cases")
    parser.add_argument("--duel", action="store_true", help="also compare four dressed combat views")
    parser.add_argument("--check", type=Path, help="draw and verify via this eng executable")
    args = parser.parse_args()
    build(args.out, args.bindings.resolve())
    if args.pressure:
        pressure(args.out)
    if args.check:
        check(args.check.resolve(), args.out)
    if args.duel:
        duel(args.out / "duel", args.bindings.resolve())
        if args.check:
            check_duel(args.check.resolve(), args.out / "duel")
