"""Reproduce the exact reversed face groups from the first review."""
import base64
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import struct
import subprocess as sp
import tempfile

ENG = Path(os.environ.get("ENG","target/debug/eng")).resolve()


def corpus(dest):
    paths = sp.check_output(["git","ls-tree","-r","--name-only","3f0f77b"],text=True)
    models = [Path(p) for p in paths.splitlines() if p.endswith(".gltf")]
    world = dest/"models.world"
    lines = []
    for i, path in enumerate(models, 1):
        content = json.loads(path.read_bytes())
        sources = [path, path.with_suffix(".recipe")]
        for item in content["buffers"] + content.get("images", []):
            if "uri" in item and not item["uri"].startswith("data:"):
                sources.append(path.with_name(item["uri"]))
        for p in sources:
            (dest/p).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(p,dest/p)
        lines.append(f"{i}.body static\n{i}.shape box 1 1 1\n{i}.position {i*2} 0 0\n{i}.model {path.as_posix()}\n")
    world.write_text("".join(lines)+"world.complete\n")
    out = dest/"models.snap"
    sp.run([ENG,"snapshot",world,"--at-tick","0","--out",out],check=True,timeout=60)
    count = sum(x.startswith("body ") for x in out.read_text().splitlines())
    if count != len(models):
        raise ValueError(f"{count} loaded of {len(models)}")
    print(count, "of",len(models),"existing models loaded, snapshot",hashlib.sha256(out.read_bytes()).hexdigest())


def challenge(dest):
    base = Path("scenes/enamel")
    for p in ("show.world","flask.recipe"):
        shutil.copyfile(base/p,dest/p)
    data = json.loads((base/"flask.gltf").read_bytes())
    header, encoded = data["buffers"][0]["uri"].split(",",1)
    original = base64.b64decode(encoded)
    view = data["bufferViews"][1]
    total = view["byteLength"]//6

    def trial(seed, first, count):
        raw = bytearray(original)
        for i in range(first, first+count):
            at = view["byteOffset"]+i*6
            a,b,c = struct.unpack_from("<HHH",raw,at)
            struct.pack_into("<HHH",raw,at,c,b,a)
        data["buffers"][0]["uri"] = header+","+base64.b64encode(raw).decode("ascii")
        (dest/"flask.gltf").write_text(json.dumps(data))
        r = sp.run([ENG,"run",dest/"show.world","--ticks","1","--hashes",dest/"state"],
                   text=True,capture_output=True,timeout=60)
        if count == 0:
            r.check_returncode()
            print("original accepted", (dest/"state").read_text().splitlines()[-1])
        elif not r.returncode or "winding" not in r.stderr:
            raise ValueError((seed, count, r.returncode, r.stderr))
        else:
            print(seed, "reversed",count,"faces from",first,r.stderr.strip().split(": ")[-1])

    trial(0,0,0)
    for seed in range(56101,56121):
        rng = random.Random(seed)
        count = rng.randint(25,150)
        trial(seed,rng.randrange(total-count),count)
    trial("all",0,total)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir="target") as tmp:
        corpus(Path(tmp))
        challenge(Path(tmp))
