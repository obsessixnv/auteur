"""Each case plays from the opening. Share the controls up to each fork."""

from pathlib import Path

from authoring import templates

TAKES = Path(__file__).parent / "takes"
FOLLOWS = {
    "barb":"lanterns", "shield":"lanterns", "sidestep":"lanterns", "parry":"lanterns",
    "graft":"parry", "skip":"graft", "lower":"graft", "round":"lower",
    "home":"lower", "reach":"home", "salve":"home",
    "doors":"cellar", "cellar":"lien",
    "east_first":"salve", "west_first":"doors",
    "call":"east_first", "sever":"call", "crown":"call", "early_crown":"crown", "retry":"call",
    "choir":"rest", "lien":"choir", "maud":"choir", "rhea":"choir",
}


def recording(name):
    if name=="harvest":
        # Release the attack after the strike that opens Avel's second phase.
        prefix = "".join(row for row in recording("crown").splitlines(True)
                         if int(row.split()[0])<=12710)
        return prefix + (TAKES/"harvest.finish").read_text()
    if name=="skip_regent":
        # Skip both scenes. Replay the very same fight relative to the
        # first playable tick (10960 with the skip, 11163 without).
        fight = (TAKES/"sever.finish").read_text().splitlines()
        early = "".join(f"{int(t)-203} {s}\n" for t,s in (row.split(" ",1) for row in fight))
        return (recording("call")+"10959 1 +accept\n10960 1 -accept\n"+early+
                "13254 1 +accept\n13255 1 -accept\n")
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
            ("lien",2614,"litany",["parry","blood"]),
            ("maud",2650,"rested",["parry","blood"]),
            ("rhea",2614,"rested",["parry","blood"]),
            ("cellar",3865,"litany",["parry","wood"]),
            ("doors",5260,"litany",["parry","wood"]),
            ("east_first",10660,"litany",["parry","blood","wood"]),
            ("west_first",10830,"litany",["parry","blood","wood"]),
            ("retry",12122,"duel",["parry","blood"]),
            ("harvest",12990,"duel",["parry","blood","hotmetal"]),
            ("sever",13726,"severed",["parry","blood","wood"]),
            ("crown",14345,"crowned",["blood","wood"]),
            ("early_crown",14236,"crowned",["blood","wood"]),
            ("skip_regent",13442,"severed",["parry","blood","wood"]),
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
        if name in ("lien","maud","rhea"):
            required.extend(["ilex_bind","ilex_weep"])
        if name in ("cellar","doors","east_first","west_first"):
            required.extend(["ilex_bind","ilex_graft","ilex_gate","ilex_break"])
        if name=="lien":
            required.extend(["ilex_mother","ilex_gate","ilex_unlock"])
        take.update(outcomes=["litany","ink","lift_ready","bloom","thorn_ally","thorn_hit","thorn_guard","thorn_miss",
                              "crossed","latch","crank_lost","press_deflect","press_hit",
                              "rested","arrived","fallen","returns","fruit_used"],
                    require=required,measure=["cb100_stun","cb200_stun","boom","crank_age"])
        if name in ("lien","maud","rhea"):
            # A missed barb in the earlier combat should not answer which
            # effigy opened the portcullis. Check the exact mask separately.
            take["outcomes"] = ["litany","rested"]
        if outcome in ("duel","severed","crowned"):
            required.extend(["ilex_regent","ilex_graft"])
            take.update(outcomes=["severed","crowned","duel","returns"],
                        measure=["cb100_health","cb1400_health","unmasked","challenge"])
        project.cases[name] = take
