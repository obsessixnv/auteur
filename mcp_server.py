"""Small read-only MCP interface. No commands or file writes from tool calls."""

import json
import sys

from core import assets, project
from review import keep, production

TOOLS = {
    "context": ("Read the brief, recent handoffs and asset records", {}),
    "audit": ("List changed or missing registered assets", {}),
    "inspect": ("Verify a take and summarize measured channels", {"take": {"type": "string"}}),
    "gate": (
        "Check normal play, motion limits and independent reviews",
        {"take": {"type": "string"}},
    ),
    "motion": (
        "Measure a joint from start tick through stop exclusive",
        {
            "take": {"type": "string"},
            "mark": {"type": "string"},
            "start": {"type": "integer"},
            "stop": {"type": "integer"},
        },
    ),
    "sight": (
        "Check marked frame visibility",
        {
            "take": {"type": "string"},
            "condition": {"type": "string"},
            "limit_cm": {"type": "number", "minimum": 0},
        },
    ),
}


def call(name, args):
    schema = TOOLS[name][1]
    if not isinstance(args, dict) or args.keys() != schema.keys():
        raise ValueError("Expected " + str(list(schema)))
    for field, spec in schema.items():
        expected = (int, float) if spec["type"] == "number" else (str,)
        if spec["type"] == "integer":
            expected = (int,)
        if type(args[field]) not in expected:
            raise ValueError("Invalid " + field)
    if name == "context":
        return project.context()
    if name == "audit":
        return assets.audit()
    folder = project.local(args["take"])
    for filename in keep.STANDARD + ("receipt.json", "take.mp4", "mix.wav"):
        if (folder / filename).is_symlink():
            raise ValueError("Linked evidence is unsupported")
    if name == "gate":
        return production.gate(folder)
    path, meta, rows = keep.receipt(folder)
    if name == "motion":
        return production.motion(rows, args["mark"], args["start"], args["stop"])
    table = keep.tracks(rows)
    if name == "inspect":
        return dict(
            ticks=len(rows),
            frames=len(meta["frames"]),
            audio=bool(meta.get("audio")),
            channels={k: keep.changes(v) for k, v in table.items()},
        )
    probes = keep.evidence(table, args["condition"], args["limit_cm"])
    failed = [v for v in probes if "issue" in v]
    return dict(frames=len(probes), failed=len(failed), first=failed[:10])


def handle(req):
    if (
        not isinstance(req, dict)
        or req.get("jsonrpc") != "2.0"
        or not isinstance(req.get("method"), str)
    ):
        return dict(jsonrpc="2.0", id=None, error=dict(code=-32600, message="Invalid request"))
    if "id" not in req:
        return
    reply = dict(jsonrpc="2.0", id=req["id"])
    method = req["method"]
    params = req.get("params", {})
    if not isinstance(params, dict):
        return dict(reply, error=dict(code=-32602, message="Invalid params"))
    if method == "initialize":
        supported = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
        version = params.get("protocolVersion")
        result = dict(
            protocolVersion=version if version in supported else supported[0],
            capabilities={"tools": {}},
            serverInfo=dict(name="auteur", version="2.0.0-dev"),
        )
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = dict(
            tools=[
                dict(
                    name=name,
                    description=description,
                    inputSchema=dict(
                        type="object",
                        properties=fields,
                        required=list(fields),
                        additionalProperties=False,
                    ),
                )
                for name, (description, fields) in TOOLS.items()
            ]
        )
    elif method == "tools/call":
        if not isinstance(params.get("name"), str) or params["name"] not in TOOLS:
            return dict(reply, error=dict(code=-32602, message="Unknown tool"))
        try:
            content = json.dumps(call(params["name"], params.get("arguments", {})), allow_nan=False)
            result = dict(content=[dict(type="text", text=content)])
        except (ValueError, TypeError, KeyError, OSError, OverflowError, IndexError) as exc:
            result = dict(isError=True, content=[dict(type="text", text=str(exc))])
    else:
        return dict(reply, error=dict(code=-32601, message="Method not found"))
    return dict(reply, result=result)


def serve():
    for line in sys.stdin:
        try:
            reply = handle(json.loads(line))
        except json.JSONDecodeError:
            reply = dict(jsonrpc="2.0", id=None, error=dict(code=-32700, message="Invalid JSON"))
        if reply is not None:
            print(json.dumps(reply), flush=True)
