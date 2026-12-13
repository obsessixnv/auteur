"""Small stdio MCP client. Run from game/ with an input log and commands."""
import sys, subprocess, json

p = subprocess.Popen(['../server'] + ([] if sys.argv[1] == '-' else [sys.argv[1]]),
                     text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
n=0
def rpc(method,params=None):
    global n
    n+=1
    msg=dict(jsonrpc='2.0',method=method)
    if params is not None:
        msg.update(params=params,id=n)
    p.stdin.write(json.dumps(msg)+'\n')
    p.stdin.flush()
    if params is None:
        return
    line=p.stdout.readline()
    if not line:
        raise SystemExit("Server stopped")
    data=json.loads(line)
    assert data.get('id')==n, data
    if 'error' in data:
        raise SystemExit(data['error'])
    return data['result']

try:
    rpc('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='garden',version='1')))
    rpc('notifications/initialized')
    for command in sys.argv[2:]:
        name,_,amount=command.partition(':')
        args={} if not amount else {'id' if name=='body' else 'ticks':int(amount)}
        result=rpc('tools/call',dict(name=name,arguments=args))
        print(result['content'][0]['text'],flush=True)
        if result.get('isError'): break
finally:
    p.stdin.close()
    p.wait()
