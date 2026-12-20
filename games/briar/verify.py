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
    def tools(name,source,description,requires):
        folder = root/"extensions"/name
        folder.mkdir()
        shutil.copyfile(Path(__file__).with_name(source),folder/(name+".ts"))
        project.data["extensions"][name]=1
        questions = {}
        def add(key,case,why,checks):
            questions[key] = dict(case=case,description=why,checks=checks)
            project.cases[case].setdefault("checks",{})[name+"."+key] = why
        def save():
            meta = dict(name=name,api=2,version=1,requires=requires,
                        description=description,tools=questions)
            templates.write_json(folder/"extension.json",meta)
        return add,save

    add,save = tools("orchard","measure.ts","Combat, gears and grafts at Castle Ilex",{"combat":1})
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
    save()
    add,save = tools("memorial","memorial.ts","The effigies and the crypt underneath",{"orchard":1})
    for index,name in enumerate(("lien","maud","rhea")):
        opens = int(index==0)
        add("vigil_"+name,name,"Follow the three voices, lift the portcullis only for Lien.",[
            value("hunt900_node",1,None,"max"), value("hunt900_seen",1520,None,"max"),
            value("cb100_health",1),value("returns",0,0),value("chapter",5,5),
            *[value(f"cb{n}_health",0,0) for n in (800,900,1000)],
            value("visit",index,index),value("vigil",1<<index,1<<index),
            value("tears",8),value("pupil",6.4,10.31,"max"),value("pupil",0,0),
            value("scene",0,0),value("litany",opens,opens),count("ilex_unlock",opens),
            value("bier",159*opens,159*opens),value("caption",20+index,20+index)])
    under = [
        value("weft_by",100,100),value("warp_by",100,100),
        value("weft",39,39),value("warp",39,39),value("tithe",141,141),
        value("cb1100_health",0,0), value("cb1200_health",1), value("cb1300_health",1),
        value("grasp_mm",0,6,"max"),value("grasp_samples",1,1),
        value("bloom",2,2),value("east_bud",0,0),count("ilex_graft",1),
        value("retold",0,0), value("returns",0,0),value("cb100_health",1)]
    add("silk","cellar","Cut both live threads and take the stone graft with two guards still alive.",[
        *under,value("cb100_y",-.001,.001),value("chapter",6,6),value("bolt",0,0)])
    add("pintles","doors","Unbar both leaves from the crypt and reach the original bench.",[
        *under,value("bolt",166,166),value("door_samples",115,115),
        value("door_mm",0,.05,"max"),value("west_bud",117,117),
        value("chapter",2,2),value("cb100_x",-1,1),value("cb100_z",-18.8,-16.9)])
    for name in ("east_first","west_first"):
        add("house_"+name,name,"Open both returns and the garden. Bind one of each graft.",[
            value("door_samples",115,115),value("door_mm",0,.05,"max"),
            value("bolt",166,166),value("tithe",141,141),value("litany",1,1),
            value("ride_samples",219,219),value("ride_gap",0,.05,"max"),
            value("grasp_samples",2,2),value("grasp_mm",0,6,"max"),
            value("bloom",3,3),value("garden",171,171),
            value("reach",1,1),value("ink",2,2),value("charges",4,4),
            value("cb100_health",100,100),value("chapter",2,2),
            value("retold",0,0),value("returns",0,0),
            count("ilex_bind",3),count("ilex_graft",2),count("ilex_unlock",6)])
    ready = [
        value("chapter",7,7),value("sworn",0,0),value("scene",0,0),
        value("garden",171,171),value("reach",1,1),value("ink",2,2),
        value("charges",4,4),count("ilex_graft",2)]
    add("counter","harvest","Pass under Avel's reaping turn and cleave her before she rises.",[
        *ready, value("duel",1,1),value("returns",0,0),value("challenge",1,1),
        value("unmasked",1,1),value("cb100_health",2,2),value("cb1400_health",106,106),
        value("cb100_move",3,3),value("cb1400_move",4,4),
        value("cb100_age",33,33),value("cb1400_age",129,129),
        count("ilex_regent",1),count("ilex_death",0)])
    add("reprise","retry","Fall to Avel, rise at her bell and skip directly into a second duel.",[
        *ready, value("duel",1,1),value("returns",1,1),value("challenge",2,2),
        value("locked",3,3),value("answer",0,0),value("unmasked",0,0),
        value("cb100_health",0,0,"min"),value("cb100_health",100,100),
        value("cb1400_health",345,345),count("ilex_death",1),count("ilex_rise",1),
        count("ilex_regent",2),count("ilex_fall",0)])
    for name,crown in [("sever",0),("skip_regent",0),("crown",1),("early_crown",1)]:
        samples = int(name=="crown")
        health = 2 if crown else 81
        add("knot_"+name,name,"Face both phases of Avel and choose one fate for the orchard.",[
            *ready, value("duel",0,0),value("returns",0,0),value("challenge",1,1),
            value("unmasked",1,1),value("victory",135,135),value("cb1400_health",0,0),
            value("cb100_health",health,health),value("answer",5+crown,5+crown),
            value("curtain",100,420),value("pear_samples",samples,samples),
            value("pear_mm",0,6,"max"),count("ilex_regent",1),count("ilex_fall",1),
            count("ilex_cut",1-crown),count("ilex_keep",crown)])
    save()
