"""Declared conversations and the replies actually committed in a recorded visit."""
from collections import deque
import json
from pathlib import Path
import re

from .project import digest, inventory, require


def dialogue(game,stage,file):
    bank=Path(file).with_suffix(".strings").as_posix()
    words={}
    for n,line in enumerate(game.local(bank).read_text().splitlines(),1):
        if line.strip() and not line.lstrip().startswith("#"):
            fields=line.split(maxsplit=1)
            require(len(fields)==2,f"Expected display text in {bank}:{n}")
            words[fields[0]]=dict(file=bank,line=n,text=fields[1].strip())
    graph=dict(stage=stage,file=file,nodes={},words=words)
    node=None
    for n,line in enumerate(game.local(file).read_text().splitlines(),1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        op,*fields=line.split()
        if op=="start":
            tick,seat,first=fields
            graph.update(start=first,tick=int(tick),player=int(seat))
        if op=="node":
            key,speaker,message=fields
            node=dict(name=key,speaker=speaker,message=message,line=n,replies=[])
            graph["nodes"][key]=node
        if op=="choice":
            require(node is not None,f"Missing node in {file}:{n}")
            label,target,*changes=fields
            item=dict(label=label,target=target,line=n,row=len(node["replies"])+1,
                      set=dict(zip(changes[::2],changes[1::2],strict=True)))
            node["replies"].append(item)
    return graph


def index_graph(index,graph,manifest,line):
    stage,file=graph["stage"],graph["file"]
    root="dialogue:"+stage
    index.link("level:"+stage,"opens",root,manifest,line)
    index.define(root,file,player=graph["player"],tick=graph["tick"])
    index.link(root,"starts","node:"+stage+":"+graph["start"],file)
    for key,word in graph["words"].items():
        index.define("text:"+stage+":"+key,**word)
    for key,node in graph["nodes"].items():
        source="node:"+stage+":"+key
        index.define(source,file,node["line"])
        for role in ("speaker","message"):
            index.link(source,role,"text:"+stage+":"+node[role],file,node["line"])
        for reply in node["replies"]:
            choice=f'reply:{stage}:{key}:{reply["label"]}'
            n=reply["line"]
            index.define(choice,file,n,row=reply["row"])
            index.link(source,"offers",choice,file,n)
            index.link(choice,"shows","text:"+stage+":"+reply["label"],file,n)
            if reply["target"]!="end":
                index.link(choice,"enters","node:"+stage+":"+reply["target"],file,n)
            for name,value in reply["set"].items():
                index.link(choice,"sets","value:"+name,file,n,value=value)


def paths(graph):
    """Shortest routes through the declared conversation. Rules may end a visit earlier."""
    routes={graph["start"]:[]}
    queue=deque(routes)
    while queue:
        key=queue.popleft()
        for reply in graph["nodes"][key]["replies"]:
            target=reply["target"]
            if target!="end" and target not in routes:
                routes[target]=routes[key]+[reply["row"]]
                queue.append(target)
    return routes


def stories(game,manifest="game.levels"):
    from .index import lines
    return {stage:file for _,(op,stage,*rest) in lines(game.local(manifest))
            if op=="dialogue" for file in rest}


def branches(game,cases="*",stage=None,limit=20,minimum=100):
    require(1<=limit<=100,"Use limit 1–100")
    report=coverage(game,cases,stage,minimum)
    report["truncated"]=len(report["choices"])>limit
    report["choices"]=report["choices"][:limit]
    return report


def coverage(game,cases,stage,minimum):
    from .trace import recorded, fingerprint
    from .evidence import frames, timeline_cues
    from .trials import select
    require(0<=minimum<=100,"Use minimum 0–100 percent")
    files=inventory(game.root)
    source=fingerprint(files)
    engine=digest(game.engine)
    scripts=stories(game)
    require(stage is None or stage in scripts,"No declared dialogue for that stage")
    choices={}
    for level,file in scripts.items():
        if stage and stage!=level:
            continue
        graph=dialogue(game,level,file)
        routes=paths(graph)
        for key,node in graph["nodes"].items():
            for reply in node["replies"]:
                choices[(level,reply["line"])]=dict(stage=level,file=file,node=key,**reply,
                    text=graph["words"][reply["label"]]["text"],route=routes[key]+[reply["row"]],
                    count=0,first=None)
    require(choices,"No dialogue choices declared in game.levels")
    runs=[]
    for case in select(game,cases):
        spec=game.cases[case]
        actual=stories(game,spec.get("stage","game")+".levels")
        with recorded(game,case) as (_,stream,report):
            stamp=report["stamp"]
            require(stamp["source"]==source and stamp["engine"]==engine,"Game changed between recordings")
            count=0
            for row in frames(stream,timeline_cues(game,spec)):
                require("answer" in row or not actual,"This engine cannot observe dialogue choices")
                if not row.get("answer"):
                    continue
                level,line=row["answer"].split(":")
                if stage and stage!=level:
                    continue
                require(level in scripts and actual.get(level)==scripts[level],
                        f"Different dialogue file used by {case} in {level}")
                choice=choices[(level,int(line))]
                count+=1
                choice["count"]+=1
                if choice["first"] is None:
                    choice["first"]=dict(case=case,picture=row["tick"],hash=row["hash"],
                                         next_stage=row["level"],sounds=[x["name"] for x in row["sounds"]])
            runs.append(dict(case=case,inputs=stamp["inputs"],answers=count,
                             ticks=spec["ticks"],result=report["result"]["result"]))
    require(inventory(game.root)==files and digest(game.engine)==engine,"Source or engine changed")
    covered=sum(c["count"]>0 for c in choices.values())
    total=len(choices)
    rows=sorted(choices.values(),key=lambda c:bool(c["count"]))
    return dict(passed=bool(covered) and covered*100>=minimum*total,source=source,engine=engine,
                minimum=minimum,covered=covered,total=total,unseen=total-covered,
                cases=runs,choices=rows)


def panels(game,spec,*,locations=None):
    """Resolve the actual display strings for each traced stage and node."""
    result={}
    indexed = stories(game) if locations is not None else {}
    for level,file in stories(game,spec.get("stage","game")+".levels").items():
        graph=dialogue(game,level,file)
        words=graph["words"]
        for key,node in graph["nodes"].items():
            if locations is not None:
                def site(word):
                    source = dict(file=words[word]["file"],line=words[word]["line"])
                    if indexed.get(level)==file:
                        source["source_key"] = f"text:{level}:{word}"
                    return source
                locations[(level,key)] = dict(speaker=site(node["speaker"]),message=site(node["message"]),
                                              replies=[site(r["label"]) for r in node["replies"]])
            result[(level,key)]=dict(
                speaker=words[node["speaker"]]["text"],message=words[node["message"]]["text"],
                replies=[words[r["label"]]["text"] for r in node["replies"]])
    return result


def script(game,stage):
    file=stories(game)[stage]
    graph=dialogue(game,stage,file)
    referenced=set()
    for node in graph["nodes"].values():
        referenced.update((node["speaker"],node["message"]))
        referenced.update(reply["label"] for reply in node["replies"])
    graph["words"]={key:word for key,word in graph["words"].items() if key in referenced}
    graph["bank"]=Path(file).with_suffix(".strings").as_posix()
    graph["shared"]=[level for level,path in stories(game).items()
                     if Path(path).with_suffix(".strings").as_posix()==graph["bank"]]
    return graph


def editor(game,out,stage,cases):
    from .trace import fingerprint
    require(not out.exists() and not out.resolve().is_relative_to(game.root),
            "Export to a new file outside the game")
    scripts=stories(game)
    stage=stage or next(iter(scripts),None)
    require(stage in scripts,f"Choose a dialogue stage from {list(scripts)}")
    report=coverage(game,cases,stage,100)
    graph=script(game,stage)
    require(fingerprint(inventory(game.root))==report["source"],"Source changed while exporting")
    data=json.dumps(dict(title=game.data["title"],graph=graph,report=report),
                    separators=(",",":")).replace("<","\\u003c")
    html=Path(__file__).with_name("dialogue.html").read_text()
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("x") as f:
        f.write(html.replace("__DIALOGUE_DATA__",data))
    return dict(file=str(out.absolute()),stage=stage,covered=report["covered"],total=report["total"])


def change(game,patch):
    require(set(patch)=={"format","stage","file","words"} and patch["format"]==1,
            "Expected format, stage, file and words")
    graph=script(game,patch["stage"])
    path=game.local(graph["bank"])
    require(graph["bank"]==patch["file"]==path.relative_to(game.root).as_posix(),
            "Use the declared local dialogue strings file")
    require(isinstance(patch["words"],list) and patch["words"],"No text changes")
    text=path.read_bytes().decode().splitlines(keepends=True)
    touched=set()
    reverse=[]
    for edit in patch["words"]:
        require(isinstance(edit,dict) and set(edit)=={"key","from","to"},"Expected key, from and to")
        key,old,new=edit["key"],edit["from"],edit["to"]
        require(key in graph["words"] and key not in touched,f"Unknown or repeated text key {key}")
        touched.add(key)
        word=graph["words"][key]
        require(word["text"]==old,f"Text conflict at {key}. Reopen the dialogue.")
        require(isinstance(new,str) and new!=old and new.strip()==new and new and new.isprintable(),
                f"Provide one changed, printable line for {key} with no outer spaces")
        i=word["line"]-1
        match=re.fullmatch(r"([ \t]*"+re.escape(key)+r"[ \t]+)"+re.escape(old)+r"([ \t]*(?:\r?\n)?)",text[i])
        require(match is not None,f"Unexpected formatting at {key}")
        text[i]=match[1]+new+match[2]
        reverse.append(dict(key=key,to=old,**{"from":new}))
    return path,"".join(text).encode(),dict(patch,words=reverse)
