"""Build the board by applying ten reversible moves to the solved board."""
from pathlib import Path

here = Path(__file__).resolve().parent
solution = [(2, 4), (0, 7), (7, 5), (1, 0), (3, 5),
            (5, 6), (0, 4), (4, 1), (6, 6), (2, 7)]
lines = [
    "# Crossfade. One gold tile and one fixed blue recess per square.",
    "world.gravity 0 0 0", "value.moves 0", "value.limit 12",
    "50.view 90", "50.position 0 0 180", "50.target 0 0 0",
    "1.body static", "1.shape box 270 270 0.4", "1.position 0 0 -2",
    "1.colour 0.07 0.14 0.21",
]
labels = [
    ("CROSSFADE", 0, 157, 21), ("CLICK A TILE", -230, 35, 12),
    ("FLIP ITS ROW", -230, 5, 12), ("AND COLUMN", -230, -16, 12),
    ("LIT", 230, 66, 14), ("{lit} / 64", 230, 35, 19),
    ("MOVES", 230, -28, 14), ("{moves} / {limit}", 230, -59, 19),
    ("LIGHT EVERY SQUARE", 0, -157, 13)
]
for i, (caption, x, y, size) in enumerate(labels, 60):
    lines += [f"{i}.label {caption}", f"{i}.position {x} {y} 0", f"{i}.size {size}"]

lit = 0
for row in range(8):
    for col in range(8):
        x, y = 32 * col - 112, 112 - 32 * row
        on = sum(c == col or r == row for c, r in solution) % 2 == 0
        lit += on
        for base, kind, z, ink in [
            (100, "static", 0, "0.12 0.32 0.43"),
            (200, "dynamic", 1 if on else -1, "1 0.75 0.16"),
        ]:
            i = base + row * 8 + col
            lines += ["", f"{i}.body {kind}", f"{i}.shape box 28 28 0.4",
                      f"{i}.position {x} {y} {z}", f"{i}.colour {ink}"]
lines += ["", f"value.lit {lit}", "world.complete"]
(here / "game.world").write_text("\n".join(lines)+"\n")

def play(name, moves):
    log = ["0 1 +pointer_inside"]
    for i, (c, r) in enumerate(moves):
        t = 20 * (i+1)
        log += [f"{t} 1 +pointer_x={208 + 32*c} +pointer_y={68 + 32*r} +pointer_click",
                f"{t+1} 1 -pointer_click"]
    (here / (name+".log")).write_text("\n".join(log)+"\n")

play("solve", solution)
play("repeat", [(3, 2)] * 12)
play("outside", [(-1, 0)] * 13)
