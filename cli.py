"""Work on a game from its own repository."""

import argparse
import json
import os
import subprocess
import sys
import wave
from pathlib import Path

import mcp_server
from core import assets, project
from integrations import blender, unreal
from review import keep


def parser():
    p = argparse.ArgumentParser(prog="auteur", description=__doc__)
    p.add_argument("--project", default=".", type=Path, help="Game root for all relative paths")
    sub = p.add_subparsers(dest="op", required=True)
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
        if a.op == "init":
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
