"""Small stdio MCP client. Start from the game directory."""
import json,sys,subprocess
from pathlib import Path
log=sys.argv[1]
with subprocess.Popen(["../server"]+([] if log=="-" else [log]),stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
    def rpc(method,params=None,id=None):
        d={"jsonrpc":"2.0","method":method}
        if params is not None:d.update(params=params)
        if id is not None:d.update(id=id)
        print(json.dumps(d),file=p.stdin,flush=True)
        if id is None:return
        line=p.stdout.readline()
        if not line:raise SystemExit("Server closed")
        obj=json.loads(line)
        if obj["id"]!=id or "error" in obj:raise SystemExit(obj)
        return obj["result"]
    rpc("initialize",dict(protocolVersion="2025-06-18",capabilities={},clientInfo={"name":"author","version":"1"}),1)
    rpc("notifications/initialized")
    for n, command in enumerate(sys.argv[2:],2):
        method,_,value=command.partition(":")
        args={} if not value else {"id" if method=="body" else "ticks":int(value)}
        out=rpc("tools/call",dict(name=method,arguments=args),n)
        print(command,out["content"][0]["text"].strip(),flush=True)
        if out.get('isError'):break
    p.stdin.close()
