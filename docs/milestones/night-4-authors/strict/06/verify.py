"""Use the room's stdio MCP service. Numeric arguments are absolute frame numbers."""
import json,sys,subprocess
from pathlib import Path
assert Path.cwd().name=="game"
server=subprocess.Popen(["../server",sys.argv[1]],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
serial=0
def send(method,params=None,notice=False):
    global serial
    msg=dict(jsonrpc="2.0",method=method)
    if params is not None:msg["params"]=params
    if not notice:
        serial+=1
        msg["id"]=serial
    server.stdin.write(json.dumps(msg)+"\n")
    server.stdin.flush()
    if notice:return
    line=server.stdout.readline()
    if not line:raise SystemExit("No reply")
    reply=json.loads(line)
    assert reply["id"]==serial and "result" in reply,reply
    return reply["result"]
def call(name,**args):
    r=send("tools/call",dict(name=name,arguments=args))
    print(r["content"][0]["text"],flush=True)
    if r.get("isError"): raise SystemExit("Tool error")
try:
    print(send("initialize",dict(protocolVersion="2025-06-18",capabilities={},clientInfo=dict(name="quartet",version="1"))))
    send("notifications/initialized",notice=True)
    print([x["name"] for x in send("tools/list",{})["tools"]])
    call("status")
    tick=0
    for spec in sys.argv[2:]:
        numbers=spec.split("-")
        target=int(numbers[0])
        last=int(numbers[-1])
        if target>tick+1:call("step",ticks=target-tick-1)
        call("film",ticks=last-target+1)
        tick=last
    call("status")
finally:
    server.stdin.close()
    print("Server exit",server.wait())
