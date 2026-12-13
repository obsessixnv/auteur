"""Run the author guide's example and reload the two refused first launches."""
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile

from score import restored, HASH
from studio import HERE, ROOT, ENG


def first(index):
    with (HERE / "strict" / index / "wire.jsonl").open() as stream:
        return json.loads(next(stream))["launch"]


def load(game):
    program = Path(os.getenv("ENG", ENG)).resolve()
    return sp.run([program, "live", "game.world", "--rules", "rules", "--inputs", "win.log"],
                  input="status\nquit\n", text=True, cwd=game, timeout=60, capture_output=True)


def main():
    guide = (ROOT / "docs/game-author.md").read_text()
    [snippet] = [s for s in re.findall(r"^```python\n(.*?)^```", guide, re.S|re.M)
                 if "world.complete" in s and "seen" in s]

    def example(game):
        return sp.run([sys.executable, "-B", "-c", snippet], cwd=game, timeout=10,
                      text=True, capture_output=True)

    for i in range(1,11):
        answer = example(HERE / "strict" / f"{i:02}" / "game")
        assert answer.returncode == 0, answer.stderr
    with tempfile.TemporaryDirectory(dir=ROOT / "target") as tmp:
        for text in ("", "value.a 3", "world.complete # extra", "world.complete\n# later",
                     "world.complete\nworld.complete", "value.a 1\nvalue.a 2\nworld.complete"):
            (Path(tmp) / "game.world").write_text(text)
            assert example(tmp).returncode != 0
    print("Guide example accepted 10 deliveries and rejected 6 incomplete or duplicate examples")
    launch = first("02")
    with restored(launch, launch["revision"]) as game:
        answer = example(game)
        error = answer.stderr.splitlines()[-1]
        assert answer.returncode and "210.body" in error and "509" in error
        refused = load(game)
        assert refused.returncode and "210.body" in refused.stderr and "509" in refused.stderr
        print("02", error, "|", refused.stderr.strip())
    launch = first("03")
    with restored(launch, launch["revision"]) as game:
        refused = load(game)
        assert refused.returncode and "disc18.gltf" in refused.stderr and "0.0081" in refused.stderr
        print("03", refused.stderr.strip())
        file = game / "models/disc18.recipe"
        original = file.read_text()
        assert "scale 0.090000" in original
        file.write_text(original.replace("scale 0.090000", "scale 1"))
        ready = load(game)
        assert ready.returncode == 0 and HASH.search(ready.stdout)[1] == "0", ready.stderr
        print("03 scratch copy, changed only disc18.recipe to scale 1.", HASH.search(ready.stdout)[0])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
