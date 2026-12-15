"""Generate opaque cockpit instruments as individual faces on a shared atlas."""
from pathlib import Path
import subprocess
from html import escape

WIDTH, HEIGHT = 1280, 1440
DARK, PALE, ORANGE, ICE = '080e14','f7f6ec','ff6325','79ebf8'


def text(x,y,size,label,ink=PALE,spacing=0,face='Liberation Sans',anchor='start'):
    return (f'<text x="{x}" y="{y}" font-family="{face}" font-weight="bold" xml:space="preserve" '
            f'font-size="{size}" letter-spacing="{spacing}" text-anchor="{anchor}" '
            f'fill="#{ink}">{escape(label)}</text>')


def rect(x,y,w,h,ink):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#{ink}"/>'


def artwork():
    yield 'title',546,133,(
        rect(0,0,6,133,ORANGE)+text(24,28,14,'SAR     /     07                        BLACK TIDE',ORANGE,3)+
        text(21,101,70,'RIFT COURIER',PALE,-2)+
        ''.join(f'<path fill="#{ORANGE}" d="M{x} 112h12l-4 9h-12z"/>' for x in range(25,118,17))+
        rect(135,116,384,1,'889299'))
    yield 'start',546,77,(text(23,29,18,'Two distress calls. One empty seat. 75 seconds.')+
        text(23,59,16,'ENTER    /    BEGIN EXTRACTION',ORANGE,2))
    yield 'guide',830,43,text(415,27,16,'A D   STRAFE       W S   CLIMB / DIVE       SPACE   BOOST       X   BRAKE       R   RETRY',PALE,0,anchor='middle')
    for i,(tag,line) in enumerate([
        ('CONTROL','Blast front inbound. Use short bursts of boost.'),
        ('CONTROL','Stay clear of pylons. Fly over or under pipes.'),
        ('PUMPS','My override buys you seven more seconds.'),
        ('MED BAY','I can patch your hull. I see you from here.'),
        ('CHOOSE ONE','LOW LEFT    Pumps +7s           HIGH RIGHT    Medic +1 hull'),
        ('PUMPS','Override sent. Med bay is still calling.'),
        ('MED BAY','Hull patched. We lost contact with pumps.'),
        ('CONTROL','Clear the last crossing. Push it all the way.'),
        ('WARNING','Hull breached. Correct course.'),
        ('THERMAL TRIP','Thrust locked. Brake to vent heat faster.'),
        ('CONTROL','Fly through a blue collar to collect a survivor.'),
        ('DEBRIEF','Operator extracted. No signal from med bay.'),
        ('DEBRIEF','Medic extracted. No signal from pumps.'),
        ('SIGNAL LOST','Hull failure. Both seats lost.'),
        ('SIGNAL LOST','Both collars missed. No recovery possible.'),
        ('SIGNAL LOST','Blast front overtook the courier.')
    ]):
        colour=ORANGE if i in (0,1,4,8,9,10) or i>=13 else ICE
        yield 'radio'+str(i),750,46,(rect(0,0,5,46,colour)+text(19,29,15,tag,colour,1)+
                                     text(176,29,18,line))
    yield 'again',494,44,text(247,28,16,'R    /    RETRY                     ENTER    /    FILE REPORT',PALE,1,anchor='middle')
    yield 'closed',494,44,text(247,28,16,'REPORT FILED                     ESC    /    CLOSE',PALE,1,anchor='middle')
    yield 'dash',235,60,(text(13,25,15,'HULL',PALE,1)+text(13,49,15,'HEAT',PALE,1)+rect(72,14,146,11,'293544')+rect(72,38,146,11,'293544'))
    for i,(name,ink) in enumerate([('armour',ICE),('thermal',ORANGE)]):
        yield name,11,11,rect(0,0,11,11,ink)
    yield 'clock',208,60,(text(13,24,15,'BLAST',ORANGE,1)+text(13,47,15,'EXIT',PALE,1)+
                           text(183,24,15,'S',PALE)+text(183,47,15,'M',PALE))
    for i in range(10):
        yield 'digit'+str(i),16,22,text(8,18,21,str(i),PALE,0,'Liberation Mono','middle')


def build(art,place):
    x=y=row=0
    pieces=[rect(0,0,WIDTH,HEIGHT,DARK)]
    for i,(name,width,height,svg) in enumerate(artwork()):
        if x+width+12>WIDTH:
            x,y,row=0,y+row+8,0
        assert y+height+6<HEIGHT, (name,y)
        x+=5
        yy=y+3
        pieces.append(f'<g transform="translate({x} {yy})">{svg}</g>')
        m=art.Mesh('instruments')
        u,v=(x+.1)/WIDTH,(yy+.1)/HEIGHT
        s,t=(x+width-.1)/WIDTH,(yy+height-.1)/HEIGHT
        if name in ('armour','thermal'):
            width,height=(46,11) if name=='armour' else (11,11)
        # One 1280 x 720 reference frame at 2.2 metres from the eye.
        k=2.2*1.0190509/1440
        a,b=width*k,height*k
        m.face([(-a,-b,0),(a,-b,0),(a,b,0),(-a,b,0)],
               uv=[(u,t),(s,t),(s,v),(u,v)],normals=[(.4,.8,.447214)]*4)
        m.export(name,'Cockpit instrument '+name)
        if name.startswith('digit'):
            for j in range(6):
                place(600+10*j+int(name[-1]),name,0,-12,0)
        elif name=='armour' or name=='thermal':
            for j in range(3 if name=='armour' else 12):
                place((530 if name=='armour' else 540)+j,name,0,-12,0)
        else:
            place(500+i,name,0,-12,0)
        x+=width+4
        row=max(row,height)
    return ''.join(pieces)


if __name__=='__main__':
    # Run only when the text changes. A normal project build uses the checked-in sheet.
    class Dry:
        def face(self,*args,**kwargs): pass
        def export(self,*args): pass
    class Atlas:
        Mesh = staticmethod(lambda name: Dry())
        MODELS = Path(__file__).parent/'art'
    path=Atlas.MODELS/'instruments.png'
    path.touch()
    svg=(f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}">'+
         build(Atlas,lambda *args:None)+'</svg>')
    subprocess.run(['rsvg-convert','--zoom','1.5','-o',path],input=svg.encode(),check=True)
