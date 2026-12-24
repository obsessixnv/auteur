"""Work on a game from its own repository."""

import argparse
import json
import os
import subprocess
import sys
import wave
from pathlib import Path

import mcp_server
from core import assets, jobs, project, start
from integrations import blender, unreal
from integrations.unreal import scaffold
from review import audition, board, keep, production


def parser():
    p = argparse.ArgumentParser(prog="auteur", description=__doc__)
    p.add_argument("--project", default=".", type=Path, help="Game root for all relative paths")
    sub = p.add_subparsers(dest="op", required=True)
    production.commands(sub)
    page = sub.add_parser("board", help="Index takes and jump to review ticks in the browser")
    page.add_argument("output", type=Path)
    page.add_argument("--root", default="Takes")
    clip = sub.add_parser("mocap", help="Import a trusted FBX/BVH performance through Blender")
    clip.add_argument("source")
    clip.add_argument("output", type=Path)
    clip.add_argument("--scale", type=float, default=1)
    clip.add_argument("--rights", required=True)
    new = sub.add_parser("new-game", help="Create a fresh production workspace")
    new.add_argument("path", type=Path)
    brief = new.add_mutually_exclusive_group(required=True)
    brief.add_argument("--idea", help="Short idea to insert into the brief template")
    brief.add_argument("--idea-file", type=Path, help="Copy a complete UTF-8 text or Markdown brief")
    new.add_argument(
        "--unreal", metavar="MODULE", help="Include blank UE 5.9 C++ project and recorder"
    )
    sub.add_parser("build", help="Build this project's default Linux Editor target")
    job = sub.add_parser("lock", help="Serialize heavy jobs across games on this machine")
    job.add_argument("--timeout", type=int, default=900)
    job.add_argument("resource", choices=["gpu", "build"])
    job.add_argument("command", nargs=argparse.REMAINDER)
    listen = sub.add_parser("audition", help="Prepare a randomized loudness-matched blind test")
    listen.add_argument("output", type=Path)
    listen.add_argument("files", nargs="+")
    sub.add_parser("init", help="Create a game brief without overwriting existing direction")
    sub.add_parser("context", help="Read the brief, recent handoffs and asset records")
    sub.add_parser("install", help="Install the Unreal recorder in Plugins/Auteur")
    r = sub.add_parser("record", help="Run the installed recorder (record --help for options)")
    unreal.take.options(r)
    sub.add_parser("mcp", help="Serve local read-only review tools on stdio")
    h = sub.add_parser("handoff", help="Leave a message and fingerprint supporting files")
    h.add_argument("sender", choices=project.ROLES)
    h.add_argument("to", choices=project.ROLES)
    h.add_argument("message")
    h.add_argument("--evidence", action="append", default=[])
    a = sub.add_parser("asset", help="Record source, rights and optional exported file")
    a.add_argument("source")
    a.add_argument("--rights", required=True)
    a.add_argument("--delivery")
    a.add_argument(
        "--blender", action="store_true", help="Measure mesh instances in a trusted .blend"
    )
    sub.add_parser("audit", help="Check if registered source and delivery files still match")
    keep.commands(sub)
    return p


def main():
    a = parser().parse_args()
    try:
        os.chdir(a.project)
        if a.op == "new-game":
            setup = (lambda root: scaffold.generate(root, a.unreal)) if a.unreal else None
            print(start.create(a.path, a.idea_file if a.idea_file else a.idea, setup))
        elif a.op == "build":
            scaffold.build()
        elif a.op == "lock":
            cmd = a.command[1:] if a.command[:1] == ["--"] else a.command
            if not cmd:
                raise ValueError("Provide a command")
            with jobs.lock(a.resource, a.timeout):
                return subprocess.run(cmd).returncode
        elif a.op == "board":
            print(board.build(a.root, a.output))
        elif a.op == "mocap":
            print(
                json.dumps(blender.import_motion(a.source, a.output, a.scale, a.rights), indent=2)
            )
        elif a.op == "motion":
            joints = Path(a.take) / "joints.jsonl"
            if joints.exists() and not (Path(a.take) / "receipt.json").exists():
                with joints.open(encoding="utf-8") as f:
                    rows = [json.loads(line) for line in f]
            else:
                rows = keep.receipt(a.take)[2]
            print(json.dumps(production.motion(rows, a.mark, a.start, a.stop), indent=2))
        elif a.op == "audition":
            print(audition.build(a.output, a.files))
        elif a.op == "gate":
            result = production.gate(a.take)
            print(json.dumps(result, indent=2))
            return int(not result["ready_for_director"])
        elif a.op == "coverage":
            result = production.coverage(a.root)
            print(json.dumps(result, indent=2))
            return int(bool(result["invalid"] or result["missing"] or not result["configured"]))
        elif a.op == "review":
            print(production.verdict(a))
        elif a.op == "init":
            print(project.init())
        elif a.op == "install":
            print(unreal.install())
        elif a.op == "record":
            return unreal.record(a)
        elif a.op == "mcp":
            project.require_project()
            mcp_server.serve()
        elif a.op == "handoff":
            print(project.handoff(a.sender, a.to, a.message, a.evidence))
        elif a.op == "context":
            print(json.dumps(project.context(), indent=2, ensure_ascii=False))
        elif a.op == "asset":
            project.require_project()
            print(
                assets.register(
                    a.source, a.rights, a.delivery, blender.inspect if a.blender else None
                )
            )
        elif a.op == "audit":
            result = assets.audit()
            print(json.dumps(result, indent=2))
            return int(bool(result["changed"]))
        else:
            if a.op in ("pin", "notes", "check"):
                project.require_project()
            return keep.run(a, unreal.repeat)
    except (
        ValueError,
        OSError,
        KeyError,
        TypeError,
        EOFError,
        wave.Error,
        subprocess.SubprocessError,
    ) as exc:
        print(f"Auteur could not finish: {exc}", file=sys.stderr)
        return 2
    return 0
