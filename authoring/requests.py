"""Audit rule commands at a picture and reconcile the replay with the ordinary trace."""
from pathlib import Path
import tempfile

from .evidence import frames, timeline_cues
from .index import Index
from .project import Project, copy_source, inventory, require
from .trace import fingerprint, recorded


def groups(log,at):
    lines = iter(s for s in log.splitlines() if s.startswith(("requests ","issuer ","request ")))
    header = next(lines,"").split()
    require(len(header)==5 and header[:2]==["requests",str(at)],"Missing rule observation")
    result = []
    for _ in range(int(header[4])):
        issuer = next(lines,"").split()
        require(len(issuer)==3 and issuer[0]=="issuer","Missing issuing rule")
        rule = "".join(chr(int(c,16)) for c in issuer[1].split(","))
        commands = []
        for _ in range(int(issuer[2])):
            line = next(lines,"")
            require(line.startswith("request "),"Missing rule command")
            commands.append(line.removeprefix("request "))
        result.append((rule,commands))
    require(result and next(lines,None) is None,"Invalid rule observation")
    return header[2],int(header[3]),result


def check_query(query):
    if query is not None:
        require(query and not any(c.isspace() for c in query) and query.count(":")<=1 and
                all(query.split(":")),"Match a command or a command and target, e.g. sound:bell")


def select_requests(observed,index,query,limit):
    """Filter before limiting so late commands keep their original ordinals."""
    results = []
    matched = issued = 0
    for rule,commands in observed:
        hits = []
        for command in commands:
            issued+=1
            op,target,*_ = command.split()
            if query is None or query in (op,op+":"+target):
                matched+=1
                if matched<=limit:
                    hits.append(dict(ordinal=issued,command=command))
        if hits:
            key = "rule:"+rule
            results.append(dict(rule=rule,source_key=key,definitions=index.nodes.get(key,[]),commands=hits))
    return dict(rules=len(observed),issued=issued,query=query,matches=matched,
                truncated=matched>limit,groups=results)


def requests(project,case,at,query=None,limit=32,baseline=None):
    require(1<=limit<=160,"Request 1–160 commands")
    check_query(query)
    with recorded(project,case,baseline) as (game,stream,info), tempfile.TemporaryDirectory() as work:
        spec = game.cases[case]
        require(1<=at<=spec["ticks"],"Use a picture after the initial state within the recording")
        tmp = Path(work)
        copy_source(game.root,tmp/"game")
        require(fingerprint(inventory(tmp/"game"))==info["stamp"]["source"],"Source changed while copying")
        candidate = Project(tmp/"game",engine=game.engine)
        args = ["--inputs",candidate.local(spec["inputs"]),"--ticks",str(at),"--hashes",tmp/"states",
                "--requests",str(at)]
        stage = spec.get("stage")
        if stage:
            args += ["--levels",candidate.local(stage+".levels")]
        log = candidate.run("run",args,stage,capture_output=True,text=True,timeout=300).stdout
        origin,local,observed = groups(log,at)
        ticks = (tmp/"states").read_text().splitlines()
        require(len(ticks)==at+1,"Incomplete observed replay")
        for row in frames(stream,timeline_cues(game,spec)):
            t = row["tick"]
            require(ticks[t].split()==[str(t),row["hash"]],f"Observed replay diverged at picture {t}")
            if t==at-1:
                require((origin,local)==(row["level"],row["local"]),"Wrong stage for observed commands")
            if t==at:
                break
        require(t==at,"Incomplete reference trace")
        return dict(case=case,baseline=baseline,stamp=info["stamp"],picture=at,decision_tick=at-1,
                    stage=origin,local_tick=local,destination=row["level"],event=row["event"],
                    verified_states=at+1,hash=row["hash"],
                    **select_requests(observed,Index(candidate),query,limit),
                    scope="Rule requests in issue order, before merging and physics. The rule can call helpers. "
                          "Dialogue changes and timeline cues are separate. A match does not establish cause.")
