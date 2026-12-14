"""The same project operations are available locally and over stdio."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from . import evidence
from .project import (Project, copy_source, create, destination, name, require,
                      save, version, write_json)
from .templates import extension


def error(e):
    if isinstance(e, subprocess.CalledProcessError):
        return e.stderr or f"Engine exited with status {e.returncode}"
    if isinstance(e, KeyError):
        return f"Missing or unknown field, case or stage: {e}"
    return str(e)


def operate(path, action, case=None, baseline=None):
    project = Project(path)
    if action == "inspect":
        return project.describe()
    case = case or next(iter(project.cases),None)
    require(case in project.cases, f"Choose a case from {list(project.cases)}")
    if action == "check":
        return evidence.check(project,case)
    if action == "compare":
        return evidence.compare(project,baseline,case)
    raise ValueError(f"Unknown action {action}")


TOOLS = [
    ("inspect","List the project's stages, enabled extensions, editable files and replay cases.",[]),
    ("check","Play one case headlessly and return its outcome, events and measurements.",["case"]),
    ("compare","Replay a saved version and current sources on the same take. Report the first observed change.",["case","baseline"])
]


def serve(path):
    # Project server has no file-write tools. Use eng mcp for the live world.
    for line in sys.stdin:
        ident = None
        try:
            req = json.loads(line)
            if "id" not in req:
                continue
            ident, method = req["id"], req["method"]
            params = req.get("params",{})
            if method == "initialize":
                v = params.get("protocolVersion")
                result = {"protocolVersion": v if v in ("2024-11-05","2025-03-26","2025-06-18","2025-11-25") else "2025-06-18",
                          "capabilities":{"tools":{}}, "serverInfo":{"name":"auteur-project","version":"0.1.0"}}
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools":[dict(name=n, description=desc, inputSchema=dict(type="object",
                    properties={k:dict(type="string") for k in keys}, required=keys, additionalProperties=False))
                    for n,desc,keys in TOOLS]}
            elif method == "tools/call":
                try:
                    action, args = params["name"], params.get("arguments",{})
                    schema = {n:keys for n,_,keys in TOOLS}[action]
                    require(set(args)==set(schema) and all(isinstance(s,str) for s in args.values()),"Invalid tool arguments")
                    data = operate(path,action,**args)
                    result = {"content":[{"type":"text","text":json.dumps(data)}]}
                except Exception as e:
                    result = {"isError":True, "content":[{"type":"text","text":error(e)}]}
            else:
                print(json.dumps({"jsonrpc":"2.0","id":ident,"error":{"code":-32601,"message":"Unknown method"}}),flush=True)
                continue
            reply = {"result":result}
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            reply = {"error":{"code":-32600,"message":str(e)}}
        print(json.dumps(dict(jsonrpc="2.0",id=ident,**reply)),flush=True)


def parser():
    cli = argparse.ArgumentParser(description="Auteur · create, play and revise a local game")
    commands = cli.add_subparsers(dest="action",required=True)
    def command(key, help):
        sub = commands.add_parser(key, help=help)
        sub.add_argument("project", type=Path)
        return sub
    command("new","Create a self-contained editable project").add_argument("--template",choices=["bells","switchback"],default="bells")
    command("inspect","List levels, rules, extensions and tests")
    command("save","Pin the source tree and engine digest").add_argument("label")
    copy = command("restore","Recover a saved version into a NEW project")
    copy.add_argument("label")
    copy.add_argument("out",type=Path)
    command("extend","Create and enable a TypeScript extension").add_argument("label")
    command("mcp","Expose inspect, check and compare over MCP stdio")
    for kind in ("live","world-mcp"):
        command(kind,"Open a live engine session for one stage").add_argument("--stage")
    for key, desc in [("play","Play with a local checkpoint"),("demo","Watch a take without touching your save"),
                      ("build","Package a native standalone game"),("film","Render a take with audio"),
                      ("compare","Compare a saved version to current files"),("check","Replay a test and verify expectations")]:
        sub = command(key,desc)
        if key in ("play","demo","build","film"):
            sub.add_argument("--size",default="960x540" if key=="film" else "1280x720")
        if key in ("build","film"):
            sub.add_argument("out",type=Path)
        if key=="play":
            sub.add_argument("--fresh",action="store_true",help="Ignore saves for this session")
            sub.add_argument("--record",type=Path)
        if key=="compare":
            sub.add_argument("baseline")
        if key not in ("play","build"):
            sub.add_argument("--case")
    return cli


def execute(args):
    action, path = args.action, args.project.absolute()
    if action=="new":
        create(path,args.template)
        print(f"Created {path}\nRead {path}/PLAY.md")
        return
    if action=="restore":
        source,_ = version(path,args.label)
        require(not args.out.resolve().is_relative_to(path.resolve()),"Choose a separate project directory")
        with destination(args.out) as tmp:
            copy_source(source.root,tmp)
        return
    if action=="mcp":
        serve(path)
        return
    if action in ("inspect","check","compare"):
        result = operate(path,action,getattr(args,"case",None),getattr(args,"baseline",None))
        print(json.dumps(result,indent=2))
        return 0 if result.get("passed",True) else 1
    game = Project(path)
    if action=="save":
        print(json.dumps(save(game,args.label)))
    elif action=="extend":
        key = name(args.label)
        require(key not in game.data["extensions"],"Already enabled")
        before = (path/"auteur.json").read_bytes()
        require(json.loads(before)==game.data,"Manifest changed. Retry.")
        extension(path,key,"New game capability",f'// {key} · API 2. Store persistent state in the world.\nrule("{key.replace("-","_")}", w => {{\n}});\n')
        game.data["extensions"][key] = 1
        config = path/"auteur.json"
        if config.read_bytes()!=before:
            raise ValueError(f"Manifest changed. {key} created but not enabled.")
        temp = path/"extensions"/key/"enable.tmp"
        write_json(temp,game.data)
        temp.replace(config)
        print(path/"extensions"/key)
    elif action in ("live","world-mcp"):
        game.run("live" if action=="live" else "mcp",["--render","pbr"],args.stage or game.first)
    else:
        common = ["--render","pbr","--size",args.size]
        if action in ("film","build"):
            out = args.out.absolute()
            require(not out.exists() and not out.resolve().is_relative_to(game.root),"Use a new folder outside the game source")
            common += ["--out",out]
        if action=="build":
            game.run("build",common+["--target","native","--keys","play.keys"])
        elif action=="play":
            if not args.fresh:
                common += ["--progress",path/".auteur/progress.save"]
            if args.record:
                require(not args.record.exists(),"Choose a new recording file")
                common += ["--record",args.record.absolute()]
            game.run("play",common+["--keys","play.keys"])
        else:
            spec = game.cases[args.case or next(iter(game.cases))]
            stage = spec.get("stage")
            if stage:
                common += ["--levels",game.local(stage+".levels")]
            common += ["--inputs",game.local(spec["inputs"])]
            if action=="demo":
                game.run("play",common+["--for",str(spec["ticks"])],stage)
            else:
                game.run("film",common+["--ticks",str(spec["ticks"])],stage)


def main():
    args = parser().parse_args()
    try:
        return execute(args)
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print(f"auteur: {error(e)}",file=sys.stderr)
        return 2
