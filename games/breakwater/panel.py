"""Film-plane instruments. Build lettering once with python3 -B games/breakwater/panel.py."""
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'rift'))
from displays import text,rect

BG='08121b'
LIGHT='f3ede1'
PUNCH='ffac39'
SAFE='93e9db'
ALARM='ff5b37'
SIZE=1024


def labels():
    yield 300,'title',548,130,(
        rect(0,0,6,130,PUNCH)+text(24,28,14,'NORTH QUAY    /    NIGHT SHIFT       01',PUNCH,2)+
        text(21,92,67,'BREAKWATER',LIGHT,-2)+
        text(25,118,14,'GANTRY 04      /      3 600 KG      /      STORM WARNING',LIGHT,2))
    yield 301,'brief',548,106,(
        text(24,28,18,'Bring down 14 blocks from the top four rows.',LIGHT)+
        text(24,54,18,'Keep debris away from the red relay on the right.',LIGHT)+
        text(24,88,17,'ENTER    /    START SHIFT',PUNCH,2))
    yield 302,'keys',832,40,text(416,26,16,'A  D    DRIVE        W  S    DEPTH        SPACE    BRAKE      C    VIEW      R    RESET      ESC    QUIT',LIGHT,1,anchor='middle')
    for num,label,info,ink in [
        (1,'QUAY CLEAR','Relay online. The repair crew can move in.',SAFE),
        (2,'POWER LOST','Debris moved the relay. Brake earlier.',ALARM),
        (3,'SHIFT ENDED','The upper floors are still standing.',PUNCH)]:
        yield 302+num,'end'+str(num),496,91,rect(0,0,6,91,ink)+text(23,43,34,label,ink,1)+text(24,72,18,info,LIGHT)
    yield 306,'restart',496,39,text(248,25,15,'R    /    RETRY             ENTER    /    FILE REPORT',LIGHT,1,anchor='middle')
    yield 307,'done',496,39,text(248,25,15,'REPORT FILED             ESC    /    EXIT',LIGHT,1,anchor='middle')
    yield 308,'target',274,67,(text(16,25,15,'UPPER BLOCKS',PUNCH,1)+text(236,25,16,'14',LIGHT)+
                            ''.join(rect(16+i*17,39,14,12,'2c3b48') for i in range(14)))
    yield 309,'time',212,67,text(17,26,15,'SHIFT',LIGHT,1)+text(148,26,15,'30 S',PUNCH)+rect(17,40,178,9,'35424a')
    yield 310,'danger',206,38,rect(0,0,4,38,ALARM)+text(19,24,14,'LIVE RELAY',LIGHT,1)+text(135,24,15,'  HV',ALARM)
    yield 311,'settling',245,36,text(122,24,15,'HOLD CLEAR   /   2.5 S',SAFE,1,anchor='middle')
    yield 312,'goal',14,12,rect(0,0,14,12,SAFE)
    yield 313,'cursor',8,17,rect(0,0,8,17,PUNCH)


def build(emit=None):
    x=y=row=0
    pieces=[rect(0,0,SIZE,SIZE,BG)]
    for i,name,w,h,body in labels():
        if x+w+10>SIZE:
            x,y,row=0,y+row+9,0
        x+=4
        yy=y+4
        assert yy+h<SIZE
        pieces.append(f'<g transform="translate({x} {yy})">{body}</g>')
        if emit:
            emit(i,name,w,h,(x+.1)/SIZE,(yy+.1)/SIZE,(x+w-.1)/SIZE,(yy+h-.1)/SIZE)
        x+=w+4
        row=max(row,h)
    return ''.join(pieces)


if __name__=='__main__':
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}">'+build()+'</svg>'
    subprocess.run(['rsvg-convert','--zoom','2','-o',HERE/'screens.png'],input=svg.encode(),check=True)
