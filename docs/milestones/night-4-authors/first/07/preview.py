import json,sys,subprocess
log,*commands=sys.argv[1:]
proc=subprocess.Popen(['../server']+([log] if log!='_' else []),cwd='game',stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
def request(method,params=None,ident=None):
    msg={'jsonrpc':'2.0','method':method}
    if params is not None:msg['params']=params
    if ident is not None:msg['id']=ident
    print(json.dumps(msg),file=proc.stdin,flush=True)
    if ident is None:return
    while line:=proc.stdout.readline():
        ans=json.loads(line)
        if ans.get('id')==ident:
            if 'error' in ans:raise ValueError(ans)
            return ans['result']
    raise RuntimeError('No MCP response')
try:
    request('initialize',{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'author','version':'1'}},1)
    request('notifications/initialized')
    for num,command in enumerate(commands,2):
        name,_,size=command.partition('=')
        output=request('tools/call',{'name':name,'arguments':{('id' if name=='body' else 'ticks'):int(size)} if size else {}},num)
        print(output['content'][0]['text'],flush=True)
        if output.get('isError'): break
finally:
    proc.stdin.close()
    proc.wait()
