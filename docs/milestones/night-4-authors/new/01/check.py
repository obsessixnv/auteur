"""Run the room's MCP server from game/ with an optional input recording."""
from pathlib import Path
import json
import subprocess
import sys
process = subprocess.Popen(["../server"]+([sys.argv[1]] if sys.argv[1] != "-" else []),
                           cwd="game", text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
def send(method, params=None, index=None):
    line = dict(jsonrpc="2.0",method=method)
    if params is not None:
        line["params"]=params
    if index is not None:
        line["id"]=index
    print(json.dumps(line),file=process.stdin,flush=True)
    if index is not None:
        reply=process.stdout.readline()
        if not reply:
            raise RuntimeError("Server closed")
        item=json.loads(reply)
        assert item["id"] == index and "result" in item,item
        return item["result"]
try:
    send("initialize",dict(protocolVersion="2025-06-18",capabilities={},clientInfo=dict(name="author",version="1")),1)
    send("notifications/initialized")
    for i,arg in enumerate(sys.argv[2:], 2):
        method,_,number=arg.partition("=")
        args = {("id" if method=="body" else "ticks"):int(number)} if number else {}
        result=send("tools/call",dict(name=method,arguments=args),i)
        print(result["content"][0]["text"],flush=True)
        if result.get("isError"):
            raise RuntimeError("call failed")
finally:
    process.stdin.close()
    process.wait()
