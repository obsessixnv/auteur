import json,sys,subprocess
from pathlib import Path
args = ['../server']
if sys.argv[1] != '-':
    args.append(sys.argv[1])
process = subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
def send(method,params,id=None):
    req = dict(method=method,jsonrpc="2.0",params=params)
    if id is not None: req["id"] = id
    print(json.dumps(req),file=process.stdin,flush=True)
    if id is None: return
    line = process.stdout.readline()
    if not line: raise SystemExit("Server stopped.")
    response = json.loads(line)
    if "error" in response: raise SystemExit(str(response["error"]))
    return response["result"]
send("initialize",dict(protocolVersion="2025-06-18",capabilities={},clientInfo={"name":"author","version":"1"}),1)
send("notifications/initialized",{})
for n,cmd in enumerate(sys.argv[2:],2):
    tool,_,value = cmd.partition(":")
    data = {"id" if tool=="body" else "ticks":int(value)} if value else {}
    result = send('tools/call',dict(name=tool,arguments=data),n)
    print(result["content"][0]["text"],flush=True)
    if result.get("isError"): raise SystemExit("Step failed")
process.stdin.close()
process.wait()
