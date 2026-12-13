"""Assemble synchronized 60 fps comparisons from the two independent takes.

Run observe.py --film first. This file only selects and annotates recorded
frames. The shoe close-up stays at the tick of the old run's deepest corner.
"""
import csv
from hashlib import sha256
import os
from pathlib import Path
import subprocess as sp

from observe import ROOT, CASES, LAST

# Each case gets 900 frames. Both columns always show the same tick.
TIMES = [(t, "6×") for t in range(0, 1200, 6)]
TIMES += [(t, "1×") for t in range(1200, 1500)]
TIMES += [(t, "6×") for t in range(1500, 2340, 6)]
TIMES += [(t, "3×") for t in range(2340, LAST, 3)]
TIMES += [(LAST, "End")] * 70
assert len(TIMES) == 900

WHITE, MUTED, GRID = "F6F8FA", "B7C7DA", "324762"
ORANGE, GREEN = "FFB252", "60E5C5"
HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1600
PlayResY: 900
ScaledBorderAndShadow: yes
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Tag,DejaVu Sans,28,&H00FFFFFF,&H00FFFFFF,&H0,&H0,0,0,0,0,100,100,0,0,1,0,0,4,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def clock(frame):
    seconds, cs = divmod(frame * 100 // 60, 100)
    return f"0:00:{seconds:02}.{cs:02}"


def colour(rgb):
    return rgb[4:6] + rgb[2:4] + rgb[:2]


def points(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    assert [int(r["tick"]) for r in rows] == list(range(LAST+1))
    depth = [max(0., -min(float(r[key]) for key in r if key.startswith("sole_"))) for r in rows]
    return depth, [float(r["box_y"]) for r in rows]


def link(frame, path):
    if path.exists() and path.samefile(frame):
        return
    path.unlink(missing_ok=True)
    os.link(frame, path)


def assemble(take, folder):
    for track in ("old", "fresh", "old-foot", "fresh-foot"):
        (folder/track).mkdir(exist_ok=True, parents=True)
    lines = [HEAD]
    for index, (case, (half, floor, _, _)) in enumerate(CASES.items()):
        offset = 900*index
        data = {side: points(ROOT/f"{case}-{side}.csv") for side in ("old", "fresh")}
        peak = max(range(1200, 1441), key=lambda t: data["old"][0][t])
        assert 45 < peak-1200 < 200

        def caption(x, y, text, size=28, colour_hex=WHITE, align=4, bold=False,
                    mono=False, start=0, stop=900, shape=False, layer=3):
            font = "DejaVu Sans Mono" if mono else "DejaVu Sans"
            tags = (fr"\pos({x},{y})\an{align}\fs{size}\fn{font}\b{int(bold)}"
                    fr"\1c&H{colour(colour_hex)}&")
            if shape:
                tags += r"\p1"
            a, b = clock(offset + start), clock(offset + stop)
            lines.append(f"Dialogue: {layer},{a},{b},Tag,,0,0,0,,{{{tags}}}{text}\n")

        def bar(x, y, width, height, paint, layer=0, **time):
            shape = f"m 0 0 l {width} 0 {width} {height} 0 {height} 0 0"
            caption(x, y, shape, colour_hex=paint, align=7, shape=True, layer=layer, **time)

        caption(28, 33, f"0{index+1}   TWO-PERSON CARRY", 29, WHITE, bold=True)
        displacement = "Floor unchanged" if floor == 0 else f"Floor {floor} mm"
        caption(800, 33, f"20 kg     /     Box {half/2:g} mm     /     {displacement}", 27, MUTED, align=5)
        bar(28, 63, 1544, 2, GRID)
        bar(798, 77, 4, 763, "0D1A2C")
        for j, (side, paint, title) in enumerate((
                ("old", ORANGE, "Reused contacts"), ("fresh", GREEN, "Fresh contacts every tick"))):
            l = 800*j
            depth, heights = data[side]
            maximum = max(depth[1200:1441])
            assert maximum < 50
            caption(l+28, 91, title, 30, paint, bold=True)
            bar(l, 113, 800, 5, paint)
            caption(l+28, 607, f"Right carrier at tick {peak}", 25, WHITE, bold=True)
            caption(l+363, 607, "Peak depth below floor", 25, WHITE, bold=True)
            caption(l+774, 607, f"{maximum:.1f} mm", 26, paint, 6, True, True)
            x, y = l+370, 650
            for mm in (0, 10, 30, 50):
                caption(x-12, y+mm*3, str(mm), 19, MUTED, 6, mono=True)
                bar(x, y+mm*3, 400, 2, "8296B0" if mm == 10 else GRID)
            for tick in (1200, 1320, 1440):
                caption(x+round((tick-1200)*400/240), 823, str(tick), 19, MUTED, 5, mono=True)
            line = "m 0 0 l " + " ".join(
                f"{round(n*400/240)} {max(1, round(3*h))}" for n, h in enumerate(depth[1200:1441]))
            caption(x, y, line+" 400 0 0 0", colour_hex=paint, align=7, shape=True, layer=1)
            src = ROOT/f"{case}-{side}-{take}"
            assert (ROOT/f"{case}-{side}-{take}.hashes").read_bytes() == (ROOT/f"{case}-{side}.hashes").read_bytes()
            for f, (t, speed) in enumerate(TIMES):
                out = f"{offset+f:04d}.png"
                link(src/f"tick_{t:06d}.png", folder/side/out)
                link(src/f"tick_{peak:06d}.png", folder/(side+"-foot")/out)
                if j == 0:
                    caption(1572, 33, f"Tick {t:04d}   {speed:>3}", 26, WHITE, 6, mono=True, start=f, stop=f+1)
                caption(l+774, 91, f"Box height {heights[t]:.2f} m", 24, WHITE, 6,
                        mono=True, start=f, stop=f+1)
                if 1200 <= t <= 1440:
                    bar(x+round((t-1200)*400/240), y-3, 2, 158, WHITE, 2, start=f, stop=f+1)
        bar(28, 846, 1544, 2, GRID)
        for start, end, text in [
            (0, 200, "Same balance rule and motor limits. Only contact reuse differs."),
            (200, 406, "The charts show shoe depth below the floor. The limit is 10 mm."),
            (406, 640, "At tick 1406 the load on the left drops below its starting height."),
            (640, 900, "The two carriers on the right set the box down, let go and step back."),
        ]:
            caption(800, 871, text, 26, WHITE, 5, start=start, stop=end)
    path = folder / "evidence.ass"
    path.write_text("".join(lines))
    return path


def encode(number):
    folder = ROOT/f"cut-{number}"
    labels = assemble(number, folder)
    dest = folder/"comparison.mp4"
    args = ["ffmpeg", "-y", "-v", "error", "-filter_complex_threads", "4"]
    for track in ("old", "fresh", "old-foot", "fresh-foot"):
        args += ["-threads", "2", "-framerate", "60", "-i", folder/track/"%04d.png"]
    graph = ("[0:v]scale=800:450:flags=lanczos,setsar=1[l];"
             "[1:v]scale=800:450:flags=lanczos,setsar=1[r];"
             "[l][r]hstack=inputs=2,pad=1600:900:0:118:color=0x101E32[p];"
             "[2:v]crop=178:116:464:354,scale=296:192:flags=lanczos,setsar=1[a];"
             "[3:v]crop=178:116:464:354,scale=296:192:flags=lanczos,setsar=1[b];"
             "[p][a]overlay=28:638[one];[one][b]overlay=828:638,"
             f"ass=filename={labels},format=yuv420p[out]")
    sp.run([*args, "-filter_complex", graph, "-map", "[out]", "-vframes", "1800",
            "-movflags", "+faststart", "-c:v", "libx264", "-threads", "5", "-crf", "18", dest],
           check=True)
    stats = sp.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                             "stream=width,height,avg_frame_rate,nb_frames,duration", "-of", "csv=p=0", dest],
                            text=True).strip()
    assert stats == "1600,900,60/1,30.000000,1800", stats
    print(number, stats, sha256(dest.read_bytes()).hexdigest(), flush=True)
    return dest


if __name__ == "__main__":
    a, b = encode(1), encode(2)
    assert a.read_bytes() == b.read_bytes()
    print("Both complete cuts match.")
