"""Assemble the pitch, railcar, timbering and surrounding Alpine cirque."""
import argparse
import json
from workshop import world, bodies, vec, HERE, MODELS
from coats import bake_all
from car import coach
from bridge import bridge
from cirque import valley


def assemble():
    eye,aim = coach()
    bridge()
    valley()
    world.extend(["", "value.distance 0", "9000.view 40.5", "9000.position "+vec(eye),
                  "9000.target "+vec(aim),"world.complete"])
    (HERE/"show.world").write_text("\n".join(world)+"\n")
    used={m for m in bodies if m is not None}
    images=set()
    faces={}
    for name in sorted(used):
        model=json.loads((MODELS/(name+".gltf")).read_text())
        faces[name]=model["accessors"][-1]["count"]//3
        images.update(entry["uri"] for entry in model["images"])
        assert (MODELS/(name+".recipe")).is_file()
        assert (MODELS/model["buffers"][0]["uri"]).is_file()
    assert all((MODELS/p).is_file() for p in images)
    print(len(bodies),"placed parts from",len(used),"distinct models and",len(images),"maps")
    print(sum(faces.values()),"unique triangles,",sum(faces[name] for name in bodies),
          "before culling")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry-only",action="store_true")
    args=parser.parse_args()
    if not args.geometry_only:
        bake_all()
    assemble()
