"""Run a recording or preview from a new room server. Example: python3 -B replay.py win.log 700 status"""
import json
import subprocess
import sys
import pathlib

recording, *commands=sys.argv[1:]
args=["../server"]+([] if recording=="-" else [recording])
server=subprocess.Popen(args,cwd="game",stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
def send(method, params, n=None):
    req={"jsonrpc":"2.0","method":method,"params":params}
    if n is not None:
        req["id"]=n
    server.stdin.write(json.dumps(req)+"\n")
    server.stdin.flush()
    if n is None:
        return
    line=server.stdout.readline()
    if not line:
        raise SystemExit("Server closed")
    reply=json.loads(line)
    if "error" in reply:
        raise SystemExit(reply["error"])
    return reply["result"]
try:
    send("initialize",{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"dispatcher","version":"1"}},1)
    send("notifications/initialized",{})
    for i,command in enumerate(commands,2):
        name,_,arg=command.partition(":")
        if name.isdecimal():
            arg,name=name,"step"
        params={}
        if arg:
            params["id" if name=="body" else "ticks"]=int(arg)
        result=send("tools/call",{"name":name,"arguments":params},i)
        print(result["content"][0]["text"],flush=True)
        if result.get("isError"):
            raise SystemExit(1)
finally:
    server.stdin.close()
    server.wait()
