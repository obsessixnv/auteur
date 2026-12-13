"""Run inside game with python3 -B ../check.py win.log or lose.log."""
import json
import subprocess
import sys
import tempfile

def test(recording,frames):
    with tempfile.TemporaryFile(dir='.',mode='w+t') as errors:
        server=subprocess.Popen(['../server',recording],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=errors,text=True)
        request=0
        def call(method,params=None,notice=False):
            nonlocal request
            msg={'jsonrpc':'2.0','method':method}
            if params is not None: msg['params']=params
            if not notice:
                request+=1
                msg['id']=request
            server.stdin.write(json.dumps(msg)+'\n')
            server.stdin.flush()
            if notice: return
            line=server.stdout.readline()
            if not line: raise IOError('The service closed the connection.')
            response=json.loads(line)
            if response.get('id')!=request or 'error' in response: raise ValueError(response)
            return response['result']
        def use(name,**args):
            reply=call('tools/call',{'name':name,'arguments':args})
            out=reply['content'][0]['text']
            print(out,flush=True)
            if reply.get('isError'): raise ValueError('tool error')
        try:
            call('initialize',{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'press','version':'1'}})
            call('notifications/initialized',notice=True)
            print([t['name'] for t in call('tools/list',{})['tools']])
            use('status')
            last=0
            for tick in frames:
                if isinstance(tick,str) and tick.startswith('film'):
                    amount=int(tick[4:])
                    use('film',ticks=amount)
                    use('status')
                    last+=amount
                    continue
                if tick<0:
                    use('step',ticks=-tick-last)
                    use('status')
                    last=-tick
                    continue
                if tick>last+1: use('step',ticks=tick-last-1)
                use('film',ticks=1)
                if tick==1 or tick==frames[-1] or tick in [140,321,502]: use('status')
                last=tick
        finally:
            server.stdin.close()
            print('Exit',server.wait(timeout=45))
            errors.seek(0)
            print(errors.read())
if __name__=='__main__':
    test(sys.argv[1],[x if x.startswith('film') else int(x) for x in sys.argv[2:]] or [1,77,160,197,341,378,502,503,525])
