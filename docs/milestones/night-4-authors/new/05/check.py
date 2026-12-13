"""Small stdio MCP client for the room's server. E.g. python3 -B check.py win.log 100 status"""
import json,sys,subprocess
log,*steps=sys.argv[1:]
proc=subprocess.Popen(['../server']+([log] if log!='-' else []), cwd='game',stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
def send(n,method,params=None):
    msg={'jsonrpc':'2.0','method':method}
    if n: msg['id']=n
    if params is not None:msg['params']=params
    print(json.dumps(msg),file=proc.stdin,flush=True)
    if n:
        response=proc.stdout.readline()
        if not response: raise SystemExit('MCP ended early')
        obj=json.loads(response)
        assert obj['id']==n,obj
        if 'error' in obj:raise SystemExit(obj['error'])
        return obj['result']
try:
    send(1,'initialize',{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'pearls','version':'1'}})
    send(None,'notifications/initialized')
    for num,step in enumerate(steps,2):
        if step.isdigit():step='step:'+step
        cmd,_,val=step.partition(':')
        args={('id' if cmd=='body' else 'ticks'):int(val)} if val else {}
        result=send(num,'tools/call',{'name':cmd,'arguments':args})
        print(result['content'][0]['text'],flush=True)
        if result.get('isError'):break
finally:
    proc.stdin.close()
    proc.wait()
