"""Issue a sequence of MCP requests to a fresh server in game/."""
import sys, subprocess, json

recording, *requests = sys.argv[1:]
proc = subprocess.Popen(['../server'] + ([] if recording=='-' else [recording]), cwd='game', stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
def rpc(i, method, params):
    msg = {'jsonrpc':'2.0','method':method,'params':params}
    if i: msg['id']=i
    print(json.dumps(msg), file=proc.stdin, flush=True)
    if i:
        data=proc.stdout.readline()
        if not data: raise SystemExit('MCP server closed stdout')
        body=json.loads(data)
        if 'error' in body: raise SystemExit(body['error'])
        return body['result']
rpc(1,'initialize',{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'drydock','version':'1'}})
rpc(0,'notifications/initialized',{})
for i, command in enumerate(requests,2):
    tool, _, arg = command.partition('=')
    data = rpc(i,'tools/call',{'name':tool,'arguments':({('id' if tool=='body' else 'ticks'):int(arg)} if arg else {})})
    print(data['content'][0]['text'],flush=True)
    if data.get('isError'): break
proc.stdin.close()
proc.wait()
