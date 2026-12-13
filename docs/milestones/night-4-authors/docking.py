"""Test a repair to Whistle Bay without rewriting a scored submission."""
import itertools
from pathlib import Path
import subprocess as sp
import tempfile

GAME = Path(__file__).resolve().parent / "repeat/03/game"
ENG = Path("target/debug/eng")
OLD = "const ready = dx<=(zone.shape.size.x-hull.size.x)/2 && dz<=(zone.shape.size.z-hull.size.z)/2;"
NEW = """const c = Math.abs(Math.cos(angle*Math.PI/180));
    const s = Math.abs(Math.sin(angle*Math.PI/180));
    const width = hull.size.x*c + hull.size.z*s;
    const depth = hull.size.z*c + hull.size.x*s;
    const ready = 2*dx+width <= zone.shape.size.x && 2*dz+depth <= zone.shape.size.z;"""


def voyage(folder, rules, log, ticks):
    snap = folder / "dock.snap"
    sp.run([ENG,"fork",GAME/"game.world","--rules",rules,"--inputs",log,
            "--at-tick",str(ticks),"--out",snap], check=True, timeout=60, capture_output=True)
    lines = snap.read_text().splitlines()
    def read(prefix):
        return next(line[len(prefix):] for line in lines if line.startswith(prefix))
    def box(n):
        tokens = read(f"body {n} static box ").split()
        assert tokens[3]=="at" and tokens[7]=="rot"
        return (float(tokens[0])/2,float(tokens[2])/2,float(tokens[4]),float(tokens[6]),
                float(tokens[9]),float(tokens[11]))
    # Independent check from the actual body quaternion and all four corners.
    w,d,a,b,_,_ = box(20)
    l,r,x,z,y,q = box(100)
    c,s = 1-2*y*y,-2*y*q
    overhang = max(max(abs(x+c*u-s*v-a)-w,abs(z+s*u+c*v-b)-d)
                   for u,v in itertools.product((-l,l),(-r,r)))
    end = next((line for line in lines if line.startswith("outcome ")),"playing")
    return end, int(read("value moored ")), overhang


def main(folder):
    rules = GAME / "rules"
    corrected = folder / "corrected"
    corrected.mkdir()
    src = (rules/"tug.ts").read_text()
    assert src.count(OLD) == 1
    (corrected/"tug.ts").write_text(src.replace(OLD,NEW))
    original = GAME/"win.log"
    slip = folder/"angled.log"
    slip.write_text(original.read_text().rstrip()+"\n328 1 +starboard\n342 1 -starboard\n")
    for code in (rules, corrected):
        clean = voyage(folder,code,original,447)
        assert clean[:2]==("outcome won 23",36) and clean[2] < 0, clean
        assert voyage(folder,code,GAME/"lose.log",144)[0]=="outcome lost 0"
        print(code.name,"original win and loss reproduced",clean)
    before = voyage(folder,rules,slip,447)
    after = voyage(folder,corrected,slip,447)
    assert before[:2]==("outcome won 23",36) and .292 < before[2] < .294, before
    assert after[:2]==("playing",0) and after[2] == before[2], after
    assert voyage(folder,corrected,slip,1800)[0]=="outcome lost 0"
    print("tick 447, metres beyond the dock",before,"->",after,"then tide lost")


if __name__=="__main__":
    with tempfile.TemporaryDirectory(dir="target") as tmp:
        main(Path(tmp))
