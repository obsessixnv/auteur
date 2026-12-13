"""Recompute the first two-outcome time using the raw relay timestamps."""
from datetime import datetime
import json
import re
from statistics import median
import subprocess as sp
import sys
from studio import HERE, ROOMS, ROOT, sha, revision, brief_file, engine_hash
from exchange import verified


def earliest(rows):
    # Reconstruct a timeline per cold child. A child exits at most once.
    # An edit or fork invalidates the run from that event onwards.
    by_child = {}
    for row in rows:
        t = row["ns"]
        timeline = by_child.setdefault(row["channel"],[])
        if type(t) is not int or t <= 0 or (timeline and t <= timeline[-1]["ns"]):
            raise ValueError(f"non-monotonic timestamps in child {row['channel']}")
        timeline.append(row)
    events = {}
    complete = verified(rows)
    for pid,trace in by_child.items():
        assert "launch" in trace[0] and sum("launch" in r for r in trace)==1
        if pid not in complete or trace[-1].get("exit")!=0:
            continue
        assert sum("exit" in r for r in trace)==1
        launch=trace[0]["launch"]
        name=launch["input"]
        if name not in ("win.log","lose.log"):
            continue
        outcome="won" if name=="win.log" else "lost"
        files=launch["files"]
        code=revision(files)
        assert launch["revision"]==code
        if not (files.get("play.keys") and files.get("game.world")
                and any(k.startswith("rules/") and k.endswith(".ts") for k in files)):
            continue
        request=None
        for row in trace[1:]:
            if "edit" in row:
                break
            if "request" in row:
                call=json.loads(row["request"])
                request=None
                if call.get("method")!="tools/call":
                    continue
                method=call["params"]["name"]
                if method in ("sync","fork","queue","review"):
                    break
                if method in ("step","status","judge","film"):
                    request=call["id"]
            elif "reply" in row and request is not None:
                obj=json.loads(row["reply"])
                assert request==obj["id"]
                request=None
                result=obj.get("result",{})
                if result.get("isError"):
                    continue
                text="\n".join(b.get("text","") for b in result.get("content",[]))
                if (re.search(r"^outcome "+outcome+r" [^\n]+$",text,re.M)
                        and re.search(r"^ok tick [1-9]\d* hash [0-9a-f]+$",text,re.M)):
                    pair=events.setdefault(code,{})
                    if outcome not in pair or row["ns"] < pair[outcome][0]:
                        pair[outcome]=(row["ns"],pid,sha(files[name].encode()))
                    break
    result=[]
    for code,pair in events.items():
        if len(pair)==2:
            a,b=pair["won"],pair["lost"]
            assert a[1]!=b[1] and a[2]!=b[2]
            result.append((max(a[0],b[0]),code,a[0],b[0]))
    return min(result)


def frozen_new_briefs(commit, names, batch="new"):
    # The ten sentences must already be in the history seen by every
    # author. Compare the entire ordered list, including later rooms.
    def original(name):
        path=(HERE/name).relative_to(ROOT).as_posix()
        return sp.check_output(["git","show",f"{commit}:{path}"],cwd=ROOT,text=True).splitlines()
    assert original(brief_file(batch))==names
    normalize=lambda s:" ".join(re.findall(r"\w+",s.casefold()))
    prompts={normalize(s) for s in names}
    assert len(prompts)==10 and not prompts.intersection(map(normalize,original("first-briefs.txt")))
    if batch=="strict":
        assert not prompts.intersection(map(normalize,original("new-briefs.txt")))


def audit(batch,originals):
    source=brief_file(batch)
    briefs=(HERE/source).read_text().splitlines()
    assert len(set(briefs))==len(briefs)==10
    offsets=[]
    times=[]
    guides=set()
    commits=set()
    binaries=set()
    print("Room  winning reply  losing reply  first pair  revision      same as submitted")
    for i,brief in enumerate(briefs,1):
        home=HERE/batch/f"{i:02}"
        meta=json.loads((home/"start.json").read_text())
        assert meta["room"]==f"{batch}/{i:02}" and meta["brief"]==brief
        rev=meta["revision"]
        assert re.fullmatch("[0-9a-f]{40}",rev)
        if batch in ("new", "strict") and rev not in commits:
            frozen_new_briefs(rev,briefs,batch)
        if batch=="strict":
            assert re.fullmatch("[0-9a-f]{64}",meta["engine_sha256"])
            binaries.add(meta["engine_sha256"])
        commits.add(rev)
        guide=sp.check_output(["git","show",rev+":docs/game-author.md"],cwd=ROOT)
        assert sha(guide)==meta["guide_sha256"]
        guides.add(sha(guide))
        tape=(home/"wire.jsonl").read_bytes()
        if originals:
            room=ROOMS/meta["room"]
            assert meta==json.loads((room/".run").read_text())
            assert tape==(room/".wire").read_bytes()
            if batch=="strict":
                assert (home/"attempts.jsonl").read_bytes()==(room/".attempts").read_bytes()
            assert guide==(room/"docs/game-author.md").read_bytes()
        offset=datetime.fromisoformat(meta["utc"]).timestamp()-meta["started_ns"]/1e9
        offsets.append(offset)
        when,code,won,lost=earliest([json.loads(s) for s in tape.splitlines()])
        published=json.loads((home/"score.json").read_text())
        assert code==published["first_revision"] and when/1e9==published["first_seconds"]
        same=code==published["delivered_revision"]
        print(f"{i:02}    {won/1e9:11.5f}    {lost/1e9:10.5f}  {when/1e9:10.5f}  {code[:12]}  {same}")
        times.append(when)
    if batch=="strict":
        assert len(binaries)==1
        if originals:
            assert binaries=={engine_hash()}
        print("Engine SHA256",next(iter(binaries)))
    if batch in ("new", "strict"):
        assert len(commits)==1
        print("All ten unseen briefs frozen before dispatch at",next(iter(commits)))
    assert len(guides)==1
    print("Guide SHA256",guides.pop())
    print("Spread of UTC start minus monotonic start (UTC rounded to seconds)",
          f"{max(offsets)-min(offsets):.3f} s")
    if originals:
        print("All 10 original room manifests, guide copies and transcripts matched")
    print(f"Median of 10 first playable pairs {median(times)/1e9:.9f} s")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    audit(sys.argv[1],"--originals" in sys.argv)
