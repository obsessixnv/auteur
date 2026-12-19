"""Each case plays from the opening. Share the controls up to each fork."""

from pathlib import Path

from authoring import templates

TAKES = Path(__file__).parent / "takes"
FOLLOWS = {
    "barb":"lanterns", "shield":"lanterns", "sidestep":"lanterns", "parry":"lanterns",
    "graft":"parry", "skip":"graft", "lower":"graft", "round":"lower",
    "home":"lower", "reach":"home", "salve":"home",
}


def recording(name):
    if name in FOLLOWS:
        return recording(FOLLOWS[name]) + (TAKES/(name+".finish")).read_text()
    return (TAKES/(name+".log")).read_text()


def install(root,project):
    for name,ticks,outcome,sounds in (
            ("gate",734,"fallen",["block","blood","parry","hotmetal"]),
            ("court",1055,"arrived",["block","blood","parry","hotmetal"]),
            ("return",1010,"returns",["hotmetal"]),
            ("rest",1260,"rested",["parry","blood"]),
            ("mend",450,"fruit_used",["hotmetal"]),
            ("shear",1880,"press_deflect",["parry","wood"]),
            ("slip",2190,"crank_lost",["parry","blood"]),
            ("press",2840,"crossed",["parry","blood","hotmetal"]),
            ("barb",3310,"thorn_hit",["blood"]),
            ("shield",3310,"thorn_guard",["block"]),
            ("sidestep",3364,"thorn_miss",["swing"]),
            ("parry",3540,"thorn_ally",["parry","blood"]),
            ("graft",4750,"bloom",["parry","blood"]),
            ("skip",4660,"bloom",["parry","blood"]),
            ("round",6310,"lift_ready",["parry","blood"]),
            ("reach",6360,"ink",["parry","blood"]),
            ("salve",6360,"ink",["parry","blood"]),
            ("stone",160,"unfinished",["chips"])):
        take = templates.case(name,ticks,outcome)
        (root/take["inputs"]).write_text(recording(name))
        required = [f"impact_{cue}_" for cue in sounds]
        if name=="mend":
            required.append("ilex_heal")
        if name=="rest":
            required.append("ilex_bind")
        if name=="press":
            required.extend(["ilex_unlock","ilex_gate","ilex_break"])
        if name=="slip":
            required.append("ilex_break")
        if name in ("graft","skip"):
            required.append("ilex_graft")
        if name in ("reach","salve","round"):
            required.extend(["ilex_bind","ilex_graft","ilex_gate"])
        take.update(outcomes=["ink","lift_ready","bloom","thorn_ally","thorn_hit","thorn_guard","thorn_miss",
                              "crossed","latch","crank_lost","press_deflect","press_hit",
                              "rested","arrived","fallen","returns","fruit_used"],
                    require=required,measure=["cb100_stun","cb200_stun","boom","crank_age"])
        project.cases[name] = take
