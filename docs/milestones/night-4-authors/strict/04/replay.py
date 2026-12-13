"""Small line-oriented MCP client. Arguments are a log and absolute film ticks."""
from pathlib import Path
import subprocess,sys,json
log=sys.argv[1]
times=[int(x) for x in sys.argv[2:]]
p=subprocess.Popen(['../server',log],cwd='game',stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
seq=0
def send(op,params=None,notify=False):
    global seq
    msg=dict(jsonrpc='2.0',method=op)
    if params is not None: msg['params']=params
    if not notify:
        seq+=1
        msg['id']=seq
    p.stdin.write(json.dumps(msg)+'\n')
    p.stdin.flush()
    if notify: return
    reply=p.stdout.readline()
    if not reply: raise RuntimeError('No MCP response')
    r=json.loads(reply)
    if r.get('id')!=seq or 'error' in r: raise RuntimeError(r)
    return r['result']
def call(name,**args):
    r=send('tools/call',dict(name=name,arguments=args))
    print(r['content'][0]['text'],flush=True)
    if r.get('isError'): raise RuntimeError('MCP tool failure')
try:
    print(send('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='airshow',version='1')))['serverInfo'])
    send('notifications/initialized',notify=True)
    print([x['name'] for x in send('tools/list',{})['tools']])
    call('status')
    pos=0
    for target in times:
        if target>pos+1: call('step',ticks=target-pos-1)
        if target<0:
            call('step',ticks=-target-pos)
            pos=-target
        else:
            call('film',ticks=1)
            pos=target
        call('status')
finally:
    p.stdin.close()
    code=p.wait()
    print('MCP exit',code)
    if code: sys.exit(code)
