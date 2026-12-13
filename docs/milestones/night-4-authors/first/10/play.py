"""Small line-based client for the author's room."""
import json, subprocess, sys
recording, *ops = sys.argv[1:]
proc = subprocess.Popen(['../server'] + ([] if recording=='-' else [recording]), stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding='utf8')
count = 0
def send(method, params=None, notify=False):
    global count
    data = {'jsonrpc':'2.0', 'method':method}
    if params is not None:
        data['params'] = params
    if not notify:
        count += 1
        data['id'] = count
    print(json.dumps(data), file=proc.stdin, flush=True)
    if notify:
        return
    line = proc.stdout.readline()
    if not line:
        sys.exit('server closed early')
    response = json.loads(line)
    assert response['id']==count
    if 'error' in response:
        sys.exit(response['error'])
    return response['result']

send('initialize', {'protocolVersion':'2025-06-18', 'capabilities':{},'clientInfo':{'name':'author','version':'1'}})
send('notifications/initialized',notify=True)
for command in ops:
    name, *args = command.split(':')
    params = {('id' if name=='body' else 'ticks'):int(args[0])} if args else {}
    result = send('tools/call', {'name': name, 'arguments':params})
    print(result['content'][0]['text'], flush=True)
    if result.get('isError'):
        break
proc.stdin.close()
sys.exit(proc.wait())
