"""Rehearse combinations of dialogue decisions in an unchanged recorded journey."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from itertools import product
from math import prod
from pathlib import Path
import shutil
import tempfile

from . import evidence
from .project import Project, copy_source, destination, digest, inventory, require, write_json
from .story import dialogue, stories
from .trace import actions, fingerprint


def observations(game,case,folder,inputs=None):
    report,states,cues=evidence.replay(game,case,folder,details=True,inputs=inputs)
    samples=[]
    answers=[]
    with (folder/"trace").open() as stream:
        for row in evidence.frames(stream,evidence.timeline_cues(game,game.cases[case])):
            require("answer" in row,"Choose a recording with native dialogue observations")
            if row["tick"]:
                samples.append(actions(row["raw"]))
            if row["answer"]:
                answers.append((row["tick"],row["answer"]))
    return report,states,cues,samples,answers


def options(game,spec,ordinals,answers,raw):
    graphs={level:dialogue(game,level,file) for level,file in stories(game,spec.get("stage","game")+".levels").items()}
    targets=[]
    for number in ordinals:
        require(1<=number<=len(answers),f"Choose a decision from 1 to {len(answers)}")
        picture,answer=answers[number-1]
        stage,line=answer.split(":")
        graph=graphs[stage]
        node,choice=next((node,c) for node in graph["nodes"].values() for c in node["replies"]
                         if c["line"]==int(line))
        tick=picture-1
        seat=str(graph["player"])+":"
        # One fresh up or down action moves to any other row in a 2–3 row panel.
        # Leave the actual confirmation, later inputs and other players untouched.
        require(tick>=2 and raw[tick].get(seat+"ok") and
                not any(seat+action in raw[t] for t in (tick-2,tick-1) for action in
                        ("ok","down","up","pointer_click")),
                f"Answer {number} needs an OK press after two neutral navigation ticks")
        variants=[]
        for c in node["replies"]:
            if c["target"]!=choice["target"]:
                continue
            delta=(c["row"]-choice["row"])%len(node["replies"])
            variants.append(dict(label=c["label"],line=c["line"],text=graph["words"][c["label"]]["text"],
                                 press=None if not delta else seat+("down" if delta==1 else "up")))
        require(len(variants)>1,f"Answer {number} has no other reply to the same destination")
        targets.append(dict(ordinal=number,stage=stage,node=node["name"],picture=picture,
                            original=choice["label"],variants=variants))
    return targets


def alternatives(game,case,answers,jobs=2,out=None):
    ordinals=[int(k) for k in answers.split(",")]
    require(1<=len(ordinals)<=5 and sorted(set(ordinals))==ordinals,
            "Choose up to five distinct answer numbers in increasing order")
    require(1<=jobs<=4,"Choose 1–4 workers")
    if out is not None:
        require(not out.resolve().is_relative_to(game.root),"Export outside this game")
    spec=game.cases[case]
    binary,files=digest(game.engine),inventory(game.root)
    with (destination(out) if out is not None else nullcontext()) as exported, tempfile.TemporaryDirectory() as work:
        tmp=Path(work)
        copy_source(game.root,tmp/"game")
        ref=Project(tmp/"game",engine=game.engine)
        require(inventory(ref.root)==files,"Source changed before replay")
        original,states,cues,raw,route=observations(ref,case,tmp)
        targets=options(ref,spec,ordinals,route,raw)
        require(prod(len(t["variants"]) for t in targets)<=32,"At most 32 combinations")
        def run(item):
            n,combo=item
            folder=tmp/str(n)
            folder.mkdir()
            take=folder/"take.log"
            requested=raw.copy()
            expected=route.copy()
            inserted=[]
            for target,variant in zip(targets,combo,strict=True):
                if not variant["press"]:
                    continue
                t=target["picture"]-2
                requested[t]={**raw[t],variant["press"]:1}
                inserted.append(t)
                expected[target["ordinal"]-1]=(t+2,target["stage"]+":"+str(variant["line"]))
            if inserted:
                take.write_text("".join(evidence.input_changes(requested)))
            else:
                shutil.copyfile(ref.local(spec["inputs"]),take)
            result,trial,sounds,actual,observed=observations(ref,case,folder,take)
            require(actual==requested,"Raw inputs differ outside the proposed changes")
            first=next((i for i,(before,after) in enumerate(zip(states,trial,strict=True)) if before!=after),None)
            require(first is None or (inserted and first>inserted[0]),"State changed before the first proposed input")
            if not inserted:
                require((trial,sounds,observed)==(states,cues,route),"The unchanged control did not repeat")
            mismatch=None
            if observed!=expected:
                k=next((i for i,(a,b) in enumerate(zip(expected,observed)) if a!=b),min(len(expected),len(observed)))
                mismatch=dict(ordinal=k+1,expected=expected[k] if k<len(expected) else None,
                              actual=observed[k] if k<len(observed) else None)
            changed_sound=next((i for i,(a,b) in enumerate(zip(cues,sounds)) if a!=b),min(len(cues),len(sounds)))
            cue=sounds[changed_sound] if changed_sound<len(sounds) else None
            previous=cues[changed_sound] if changed_sound<len(cues) else None
            row=dict(choices=[c["label"] for c in combo],control=not inserted,changes=inserted,
                     followed=mismatch is None,mismatch=mismatch,first_state=first,
                     first_cue=dict(before=previous,after=cue) if previous or cue else None,
                     input_sha256=digest(take),result=result["result"],score=result["score"],hash=result["hash"])
            if exported:
                row["file"]=f"route-{n:02}.log"
                shutil.copyfile(take,exported/row["file"])
            return row
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            rows=list(pool.map(run,enumerate(product(*(t["variants"] for t in targets)))))
        require(inventory(game.root)==inventory(ref.root)==files and digest(game.engine)==binary,
                "Source or engine changed during rehearsal")
        report=dict(case=case,source=fingerprint(files),engine=binary,input_sha256=files[spec["inputs"]],
                    ticks=spec["ticks"],jobs=jobs,targets=targets,trials=rows,
                    passed=all(row["followed"] for row in rows),original=original["result"])
        if exported:
            write_json(exported/"report.json",report)
        return report
