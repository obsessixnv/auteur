"""Issue MCP requests in sequence, with film stops at absolute ticks."""
import subprocess,json,sys
def run(log,stops):
    proc=subprocess.Popen(['../server',log],cwd='game',stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    seq=0
    def msg(method,params=None,notify=False):
        nonlocal seq
        packet=dict(jsonrpc='2.0',method=method)
        if params is not None:packet['params']=params
        if not notify:seq+=1;packet['id']=seq
        print(json.dumps(packet),file=proc.stdin,flush=True)
        if notify:return
        line=proc.stdout.readline()
        if not line:raise RuntimeError('closed')
        o=json.loads(line)
        assert o['id']==seq,o
        return o['result']
    def call(name,**args):
        o=msg('tools/call',dict(name=name,arguments=args))
        print(o['content'][0]['text'],flush=True)
        if o.get('isError'):raise RuntimeError(name)
    try:
        print(msg('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='tower',version='1'))))
        msg('notifications/initialized',notify=True)
        print([t['name'] for t in msg('tools/list',{})['tools']])
        call('status')
        tick=0
        for target in stops:
            picture=not str(target).startswith('-')
            target=abs(int(target))
            if target>tick+1:call('step',ticks=target-tick-1)
            call('film' if picture else 'step',ticks=1)
            call('status')
            tick=target
    finally:
        proc.stdin.close()
        print('server exit',proc.wait())
if __name__=='__main__':run(sys.argv[1],sys.argv[2:])
