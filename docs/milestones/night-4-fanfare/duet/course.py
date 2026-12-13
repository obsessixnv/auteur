"""Assemble the third course in its own folder, with the original physics and art."""
from decimal import Decimal as D
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build import edition, stage, ROOT


def shift(row, number, x=0, y=0):
    """Reuse a visible part with the same offsets in another span."""
    key, data = row.split(" ", 1)
    field = key.split(".")[1]
    if field == "position":
        a, b, z = data.split()
        data = f"{D(a)+D(x)} {D(b)+D(y)} {z}"
    return f"{number}.{field} {data}"


# A high bell must fit between the burner and the fully raised basket.
# Its five parts all count, including the pale rim and hanging clapper.
HIGH = """220.body static
220.shape ball 0.16
220.position 37.4 -2.046 0.45
220.colour 0.02 0.97 0.98
221.body static
221.shape ball 0.046
221.position 37.4 -1.92 0.40
221.colour 0.20 0.15 0.28
222.body static
222.shape box 0.44 0.055 0.08
222.position 37.4 -2.135 0.61
222.colour 1 0.97 0.77
223.body static
223.shape ball 0.049
223.position 37.4 -2.185 0.47
223.colour 0.02 0.97 0.98
224.body static
224.shape ball 0.045
224.position 37.35 -2.00 0.59
224.colour 1 0.97 0.77"""


def level(text):
    rows = []
    # The roof and tent move together. Three trusses now carry the
    # low bridge. Its centre is 35.8 m, width 9.6 m, underside 0.02 m.
    for row in text.splitlines():
        key = row.partition(" ")[0]
        if key == "value.second":
            rows.append("value.third 0")
        head = key.partition(".")[0]
        if not head.isdigit():
            rows.append(row)
            continue

        n = int(head)
        if n in (104, 150, 9105) or 1200 <= n < 1300 or 1600 <= n < 1700:
            row = shift(row, n, 8)
        if n == 103 or 1500 <= n <= 1502:
            row = shift(row, n, "4.3", "-0.23").replace(".shape box 3 ", ".shape box 9.6 ")
        if 1503 <= n <= 1524:
            for i, x in enumerate(("1.1","4.3","7.5")):
                rows.append(shift(row, n if i==1 else 1800 + 100*i + n-1500, x, "-0.23"))
            continue
        if n == 9101:
            for i, (x, label) in enumerate(zip(("1.1","4.3","7.5"),
                                                 ("STAY LOW","REEL UP","STAY LOW"))):
                rows.append(shift(row, 9120+i, x, "-0.23").replace("BRIDGE 2", label))
            continue
        if 210 <= n <= 214:
            if key == "210.body":
                rows.append(HIGH)
            row = shift(row, n, "2.8")
        if n in (3900,3901):
            row = row.replace(".shape box 80 ", ".shape box 88 ")

        # Keep the cap of the envelope within its flight circle.
        # Bring the passenger to the face of the basket, inside its
        # collision outline, including the brim of the small hat.
        row = {
            "20.position": "20.position 0 0.82 0",
            "42.shape": "42.shape box 0.78 0.11 0.08",
            "47.position": "47.position -0.02 -2.35 0.38",
            "48.position": "48.position 0.085 -2.36 0.504",
            "49.position": "49.position -0.05 -2.22 0.38",
        }.get(key, row)
        rows.append(row)
    assert rows[-1] == "world.complete"
    return "\n".join(rows) + "\n"


def rules(source):
    start = source.index("  if (!hit) {\n    for (let i = 0; i < 2; i++)")
    end = source.index("  const won =",start)
    source = source[:start] + """  if (!hit) {
    const next = bellsAtBasket(w, bells, bx, by, halfWidth, halfHeight, rope);
    hit = next.miss;
    bells = next.count;
  }
""" + source[end:]
    for before, after in [
        ('"BELL RUN"', '"DUET"'),
        ('bells + "/2"', 'bells + "/3"'),
        ('"WON!  FIVE GATES AND BOTH BELLS"', '"WON!  FIVE GATES AND THREE BELLS"'),
        ('hit === 4 ?', '''hit === 8 ? "LOST! P2 REEL UP EARLIER FOR THE HIGH BELL" :
      hit === 7 ? "LOST! VENT AND LOWER EARLIER FOR THE BELL" :
      hit === 6 ? "LOST! P2 REEL UP FOR THE HIGH BELL" :
      hit === 5 ? "LOST! P1 VENT MORE TO REACH THE LOW BELL" :
      hit === 4 ?'''),
        ("REEL UP FOR ROOFS - LOWER TO RING BOTH BELLS", "REEL UP FOR ROOFS - RING ALL THREE BELLS"),
        ("bells === 2", "bells === 3"),
        ("y + .78, 0", "y + .70, 0"),
        ("by + .33, .1", "by - .03, .38"),
        ("by + .32, .224", "by - .04, .504"),
        ("by + .46, .1", "by + .10, .38"),
    ]:
        if source.count(before)!=1:
            raise ValueError(f"Different parade near {before!r}")
        source = source.replace(before,after)
    return source + "\n" + (HERE / "bells.ts").read_text()


def build():
    files = edition()
    files["game.world"] = level(files["game.world"].decode()).encode()
    files["rules/parade.ts"] = rules(files["rules/parade.ts"].decode()).encode()
    files["win.log"] = (HERE / "win.log").read_bytes()
    # The submitted late-winch recording is still a loss at the second roof.
    return stage(files)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    print(build())
