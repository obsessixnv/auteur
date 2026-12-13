import json,sys,subprocess
log,*commands=sys.argv[1:]
def call(method, params=None, request=True):
    global seq
    seq+=1
    msg=dict(jsonrpc="2.0",method=method)
    if params is not None:msg['params']=params
    if request:msg['id']=seq
    p.stdin.write(json.dumps(msg)+'\n')
    p.stdin.flush()
    if request:
        raw = p.stdout.readline()
        if not raw: raise RuntimeError("no response")
        response=json.loads(raw)
        if 'error' in response: raise RuntimeError(response['error'])
        return response['result']

with subprocess.Popen(['../server']+([log] if log!='-' else []),stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
    seq=0
    call('initialize',dict(protocolVersion='2025-06-18', capabilities={}, clientInfo=dict(name='author',version='1')))
    call('notifications/initialized',request=False)
    for command in commands:
        name,_,argument=command.partition(':')
        args={} if not argument else ({'id':int(argument)} if name=='body' else {'ticks':int(argument)})
        reply=call("tools/call",dict(name=name,arguments=args))
        print(reply['content'][0]['text'])
        if reply.get('isError'): break
    p.stdin.close()
