"""Scripted author. Run at the repository root. Never decides or edits."""
import json
import os
from pathlib import Path
import subprocess

world = Path("scenes/m4_reach.world")
director = world.with_suffix(".director")
before = world.read_bytes(), director.read_bytes()
options = json.loads(Path("review/reach-options.json").read_text())
server = subprocess.Popen([os.getenv("ENG", "target/debug/eng"), "mcp", str(world)],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)


def rpc(method, params=None, number=None):
    request = dict(jsonrpc="2.0", method=method)
    if params is not None:
        request["params"] = params
    if number is not None:
        request["id"] = number
    print(json.dumps(request), file=server.stdin, flush=True)
    if number is not None:
        reply = json.loads(server.stdout.readline())
        assert reply["id"] == number and "result" in reply, reply
        return reply["result"]


def tool(number, name, arguments):
    reply = rpc("tools/call", dict(name=name, arguments=arguments), number)
    text = reply["content"][0]["text"]
    print(text)
    assert not reply.get("isError"), text
    return text.splitlines()


try:
    rpc("initialize", dict(protocolVersion="2025-06-18", capabilities={},
        clientInfo=dict(name="reach-options", version="1")), 1)
    rpc("notifications/initialized")
    start = tool(2, "judge", {"ticks": 300})
    assert any("FAIL joint_limits 20:" in s for s in start)
    result = tool(3, "queue", {"proposal": options})
    end = tool(4, "status", {})
    assert start[-1] == result[-1] == end[-1]
    queue = Path(next(s[5:] for s in result if s.startswith("file ")))
    evidence = json.loads(queue.read_text())
    assert len(evidence["options"]) == 2
    for proposal, original in zip(evidence["options"], options["options"]):
        assert proposal["name"] == original["name"]
        assert len(proposal["changes"]) == 1
        judges = proposal["result"]["judges"]
        assert len(judges) == 6 and all(v["pass"] and v["measured"] for v in judges)
    assert before == (world.read_bytes(), director.read_bytes())
    print("Both fixes filed. Same tick, hash and files. No decision requested.")
finally:
    server.stdin.close()
    assert server.wait(timeout=10) == 0
