"""Re-cut Mara around twenty shifted knees and elbows, then inspect tick zero.

Run from the repository root with ENG set to the engine under test.
The ground, gravity, caps, masses, textures, rig weights and text world
never change. The importer computes fresh anchors from the model. Only
glTF skeleton translations, inverse binds, affected surface vertices and
their normals differ.
"""
import base64
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import struct
import subprocess


SOURCE = Path("scenes/body/porter")
WORK = Path("target/night5-codex/b3/lengths")
ENGINE = os.environ.get("ENG", "target/debug/eng")
IDS = [10, 11, 12, 20, 21, 22, 23, 24, 30, 31, 32, 33, 34]
TOLERANCE = .000001  # metres, same as the importer's rounding unit
SEEDS = range(58301, 58321)


def need(ok, explanation):
    if not ok:
        raise ValueError(explanation)


def accessor(model, index, kind, layout, data):
    info = model["accessors"][index]
    view = model["bufferViews"][info["bufferView"]]
    need(info["type"] == kind and view["buffer"] == 0, "unexpected Mara accessor")
    need(info["componentType"] == (5123 if layout.endswith("H") else 5126), "wrong type")
    stride = struct.calcsize("<"+layout)
    need(view.get("byteStride", stride) == stride, "packed arrays expected")
    start = view["byteOffset"] + info.get("byteOffset", 0)
    return memoryview(data)[start:start+stride*info["count"]]


def pivots(nodes):
    up = {child: i for i, n in enumerate(nodes) for child in n.get("children", [])}
    def y(i):
        return nodes[i]["translation"][1] + (y(up[i]) if i in up else 0)
    return [round(y(i), 6) for i in range(len(nodes)-1)]


def cut(folder, knee, elbow):
    model = json.loads((SOURCE/"mara.gltf").read_bytes())
    nodes, skin = model["nodes"], model["skins"][0]
    uri, encoded = model["buffers"][0]["uri"].split(",", 1)
    data = bytearray(base64.b64decode(encoded, validate=True))
    attr = model["meshes"][0]["primitives"][0]["attributes"]
    pos = accessor(model, attr["POSITION"], "VEC3", "3f", data)
    normal = accessor(model, attr["NORMAL"], "VEC3", "3f", data)
    joints = accessor(model, attr["JOINTS_0"], "VEC4", "4H", data)
    weights = accessor(model, attr["WEIGHTS_0"], "VEC4", "4f", data)
    binds = accessor(model, skin["inverseBindMatrices"], "MAT4", "16f", data)

    # Move each middle pivot independently of the other pair. A longer
    # shin consumes exactly the same length from the thigh, and likewise
    # for the sleeve. The ends of both chains stay where they were.
    before = pivots(nodes)
    chains = [(3,4,5,knee), (8,9,10,knee), (6,7,15,elbow), (11,12,17,elbow)]
    for _, middle, tip, shift in chains:
        for i, delta in [(middle,shift), (tip,-shift)]:
            v = nodes[i]["translation"]
            need(abs(delta) <= .03*abs(v[1]), "more than 3% change")
            v[1] = round(v[1] + delta, 6)
    after = pivots(nodes)
    for start, middle, tip, shift in chains:
        need(before[start] == after[start] and before[tip] == after[tip], "end moved")
        need(abs(after[middle]-before[middle]-shift) < 1e-8, "joint did not move")
        # Inverse joint frames use column-major translations.
        struct.pack_into("<f", binds, (16*skin["joints"].index(middle)+13)*4, -after[middle])

    # Piecewise linear stretching about the endpoints, with the old joint
    # at the break. Fade across blends into the unchanged torso. Repeated
    # vertices have identical influences even on a UV or normal seam.
    groups = {i: (before[a], before[b], before[c], d)
              for a,b,c,d in chains for i in (a,b)}
    moved = 0
    bounds = []
    for i, (x, y, z) in enumerate(struct.iter_unpack("<3f", pos)):
        dy, scale = 0., 1.
        ids = struct.unpack_from("<4H", joints, i*8)
        mix = struct.unpack_from("<4f", weights, i*16)
        for joint, weight in zip(ids, mix):
            if not weight or joint not in groups:
                continue
            top, pivot, bottom, shift = groups[joint]
            if bottom <= y <= top:
                end = top if y > pivot else bottom
                gradient = weight*shift/(pivot-end)
                dy += (y-end)*gradient
                scale += gradient
        if dy:
            moved += 1
            struct.pack_into("<f", pos, i*12+4, y+dy)
            # Inverse transpose of the local stretch, followed by normalization.
            a,b,c = struct.unpack_from("<3f", normal, i*12)
            b /= scale
            size = math.hypot(a,b,c)
            struct.pack_into("<3f", normal, i*12, a/size, b/size, c/size)
        bounds.append((x, y+dy, z))
    box = model["accessors"][attr["POSITION"]]
    for key, op in (("min", min), ("max", max)):
        need(math.dist(list(map(op,zip(*bounds))), box[key]) < TOLERANCE, "mesh bounds changed")
    need(moved > 1000, "mesh did not follow flex points")
    model["buffers"][0]["uri"] = uri + "," + base64.b64encode(data).decode()
    (folder/"mara.gltf").write_text(json.dumps(model,separators=(",",":"))+"\n")
    return moved


def read(folder):
    commands = "".join(f"body {i}\n" for i in IDS) + "quit\n"
    child = subprocess.run([ENGINE,"live",folder/"game.world"], input=commands, text=True,
                           capture_output=True, timeout=30, check=True)
    need("error " not in child.stdout, child.stdout)
    rows = re.findall(r"^position (.*)$", child.stdout, re.M)
    hashes = re.findall(r"^ok tick 0 hash ([0-9a-f]{16})$", child.stdout, re.M)
    need(len(rows) == len(hashes) == len(IDS) and len(set(hashes)) == 1, child.stdout)
    return dict(zip(IDS,map(json.loads,rows))), hashes[0]


def resolved_dimensions(folder, knee, elbow):
    """Check all edited solids and anchors against the changed pivot spans."""
    p = subprocess.run([ENGINE,"diff",SOURCE/"game.world",folder/"game.world"],
                       capture_output=True,text=True,timeout=30,check=True)
    records = {}
    for line in p.stdout.splitlines():
        mark,key,value = line.split(maxsplit=2)
        need(mark=="~" and key not in records,line)
        records[key] = value.split(" -> ")[1].split()
    records.pop("10.skin")
    errors = []

    def check(key, sizes, kind=None):
        words = records.pop(key)
        if kind is not None:
            need(words.pop(0)==kind, key)
        need(len(words)==len(sizes),key)
        errors.extend(abs(float(w)-v) for w,v in zip(words,sizes))

    for base in (20,30):
        for i,kind,size,length,shift in (
                (0,"box",(.127,.404,.146),.410,-knee),
                (1,"box",(.106,.392,.117),.400,knee),
                (3,"capsule",(.062,.190),.320,-elbow),
                (4,"capsule",(.055,.225),.340,elbow)):
            records.pop(f"{base+i}.position")  # measured independently by 'live'
            check(f"{base+i}.shape",[v*(1+shift/length) for v in size],kind)
            joint = base + 30 + i
            half = (length+shift)/2
            check(f"{joint}.anchor2",(0,half,0))
            if i != 4:
                check(f"{joint+1}.anchor1",(0,-half,0))
    need(not records, f"unrelated measurement changed: {records}")
    need(max(errors) <= TOLERANCE, f"collider or anchor error {max(errors)}")
    return max(errors)


def run():
    world = (SOURCE/"game.world").read_text()
    for i in IDS:
        need(f"{i}.shape bone\n" in world and f"{i}.position " not in world,
             "test requires bone shapes without explicit positions")
    initial, original_hash = read(SOURCE)
    # Confirm the reference itself. The knee, elbow and ankle lines in
    # these equations are skin pivots, independent of engine measurements.
    nodes = json.loads((SOURCE/"mara.gltf").read_bytes())["nodes"]
    height = pivots(nodes)
    chains = [(20,3,4,5,14), (23,6,7,15), (30,8,9,10,16), (33,11,12,17)]
    for first, *path in chains:
        for i, (start, end) in enumerate(zip(path, path[1:]), first):
            need(abs(initial[i][1]-(height[start]+height[end])/2) <= TOLERANCE,
                 f"baseline position of {i} does not match the model")
    need(height[14] == height[16] == 0., "unsupported soles in the reference")
    seen = {original_hash}
    motions = set()
    print("seed\tknee_mm\telbow_mm\tvertices_moved\tthigh_y\tshin_y\tfoot_y\tarm_y\tforearm_y"
          "\tmax_error_um\tfit_error_um\ttick_0_hash")
    for seed in SEEDS:
        rng = random.Random(seed)
        knee = rng.choice((-1,1))*rng.randint(10,118)/10000
        elbow = rng.choice((-1,1))*rng.randint(10,94)/10000
        folder = WORK / str(seed)
        folder.mkdir(parents=True, exist_ok=True)
        for file in ("game.world","game.director","mara.recipe","mara.png",
                     "mara-finish.png","mara-relief.png"):
            shutil.copyfile(SOURCE/file,folder/file)
        moved = cut(folder,knee,elbow)
        fit_error = resolved_dimensions(folder, knee, elbow)
        centres, summary = read(folder)
        errors = []
        for i,(x,y,z) in initial.items():
            offset = 0.
            if i in (20, 21, 30, 31):
                offset = knee/2
            elif i in (23, 24, 33, 34):
                offset = elbow/2
            errors.append(math.dist(centres[i], (x,y+offset,z)))
        for i in (22,32):
            errors.append(abs(centres[i][1]-.045))
        need(all(e <= TOLERANCE for e in errors), f"seed {seed} position errors {errors}")
        need(summary not in seen and (knee,elbow) not in motions, "repeated pose or tick hash")
        seen.add(summary)
        motions.add((knee,elbow))
        print(f"{seed}\t{knee*1000:.1f}\t{elbow*1000:.1f}\t{moved}", end="\t")
        print(*(f"{centres[i][1]:.6f}" for i in range(20,25)),
              f"{max(errors)*1e6:.4f}", f"{fit_error*1e6:.4f}", summary, sep="\t")


if __name__ == "__main__":
    run()
