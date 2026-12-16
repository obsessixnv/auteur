"""Render matched response pictures, verifying every state up to each check."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile

from .project import digest, require


def render(game, spec, export, source, times, prefix):
    stage = spec.get("stage")
    states = (source/"states").read_text().splitlines()
    take = source/"take.log" if prefix != "cue" else game.local(spec["inputs"])
    frames = {}
    # Native frame selection is bounded to six pictures per call.
    for i in range(0, len(times), 6):
        group = times[i:i+6]
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            hashes, images = folder/"hashes", folder/"images"
            args = ["--inputs",take,"--hashes",hashes,"--ticks",str(group[-1]),
                    "--pictures",",".join(map(str, group)),"--size","960x540",
                    "--render","pbr","--out",images]
            if stage:
                args.extend(["--levels",game.local(stage+".levels")])
            game.run("run",args,stage,capture_output=True,text=True,timeout=300)
            require(hashes.read_text().splitlines() == states[:group[-1]+1],
                    f"Picture replay changed a state in {prefix}")
            for tick in group:
                png = (images/f"tick_{tick:06}.png").read_bytes()
                require(png[:8] == b"\x89PNG\r\n\x1a\n" and len(png) <= 4*1024*1024 and
                        int.from_bytes(png[16:20],"big") == 960 and int.from_bytes(png[20:24],"big") == 540,
                        f"Invalid picture for {prefix} at {tick}")
                path = export/f"{prefix}-{tick}.png"
                path.write_bytes(png)
                frames[tick] = dict(file=path.name,sha256=digest(path),
                                    hash=states[tick].split()[1],picture=tick)
    return frames


def illustrate(game, spec, tmp, export, anchor, trials, jobs):
    tick = anchor["picture"]
    anchor["frame"] = render(game,spec,export,tmp,[tick],"cue")[tick]
    held = render(game,spec,export,tmp/"held",[r["check"] for r in trials],"held")

    def draw(row):
        name = f"delay-{row['delay']}"
        t = row["check"]
        row["frame"] = render(game,spec,export,tmp/name,[t],name)[t]
        row["held_frame"] = held[t]

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(draw,trials))
