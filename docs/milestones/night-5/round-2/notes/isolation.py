"""Rehearse two games together. Break saved manifests, then read the other game.

Run from the checkout root with a built eng and a fresh path under target.
"""
import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
import random
from shutil import copyfile
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "notes"))
from check import ENG, check, generate, mcp, metadata


def run(project, *args, stdin=None, success=True):
    p = subprocess.run([ENG, *args], cwd=project, input=stdin, text=True,
                       capture_output=True, timeout=180)
    check((p.returncode == 0) == success, args, p.stdout[-300:], p.stderr[-500:])
    return p


def trial(project):
    good = "game.world"
    other = "other/game.world"
    seeds = range(93810, 93830)
    _, words, stop = generate(project, 81981)
    # Even identical worlds with the same basename have independent notes.
    (project / "other").mkdir()
    copyfile(project / good, project / other)
    (project / "other/director.txt").write_text("".join(
        f"{i} save A {seed}\n" for i, seed in enumerate(seeds, start=1)))
    for world, end in [(good, stop), (other, len(seeds) + 2)]:
        folder = Path(world).parent
        run(project, "play", world, "--for", str(end), "--audio", "off", "--pad", "off",
            "--inputs", "move.log", "--keys", "off.keys",
            "--rehearse-notes", folder / "director.txt")

    def listing(world):
        return run(project, "live", world, stdin="notes\nquit\n")

    def page(world, name, success=True):
        return run(project, "review", world, world, "--ticks", "1",
                   "--out", name, success=success)

    clean = listing(good).stdout
    ready = clean.splitlines()[-1]
    keep = metadata(clean)
    change = metadata(listing(other).stdout)
    check([n["text"] for n in keep] == list(words.values()), "wrong game")
    check([n["text"] for n in change] == [f"A {s}" for s in seeds], "missing rehearsals")
    check(all(n["rehearsal"] for n in keep + change), "unexpected real note")
    page(good, "before.html")
    before = (project / "before.html").read_bytes()
    data = json.loads(before.split(b"const DATA = ", 1)[1].split(b";\n", 1)[0])
    expected = []
    for note in keep:
        png = base64.b64encode((project / note["picture"]).read_bytes()).decode()
        expected.append(dict(note, picture="data:image/png;base64," + png))
    check(data["notes"] == expected, "wrong pictures in original page")

    for seed, row in zip(seeds, change, strict=True):
        key = row["id"]
        record = project / "review/notes" / key
        manifest = record / "note.json"
        original = manifest.read_bytes()
        at = random.Random(seed).randrange(len(original))
        bad = bytearray(original)
        bad[at] ^= 1
        try:
            manifest.write_bytes(bad)
            error = listing(other).stdout
            check(error.startswith("error ") and key in error and not metadata(error), seed, error)
            result = listing(good)
            check(result.stdout == clean and key in result.stderr, seed, result.stderr)
            name = f"good-{seed}.html"
            result = page(good, name)
            check(key in result.stderr and (project / name).read_bytes() == before,
                  seed, "page changed or warning lost")
            mcp(project, keep, ready)
            if seed == seeds.start:
                manifest.write_bytes(b"{")
                error = page(other, "refused.html", success=False)
                check(key in error.stderr and not (project / "refused.html").exists(),
                      seed, "damaged game got a page")
                result = page(good, "bad-json.html")
                check(key in result.stderr and (project / "bad-json.html").read_bytes() == before,
                      seed, "invalid JSON affected another game")
            print(seed, key, "byte", at, "isolated, live MCP page matched", flush=True)
        finally:
            manifest.write_bytes(original)
    check(metadata(listing(other).stdout) == change, "restored notes changed")
    check(not (project / "review/records").exists(), "unexpected decision")
    print(len(change), "damaged notes isolated, original page SHA256", sha256(before).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    project = parser.parse_args().project.resolve()
    check(project.is_relative_to(Path("target").resolve()) and not project.exists(),
          "use a fresh directory under target")
    trial(project)
