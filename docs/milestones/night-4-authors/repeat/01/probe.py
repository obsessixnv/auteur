"""Call game MCP from game/, one argument per tool. No other engine access."""
import json
import sys
import subprocess
from pathlib import Path

recording, *steps = sys.argv[1:]
proc = subprocess.Popen(['../server'] + ([recording] if recording != '-' else []),
                       stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
def write(request):
    print(json.dumps(request),file=proc.stdin,flush=True)
def request(number,method,args):
    write({"jsonrpc":"2.0","id":number,"method":method,"params":args})
    line = proc.stdout.readline()
    if not line:
        raise RuntimeError(f"No response, server exit {proc.wait()}")
    packet = json.loads(line)
    assert packet["id"] == number, packet
    if "error" in packet: raise ValueError(packet['error'])
    return packet["result"]
try:
    res=request(1,'initialize',{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"lantern","version":"1"}})
    write({"jsonrpc":"2.0","method":"notifications/initialized"})
    for n,step in enumerate(steps,2):
        method, _, arg=step.partition(':')
        if method=='tools':
            print(request(n,'tools/list',{}))
            continue
        args={('id' if method=='body' else 'ticks'):int(arg)} if arg else {}
        res=request(n,'tools/call',{'name':method,'arguments':args})
        print(step, res['content'][0]['text'],flush=True)
        if res.get('isError'): break
finally:
    proc.stdin.close()
    proc.wait()
