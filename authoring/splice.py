"""Try part of another take on the same input clock, then resume the original."""
from . import evidence
from .challenge import variation
from .project import digest, inventory, require
from .trace import actions, fingerprint, recorded


def splice(game,case,other,start=0,end=None,player="all",out=None):
    require(case in game.cases and other in game.cases and case!=other,
            "Choose two distinct recordings in the current game")
    original,donor=game.cases[case],game.cases[other]
    require(original.get("stage")==donor.get("stage"),"Both recordings must start in the same scope")
    require(player in ("all","1","2","3","4"),"Choose player 1 to 4 or all")
    common=min(original["ticks"],donor["ticks"])
    if end is None:
        end=common-1
    require(type(start) is int and type(end) is int and 0<=start<=end<common,
            f"Choose an inclusive input interval within ticks 0–{common-1}")
    files=inventory(game.root)
    engine=digest(game.engine)
    prefix=[]
    edit={}

    def alter(samples):
        # Work with native raw samples. An action or axis can be held long
        # before the first tick of this interval and across a level change.
        # The alternate can diverge from both sources. Verify the donor
        # independently even where its state hashes no longer apply.
        with recorded(game,other,refresh=True) as (_,stream,info):
            stamp=info["stamp"]
            require(stamp["source"]==fingerprint(files) and stamp["engine"]==engine,
                    "Take source or engine changed")
            new=list(samples)
            changed=[]
            seats=set()
            reached=False
            def selected(key):
                return key.startswith(player+":")
            for row in evidence.frames(stream,{}):
                tick=row["tick"]-1
                incoming=actions(row["raw"]) if tick>=0 else {}
                if tick>=start:
                    sample=incoming
                    if player!="all":
                        sample={k:v for k,v in samples[tick].items() if not selected(k)}
                        sample.update((k,v) for k,v in incoming.items() if selected(k))
                    if sample!=samples[tick]:
                        changed.append(tick)
                        seats.update(int(k.split(":")[0]) for k in evidence.differences(samples[tick],sample))
                    new[tick]=sample
                if tick<0 or (len(prefix)==tick+1 and new[tick]==incoming):
                    prefix.append(row["hash"])
                if tick==end:
                    reached=True
                    break
            require(reached,"Incomplete second recording")
        edit.update(other=other,other_inputs=stamp["inputs"],start=start,end=end,player=player,
                    changed_ticks=len(changed),changed_players=sorted(seats),
                    first_changed_input=changed[0] if changed else None,
                    last_changed_input=changed[-1] if changed else None,
                    resume_tick=end+1 if end+1<len(samples) else None)
        key=stem=f"splice-{start}-{end}-{player}"
        serial=1
        while key in game.cases or f"takes/{key}.log" in files:
            serial+=1
            key=f"{stem}-{serial}"
        return key,edit,new

    def check_prefix(before,after):
        # A true live takeover has an identical prefix. When borrowing
        # input from a different route, only prove the common part.
        with after.open() as stream:
            for expected,row in zip(prefix,evidence.frames(stream,{})):
                require(row["hash"]==expected,f"Attempt differs at picture {row['tick']}")
        edit["matched_other_states"]=len(prefix)
        require(inventory(game.root)==files and digest(game.engine)==engine,"Source or engine changed")

    return variation(game,case,alter,out,inspect_pair=check_prefix)
