"""Small line-based stdio MCP client. Run from game/ with python3 -B ../check.py win.log 582 status."""
import sys, subprocess, json, itertools
log, *steps = sys.argv[1:]
proc = subprocess.Popen(['../server']+([] if log=='-' else [log]),stdin=subprocess.PIPE, stdout=subprocess.PIPE,text=True)
ids=itertools.count(1)
def rpc(method,params,notify=False):
    data={'jsonrpc':'2.0','method':method,'params':params}
    if not notify: data['id']=next(ids)
    print(json.dumps(data),file=proc.stdin,flush=True)
    if notify: return
    line=proc.stdout.readline()
    if not line: raise SystemExit('MCP ended')
    resp=json.loads(line)
    assert resp['id']==data['id'],resp
    if 'error' in resp: raise SystemExit(resp['error'])
    return resp['result']
try:
    rpc('initialize',{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'glasshouse','version':'1'}})
    rpc('notifications/initialized',{},True)
    for s in steps:
        call,params=('step',{'ticks':int(s)}) if s.isdigit() else ('film',{'ticks':int(s[1:])}) if s.startswith('f') else (s,{})
        r=rpc('tools/call',{'name':call,'arguments':params})
        print(r['content'][0]['text'],flush=True)
        if r.get('isError'): raise SystemExit(1)
finally:
    proc.stdin.close()
    proc.wait()
