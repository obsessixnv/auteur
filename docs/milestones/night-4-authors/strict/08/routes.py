from pathlib import Path
root=Path('game')
def play(name,orders):
    events=[]
    for start,ingredient,key,delay in orders:
        for tick,cmd in [(start,'+'+ingredient),(start+52,'-'+ingredient),(start+65,'+send'),(start+70,'-send')]:
            events.append((tick,1,cmd))
        if key:
            tap=start+65+delay
            events.extend([(tap,2,'+'+key),(tap+5,2,'-'+key)])
    text='# tick  cook  key changes\n'+''.join(f'{t} {seat} {cmd}\n' for t,seat,cmd in sorted(events))
    (root/(name+'.log')).write_text(text)
orders=[(105,'tomato','sunset',193),(239,'onion','garden',200),
        (385,'leek','sunset',208),(525,'tomato','blush',185),
        (669,'leek','garden',201),(811,'onion','blush',196)]
play('win',orders)
play('lose',orders[:4]+[(669,'leek','blush',201),orders[5],
                        (1330,'leek','garden',250)])
