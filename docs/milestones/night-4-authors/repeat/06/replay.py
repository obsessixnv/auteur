"""Small line-based local MCP client. E.g. python3 -B replay.py win.log 250 status film:1"""
import sys,json,subprocess
args=sys.argv[1:]
proc=subprocess.Popen(["../server"]+([args[0]] if args[0]!='-' else []),cwd='game',stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
def send(name,params=None,i=None):
    req={"jsonrpc":"2.0","method":name}
    if params is not None: req["params"]=params
    if i: req["id"]=i
    print(json.dumps(req),file=proc.stdin,flush=True)
    if i:
        reply=proc.stdout.readline()
        if not reply: raise SystemExit("Service closed")
        res=json.loads(reply)
        if "error" in res: raise SystemExit(res["error"])
        return res["result"]
try:
    send("initialize",{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"moth","version":"1"}},1)
    send("notifications/initialized")
    for j,c in enumerate(args[1:],2):
        what,_,n=c.partition(':')
        if what.isdigit(): what,n='step',what
        arg=({"id" if what=="body" else "ticks":int(n)} if n else {})
        result=send("tools/call",{"name":what,"arguments":arg},j)
        print(result["content"][0]["text"])
        if result.get("isError"): raise SystemExit("Tool failed")
finally:
    proc.stdin.close()
    proc.wait()
