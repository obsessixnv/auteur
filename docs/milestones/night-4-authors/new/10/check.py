"""Small single-session MCP client. Run from game/ with ../check.py LOG COMMAND[TICKS] ..."""
import json,sys,subprocess
server=subprocess.Popen(['../server']+([sys.argv[1]] if sys.argv[1]!='-' else []),stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
def send(method,params=None,i=None):
    msg={'jsonrpc':'2.0','method':method}
    if params is not None:msg['params']=params
    if i is not None:msg['id']=i
    print(json.dumps(msg),file=server.stdin,flush=True)
    if i is None:return
    while True:
        response=server.stdout.readline()
        if not response: raise RuntimeError(f'Server exited {server.wait()}')
        data=json.loads(response)
        if data.get('id')==i:break
    if 'error' in data: raise RuntimeError(data['error'])
    return data['result']
try:
    init=send('initialize',{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'chime','version':'1'}},1)
    send('notifications/initialized')
    for n,query in enumerate(sys.argv[2:],2):
        method,_,amount=query.partition(':')
        result=send('tools/call',{'name':method,'arguments':{('id' if method=='body' else 'ticks'):int(amount)} if amount else {}},n)
        print(result['content'][0]['text'],flush=True)
        if result.get('isError'):break
finally:
    server.stdin.close()
    server.wait()
