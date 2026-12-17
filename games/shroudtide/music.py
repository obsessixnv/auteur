"""Print acoustic stems and game cues into a standalone project."""
from canticle import LOOPS,loop_file
from foley import DURATIONS,cue_file


def jobs():
    # Keep the longest movements at the front of the build queue.
    return [[name]for name in LOOPS]+[list(DURATIONS)]


def bake(models,group):
    for name in group:
        if name in LOOPS:loop_file(models,name)
        else:cue_file(models,name)


def art(models):
    for group in jobs():bake(models,group)


def place(site,layout):
    beds=[("drift","spray"),("abbey","gust"),("drydock","hold"),
          ("march","flood","breach","yoke","swell")][site.index]
    for name in (*beds,*DURATIONS):
        site.lines.append(f"sound.{name} models/sound_{name}.wav")
    site.values(dict(song=-1,volume=-1,environment=-1,step_parity=0))
