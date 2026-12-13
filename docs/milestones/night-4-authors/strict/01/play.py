"""One cold local stdio MCP session. Film ticks are absolute, in ascending order."""
import json, subprocess, sys
p=subprocess.Popen(["../server",sys.argv[1]],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
count=0
def rpc(method,params=None):
    global count
    count+=1
    req=dict(jsonrpc="2.0",method=method)
    if params is not None:req.update(id=count,params=params)
    p.stdin.write(json.dumps(req)+"\n")
    p.stdin.flush()
    if params is None:return
    data=p.stdout.readline()
    assert data, 'service closed'
    reply=json.loads(data)
    assert reply.get("id")==count and 'result' in reply, reply
    return reply['result']
def call(name,**args):
    res=rpc("tools/call",dict(name=name,arguments=args))
    print(res['content'][0]['text'],flush=True)
    if res.get('isError'):raise RuntimeError('failed '+name)
try:
    rpc('initialize',dict(protocolVersion="2025-06-18",capabilities={},clientInfo={"name":"bellweather","version":"1"}))
    rpc('notifications/initialized')
    print("MCP tools:",[item['name'] for item in rpc('tools/list',{})['tools']])
    call("status")
    current=0
    for target in map(int,sys.argv[2:]):
        if target-current>1:call("step",ticks=target-current-1)
        call("film",ticks=1)
        call("status")
        current=target
finally:
    p.stdin.close()
    print('server exit',p.wait())
    assert p.returncode==0
