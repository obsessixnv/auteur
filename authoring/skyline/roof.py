"""Architectural joins read the original roof stations instead of duplicating a town plan."""
from math import cos, pi, sin, tau
from pathlib import Path
from random import Random

from ..architecture import read
from ..architecture.mesh import Batch
from ..architecture.space import Frame, ZERO, count, mul, seed_for, vector
from .layers import Layer


def _lamp(rng):
    return rng.choice(("ashes", "ashes", "glass", "frost", "shadow", "shadow"))


def _dial(layer, radius, lit="tracery", segments=16):
    """Octofoil vent in a projecting toothed bezel."""
    angles = [i*tau/segments for i in range(segments)]
    unit = [(cos(a),sin(a)) for a in angles]
    rim = [(radius*x,radius*y,0) for x,y in unit]
    edge = [(1.157*x,1.157*y,-radius*.135) for x,y,_ in rim]
    lip = [(x,y,-radius*.396) for x,y,_ in edge]
    uv = [(.5+x*.494,.5-y*.494) for x,y in unit]
    for i in range(segments):
        layer.face(lit, (ZERO,rim[i-1],rim[i]), ((.5,.5),uv[i-1],uv[i]))
        layer.face("gilding" if i % 2 else "ridge", (rim[i-1],edge[i-1],edge[i],rim[i]))
        layer.face("iron", (edge[i-1],lip[i-1],lip[i],edge[i]))


def _dormer(layer, light):
    layer.block("frame", (0,.298,-.508), (.834,.59,1.072), bottom=False, top=False)
    layer.face("slate", [(-.42,.59,.041),(.42,.59,.041),(0,1.193,.041)])
    for side in (-1,1):
        layer.beam("ridge", (.546*side,.471,.106), (0,1.234,.106), .095)
        roof = [(-.519,.485,.08),(0,1.222,.08),(0,1.222,-1.06),(-.519,.485,-1.06)]
        if side > 0:
            roof = [(-x,y,z) for x,y,z in roof][::-1]
        layer.face("slate", roof)
    layer.pane(light, 0,.047,.061,.356,.828,.258)


def _houses(layer, rng, parts, profile):
    roof = parts[profile]
    points = roof["points"]
    peak = max(p[1] for p in points)
    eave = min(p[1] for p in points)
    width = max(p[0] for p in points)
    z = roof["at"][2]+roof["depth"]*.5
    rim = z+.089
    rise = peak-eave
    attic = rng.randrange(4)
    layer.block("frame", (0,eave+.278,z+.017), (width*1.713,.15,.197))
    for side in (-1,1):
        layer.beam("iron", (side*width*.898,eave+.087,rim), (0,peak-.23,rim), .142,.181)
        layer.beam("frame", (side*width*.879,eave+.297,rim),
                   (side*width*.253,eave+rise*.343,rim), .116)
        layer.beam("gilding" if attic == 3 else "ridge", (side*width*.966,eave+.135,z-.011),
                   (0,peak+.116,z-.011), .111,.162)
    if attic == 1 or profile == "gable":
        if profile == "gable":
            z += .033
        _dial(layer.place((0, eave+rise*.376, z+.146)), .472)
    else:
        panes = 1 if attic == 0 else 2
        for n in range(panes):
            x = (n-(panes-1)*.5)*.568
            h = rise*(.476 if panes == 1 else .371)
            w = .642 if panes == 1 else .378
            layer.pane("shadow", x,eave+.378,z+.013,w+.203,h+.219,.421)
            layer.pane(_lamp(rng), x,eave+.487,z+.047,w,h,.372)
        layer.block("limestone", (0,eave+.417,rim), (1.51,.115,.347), bottom=True)
        layer.beam("ridge", (0,peak-1.144,rim), (0,peak-.026,rim), .124)
    if profile == "roof":
        layer.pane("glass",0,3.257,1.026,.498,1.943,.437)
        for x in (-1.382,1.382):
            layer.pane(_lamp(rng), x,3.257,1.007,.521,1.935,.437)
        layer.block("ridge", (0,peak+.034,z-roof["depth"]*.5), (.211,.168,roof["depth"]+.171))
        # Different chimney repairs alter the profile even when the host
        # houses share one drawing.
        chimney = parts["smoke"]
        pots = layer.place(chimney["at"])
        for i in range(1+int(attic == 2)):
            d = pots.place((0,.135,i*.419-.163))
            h = rng.uniform(.337,1.24)
            d.profile("brick", [(.184,0),(.164,h),(.196,h+.061),(.196,h+.18)], 5)
            d.profile("iron", [(.196,h+.18),(.135,h+.19)], 5)
        if rng.random() < .72:
            side = rng.choice((-1,1))
            _dormer(layer.place((side*width*.763,eave+.874,-.399), side*90), _lamp(rng))
    if attic == 0:
        layer.beam("gilding", (-.439,peak+.778,rim),( .439,peak+.778,rim),.069)
        layer.place((0,0,rim)).profile("ridge", [(.077,peak-.113),(.074,peak+.949),(0.,peak+1.549)], 5)


def _watch(layer, rng, parts, profile):
    # The upper row catches the sparse lit rooms facing the harbour.
    slots = parts["bell_bay"]
    _,y,z = slots["at"]
    z += slots["depth"]*.5
    for i in range(slots["repeat"]["count"]):
        face = layer.place(yaw=45*i)
        status = "glass" if i % 3 == 0 else _lamp(rng)
        face.pane(status, 0,y+.116,z+.016,.553,1.93,.464)
        face.beam("ridge", (0,y+.12,z+.063), (0,y+1.966,z+.063), .055)
        face.pane(_lamp(rng), 0,y-3.816,z+.147,.517,1.902,.467)
        face.beam("limestone", (-.403,y+1.492,z+.027), (0,y+2.416,z+.027), .102)
        face.beam("limestone", (.403,y+1.492,z+.027), (0,y+2.416,z+.027), .102)
        rib = layer.place(yaw=45*i+22.5)
        rib.beam("ridge", (0,15.75,2.214), (0,16.399,1.381), .112)
        rib.beam("gilding", (0,16.358,1.416), (0,18.163,.665), .075)
        rib.beam("ridge", (0,18.067,.686), (0,20.981,.136), .092)
        rib.place((0,15.661,2.033)).profile("iron", [(.127,0),(.135,.46),(0.,1.271)], 5)
        if i % 2:
            rib.beam("gilding", (-.41,16.272,2.039), (.41,16.272,2.039), .077)
    layer.profile("gilding", [(2.312,12.483),(2.421,12.511),(2.37,12.659)], 8, pi/8)
    layer.profile("ridge", [(2.041,15.41),(2.266,15.531),(2.29,15.716)], 8, pi/8)
    layer.profile("gilding", [(.31,19.914),(.397,20.171),(.283,20.251)], 8)
    vane = layer.place((0,21.173,0), rng.uniform(-45,45))
    vane.beam("iron", (0,.013,0), (0,2.162,0), .101)
    vane.beam("gilding", (-.839,1.284,0), (.66,1.284,0), .101)
    for k in (-1,1):
        vane.beam("gilding", (.42,1.03,0), (.42+k*.157,1.491,0), .074)
    for face, size in [(layer,1.029),(layer.place(yaw=90),.937)]:
        if size < 1 and rng.random() >= .52:
            continue
        face.beam("iron",(0,8.514,2.181),(0,9.816,2.594),.284)
        face.beam("limestone",(0,11.346,2.513),(0,11.94,1.827),.21)
        _dial(face.place((0,10.369,2.667)), size, segments=24 if size > 1 else 16)


def _needles(layer, rng, parts, profile):
    upper = profile == "chapel_spire"
    height = parts["spire" if upper else "core"]["profile"][-1][1]
    layer.profile("ridge", [(1.021,8.398),(1.221,8.541),(.956,8.731)], 8)
    for k in range(8):
        face = layer.place(yaw=45*k)
        face.pane(_lamp(rng),0,6.595 if upper else 6.891,.853 if upper else .925,
                  .247,1.291,.314)
        if k % 2:
            face.beam("gilding", (0,8.743,.921), (0,height-.197,.069), .053)
            face.place((0,8.398,.997)).profile("iron", [(.087,0),(.102,.194),(0.,1.061)],5)
    layer.profile("gilding", [(.161,height-.633),(.16,height-.278),(0.,height+.677)],5)
    layer.beam("gilding", (-.259,height+.162,0),(.259,height+.162,0),.079)


ROOFS = {
    "lean_roof": (_houses, "roof"),
    "half_house": (_houses, "attic"),
    "mercantile": (_houses, "gable"),
    "belfry": (_watch, None),
    "pinnacle": (_needles, "pinnacle"),
    "chapel_spire": (_needles, "chapel_spire"),
}


def neighbours(sheet, base, world, drawing=None):
    """Follow top-level roof definitions and repeated stations in an architectural drawing."""
    if drawing is False:
        return
    if drawing is None:
        # Recognise the sample by the actual roof batches. All poses come
        # from its drawing. A different project can supply its own drawing.
        tags = {line.strip() for line in world.splitlines()}
        if not all(f"{i}.model gate/mesh_{i}.gltf" in tags for i in (14816, 15116, 15308)):
            return
        drawing = Path(__file__).resolve().parents[2]/"scenes"/"architecture"/"district.json"
    if isinstance(drawing, Path):
        drawing = read(drawing)
    if not isinstance(drawing, dict):
        raise ValueError("drawing must be an architectural drawing, a Path, or False")
    for index, group in enumerate(drawing["assemblies"]):
        if index >= 512:
            raise ValueError("Too many neighbouring roof groups")
        anchor = vector(group.get("at", ZERO))
        mesh = Batch(base+index, group["name"])
        parent = Frame().local(anchor, vector(group.get("rotate", ZERO), low=-360, high=360))
        for item in group["items"]:
            name = item.get("use")
            if name not in ROOFS:
                continue
            method, profile = ROOFS[name]
            repeat = item.get("repeat", {})
            if "arch" in repeat:
                raise ValueError("Supported roofing stations use step or turn repeats")
            step, turn = repeat.get("step", ZERO), repeat.get("turn", ZERO)
            parts = {q["name"]: q for q in drawing["definitions"][name]}
            for i in range(count(repeat.get("count",1), 1, 512)):
                at, rotate = item.get("at", ZERO), item.get("rotate", ZERO)
                pose = parent.local(mul(step,i),mul(turn,i)).local(at, rotate)
                label = f"{group['name']}/{item['name']}[{i}]"
                method(Layer(sheet, mesh, pose, anchor, label=label),
                       Random(seed_for(sheet.sky["seed"],label)), parts, profile)
        if mesh.indices:
            yield Layer(sheet, mesh, origin=anchor)
