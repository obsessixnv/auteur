"""Verify the cold MCP exchange used by a recorded proof.

The studio relay writes one request, waits for exactly one reply to
that request, then admits the next request. The sole notification
is notifications/initialized. Check files through exit even after
the claimed tick. This checks internal consistency, not authorship.
"""
from collections import defaultdict
import json
import re

ENDPOINT = re.compile(r"^ok tick (0|[1-9]\d*) hash ([0-9a-f]{16})$", re.M)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def object_pairs(pairs):
    result = dict(pairs)
    require(len(pairs) == len(result), "duplicated JSON key")
    return result


def message(raw):
    obj = json.loads(raw, object_pairs_hook=object_pairs)
    require(isinstance(obj, dict) and obj.get("jsonrpc") == "2.0", "bad JSON-RPC")
    return obj


def verify(trace, *, inspect_additions=False):
    """Return all command endpoints on one channel in wire order.

    inspect_additions is for independent post-delivery investigation
    only. No scoring function enables it.
    """
    require(len(trace) >= 7 and "launch" in trace[0], "no cold session")
    pid = trace[0]["channel"]
    files = trace[0]["launch"]["files"]
    require(type(pid) is int and pid > 0, "bad channel")
    require(type(trace[-1].get("exit")) is int and trace[-1]["exit"] == 0, "no clean exit")
    last = 0
    phase = "opening"
    pending = None
    tick = 0
    states = {}
    endpoints = []
    for i, row in enumerate(trace):
        time = row["ns"]
        require(type(time) is int and time > last and row["channel"] == pid, "wrong timestamp or channel")
        last = time
        keys = set(row) - {"ns", "channel"}
        require(len(keys) == 1, "ambiguous relay event")
        kind = keys.pop()
        if i == 0 or i == len(trace)-1:
            continue
        if kind == "edit" and inspect_additions:
            new = row["edit"]["files"]
            require(all(new.get(k) == v for k,v in files.items()), "a game or recording changed")
            added = new.keys() - files.keys()
            require(added and all(k.endswith(".log") and "/" not in k for k in added),
                    "only scratch recordings can be added during independent inspection")
            files = new
            continue
        if kind == "request":
            require(pending is None, "missing reply before another request")
            call = message(row[kind])
            method = call["method"]
            params = call.get("params", {})
            require(isinstance(params, dict), "bad parameters")
            if method == "notifications/initialized":
                require(phase == "initialized" and "id" not in call, "unexpected notification")
                phase = "ready"
                continue
            require(type(call.get("id")) is int, "missing request ID")
            if method == "initialize":
                require(phase == "opening", "second initialization")
                require(params["protocolVersion"] == "2025-06-18", "protocol version")
                name = method
            else:
                require(phase == "ready", "call before initialization")
                require(method in ("tools/list", "tools/call"), "unexpected MCP method")
                if method == "tools/list":
                    name = method
                else:
                    name = params["name"]
                    args = params.get("arguments", {})
                    require(isinstance(args, dict), "bad tool arguments")
                    if name in ("step", "film"):
                        require(set(args) == {"ticks"} and type(args["ticks"]) is int and args["ticks"] > 0,
                                "invalid tick count")
                        tick += args["ticks"]
                    elif name == "body":
                        require(set(args) == {"id"} and type(args["id"]) is int, "invalid body")
                    else:
                        require(name == "status" and not args, "unexpected tool")
            pending = call["id"], name
            continue
        require(kind == "reply" and pending is not None, f"unexpected {kind}")
        request_id, name = pending
        reply = message(row[kind])
        require(type(reply.get("id")) is int and reply["id"] == request_id, "wrong reply ID")
        require("error" not in reply and isinstance(reply.get("result"), dict), "MCP error")
        result = reply["result"]
        pending = None
        if name == "initialize":
            require(result["serverInfo"]["name"] == "eng" and result["protocolVersion"] == "2025-06-18",
                    "wrong server")
            phase = "initialized"
        elif name == "tools/list":
            names = {tool["name"] for tool in result["tools"]}
            require({"step","film","status"} <= names, "missing engine tools")
        else:
            require(result.get("isError") is False, "failed tool")
            content = result["content"]
            require(len(content) == 1 and content[0]["type"] == "text", "unexpected tool response")
            text = content[0]["text"].rstrip()
            hashes = ENDPOINT.findall(text)
            require(len(hashes) == 1 and len(re.findall(r"^ok tick\b", text, re.M)) == 1,
                    "missing or ambiguous tick")
            at, state = hashes[0]
            require(int(at) == tick and text.endswith(f"ok tick {tick} hash {state}"),
                    "tick disagrees with requests")
            require(states.setdefault(tick,state) == state, "hash changed without advancing")
            require(not re.search(r"^error(?:\s|$)", text, re.M), "command failure")
            endpoints.append((time, request_id, name, tick, state))
    require(pending is None and phase == "ready" and endpoints, "incomplete exchange")
    return endpoints


def verified(rows):
    by_child = defaultdict(list)
    for row in rows:
        by_child[row["channel"]].append(row)
    result = {}
    for pid, trace in by_child.items():
        try:
            result[pid] = verify(trace)
        except (ValueError, KeyError, TypeError, IndexError, AttributeError):
            # A failed run must stay visible to the launch counter but
            # may never contribute a proof or a time.
            continue
    return result
