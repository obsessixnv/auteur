"""Blender background import. Retain the source rig and sample evaluated joint positions."""

import json
import math
import sys
from pathlib import Path

import bpy

source, folder, scale = sys.argv[sys.argv.index("--") + 1 :]
source = Path(source)
folder = Path(folder)
bpy.ops.wm.read_factory_settings(use_empty=True)
if source.suffix.lower() == ".bvh":
    bpy.ops.import_anim.bvh(
        filepath=str(source),
        global_scale=float(scale),
        update_scene_fps=True,
        update_scene_duration=True,
    )
else:
    bpy.ops.import_scene.fbx(filepath=str(source), global_scale=float(scale), use_anim=True)
scene = bpy.context.scene
rigs = [
    obj
    for obj in scene.objects
    if obj.type == "ARMATURE" and obj.animation_data and obj.animation_data.action
]
if len(rigs) != 1:
    raise ValueError(
        f"Expected one animated skeleton, found {len(rigs)}. Export each performer separately."
    )
rig = rigs[0]
action = rig.animation_data.action
first, last = action.frame_range
rate = scene.render.fps / scene.render.fps_base
count = math.floor((last - first) * 60 / rate + 0.0001) + 1
if not 2 <= count <= 18000:
    raise ValueError("Select an active action between two samples and five minutes")
scene.frame_start = math.floor(first)
scene.frame_end = math.ceil(last)
scene.frame_set(scene.frame_start)
bpy.ops.wm.save_as_mainfile(filepath=str(folder / "performance.blend"))
with (folder / "joints.jsonl").open("w", encoding="utf-8") as stream:
    for tick in range(count):
        frame = first + tick * rate / 60
        scene.frame_set(math.floor(frame), subframe=frame - math.floor(frame))
        pose = {}
        for bone in rig.pose.bones:
            position = rig.matrix_world @ bone.head
            pose[bone.name] = {
                key: round(value * 100 * scene.unit_settings.scale_length, 4)
                for key, value in zip("xyz", position)
            }
        stream.write(
            json.dumps(dict(tick=tick, pose=pose), allow_nan=False, separators=(",", ":")) + "\n"
        )
info = dict(
    active_action=action.name,
    actions=[a.name for a in bpy.data.actions],
    rig=rig.name,
    bones=list(pose),
    source_fps=rate,
    hz=60,
    ticks=count,
    scale=float(scale),
)
(folder / "performance.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
