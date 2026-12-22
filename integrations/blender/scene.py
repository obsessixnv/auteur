"""Summarize evaluated mesh instances in the active Blender view layer."""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

graph = bpy.context.evaluated_depsgraph_get()
scale = bpy.context.scene.unit_settings.scale_length
meshes = []
for instance in graph.object_instances:
    obj = instance.object
    if obj.type != "MESH" or obj.hide_render:
        continue
    mesh = obj.data
    corners = [instance.matrix_world @ Vector(v) for v in obj.bound_box]
    dimensions = [round((max(axis) - min(axis)) * scale, 6) for axis in zip(*corners)]
    meshes.append(
        dict(
            name=obj.name,
            triangles=len(mesh.loop_triangles),
            bounds_m=dimensions,
            materials=[
                slot.material.name if slot.material else None for slot in obj.material_slots
            ],
        )
    )
if not meshes:
    raise ValueError("No renderable mesh instances found")
missing = [
    image.name
    for image in bpy.data.images
    if image.source == "FILE"
    and not image.packed_file
    and not Path(bpy.path.abspath(image.filepath, library=image.library)).is_file()
]
report = dict(meshes=meshes, triangles=sum(m["triangles"] for m in meshes), missing_images=missing)
Path(sys.argv[sys.argv.index("--") + 1]).write_text(
    json.dumps(report, allow_nan=False), encoding="utf-8"
)
