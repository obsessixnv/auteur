"""Copy selected pictures provided by MCP and check the matching state."""
from pathlib import Path
import shutil
from client import Session
from verify import call, step, state

if not __debug__:
    raise RuntimeError("Run without -O so every assertion executes")
out = Path("../../target/skywire-frames")
out.mkdir(parents=True, exist_ok=True)
for log, start, names, expected in [
    ("duet", 120, {179: "aligned", 180: "next"}, (2, 1, 1, None)),
    ("duet", 1020, {1080: "won"}, (-2, 1, 6, "won")),
    ("partial", 1020, {1080: "lost"}, (2, -1, 5, "lost")),
]:
    with Session(log + ".log") as g:
        step(g, start)
        film = call(g, "film", ticks=60)
        print(log, start, *film.splitlines()[-2:], sep="\n")
        print("hash", state(g, start + 60, *expected))
        pngs = [Path(line) for line in film.splitlines() if line.endswith(".png")]
        assert len(pngs) == 60
        for tick, name in names.items():
            src = pngs[tick - start - 1]
            print(name, src)
            shutil.copyfile(src, out / (name + ".png"))
