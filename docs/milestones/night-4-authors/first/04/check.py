"""Small stdio MCP client. Run with python3 -B ../check.py [log] [step:N] [film:N] status from game/."""
import sys,json,subprocess
args=sys.argv[1:]
log=[args.pop(0)] if args and args[0].endswith(".log") else []
p=subprocess.Popen(["../server"]+log,text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
def ask(method,params=None,id=None):
    msg={"jsonrpc":"2.0","method":method}
    if params is not None:msg["params"]=params
    if id is not None:msg["id"]=id
    print(json.dumps(msg),file=p.stdin,flush=True)
    if id is None:return
    line=p.stdout.readline()
    if not line:raise SystemExit("Server closed")
    ans=json.loads(line)
    if "error" in ans:raise SystemExit(ans["error"])
    return ans["result"]
try:
    ask("initialize",{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"orchard","version":"1"}},1)
    ask("notifications/initialized")
    for n,arg in enumerate(args,2):
        name,_,amount=arg.partition(":")
        fields={"ticks":int(amount)} if amount else {}
        ans=ask("tools/call",{"name":name,"arguments":fields},n)
        print(ans["content"][0]["text"],flush=True)
        if ans.get("isError"): raise SystemExit(1)
finally:
    p.stdin.close()
    p.wait()
