"""Small line-at-a-time stdio client. Run from game/."""
import sys,json,subprocess
args=sys.argv[1:]
server=['../server']
if args[0].endswith('.log'):server.append(args.pop(0))
p=subprocess.Popen(server,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
def send(rid,name,params=None):
    line={'jsonrpc':'2.0','method':name}
    if rid:line['id']=rid
    if params is not None:line['params']=params
    print(json.dumps(line),file=p.stdin,flush=True)
    if rid:
        answer=p.stdout.readline()
        if not answer:raise SystemExit(p.wait())
        data=json.loads(answer)
        if 'error' in data: raise ValueError(data['error'])
        assert data['id']==rid
        return data['result']
try:
    send(1,'initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='author',version='1')))
    send(None,'notifications/initialized')
    for rid,s in enumerate(args,2):
        bits=s.split('=')
        opts={}
        if len(bits)>1:opts['id' if bits[0]=='body' else 'ticks']=int(bits[1])
        result=send(rid,'tools/call',{'name':bits[0],'arguments':opts})
        print(result['content'][0]['text'],flush=True)
        if result.get('isError'):break
finally:
    p.stdin.close()
    p.wait()
