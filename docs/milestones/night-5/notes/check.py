"""Exercise director notes under real play, from randomized moving scenes.

Run from the root with a built eng. Keep each rehearsal inside a fresh
project under target. The tests never touch other notes or a display grab.
"""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import re
import subprocess as sp
import threading

ENG=Path(os.environ.get("ENG","target/debug/eng")).resolve()
SEEDS=range(81981,82001)


def check(valid,*evidence):
    if not valid:
        raise ValueError(*evidence)


def generate(p,seed):
    rng=random.Random(seed)
    (p/".git").mkdir(parents=True)
    (p/"rules").mkdir()
    first=rng.randint(0,3)
    a=first+rng.randint(3,8)
    b=a+rng.randint(7,15)
    stop=b+rng.randint(3,9)
    side=rng.choice((-1,1))
    banner=f"At gate {seed}."
    (p/"game.world").write_text(f"""world.gravity 0 -9.81 0
1.body static
1.shape box 6 .1 4
1.position 0 -.05 0
1.colour .15 .32 .38
2.body dynamic
2.shape ball .2
2.driven .035
2.position {rng.uniform(-1.1,1.1)} {rng.uniform(1,1.8)} .09
2.colour .94 .17 .07
3.body dynamic
3.shape box .3 .4 .5
3.position 1.4 1.7 -.4
3.colour .8 .6 .26
20.view 42
20.position -2 1.9 5
20.target 0 .75 0
21.view {rng.randrange(35,47)}
21.position 3.2 1.45 4.3
21.target 0 .75 0
value.ticks 0
value.trip 0
value.sample {seed}
world.complete
""")
    # Include view edits by a rule in the actual replay snapshot.
    (p/"rules"/"move.ts").write_text("""rule("follow", w => {
    const cam=w.view(21)!;
    const eye=cam.position;
    cam.look({x:eye.x,y:eye.y+w.player(2).value("pan")/15000,z:eye.z},cam.target);
    w.set("ticks",w.value("ticks")+1);
});
""")
    (p/"cut.timeline").write_text(f"""timeline 1
cut 0 20
cut {a+2} 21
subtitle 0 {stop+1} marker
timeline.complete
""")
    (p/"cut.strings").write_text(f"marker {banner}\n")
    (p/"ticket.dialogue").write_text(f"""dialogue 1
start {a-1} 1 counter
node counter who question
choice yes end trip 1
choice no end trip -1
dialogue.complete
""")
    (p/"ticket.strings").write_text(f"who Řidič {seed}\nquestion Kam dál?\nyes Vlak\nno Pěšky\n")
    # F8 and a named text action in a game stream must have no editorial power.
    (p/"move.log").write_text(f"""0 1 +pointer_inside +pointer_x=2 +pointer_y=3 +x={side*rng.randint(1,4)} +f8 +text_0=87
0 2 +pan={side*rng.randint(1,64)}
{a-1} 1 +down
{a} 1 -down
{a+1} 1 +ok
{a+2} 1 -ok -x
{a+4} 1 +x={-side*rng.randint(1,6)}
{b-1} 2 -pan
{stop-1} 1 -f8 -text_0 -x
""")
    words={a:f'Gate {seed} • "Příště" <b>move</b> & </script>',
           b:f'Play {seed} — {rng.choice(["lean","look","jump"])} 左 🎥'}
    (p/"director.txt").write_text(
        f"{first} cancel discard {seed}\n{a} save {words[a]}\n{b} save {words[b]}\n")
    (p/"off.keys").write_text("# use only the recording\n")
    return first,words,stop


def metadata(lines):
    return [json.loads(row[5:]) for row in lines.splitlines() if row.startswith("note ")]


def mcp(p,note_rows,final,options=()):
    child=sp.Popen([ENG,"mcp","game.world",*options],cwd=p,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
    timer=threading.Timer(180,child.kill)
    timer.start()
    try:
        def request(index,method,**params):
            q=dict(jsonrpc="2.0",method=method,params=params)
            if index is not None:
                q["id"]=index
            print(json.dumps(q),file=child.stdin,flush=True)
            if index is not None:
                reply=json.loads(child.stdout.readline())
                check(reply["id"]==index and "result" in reply,reply)
                return reply["result"]
        request(1,"initialize",protocolVersion="2025-06-18",capabilities={},
                clientInfo=dict(name="director-test",version="1"))
        request(None,"notifications/initialized")
        def call(i,name,**args):
            r=request(i,"tools/call",name=name,arguments=args)
            check(not r["isError"],r["content"][0]["text"][:150])
            return r["content"]
        before=call(2,"status")
        listing=call(3,"notes")[0]["text"]
        check(metadata(listing)==note_rows and listing.splitlines()[-1]==final,"agent listing")
        for i,row in enumerate(note_rows):
            parts=call(i+4,"note",id=row["id"])
            check(metadata(parts[0]["text"])==[row],row)
            check(parts[1]["type"]=="image" and parts[1]["mimeType"]=="image/png",row)
            check(base64.b64decode(parts[1]["data"],validate=True)==(p/row["picture"]).read_bytes(),row)
        check(call(6,"status")==before,"agent command changed simulation")
        child.stdin.close()
        check(not child.stdout.read().strip() and child.wait(timeout=15)==0,"MCP exit")
    finally:
        timer.cancel()
        if child.poll() is None:
            child.kill()
        child.wait()


def play_review(cmd,p,seed,mode,rows):
    tick=rows[0]["tick"]
    options=["--rules","rules","--inputs","move.log","--dialogue","ticket.dialogue","--render",mode]
    listing=cmd("live","game.world",*options,stdin=f"notes\nreview {tick}\nquit\n")[0]
    check(metadata(listing)==rows,"active dialogue lost a note",seed)
    final=next(line for line in listing.splitlines() if line.startswith("ok tick "))
    mcp(p,rows,final,options)
    page=Path(re.search(r"^page (.+)$",listing,re.M).group(1))
    data=json.loads(page.read_text().split("const DATA = ",1)[1].split(";\n",1)[0])
    check(len(data["notes"])==2 and len(data["sides"])==2,seed,"missing comparison")
    # At this tick there is a translated question, so no timeline subtitle
    # can cover it. The cut to the second camera is still in the future.
    note=data["notes"][0]
    check(note["tick"]==tick and note["hash"]==rows[0]["hash"],seed,"comparison timing")
    expected="data:image/png;base64,"+base64.b64encode((p/rows[0]["picture"]).read_bytes()).decode()
    check(note["picture"]==expected,seed,"observed image changed")
    for side in data["sides"]:
        check(side["hash"]==note["hash"] and side["pictures"][tick]==expected, seed,"comparison differed")
    check(data["notes"][1]["tick"]>tick,seed,"second note missing")
    print(seed,"both sides match the saved dialogue and state",flush=True)


def trial(root,seed,agent_dialogue=False):
    p=root/str(seed)
    first,words,stop=generate(p,seed)
    if agent_dialogue:
        (p/"rules"/"read.ts").write_text(
            'rule("see",w=>{w.set("sample",w.value("dialogue_node")*10+w.value("dialogue_focus"));});\n')
    t1,t2=words
    mode="pbr" if seed%2 else "judge"
    base=["game.world","--rules","rules","--timeline","cut.timeline",
          "--dialogue","ticket.dialogue","--inputs","move.log"]
    def cmd(*args,stdin=None,budget=180):
        out=sp.run([ENG,*args],cwd=p,timeout=budget,capture_output=True,text=True,input=stdin)
        check(not out.returncode,(seed,args,out.stdout[-160:],out.stderr[-600:]))
        return out.stdout,out.stderr

    # An unpaused film starts at zero while play may seek directly into it.
    cmd("film",*base,"--ticks",str(stop),"--render",mode,"--out","film",
        "--trace","film.tsv","--hashes","film.txt")
    check(not (p/"review").exists(),"a game log created notes")
    truth=(p/"film.tsv").read_bytes().splitlines()
    rows=list(csv.DictReader([line.decode() for line in truth],delimiter="\t"))
    check(len(rows)==stop+1 and rows[t1]["dialogue"]=="counter" and rows[t2]["subtitle"],seed)
    check(rows[t1]["selected"]=="2" and "trip=-1" in rows[t2]["values"],seed)
    play,diagnostics=cmd("play",*base,"--for",str(stop-first),"--from",str(first),
                         "--render",mode,"--keys","off.keys","--pad","off","--audio","off",
                         "--record","played.log","--trace","play.tsv","--rehearse-notes","director.txt")
    check((p/"play.tsv").read_bytes().splitlines()==truth[:1]+truth[first+1:],seed,"play paused wrong")
    check(f"ok tick {stop} hash "+rows[-1]["hash"] in play,play)
    costs=re.findall(r"saved (\w+) after (\d+) paused frames in ([\d.]+) ms",diagnostics)
    check(len(costs)==2,(seed,diagnostics))
    cmd("run",*base[:-1],"played.log","--ticks",str(stop),"--trace","again.tsv",
        "--hashes","again.txt",budget=30)
    check((p/"again.tsv").read_bytes()==(p/"film.tsv").read_bytes(),"recording leaked editor input",seed)
    check((p/"film.txt").read_bytes()==(p/"again.txt").read_bytes(),"hashes changed",seed)

    ids=[v[0] for v in costs]
    check(sorted(q.name for q in (p/"review/notes").iterdir())==sorted(ids),"cancel leaked",seed)
    pictures=[]
    for (tick,text),(key,frames,elapsed) in zip(words.items(),costs,strict=True):
        note=p/"review/notes"/key
        meta=json.loads((note/"note.json").read_text())
        check((meta["hash"],meta["tick"],meta["text"])==(rows[tick]["hash"],tick,text),meta,seed)
        check(meta["world"]=="game.world" and meta["view"]==(20 if tick==t1 else 21),meta)
        check(meta["mode"]==mode and meta["rehearsal"] is True,meta)
        check(int(frames)==len(text)+2 and 0<float(elapsed)<180000,meta,frames)
        check((note/"picture.png").read_bytes()==(p/"film"/f"tick_{tick:06}.png").read_bytes(),seed,tick)
        pictures.append(sha256((note/"picture.png").read_bytes()).hexdigest())
        # Compare the first state after restoring, plus every subsequent state
        # when only ordinary game actions are left after the second note.
        future=0 if tick==t1 else stop-tick
        cmd("resume",note/"state.snapshot","--rules","rules","--inputs","move.log",
            "--ticks",str(future),"--hashes","restored.txt",budget=30)
        expected=(p/"film.txt").read_bytes().splitlines()
        check((p/"restored.txt").read_bytes().splitlines()==expected[tick:tick+future+1],seed,tick,"restore")
        cmd("run",*base[:-1],note/"inputs.log","--ticks",str(tick),"--hashes","prefix.txt",budget=30)
        check((p/"prefix.txt").read_bytes().splitlines()==expected[:tick+1],seed,tick,"prefix")

    check(pictures[0]!=pictures[1] and rows[t1]["hash"]!=rows[t2]["hash"],seed,"stationary")
    # A shorter comparison still has to show both paused pictures.
    listing=cmd("live","game.world",stdin="notes\nnote "+ids[0]+"\nnote "+ids[1]+"\nreview "+str(t1)+"\nquit\n")[0]
    note_rows=metadata(listing)
    check(len(note_rows)==4 and note_rows[:2]==note_rows[2:],seed,"list vs details",listing[:150])
    check([(v["id"],v["tick"],v["text"]) for v in note_rows[:2]]==
          [(key,tick,text) for key,(tick,text) in zip(ids,words.items())],seed,note_rows)
    final=next(line for line in listing.splitlines() if line.startswith("ok tick "))
    mcp(p,note_rows[:2],final)
    page=Path(re.search(r"^page (.+)$",listing,re.M).group(1))
    html=page.read_text()
    check("</script>" not in html.split("const DATA = ",1)[1].split(";\n",1)[0],"HTML markup leak")
    data=json.loads(html.split("const DATA = ",1)[1].split(";\n",1)[0])
    check(len(data["notes"])==2 and data["ticks"]==t1,seed)
    for row,shown in zip(note_rows,data["notes"]):
        expected=dict(row)
        content=base64.b64encode((p/row["picture"]).read_bytes()).decode()
        expected["picture"]="data:image/png;base64,"+content
        check(expected==shown,(seed,"wrong review evidence"))
    if agent_dialogue:
        play_review(cmd,p,seed,mode,note_rows[:2])
    check(not (p/"review/records").exists(),"unexpected decision")
    print(seed,mode,first,t1,t2,stop,*(r[2] for r in costs),
          *pictures,"trace resume prefix film live MCP page pass",flush=True)
    return stop+1,stop+1-first,stop-t2+2,pictures,[float(r[2]) for r in costs]


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--jobs",default=1,type=int)
    parser.add_argument("--agent-dialogue",action="store_true",help="also review with the game dialogue and a rule reading its state")
    args=parser.parse_args()
    root=args.root.resolve()
    check(root.is_relative_to(Path("target").resolve()),"use a fresh directory under target")
    root.mkdir(parents=True)
    with ThreadPoolExecutor(args.jobs) as pool:
        out=list(pool.map(lambda seed:trial(root,seed,args.agent_dialogue),SEEDS))
    check(len({h for r in out for h in r[3]})==40,"expected 40 distinct game pictures")
    print(len(out),"games",sum(r[0] for r in out),"replay rows,",sum(r[1] for r in out),
          "window rows,",sum(r[2] for r in out),"restored rows, 40 distinct pictures, 20 cancellations")
    for i,label in enumerate(["first","second"]):
        v=sorted(r[4][i] for r in out)
        print(label,"save ms min/median/max",v[0],(v[9]+v[10])/2,v[-1])
