import sys,json,subprocess
from pathlib import Path
name=sys.argv[1]
server=subprocess.Popen(['../server',name+'.log'],cwd='game',stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
seq=0
def send(method,params=None,notify=False):
    global seq
    msg=dict(jsonrpc='2.0',method=method)
    if params is not None:msg['params']=params
    if not notify:
        seq+=1
        msg['id']=seq
    server.stdin.write(json.dumps(msg)+'\n')
    server.stdin.flush()
    if not notify:
        line=server.stdout.readline()
        if not line:raise SystemExit('Server ended early')
        reply=json.loads(line)
        assert reply['id']==seq,reply
        if 'error' in reply: raise ValueError(reply)
        return reply['result']
def call(name,args={}):
    result=send('tools/call',dict(name=name,arguments=args))
    msg=result['content'][0]['text']
    print(msg,flush=True)
    if result.get('isError'):raise ValueError(msg)
    return msg
try:
    print(send('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='soup',version='1'))))
    send('notifications/initialized',notify=True)
    print([x['name'] for x in send('tools/list',{})['tools']])
    call('status')
    tick=0
    for cmd in sys.argv[2:]:
        if cmd=='status':call(cmd);continue
        if cmd.startswith('m'):
            n=int(cmd[1:])
            call('film',{'ticks':n})
            tick+=n
            continue
        film=cmd.startswith('f')
        target=int(cmd[1:] if film else cmd)
        amount=target-tick-int(film)
        if amount:call('step',{'ticks':amount})
        if film:call('film',{'ticks':1})
        tick=target
    call('status')
finally:
    server.stdin.close()
    print('Server exit',server.wait())
