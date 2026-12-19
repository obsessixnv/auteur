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
    for event,case,why,extra in [
        ("hit","barb","Allow the thorn through to the body.",[value("cb100_health",6,6)]),
        ("guard","shield","Catch it on the moving guard.",[value("cb100_health",22,22)]),
        ("miss","sidestep","Leave the line after the tines close.",[value("cb100_health",24,24)]),
        ("ally","parry","Strike it back into the Sealer and finish the duel.",[
            value("thorn_return",1), value("dart600",-56,-1,"min"),
            value("cb100_health",1),value("cb600_health",0,0)])
    ]:
        add("thorn_"+event,case,why,[
            value("cb100_y",11.759,11.761), value("fired",1), value("dart600",0,0),
            value("thorn_"+event,1), value("thorn_wall",0,0), value("returns",0,0),
            *extra])
    for case,n in [("graft",1),("skip",0)]:
        add("fruit_"+case,case,"Take one fruit and raise the iron scale once.",[
            value("cb100_health",1), value("returns",0,0), value("cb700_ready",1),
            value("cb700_health",0,0), value("cb100_y",11.759,11.761),
            value("east_bud",117,117), value("west_bud",0,0), value("bloom",1,1),
            value("scene",0,0), count("ilex_graft",1),
            value("grasp_samples",n,n), value("grasp_mm",0,6,"max")])
    ride = [value("lift_move",0,0), value("lift_rider",0,0),
            value("ride_gap",0,.05,"max"), value("sole_gap",0,1,"max"),
            value("returns",0,0), value("lift_ready",1,1)]
    add("windlass","round","Travel down and up, remain on the moving deck and walk clear.",[
        *ride,value("lift_trips",2,2),value("ride_samples",438,438),
        value("cb100_x",27.5),value("cb100_y",11.759,11.761),value("lift_high",1,1)])
    for name,n in [("reach",1),("salve",0)]:
        add("bind_"+name,name,"Return via the lift and spend one living graft.",[
            *ride,value("lift_trips",1,1),value("ride_samples",219,219),
            value("cb100_health",100,100),value("lift_high",0,0),
            value("reach",n,n),value("charges",4-n,4-n),value("ink",1,1),
            value("chapter",2,2),value("scene",0,0),count("ilex_bind",2)])
    meta = dict(name="orchard",api=2,version=1,requires={"combat":1},
                description="Physical tests for the household of Castle Ilex",tools=questions)
    project.data["extensions"]["orchard"]=1
    templates.write_json(folder/"extension.json",meta)
