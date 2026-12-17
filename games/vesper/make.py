"""Build the Vesper Keep campaign as an editable Auteur project."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path[:0]=[str(HERE),str(REPO/"scenes"),str(HERE.parent/"saltline"),str(REPO)]
from sites import CHAPTERS, NAMES

CONTROLS="""w forward
s back
a left
d right
left orbit_left
right orbit_right
up look_up
down look_down
mouse_dx look_x
mouse_dy look_y
mouse_left light
mouse_right heavy
mouse_middle lock
shift_left sprint
shift_right sprint
space evade
j light
k heavy
v parry
q heal
e use
f lock
l lock
r reset_view
c cycle
p pause
h hide
t retry
enter accept
pad_south evade
pad_east heavy
pad_west light
pad_north use
pad_axis_x move_x
pad_axis_y move_z
pad_view_x view_x
pad_view_y view_y
pad_ls sprint
pad_rs lock
pad_l1 heal
pad_l2 parry_pull
pad_r1 cycle
pad_back pause
pad_down heal
pad_up lock
pad_right cycle
pad_left sprint
pad_start accept
"""

SHARED="clock active deaths kills graces bottles aegis blaze bells started".split()
SCENE=SHARED+"""
 stage next stamp transfer finish film elapsed bits read lamp awoken mercy paused hidden
 echo debt reclaim perfect echo_hold charge_mark chord damage vignette exhaust
 shake hush message message_age grace closing buffer buffer_time obituary rest_delay
 lock_grace last_target target_timer source open0 open1 open2 prompt
 glance lesson phase_hits retries grace_toll
 pulled reply parries ripostes
 cam_yaw cam_x cam_y cam_z tilt zoom center camera_relax
""".split()
BASIC="x y z yaw vx vz phase hp mode age lock flash guard wait".split()
PLAYER=BASIC+"energy flasks pant dash_yaw beat combo aimed impulse throw".split()
FOE=BASIC+"mark_x mark_y mark_z delay sequence move calm breakage broken alert break_resist confirm".split()
VITAL={"hound":78,"votary":119,"singer":143,"beadle":297,"cantor":2280}
LEDGER=dict(scene=SCENE,player=PLAYER,actor=FOE)
METRICS="stage hp bits read bells kills deaths flasks echo awoken active finish".split()


def state(site,first):
    x,y,z,yaw=site.spawn
    fields=dict.fromkeys(SCENE+PLAYER,0)
    assert len(fields)==len(SCENE+PLAYER)
    fields.update(stage=site.index,started=int(not first or site.index>0),
                  film=2 if site.index==5 else 1,cam_yaw=yaw,cam_x=x,cam_z=z,cam_y=y,
                  tilt=.068,x=x,y=y,z=z,yaw=yaw,hp=120,flasks=4,lock=-1,aimed=-1,
                  last_target=-1,source=-1,energy=100)
    for i,enemy in enumerate(site.enemies):
        base=dict.fromkeys(FOE,0)
        base.update({k:enemy[k] for k in ("x","y","z","yaw")})
        base["hp"]=VITAL[enemy["kind"]]
        fields.update((f"e{i}_{k}",v) for k,v in base.items())
    site.lines.extend(f"value.{k} {v}" for k,v in fields.items())


def content(site):
    from scenery import dress
    dress(site)
    from stagecraft import cast
    cast(site)
    from lamplight import drift
    drift(site)


def write_rules(root,areas,measure=False):
    from illuminations import HEALTH_GAIN
    data=json.dumps(areas,separators=(",",":"),allow_nan=False)
    page=[f"const areas:District[]={data};",f"const ledger={json.dumps(LEDGER)};",
          f"const foeVital:Record<string,number>={json.dumps(VITAL)};",
          f"const lifePerRemnant={HEALTH_GAIN};"]
    scripts=["state","movement","parry","pilgrimage","choir","story","overture","coda","view"]
    if not measure:
        from stagecraft import scripts as more
        scripts+=more()
    page.extend((HERE/(name+".ts")).read_text() for name in scripts)
    if measure:
        page.append("function present(g:Frame) {}")
    page.append((HERE/"main.ts").read_text())
    (root/"rules/main.ts").write_text("\n".join(page))


def street_checks(root,manifest,*,measure=False):
    """Keep the original screen player's inputs independent of the test visitor."""
    from authoring.templates import extension
    # The simulation fixture has the gate state, but no HUD or sound bank.
    # In a playable build check both the decision and what reached the player.
    crossing_cues=[] if measure else [
        dict(event="sound:songbird",on_increase="west_heard"),
        dict(event="sound:answer",on_increase="east_heard"),
        dict(event="sound:songbird",min=1,max=1),
        dict(event="sound:answer",min=1,max=1),
        dict(value="ui_prompt",reduce="last",min=5,max=5),
        dict(value="ui_tutorial",reduce="last",min=9,max=9),
        dict(value="ui_needle",reduce="last",min=15,max=17)]
    goals={
        "east":("Use the bell to face The Voiceless, defeat her and ring while the hound still lives.",[
            dict(value="lock",reduce="max",min=6,max=6),
            dict(value="bells",reduce="last",min=1,max=1),
            dict(value="bits",reduce="last",min=2,max=2),
            dict(value="e1_hp",reduce="last",min=1),
            dict(value="e5_hp",reduce="last",max=0),
            dict(value="e6_hp",reduce="last",max=0),
            dict(value="deaths",reduce="last",max=0),
            *([] if measure else [
                dict(value="ui_keeper",reduce="last",max=0),
                dict(event="sound:begin",on_increase="bells")])]),
        "keeper":("Face the offscreen east keeper despite the unrelated hound at the bell.",[
            dict(value="e1_hp",reduce="last",min=1),
            dict(value="e5_hp",reduce="last",max=0),
            dict(value="e6_hp",reduce="last",min=1),
            dict(value="lock",reduce="last",min=6,max=6),
            dict(value="bells",reduce="last",max=0),
            dict(value="deaths",reduce="last",max=0),
            *([] if measure else [
                dict(value="ui_keeper",reduce="last",min=3,max=3),
                dict(value="ui_prompt",reduce="max",min=10,max=10),
                dict(value="ui_target",reduce="last",min=3,max=3),
                dict(value="ui_sigil",reduce="last",min=1,max=1)])]),
        "west":("Turn back, defeat both wardens and ring the west bell with a hound in pursuit.",[
            dict(value="read",reduce="last",min=3,max=3),
            dict(value="bells",reduce="last",min=1,max=1),
            dict(value="e3_hp",reduce="last",max=0),
            dict(value="e4_hp",reduce="last",max=0),
            dict(value="e1_hp",reduce="last",min=1),
            dict(value="kills",reduce="last",min=3,max=3),
            dict(value="x",reduce="last",max=-32),
            dict(value="deaths",reduce="last",max=0),
            *([] if measure else [dict(event="sound:begin",on_increase="bells")])]),
        "wings":("Pick up the scarf, turn the chain and see the way back just past the side street.",[
            dict(value="read",reduce="last",min=1,max=1),
            dict(value="parries",reduce="last",min=1,max=1),
            dict(value="ripostes",reduce="last",min=1,max=1),
            dict(value="kills",reduce="last",min=1,max=1),
            dict(value="deaths",reduce="last",max=0),
            dict(value="z",reduce="last",min=82,max=84),
            *([] if measure else [
                dict(value="ui_tutorial",reduce="last",min=22,max=22),
                dict(value="ui_needle",reduce="last",min=11,max=21)])]),
        "reply":("Catch the Votary's sweep, return it and finish the duel without taking a hit.",[
            dict(value="hp",reduce="min",min=120),
            dict(value="parries",reduce="last",min=1,max=1),
            dict(value="ripostes",reduce="last",min=1,max=1),
            dict(value="kills",reduce="last",min=1,max=1),
            dict(value="e0_hp",reduce="last",max=0),
            dict(value="deaths",reduce="last",max=0),
            *([] if measure else [
                dict(event="sound:parry",on_increase="parries"),
                dict(event="sound:riposte",on_increase="ripostes"),
                dict(value="ui_tutorial",reduce="max",min=20,max=20)])]),
        "overtaken":("Focus on the nearby Votary after sprinting past it and win by picture 600.",[
            dict(value="lock",reduce="max",min=0,max=0),
            dict(value="kills",reduce="last",min=1,max=1),
            dict(value="e0_hp",reduce="last",max=0),
            dict(value="hp",reduce="min",min=1),
            dict(value="deaths",reduce="last",max=0)]),
        "pilgrimage":("Rest, recover the scarf and survive the first fight.",[
            dict(event="checkpoint",min=2,max=2),
            dict(value="lamp",reduce="last",min=1),
            dict(value="read",reduce="last",min=1,max=1),
            dict(value="kills",reduce="last",min=1),
            dict(value="deaths",reduce="last",max=0)]),
        "corner":("Pass the roadside coffin, defeat the hound and run beside the coach.",[
            dict(value="kills",reduce="last",min=2,max=2),
            dict(value="e0_hp",reduce="last",max=0),
            dict(value="e1_hp",reduce="last",max=0),
            dict(value="x",reduce="min",max=-4.9),
            dict(value="x",reduce="last",min=6.4),
            dict(value="z",reduce="last",max=105),
            dict(value="deaths",reduce="last",max=0)]),
        "crossroads":("Take the scarf, bypass the fork and find the way back from the locked gate.",[
            dict(value="read",reduce="last",min=1,max=1),
            dict(value="kills",reduce="last",min=2,max=2),
            dict(value="bells",reduce="last",max=0),
            dict(value="z",reduce="last",min=3,max=5),
            dict(value="prompt",reduce="last",min=5,max=5),
            dict(value="open0",reduce="last",max=0),
            *crossing_cues,
            dict(value="deaths",reduce="last",max=0)]),
    }
    tools={}
    for case,(description,checks) in goals.items():
        tools[case]=dict(case=case,description=description,checks=checks)
        manifest["cases"][case]["checks"]={"road."+case:description}
    extension(root,"road","First encounter and checkpoint checks.",
              "// The observations live in extension.json. No runtime rule is needed.\n",tools=tools)
    manifest["extensions"]["road"]=1


def build(root,chapter=None,measure=False):
    indexes=list(range(len(NAMES))) if chapter is None else [NAMES.index(chapter)]
    subprocess.run([REPO/"auteur","new",root,"--template","empty"],check=True)
    (root/"play.keys").write_text(CONTROLS)
    manifest=json.loads((root/"auteur.json").read_text())
    manifest.update(title="Vesper Keep",cases={})
    (root/"takes/smoke.log").unlink()
    files={i:"scene.world" if i==indexes[0] else NAMES[i]+".world" for i in indexes}
    levels=["levels 1"]+[f"level {NAMES[i]} {files[i]}" for i in indexes]
    if len(indexes)>1:
        levels.extend(f"carry {value}" for value in SHARED)
    areas=[None]*len(CHAPTERS)
    for i in indexes:
        site=CHAPTERS[i](root)
        print("Building",site.title,flush=True)
        if not measure:
            content(site)
        state(site,i==indexes[0])
        if i+1 in indexes:
            levels.append(f"exit {NAMES[i]} next {NAMES[i+1]}")
        levels.append(f"checkpoint {NAMES[i]} stamp")
        areas[i]=site.scene()
        (root/files[i]).write_text("\n".join(site.lines)+"\nworld.complete\n")
    (root/"game.levels").write_text("\n".join(levels)+"\nlevels.complete\n")
    # Keep indices independent of whether the project starts in a late chapter.
    for i,area in enumerate(areas):
        if not area:
            areas[i]=areas[indexes[0]]
    write_rules(root,areas,measure)
    cases={}
    if indexes[0]==0:
        cases["dusk"]=(1580,"15 1 +accept\n17 1 -accept\n")
        cases["pilgrimage"]=(2260,(HERE/"takes/pilgrimage.log").read_text())
        cases["overtaken"]=(600,(HERE/"takes/overtaken.log").read_text())
        cases["reply"]=(675,(HERE/"takes/reply.log").read_text())
        cases["wings"]=(1623,(HERE/"takes/wings.log").read_text())
        # A player sees picture N, then replaces input N and every later decision.
        for parent,name,at,end in [("wings","west",1622,2722),("wings","keeper",1380,2220),
                                   ("keeper","east",2040,3125)]:
            approach="".join(row for row in cases[parent][1].splitlines(keepends=True)
                             if int(row.split()[0])<at)
            cases[name]=(end,approach+(HERE/f"takes/{name}.log").read_text())
        cases["corner"]=(1843,(HERE/"takes/corner.log").read_text())
        cases["crossroads"]=(2423,(HERE/"takes/crossroads.log").read_text())
    cases["arrival"]=(975,"1 1 +accept\n3 1 -accept\n35 1 +accept\n37 1 -accept\n"+
                      "45 1 +forward\n430 1 +light\n721 1 -forward\n800 1 -light\n")
    for name,(ticks,log) in cases.items():
        path="takes/"+name+".log"
        (root/path).write_text(log)
        manifest["cases"][name]=dict(ticks=ticks,inputs=path,expect="unfinished",measure=METRICS)
    if indexes[0]==0:
        street_checks(root,manifest,measure=measure)
    (root/"auteur.json").write_text(json.dumps(manifest,indent=2)+"\n")
    if (HERE/"PLAY.md").is_file():shutil.copyfile(HERE/"PLAY.md",root/"PLAY.md")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project",type=Path)
    cli.add_argument("--chapter",choices=NAMES)
    cli.add_argument("--measure",action="store_true",help="simulation fixture without presentation")
    options=cli.parse_args()
    build(options.project.absolute(),options.chapter,options.measure)
