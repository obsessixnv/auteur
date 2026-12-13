"""Small line-at-a-time MCP client. From the room run python3 -B replay.py win.log 1111 status."""
from subprocess import Popen, PIPE
import json
import sys
log,*commands = sys.argv[1:]
proc=Popen(['../server'] + ([log] if log != '-' else []), cwd='game',stdin=PIPE,stdout=PIPE,text=True)
def rpc(method,params=None,seq=None):
    msg={'jsonrpc':'2.0','method':method}
    if params is not None:msg['params']=params
    if seq is not None:msg['id']=seq
    proc.stdin.write(json.dumps(msg)+'\n')
    proc.stdin.flush()
    if seq is not None:
        line=proc.stdout.readline()
        if not line:raise SystemExit('MCP closed')
        resp=json.loads(line)
        if 'error' in resp:raise RuntimeError(resp['error'])
        assert resp['id']==seq
        return resp['result']
try:
    rpc('initialize',{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'desk','version':'1'}},1)
    rpc('notifications/initialized')
    for seq,cmd in enumerate(commands,2):
        name,_,n=cmd.partition('=')
        if cmd.isdigit():name,n='step',cmd
        params={('id' if name=='body' else 'ticks'):int(n)} if n else {}
        reply=rpc('tools/call',{'name':name,'arguments':params},seq)
        print(reply['content'][0]['text'],flush=True)
        if reply.get('isError'):raise SystemExit(1)
finally:
    proc.stdin.close()
    proc.wait()
