"""Small line-based stdio client. Invoke from game/."""
import sys, subprocess, json

p=subprocess.Popen(['../server'] + ([] if sys.argv[1]=='-' else [sys.argv[1]]),stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
def rpc(i,method,params):
    q={'jsonrpc':'2.0','method':method,'params':params}
    if i: q['id']=i
    print(json.dumps(q),file=p.stdin,flush=True)
    if i:
        msg=p.stdout.readline()
        if not msg: raise SystemExit('MCP closed')
        a=json.loads(msg)
        if 'error' in a: raise SystemExit(a['error'])
        assert a['id']==i
        return a['result']
try:
    rpc(1,'initialize',{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'author','version':'1'}})
    rpc(None,'notifications/initialized',{})
    for i,op in enumerate(sys.argv[2:],2):
        name,_,n=op.partition('=')
        opts={('id' if name=='body' else 'ticks'):int(n)} if n else {}
        res=rpc(i,'tools/call',{'name':name,'arguments':opts})
        print(res['content'][0]['text'])
        if res.get('isError'): break
finally:
    p.stdin.close()
    p.wait()
