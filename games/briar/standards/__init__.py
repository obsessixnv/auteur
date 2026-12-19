"""Castle Ilex standards for a parapet socket.

The face is local +Z, the arm extends toward +X. Yaw is measured in degrees
from +Z toward +X. The reverse bears the same device as the face.
"""
from dataclasses import dataclass
import json
from math import cos, isfinite, radians, sin
from pathlib import Path
import subprocess

from atelier.cut import add, rot, ry


@dataclass(frozen=True)
class Standard:
    first: int
    at: tuple
    yaw: float
    gust: float
    torn: bool

    def init(self):
        x, y, z = self.at
        a = radians(self.yaw)
        # One prevailing crosswind. The local sign changes between opposite
        # rails. The opposite direction of the staff also mirrors its leeway.
        sense = 1 if cos(a-.335) >= 0 else -1
        return dict(id=self.first, x=x, y=y, z=z, s=sin(a), c=cos(a),
                    halfS=sin(a/2), halfC=cos(a/2), gust=sense*self.gust,
                    phase=x*.142 + z*.092 - y*.13, curl=x*1.923 - z*.891 + y*.072)

    def bodies(self, bind, posed):
        def vector(numbers):
            return " ".join(f"{n:.10g}" for n in numbers)
        lines = []
        axis = radians(self.yaw)
        for i, p in bind.items():
            n = self.first + i
            position = add(self.at, rot(ry(axis), p))
            orientation = (0, sin(axis/2), 0, cos(axis/2))
            if str(n) in posed:
                position, orientation = posed[str(n)]
            lines.extend([f"{n}.body static", f"{n}.shape ball .008", f"{n}.collision off",
                          f"{n}.position {vector(position)}", f"{n}.rotation {vector(orientation)}"])
        joints = " ".join(str(self.first+i) for i in list(bind)[1:])
        style = "winter" if self.torn else "court"
        lines.extend([f"{self.first}.deform standards/{style}.gltf {joints}",
                      f"{self.first+8}.mount {self.first}",
                      f"{self.first+8}.model standards/staff.gltf"])
        return lines


def _posts(placements):
    result = []
    for i, p in enumerate(placements):
        if i >= 200:
            raise ValueError("Too many standards for the allocated art IDs")
        x, y, z = p["at"]
        yaw = p["yaw"]
        gust = p.get("gust", 1.)
        if not all(map(isfinite, (x, y, z, yaw, gust))) or not 0 <= gust <= 1:
            raise ValueError("Invalid standard position, yaw or gust")
        result.append(Standard(37000+10*i, (x, y, z), yaw, gust, p.get("torn", bool(i%2))))
    return result


def install(t, placements):
    """The owner builds the rail. Flags do not obstruct actors or the camera."""
    _posts(placements)


def _rule(dest, posts):
    # Generate the initial state by evaluating the same wind function as
    # gameplay. A stationary screenshot and tick zero then agree exactly.
    source = Path(__file__).with_name("wind.ts").read_text()
    data = json.dumps([p.init() for p in posts], separators=(",", ":"), allow_nan=False)
    source = source.replace("/* ARRAY */[]", data)
    rules = dest/"rules"
    rules.mkdir(parents=True, exist_ok=True)
    (rules/"standards.ts").write_text(source)
    boot = """
const bind = [[0, 0, 0]], posed = {}
for (let i=1; i<=3; i++)
    for (const x of ilexEdges) bind.push([x, ilexCrossbar-i*ilexReach, 0])
briarStandards({tick: 0, body(id) {
    const p = posed[id] = []
    return {place(...v){ p[0] = v }, turn(...v){ p[1] = v }}
}})
console.log(JSON.stringify({bind, posed}))
"""
    output = subprocess.run(["node", "--input-type=commonjs-typescript", "-"],
                            text=True, input=source+boot, check=True, stdout=subprocess.PIPE,
                            timeout=30)
    frames = json.loads(output.stdout)
    return dict(enumerate(map(tuple, frames["bind"]))), frames["posed"]


def bake(dest: Path, placements, *, draft: bool) -> str:
    """Write standards/ and rules/standards.ts. Call briarStandards(w) each tick."""
    posts = _posts(placements)
    bind, posed = _rule(Path(dest), posts)
    if not posts:
        return ""
    from .loom import Loom
    work = Loom(bind, draft)
    work.save(Path(dest)/"standards", {p.torn for p in posts})
    return "".join(line+"\n" for p in posts for line in p.bodies(bind, posed))
