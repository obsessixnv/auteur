"""Issue an asset from its local recipe and the selected station finish."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from random import Random
import base64
import csv
import json
import shutil
import subprocess as sp

from solids import Prop, bounds, normal, add, sub, mul, norm, cross, dot, FINISH, HERE
from join import join
import forms


def catalog():
    found = {}
    for family in ("outfit","switchroom","pantry"):
        entries = import_module(family).CATALOG
        if len(entries)!=10 or found.keys() & entries.keys():
            raise ValueError(f"{family} must issue ten different props")
        for slug,(what,make) in entries.items():
            found[slug] = (family,what,make)
    for surface in FINISH:
        found["sample-"+surface] = (
            "sample", surface, lambda p,material=surface:
            p.box(material,(0,0,0),(.72,.04,.48),.007))
    return found


def read_recipe(path):
    data = {}
    for line in path.read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            key, value = line.split(maxsplit=1)
            if key in data:
                raise ValueError(f"duplicate {key} in {path}")
            data[key] = value
    return data


def prepare(folder,style):
    matches = []
    for path in sorted((HERE/"sources").glob("*.recipe")):
        rec = read_recipe(path)
        if rec.get("state")=="returned" and style in rec["prompt"]:
            matches.append((path,rec))
    if len(matches)!=1:
        raise ValueError("the style line must identify one saved material source")
    path,rec = matches[0]
    source = path.with_suffix(".png")
    if (path.stem+".png"!=rec["source"] or
            sha256(source.read_bytes()).hexdigest()!=rec["sha256"]):
        raise ValueError(f"bad material source for {path.name}")
    folder.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(source,folder/"station.png")
    sp.run(["node", HERE/"finish.mjs",folder],timeout=90,check=True)
    return path.name


def add_part(mesh, part, rng):
    """Project onto the dominant plane, staying inside the finish's atlas cell."""
    k = FINISH.index(part.finish)
    center = mul(add(*part.limits),.5)
    span = sub(part.limits[1],part.limits[0])
    # Small hardware samples a subregion. The longest dimension carries the grain.
    extent = max(.085,max(span))/.84
    center_u = (k%3+.5+rng.uniform(-.031,.031))/3
    center_v = (k//3+.5+rng.uniform(-.031,.031))/2
    faces = [normal(t) for t in part.triangles]
    adjacent = defaultdict(list)
    if part.smooth:
        for t,n in zip(part.triangles,faces):
            weight = cross(sub(t[1],t[0]),sub(t[2],t[0]))
            for p in t:
                adjacent[p].append((n,weight))
    vertices = {}
    for t,n in zip(part.triangles,faces):
        d = max(range(3),key=lambda j: abs(n[j]))
        u,v = sorted([(d+1)%3,(d+2)%3],key=lambda j: -span[j])
        for p in t:
            shading = n
            if part.smooth:
                weighted = [a for b,a in adjacent[p] if dot(n,b)>.76]
                shading = norm(tuple(map(sum,zip(*weighted))))
            xy = (center_u+(p[u]-center[u])/(3*extent),center_v-(p[v]-center[v])/(2*extent))
            key = p,shading,xy
            if key not in vertices:
                vertices[key] = len(mesh.positions)
                mesh.positions.append(p)
                mesh.normals.append(shading)
                mesh.uv.append(xy)
            mesh.indices.append(vertices[key])


def export(prop,folder,name,seed,limit,recipe):
    join(prop)
    rng = Random(seed)
    mesh = forms.Mesh()
    for part in prop.parts:
        add_part(mesh,part,rng)
    count = len(mesh.indices)//3
    if not 0<count<=limit<=20000:
        raise ValueError(f"{name} needs {count} triangles, limit is {limit}")
    forms.MODELS = folder
    mesh.save(name,"station")
    path = folder/(name+".gltf")
    root = json.loads(path.read_text())
    buffer = root["buffers"][0]
    payload = base64.b64decode(buffer["uri"].split(",")[1])
    buffer["uri"] = name+".bin"
    (folder/buffer["uri"]).write_bytes(payload)
    path.write_text(json.dumps(root,indent=2)+"\n")
    (folder/(name+".recipe")).write_text(recipe)
    size = sub(*reversed(bounds(mesh.positions)))
    return (len(prop.parts),count,*[f"{a:.7f}" for a in size],
            ",".join(sorted(set(p.finish for p in prop.parts))),
            sha256(payload).hexdigest())


def compile_one(args):
    folder,slug,source = args
    path = HERE/"recipes"/(slug+".recipe")
    rec = read_recipe(path)
    if (rec.get("provider")!="depot" or rec["prompt"]!=slug
            or set(rec)!={"provider","prompt","seed","scale","triangles","cost"}
            or rec["scale"]!="1" or rec["cost"]!="0" or not 0<=int(rec["seed"])<2**64):
        raise ValueError(f"invalid model recipe {slug}")
    family,description,make = catalog()[slug]
    prop = Prop()
    make(prop)
    recipe = path.read_text()+f"# material source {source}\n"
    try:
        stats = export(prop,folder,slug,int(rec["seed"]),int(rec["triangles"]),recipe)
    except ValueError as ex:
        raise ValueError(f"{slug} {ex}") from ex
    return (slug,family,description,*stats)


def issue(destination,style_file,jobs):
    models = destination/"models"
    source = prepare(models,style_file.read_text().strip())
    recipes = sorted((HERE/"recipes").glob("*.recipe"))
    if {r.stem for r in recipes}!=set(catalog()):
        raise ValueError("every model needs exactly one source recipe")
    items = [(models,name,source) for name in catalog()]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        stats = list(pool.map(compile_one,items))
    with (destination/"manifest.tsv").open("w",newline="") as out:
        writer = csv.writer(out,delimiter="\t",lineterminator="\n")
        writer.writerow("slug family description solids triangles width height depth surfaces sha256".split())
        writer.writerows(stats)
    return stats
