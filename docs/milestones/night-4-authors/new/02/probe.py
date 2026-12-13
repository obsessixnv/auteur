"""Small line-at-a-time client for the room's game server."""
import json, subprocess, sys
from pathlib import Path

def send(proc, method, params, req_id=None):
    msg = dict(jsonrpc="2.0", method=method, params=params)
    if req_id is not None:
        msg["id"]=req_id
    print(json.dumps(msg), file=proc.stdin, flush=True)
    if req_id is not None:
        raw = proc.stdout.readline()
        if not raw:
            raise SystemExit("Game server closed")
        reply = json.loads(raw)
        assert reply["id"] == req_id, reply
        if "error" in reply:
            raise SystemExit(reply["error"])
        return reply["result"]

def session(recording, commands):
    with subprocess.Popen(["../server"]+([recording] if recording != "-" else []), stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=Path(__file__).parent / "game") as proc:
        send(proc, "initialize",dict(protocolVersion="2025-06-18",capabilities={},clientInfo={"name":"draw","version":"1"}),1)
        send(proc,"notifications/initialized",{})
        for idx,cmd in enumerate(commands,2):
            name, *value=cmd.split(':')
            args={}
            if value: args["id" if name == "body" else "ticks"]=int(value[0])
            res=send(proc,"tools/call",dict(name=name,arguments=args),idx)
            print(res["content"][0]["text"],flush=True)
            if res.get("isError"): raise SystemExit(1)
        proc.stdin.close()
        proc.wait()

if __name__ == "__main__":
    session(sys.argv[1],sys.argv[2:])
