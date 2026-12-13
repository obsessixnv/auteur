"""Small stdio MCP client. Run from game/ with ../server."""
import json, subprocess, sys
def play(log, ops):
    with subprocess.Popen(["../server"]+([log] if log != "-" else []), text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as p:
        def send(method, params=None, rid=None):
            data=dict(jsonrpc="2.0",method=method)
            if params is not None: data["params"]=params
            if rid is not None: data["id"]=rid
            print(json.dumps(data),file=p.stdin,flush=True)
            if rid is not None:
                line=p.stdout.readline()
                if not line: raise SystemExit("Server closed stdout")
                reply=json.loads(line)
                if "error" in reply: raise ValueError(reply["error"])
                return reply["result"]
        send("initialize",dict(protocolVersion="2025-06-18",capabilities={},clientInfo=dict(name="author",version="1")),1)
        send("notifications/initialized")
        for i,arg in enumerate(ops,2):
            name,_,n=arg.partition('=')
            args={("id" if name=="body" else "ticks"):int(n)} if n else {}
            result=send("tools/call",dict(name=name,arguments=args),i)
            print(result['content'][0]['text'],flush=True)
            if result.get("isError"): break
        p.stdin.close()
if __name__=="__main__": play(sys.argv[1],sys.argv[2:])
