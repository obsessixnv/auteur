"""Cold MCP playthrough. Run with python3 -B probe.py win.log 1 601."""
import json,subprocess,sys
def play(log,frames):
    p=subprocess.Popen(['../server',log],cwd='game',stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    index=0
    def rpc(method,params=None):
        nonlocal index
        index+=1
        data=dict(jsonrpc='2.0',method=method,params=params or {})
        if method!='notifications/initialized':data['id']=index
        print(json.dumps(data), file=p.stdin, flush=True)
        if 'id' not in data: return
        response=p.stdout.readline()
        if not response: raise RuntimeError('No MCP response')
        reply=json.loads(response)
        assert reply['id']==index, reply
        if 'error' in reply: raise ValueError(reply['error'])
        return reply['result']
    def call(name,n=None):
        r=rpc('tools/call',dict(name=name,arguments={} if n is None else dict(ticks=n)))
        print(r['content'][0]['text'],flush=True)
        if r.get('isError'): raise ValueError('MCP tool failed')
    try:
        rpc('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='author',version='1')))
        rpc('notifications/initialized')
        print([t['name'] for t in rpc('tools/list')['tools']])
        call('status')
        tick=0
        for end in frames:
            if end>tick+1:call('step',end-tick-1)
            call('film',1)
            tick=end
            call('status')
        call('step',60)
        call('status')
    finally:
        p.stdin.close()
        result=p.wait()
        print('Exit',result)
        assert result==0
if __name__=='__main__':play(sys.argv[1],list(map(int,sys.argv[2:])))
