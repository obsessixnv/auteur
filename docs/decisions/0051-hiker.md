# 0051. A continuous suit for the thirteen-part figure

**provisional, chosen unattended**

A chest can name a visual binding in the world file.

```text
10.skin hiker 11 12 20 21 22 23 24 30 31 32 33 34
```

Name the head and pelvis first. Follow with thigh, shin, foot, upper
arm and forearm on the negative X side of the standing figure, then
the same parts on its positive X side. Require all thirteen different
dynamic bodies and the twelve directed connections of the
[measured rig](../../scenes/body/rig.py). The arm and leg lengths
are specific to this suit. Derive rest centres from joint offsets
so that a film can start partway through a turn.

Use Bevy's skinned mesh in the shared drawing stage, with a transform
per body and vertex colours for the jacket, reflective bands, visor,
gloves and boots. The generated rings share their boundaries, including
the branches where the sleeves and legs leave the torso. Blending
occurs in the drawing pass. All contacts, masses, drives, inputs and
simulation hashes stay the same.

Undo by omitting the optional `.skin` line from the figure generator
and regenerating the worlds. All thirteen collision shapes then draw
normally.
