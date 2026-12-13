from pathlib import Path
tune='AFSDDS'
keys=dict(zip('ASDF',('ruby','amber','jade','iris')))
def play(log,phrases):
    lines=['# Space starts the melody','60 1 +start','65 1 -start']
    tick=60
    for i,phrase in enumerate(phrases):
        length=i+2 if log=='win' else min(i+2,3)
        watch=tick+25+(64 if i else 0)
        repeat=watch+length*48
        tick=repeat+30
        print(log,'watch',watch,'repeat',repeat,'echo',phrase)
        lines.append(f'# Listen from {watch}, repeat after {repeat}')
        for k,key in enumerate(phrase):
            if k:tick+=24
            lines.append(f'{tick} 1 +{keys[key]}')
            lines.append(f'{tick+5} 1 -{keys[key]}')
    Path(log+'.log').write_text('\n'.join(lines)+'\n')
    print(log,'last tick',tick,'step',tick+60)
play('win',[tune[:n] for n in range(2,7)])
play('lose',['AF','AS','AFD'])
