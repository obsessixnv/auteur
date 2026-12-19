"""Game-specific questions a directing agent can ask of any input log."""

from pathlib import Path
import shutil

from authoring import templates


def value(key,lo=None,hi=None,reduce="last"):
    out = dict(value=key,reduce=reduce)
    if lo is not None:
        out["min"]=lo
    if hi is not None:
        out["max"]=hi
    return out


def count(sound,n):
    return dict(event="sound:"+sound,min=n,max=n)


def install(root,project):
    folder = root/"extensions"/"orchard"
    folder.mkdir()
    shutil.copyfile(Path(__file__).with_name("measure.ts"),folder/"orchard.ts")
    questions = {}

    def add(key,case,why,checks):
        questions[key] = dict(case=case,description=why,checks=checks)
        project.cases[case].setdefault("checks",{})["orchard."+key] = why

    add("crossing","press","Operate the catch with the hand on the crank and escape over the bridge.",[
        value("grip_samples",27,27), value("grip_mm",0,10,"max"),
        value("crank_age",38,38), value("latch",1,1), value("lift_catch",112,112),
        count("ilex_unlock",1), count("ilex_gate",1), value("press_hit",1),
        value("cb300_ready",1), value("cb300_health",0,0),
        value("cb400_ready",1), value("cb400_health",0,0),
        value("cb500_health",1,107), value("cb100_health",1), value("returns",0,0),
        value("cb100_x",41.42), value("cb100_y",5.137,5.139), value("chapter",4,4),
    ])
    add("interruption","slip","Push the Grafter off the handle. The catch and grille must stay closed.",[
        value("grip_samples",1,26), value("crank_age",13,37,"max"),
        value("crank_age",0,0), value("crank_lost",1,1), value("latch",0,0,"max"),
        value("lift_catch",0,0,"max"), count("ilex_gate",0), count("ilex_unlock",0),
    ])
    add("deflection","shear","Check that the moving arm strikes a fighter and stops steel.",[
        value("press_deflect",1), value("press_hit",1),
        value("cb100_health",1), value("chapter",3,3),
    ])
    meta = dict(name="orchard",api=2,version=1,requires={"combat":1},
                description="Physical tests for the household of Castle Ilex",tools=questions)
    project.data["extensions"]["orchard"]=1
    templates.write_json(folder/"extension.json",meta)
