"""Place sixteen moving rows. All 512 pieces are present on the first frame."""
from pathlib import Path

here = Path(__file__).resolve().parent
scene = """# Sift. Collect round gold fruit, avoid the rotating blue husks.
world.gravity 0 0 0
value.fruit 0
value.husks 0
value.target 54
value.score 0
value.sorted 0
value.step 0.125

1.body dynamic
1.shape box 2 0.16 0.15
1.position 0 -3 0.4
1.colour 1 0.95 0.78
2.body static
2.shape box 16.9 8.3 0.08
2.position 0 0.45 -0.5
2.colour 0.05 0.12 0.2
50.view 28.072487
50.position 0 0 20
50.target 0 0 0

60.label SIFT
60.position -6.4 -4.25 0
60.size 0.55
61.label SCORE {score} / {target}
61.position 0 -4.25 0
61.size 0.4
62.label SORTED {sorted}
62.position 5.85 -4.25 0
62.size 0.34
"""
centres = [0, -1, -2, -3, -4, -3, -2, -1, 0, 1, 2, 3, 4, 3, 2, 1]
rows = [scene]
recording = []
for r, centre in enumerate(centres):
    y = -1.8 + r * 0.4
    for c in range(32):
        i = 100 + 32 * r + c
        x = (c - 15.5) * 0.5
        fruit = abs(x - centre) < 1
        shape = "ball 0.17" if fruit else "box 0.18 0.18 0.08"
        colour = "1 0.75 0.1" if fruit else "0.12 0.52 0.65"
        spin = 0 if fruit else (1 if c % 2 else -1) * (r + 10) / 10
        rows.append(f"""{i}.body dynamic
{i}.shape {shape}
{i}.position {x:g} {y:g} 0
{i}.velocity 0 -1 0
{i}.angular_velocity 0 0 {spin:g}
{i}.colour {colour}
""")
    if r:
        move = "left" if centres[r-1] > centre else "right"
        t = 75 + (r-1) * 24
        recording.extend([f"{t} 1 +{move}", f"{t+8} 1 -{move}"])

(here / "game.world").write_text("\n".join(rows)+"\nworld.complete\n")
(here / "harvest.log").write_text("\n".join(recording)+"\n")
(here / "still.log").write_text("# Staying in the centre lets many husks through.\n")
