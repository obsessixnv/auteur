"""Small stdio MCP client.  Run from the game directory."""
import sys, subprocess, json

recording, *instructions = sys.argv[1:]
with subprocess.Popen(["../server"]+([recording] if recording != "-" else []),
                      text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as process:
    def request(method, params=None, seq=None):
        rpc={"jsonrpc":"2.0","method":method}
        if seq is not None: rpc["id"]=seq
        if params is not None: rpc["params"]=params
        process.stdin.write(json.dumps(rpc)+"\n")
        process.stdin.flush()
        if seq is None: return
        answer=process.stdout.readline()
        if not answer: raise SystemExit('MCP closed')
        reply=json.loads(answer)
        if "error" in reply: raise SystemExit(reply["error"])
        assert reply["id"]==seq
        return reply["result"]
    request("initialize",{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"garden","version":"1"}},1)
    request("notifications/initialized")
    for n,item in enumerate(instructions,2):
        method,_,arg=item.partition(":")
        fields={("id" if method=="body" else "ticks"):int(arg)} if arg else {}
        result=request("tools/call",{"name":method,"arguments":fields},n)
        print(result["content"][0]["text"],flush=True)
        if result.get("isError"): raise SystemExit(1)
    process.stdin.close()
