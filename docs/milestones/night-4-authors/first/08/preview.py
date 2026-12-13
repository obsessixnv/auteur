"""Talk to the room's stdio server from game/."""
import sys
import json
from subprocess import Popen, PIPE
args=iter(sys.argv[1:])
log=next(args)
with Popen(['../server']+([log] if log!='-' else []),stdin=PIPE,stdout=PIPE,text=True) as proc:
    def rpc(method,params,id=None):
        msg={'jsonrpc':'2.0','method':method,'params':params}
        if id is not None:msg['id']=id
        print(json.dumps(msg),file=proc.stdin,flush=True)
        if id is None:return
        raw=proc.stdout.readline()
        if not raw: raise SystemExit('MCP closed')
        reply=json.loads(raw)
        if 'error' in reply: raise RuntimeError(reply['error'])
        assert reply['id']==id
        return reply['result']
    rpc('initialize',{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'planter','version':'1'}},1)
    rpc('notifications/initialized',{})
    for i,op in enumerate(args,2):
        data={'ticks':int(next(args))} if op in ['step','film'] else {}
        out=rpc('tools/call',{'name':op,'arguments':data},i)
        print(out['content'][0]['text'],flush=True)
        if out.get('isError'): break
    proc.stdin.close()
