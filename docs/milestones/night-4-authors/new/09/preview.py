import json
from subprocess import Popen, PIPE
from sys import argv
args=argv[1:]
log=[args.pop(0)] if args and args[0].endswith(".log") else []
with Popen(["../server"]+log,cwd='game',stdin=PIPE,stdout=PIPE,text=True) as server:
    def rpc(method,params,id=None):
        msg={"jsonrpc":"2.0","method":method,"params":params}
        if id is not None: msg["id"]=id
        print(json.dumps(msg),file=server.stdin,flush=True)
        if id is None: return
        line=server.stdout.readline()
        if not line: raise SystemExit("Server stopped")
        r=json.loads(line)
        if r.get("id")!=id or not "result" in r: raise SystemExit(r)
        return r["result"]
    rpc('initialize',{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"author","version":"1"}},1)
    rpc('notifications/initialized',{})
    for i,op in enumerate(args,2):
        name,_,n=op.partition("=")
        result=rpc("tools/call",{"name": name, "arguments": {("ticks" if name!="body" else "id"):int(n)} if n else {}},i)
        print(result['content'][0]['text'])
        if result.get("isError"): break
    server.stdin.close()
