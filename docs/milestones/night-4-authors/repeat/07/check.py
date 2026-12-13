import sys,json,subprocess
log,*commands=sys.argv[1:]
proc=subprocess.Popen(["../server"]+([log] if log!="-" else []), cwd="game", text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
def ask(method,params=None,id=None):
    req={"jsonrpc":"2.0","method":method}
    if params is not None:req["params"]=params
    if id is not None:req["id"]=id
    print(json.dumps(req),file=proc.stdin,flush=True)
    if id is None:return
    while True:
        reply=proc.stdout.readline()
        if not reply:raise SystemExit("Server stopped")
        obj=json.loads(reply)
        if obj.get("id")==id:
            if "error" in obj:raise SystemExit(str(obj["error"]))
            return obj["result"]
ask('initialize',dict(protocolVersion="2025-06-18",capabilities={},clientInfo=dict(name="dash",version="1")),1)
ask("notifications/initialized")
for i,command in enumerate(commands,2):
    name,_,argument=command.partition(":")
    if name=="list":
        print(ask("tools/list",{},i)); continue
    args={("id" if name=="body" else "ticks"):int(argument)} if argument else {}
    result=ask("tools/call",{"name":name,"arguments":args},i)
    for item in result["content"]:
        if item["type"]=="text":print(item["text"])
    if result.get("isError"):break
proc.stdin.close()
proc.wait()
