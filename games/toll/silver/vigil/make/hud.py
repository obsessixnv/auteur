"""An atlas of hand-drawn screens, cutouts, vignettes and in-play instruction strips."""
from atelier import *
from letters import metrics,lettering
from PIL import ImageFilter
from engravings import polar,rel

N=6
BRASS=(213,167,95)
GILT=(239,194,111)
CREAM=(255,238,199)
BRIGHT=(255,243,216)
INK=(18,13,16)
SILT=(126,95,59)
FOG=(235,215,186)
ICE=(148,236,255)
RUBY=(255,116,76)
TEAL=(33,103,116)
def rgba(c,a=255):return (*c[:3],int(a))
def pt(p):return (p[0]*N,p[1]*N)
def measure(line,h,**k):
    return metrics(line,h,**k)[0]
class Card:
    def __init__(self,width,height):
        self.w=width;self.h=height
        self.img=Image.new('RGBA',(width*N,height*N))
        self.d=ImageDraw.Draw(self.img)
    def back(self,style=0,amt=.95,color=INK):
        h,w=self.h*N,self.w*N
        y,x=np.ogrid[-1:1:complex(h),-1:1:complex(w)]
        if style==0:alpha=np.exp(-(x**6+y**4)*3.3)
        if style==1:alpha=np.clip(1-(np.abs(x)**6+np.abs(y)**4),0,1)
        if style==2:alpha=np.clip(1-((x+1)**2*.27+(y+1)**2*.27),0,1)**1.39
        if style==3:alpha=np.clip(1-((x-1)**2*.27+(y+1)**2*.27),0,1)**1.39
        if style==4:alpha=np.clip(1-(x**4+(y+1)**2*.29),0,1)
        if style==5:alpha=np.clip(1-(x**8+y**10),0,1)
        if style==6:alpha=np.ones((h,w))
        col=np.empty((h,w,4),dtype=np.uint8)
        col[:,:,:3]=color
        col[:,:,3]=np.uint8(amt*255*alpha)
        self.img.alpha_composite(Image.fromarray(col))
        return self
    def text(self,pos,message,cap=8,c=CREAM,align='center',serif=False,spacing=2.86,ratio=1,weight=1,shade=True):
        if shade:
            lettering(self.d,pt((pos[0]+.31,pos[1]+.51)),message,cap*N,(0,0,0,172),align,serif,spacing,ratio,weight*1.52)
        return lettering(self.d,pt(pos),message,cap*N,c,align,serif,spacing,ratio,weight)/N
    def line(self,points,c=BRASS,w=.65):
        self.d.line([pt(p) for p in points],c,max(1,round(w*N)),joint='curve')
    def disk(self,p,r,c=GILT,w=.61,fill=None):
        self.d.ellipse([(p[0]-r)*N,(p[1]-r)*N,(p[0]+r)*N,(p[1]+r)*N],fill=fill,outline=c,width=round(N*w))
    def poly(self,pts,c):self.d.polygon([pt(p) for p in pts],fill=c)
    def diamond(self,p,height,width,c=GILT,a=0):
        self.poly([rel(p,x,y,a) for x,y in [(0,-height),(width,0),(0,height),(-width,0)]],c)
    def tile(self,x,y,w,h,c):self.d.rectangle([x*N,y*N,(x+w)*N,(y+h)*N],c)
    def key(self,x,y,text,c=CREAM):
        h=6.9
        size=measure(text,h,spacing=2.0)+10
        b=1.6;t=14.5
        points=[(x+b,y),(x+size-b,y),(x+size,y+b),(x+size,y+t-b),(x+size-b,y+t),(x+b,y+t),(x,y+t-b),(x,y+b)]
        self.poly(points,rgba((37,27,22),249))
        self.line(points+[points[0]],c,.66)
        self.line([(x+b,y+t-1.42),(x+size-b,y+t-1.42)],SILT,.4)
        self.text((x+size*.5,y+3.06),text,h,c,spacing=2,weight=1.17,shade=False)
        return size
    def band(self,center,y,length,c=BRASS):
        for i in [-1,1]:
            x=center+length*i
            self.poly([(center+2*i,y-.46),(x,y),(center+2*i,y+.46)],c)
            self.diamond((x-5*i,y),1.53,1.34,c)
        self.diamond((center,y),2.6,2.4,c)
        self.diamond((center,y),1.68,1.38,INK)
    def sun(self,p,r,ink=BRASS,face=CREAM,night=False):
        for i in range(16):
            a=ring(i,16)
            self.diamond(polar(p,r*.824,a),r*(.15 if i%2 else .241),.82 if i%2 else 1.21,ink,a)
        self.disk(p,r*.71,ink,.68,rgba(INK,225))
        self.disk(p,r*.586,ink,.41,face)
        if night:self.disk(rel(p,2.27,-1.4),r*.493,None,0,INK)
    def finish(self):
        return self.img.resize((self.w*2,self.h*2),Image.Resampling.LANCZOS)
def vignette(tint,amount,inner=.3):
    w=640;h=360
    y,x=np.ogrid[-1:1:complex(h),-1:1:complex(w)]
    v=np.clip((x*x*.75+y*y-.43)*.74,0,1)**2
    border=np.maximum(np.abs(x),np.abs(y))
    v=np.maximum(v,np.clip((border-inner)/(1-inner),0,1)**1.81*.61)
    q=np.zeros((h,w,4),dtype=np.uint8)
    q[:,:,:3]=tint
    q[:,:,3]=np.uint8(np.clip(v*amount,0,1)*255)
    return Image.fromarray(q)
def strip(w,h,col1,col2):
    y=np.linspace(0,1,h*2)[:,None,None]
    q=(np.array(col1)*(1-y)+np.array(col2)*y)
    img=np.empty((h*2,w*2,4),dtype=np.uint8)
    img[:,:,:3]=np.clip(q,0,255)
    img[:,:,3]=255
    return Image.fromarray(img)
def flat(col):
    return Image.new('RGBA',(4,4),col)

class Atlas:
    def __init__(self):
        self.items=[]
        self.ids=5000
        self.prayer_start=99999
    def add(self,img,x,y,w=None,h=None,**meta):
        if isinstance(img,Card):img=img.finish()
        if w is None:w=img.width/2
        if h is None:h=img.height/2
        self.ids+=1
        self.items.append((self.ids,img,(x,y,w,h),meta))
    def save(self,s):
        atlas=Image.new('RGBA',(4096,2048))
        y=0;x=0;row=0
        boxes={}
        for id,img,panel,options in sorted(self.items,key=lambda v:-v[1].height):
            if id>=self.prayer_start:continue
            if x+img.width>4096:x=0;y+=row+4;row=0
            assert y+img.height<=2048,(id,y+img.height)
            atlas.paste(img,(x,y))
            boxes[id]=(x,y,img.width,img.height)
            x+=img.width+4;row=max(row,img.height)
        # Keep all old crop coordinates. The original top row leaves a
        # broad empty strip below the three vignettes and ending captions.
        u,v,line=962,368,0
        for id,img,panel,options in sorted(self.items,key=lambda obj:-obj[1].height):
            if id<self.prayer_start:continue
            if u+img.width>4096:
                u=962;v+=line+4;line=0
            assert v+img.height<620,(id,v,img.size)
            assert atlas.crop((u,v,u+img.width,v+img.height)).getbbox() is None
            boxes[id]=(u,v,img.width,img.height)
            atlas.paste(img,(u,v))
            u+=img.width+4;line=max(line,img.height)
        if os.getenv('STATS'):print('Atlas height',y+row,'panels',len(self.items))
        s.options('world',atlas='art/table.png')
        for id,img,panel,options in self.items:
            s.options(id,panel=panel,crop=boxes[id],**options)
        atlas.crop((0,0,4096,y+row+4)).save('art/table.png',compress_level=4)

def health(sheet):
    panel=Card(214,79).back(2,.913)
    q=(31,27)
    # A gilt setting with a red bead and two hand-cut glass gauges.
    panel.tile(34,20,115,10,(18,11,13,249))
    panel.tile(35,31,86,5,rgba(INK,247))
    panel.line([(41,20),(146,20),(151,25),(146,30),(38,30)],BRASS,.77)
    panel.line([(42,18.42),(125,18.42),(129,16),(143,16)],SILT,.61)
    panel.line([(44,31),(122,31),(125,33.5),(122,36),(38,36)],SILT,.59)
    for i in range(2):
        panel.diamond((31,27),20-i*2.7,17.4-i*2.7,[BRASS,INK][i],0)
    panel.disk(q,14.7,GILT,.827,rgba(INK,250))
    panel.disk(q,12.92,BRASS,.547)
    for i in range(8):
        a=ring(i,8)
        panel.diamond(polar(q,11.67,a),4.63,1.5,BRASS,a)
    panel.diamond(q,10,6,(142,38,27))
    panel.poly([(31,17),(31,28),(25,27)],(251,156,98))
    panel.poly([(31,17),(37,27),(31,28)],(239,71,55))
    panel.poly([(37,27),(31,37),(31,28)],(172,33,41))
    panel.diamond(q,4.41,1.5,CREAM)
    panel.diamond((152,25),2.19,1.86,CREAM)
    sheet.add(panel,0,0,opacity='hud')
    sheet.add(flat(GILT),46,22,100,6,fill='healthghost x',opacity='hud')
    sheet.add(strip(100,6,(232,71,54),(133,21,30)),46,22,100,6,fill='healthbar x',opacity='hud')
    sheet.add(strip(74,2,(136,231,236),(48,137,156)),46,32.5,74,2,fill='cooldown x',opacity='hud')
    cuts=Card(113,14)
    for i in range(4):
        x=3+20*(i+1)
        cuts.line([(x-.45,3.8),(x-.45,11.5)],INK,.91)
        cuts.diamond((x,3),1.83,1.22,GILT)
    sheet.add(cuts,43,17,opacity='hud')
    # Right corner tracks waning daylight.
    t=Card(192,75).back(3,.839)
    t.sun((161,27),16.113)
    t.tile(53,30,91,5,rgba(INK,237))
    t.line([(148,29),(53,29),(49.55,32.5),(53,36),(147,36)],BRASS,.65)
    t.diamond((48,32.5),2.14,2.21,GILT)
    sheet.add(t,448,0,opacity='hud')
    sheet.add(strip(90,3,(255,223,150),(201,110,53)),501,31,90,3,fill='lightleft x',opacity='hud')
    # Twenty-four moon positions share the face of the brass solar dial.
    for i in range(1,25):
        q=Card(20,20)
        t=1-i/24
        q.disk((10+t*18.4,10-3.731*t),9.33,None,0,(27,19,32))
        stencil=Image.new("L",q.img.size,0)
        ImageDraw.Draw(stencil).ellipse([.729*N,.729*N,19.271*N,19.271*N],fill=255)
        empty=Image.new("RGBA",q.img.size)
        empty.paste(q.img,(0,0),stencil)
        q.img=empty
        sheet.add(q,599,17,show="moonstage "+str(i),opacity='hud')
    for i,word in enumerate(['DAYLIGHT','ECLIPSE']):
        q=Card(100,17)
        q.text((99,3.45),word,7.31,CREAM if not i else RUBY,'right',spacing=3.31,weight=1.12)
        sheet.add(q,490,14,show='dusk '+str(i),opacity='hud')

def bossbar(sheet):
    card=Card(334,62).back(4,.889)
    card.text((167,12.3),'THE BELL KEEPER',9.4,CREAM,serif=True,spacing=4.2,weight=1.12)
    card.tile(47,26,240,7,INK)
    for i in (-1,1):
        x=167+i*122
        card.line([(167,25.79),(x,25.79),(x+4.1*i,29.52),(x,33.31),(167,33.31)],BRASS,.682)
        card.diamond((x+6.84*i,29.462),3.037,3.25,GILT)
        card.diamond((x+6.84*i,29.462),1.82,1.86,INK)
        card.line([(x+12.628*i,29.416),(x+19.886*i,29.416)],BRASS)
    sheet.add(card,153,0,opacity='bossbar')
    sheet.add(flat(GILT),200,27.5,240,4.5,fill='lifeghost x',opacity='bossbar')
    sheet.add(strip(240,5,(248,88,41),(165,29,25)),200,27.5,240,4.5,fill='lifebar x',show='enraged 0',opacity='bossbar')
    sheet.add(strip(240,5,(251,165,47),(201,48,13)),200,27.5,240,4.5,fill='lifebar x',show='enraged 1',opacity='bossbar')
    badge=Card(13,15)
    badge.diamond((6.5,7.5),6.5,3.174,BRASS)
    badge.diamond((6.5,7.5),4.9,1.904,INK)
    badge.disk((6.5,7.5),1.076,None,0,GILT)
    sheet.add(badge,313.5,22,opacity='bossbar')

def title(sheet):
    card=Card(358,79).back(0,.684,color=(12,13,19))
    card.text((179,23.24),'THE LAST TOLL',20.36,BRIGHT,serif=True,spacing=4.412)
    card.band(179,55,78)
    sheet.add(card,141,11,opacity='title')

def controls(note,cap=7.68):
    entries=[]
    for token in note.split('|'):
        if token.startswith('@'):entries.append((token[1:],'key',measure(token[1:],6.9,spacing=2)+10))
        elif token.startswith('!'):entries.append((token[1:],'hot',measure(token[1:],cap,spacing=2.47)))
        elif token.startswith('+'):entries.append((token[1:],'ice',measure(token[1:],cap,spacing=2.47)))
        elif token=='*':entries.append(('','gem',6.62))
        else:entries.append((token,'label',measure(token,cap,spacing=2.47)))
    pad=5.5
    width=sum(v[2] for v in entries)+(len(entries)-1)*pad
    total=int(width+max(54,width*.18))//2*2
    c=Card(total,39).back(1,.907,color=(14,11,15))
    start=(total-width)/2
    for s,k,v in entries:
        if k=='key':c.key(start,12,s,GILT)
        elif k=='gem':
            c.diamond((start+v/2,19),1.789,1.714,BRASS)
        else:
            c.text((start,19-cap*.5),s,cap,{'hot':GILT,'ice':ICE,'label':BRIGHT}[k],'left',spacing=2.47,weight=1.094)
        start+=v+pad
    return c

notes={
 1:'@WASD|MOVE|*|MOUSE|TURN|*|@P|HELP',
 2:'!BREAK THE SEAL|ON THE RIGHT',
 3:'@LEFT CLICK|STRIKE THE GOLD SEAL',
 4:'@SPACE|DODGE THROUGH THE WAVE',
 5:'!BREAK THE SEAL|ON THE LEFT',
 6:'@SHIFT|RUN|*|REACH THE TOWER',
 7:'!THE TOLL|STOPS AT STONE',
 8:'@LEFT CLICK|HOLD TO STRIKE',
 9:'@SPACE|DODGE WHEN HE SWINGS',
 10:'!GOLD WARD|*|STRIKE AFTER HIS BLOW',
 11:'+PERFECT DODGE|*|NEXT HIT CUTS TWICE',
 12:'!THE ROPE|*|GO BENEATH THE BELL',
 13:'!ECLIPSE|*|THE KEEPER QUICKENS',
 14:'@TAB|LOCK ONTO THE KEEPER',
 15:'!DODGE|THROUGH THE MACE',
 16:'!KEEP MOVING|*|THE BELL IS CHARGING',
 17:'+BEHIND STONE|*|SAFE FROM THE WAVE',
 18:'!GATES OPEN|*|FIND THE BELL KEEPER',
 19:'!WARD BROKEN|*|PRESS THE ATTACK',
 20:'!THE MACE|*|@SPACE|SLIP PAST IT',
 21:'!A SEAL HOLDS|*|TURN BACK TO THE GATE',
 22:'!THE ROPE|*|RETURN TO THE TOWER',
 23:'!BREAK BOTH GOLD SEALS|*|EACH RESTORES LIFE',
 24:'!ONE SEAL LEFT|*|@SHIFT|RUN TO IT',
 25:'!ENTER|THROUGH THE MIDDLE ARCH',
 26:'!THE TOWER|*|STRIKE THE BELL KEEPER',
 27:'+SAFE BEHIND STONE|*|THE WAVE BREAKS',
 28:'!ECLIPSE|*|DAYLIGHT IS ALMOST GONE',
 29:'@SPACE|DODGE WHEN HIS GOLD WARD FLASHES'
}
def captions(sheet):
    for k,line in notes.items():
        cp=controls(line)
        sheet.add(cp,320-cp.w/2,309,show='hint '+str(k),opacity='hintshow')
    # The fight offers a brief illuminated indication of a riposte.
    badge=Card(170,28).back(0,.22)
    badge.text((85,8.29),'RIPOSTE',7.54,ICE,serif=True,spacing=4.14,weight=1.3)
    badge.band(85,21,35,ICE)
    sheet.add(badge,235,48,opacity='riposte')
    msg=Card(171,43).back(1,.78)
    msg.text((85.5,10),'DUEL SAVED',7.71,GILT,serif=True,spacing=3.1)
    msg.text((85.5,23.68),'ESC   QUIT AND RESUME LATER',5.33,BRIGHT,spacing=2.57)
    sheet.add(msg,460,43,opacity='savebadge')
    stamp=Card(109,28).back(0,.52)
    stamp.text((54,10),'P  /  HELP',6.812,FOG,spacing=2.18)
    sheet.add(stamp,527,324,opacity='helpmark')

    recovery=Card(162,25).back(0,.698)
    recovery.text((81,7.67),'LIFE RESTORED',7.225,ICE,serif=True,spacing=3.186)
    sheet.add(recovery,9,38,opacity="recovery")

def sequences(sheet):
    for y in [0,326]:
        sheet.add(flat((7,6,9,248)),0,y,640,34,opacity='letterbox')
    key=Card(76,23)
    key.key(4,4,'E',FOG)
    key.text((31,8),'SKIP',6.54,FOG,'left')
    sheet.add(key,563,5,opacity='intro')
    for i,text in enumerate(['Every dawn costs a life.', 'I have given mine.']):
        c=Card(420,27)
        c.text((210,6.23),text,10.15,CREAM,serif=True,spacing=2.556,weight=1.074)
        sheet.add(c,110,330,show='phrase '+str(i),opacity='quote')
    death=Card(385,111).back(1,.924)
    death.text((192.5,19),'ASHES',20.8,CREAM,serif=True,spacing=5.32)
    death.band(192.5,50,73,RUBY)
    death.text((192.5,60),'The bell waits.',8.56,FOG,serif=True)
    death.key(147,79,'E',GILT)
    death.text((176,82),'RISE AGAIN',7.2,CREAM,'left')
    sheet.add(flat((16,4,10,118)),0,0,640,360,opacity='mourning')
    sheet.add(death,127.5,134,opacity='mourning')
    for i,words in enumerate(["Dodge as the gold ward flashes, then strike.",
                             "A column splits the wave. You can also dodge through it.",
                             "Run to a gold seal. Break it to regain a life."]):
        help=Card(440,39).back(0,.846)
        help.text((220,14.18),words,8.48,CREAM,serif=True,spacing=2.89)
        sheet.add(help,100,278,show='fault '+str(i+1),opacity='mourning')
    choose=Card(358,105).back(1,.973)
    choose.text((179,14.1),'THE PRICE OF DAWN',10.32,CREAM,serif=True,spacing=4.37)
    choose.band(179,31,87)
    for j,(key,verb,line,col) in enumerate([('E','RING','Spend your life to raise the sun.',GILT),('Q','CUT','Free the dead to endless night.',ICE)]):
        y=38+j*22
        choose.key(50,y,'HOLD '+key,col)
        choose.text((109,y+3.79),verb,7.15,col,'left',spacing=2.91,weight=1.12)
        choose.diamond((145,y+7.13),1.52,1.479,BRASS)
        choose.text((156,y+2.848),line,7.7,BRIGHT,'left',serif=True,spacing=2.141,ratio=.91,weight=1.14)
    choose.line([(58,87),(300,87)],SILT,.78)
    sheet.add(choose,141,246,opacity='decision')
    for num,col in [(1,GILT),(-1,ICE)]:
        sheet.add(flat(col),199,331.5,242,3,fill='channel x',show='choice '+str(num),opacity='decision')
    for j,(name,msg,col) in enumerate([('DAYBREAK','The city wakes without you.',GILT),('NIGHTFALL','No one owes the bell another life.',ICE)]):
        q=Card(420,112).back(1,.855)
        q.text((210,16.5),name,19.386,col,serif=True,spacing=5.286)
        q.band(210,47.214,113,col)
        q.text((210,57.098),msg,10.34,BRIGHT,serif=True,spacing=2.809,weight=1.13)
        q.text((210,82.88),'ESC    /    LEAVE',6.43,FOG,spacing=3.53)
        sheet.add(q,110,236,show='stage '+str(5+j),opacity='final')
def pause(sheet):
    q=Card(473,310).back(5,.973)
    q.text((236.5,25),'THE LAST TOLL',16.65,GILT,serif=True,spacing=5.44)
    q.band(236.5,54,132)
    q.text((236.5,66),'Reach the bell before the eclipse strengthens its keeper.',8.49,BRIGHT,serif=True,spacing=2.57)
    rows=[('WASD','Move'),('MOUSE','Look'),('SHIFT','Run'),('LEFT CLICK','Strike or hold for a flurry'),
          ('SPACE','Dodge toward movement'),('TAB','Toggle target lock'),('E','Skip or ring'),('Q','Cut the rope')]
    for j,(key,line) in enumerate(rows):
        x=52+(j//4)*198
        y=91+(j%4)*23
        q.key(x,y,key)
        q.text((x+72,y+3.75),line,7.03,BRIGHT,'left',spacing=2.261,ratio=.895,weight=1.115)
    q.band(236.5,190,154)
    q.text((236.5,201),'Stone breaks travelling waves. Dodge a hit to double your next strike.',7.37,CREAM,spacing=2.362,weight=1.118)
    q.text((236.5,218),'A gold ward blocks your sword until the keeper commits to a blow.',7.37,CREAM,spacing=2.362,weight=1.118)
    q.text((236.5,232),'Every third riposte restores one life.',6.95,ICE,spacing=2.416)
    q.text((236.5,245),'Strike the lit prayer bell to stop one wave before it starts.',7.09,ICE,spacing=2.11,weight=1.16)
    q.text((236.5,257),'P   RESUME      /      ESC   QUIT',8,GILT,weight=1.08)
    q.text((236.5,278),'Your duel saves at the tower gate.',6.897,FOG,serif=True)
    sheet.add(flat((5,9,18,161)),0,0,640,360,show='pause')
    sheet.add(q,83.5,25,show='pause')

def votive(sheet):
    # The hourglass is the time left to begin the strike, including the
    # thirteen-picture sword wind-up.
    sheet.prayer_start=sheet.ids+1
    waiting=Card(189,49).back(0,.993)
    waiting.text((48,10),'PRAYER  BELL',8.286,GILT,'left',True,spacing=3.38)
    waiting.text((48,24.3),'Cut the cord when it shines.',6.88,BRIGHT,'left',spacing=2,ratio=.929,weight=1.12)
    waiting.line([(48,37),(155,37)],BRASS,.51)
    for i,c in enumerate([GILT,ICE]):
        m=waiting if not i else Card(189,49)
        m.disk((29,23),12.8,c,.65,(17,14,24,235))
        m.disk((29,23),11.34,BRASS,.33)
        m.disk((29,16.75),1.96,c,.72)
        m.poly([(25.45,20.18),(27.96,17.92),(30.04,17.92),(32.55,20.18),
                (33.4,25.17),(35.35,27.56),(22.65,27.56),(24.6,25.17)],c)
        m.disk((29,28.96),1.63,None,0,c)
        m.line([(24.68,25.38),(33.32,25.38)],INK,.85)
        m.line([(27.21,21.13),(26.53,24.45)],INK,.84)
        if i:
            m.diamond((29,9.12),3.22,1.31,ICE)
            m.diamond((29,36.57),3.22,1.31,ICE)
            m.line([(48,37),(155,37)],TEAL,2.4)
        sheet.add(m,0,39,opacity='prayerbeat' if i else 'prayercard')
    sheet.add(flat(ICE),48,74.9,107,2.17,fill='prayerbar x',opacity='prayerbeat')
    for num,text in enumerate([
        '@A|STEP LEFT|*|!PRAYER BELL',
        '!PRAYER BELL|*|WAIT FOR THE BLUE HALO',
        '@LEFT CLICK|+CUT THE CORD|*|STOP THE WAVE',
        '+WAVE SILENCED|*|STRIKE THE KEEPER',
        '!TOO LATE|*|@SPACE|DODGE THE WAVE',
        '!TOO LATE|*|THE BELL IS SPENT',
        '!BELL SPENT|*|NO WAVE TO STOP',
    ],30):
        cp=controls(text)
        sheet.add(cp,320-cp.w/2,309,show='hint '+str(num),opacity='hintshow')

def place(s):
    # Rebuild the atlas only when changing its artwork. Reuse its exact rectangles
    # when the author iterates on geometry or story.
    sheet=Atlas()
    sheet.add(flat((7,13,38)),0,0,640,360,opacity='gloam')
    sheet.add(flat((178,222,247)),0,0,640,360,opacity='coldflash')
    sheet.add(vignette((6,7,18),.535,.61),0,0,640,360)
    sheet.add(vignette((176,15,32),1.718,.51),0,0,640,360,opacity='blood')
    sheet.add(vignette((64,181,212),1.07,.686),0,0,640,360,opacity='glint')
    sheet.add(flat((249,212,159)),0,0,640,360,opacity='flash')
    health(sheet)
    bossbar(sheet)
    title(sheet)
    captions(sheet)
    sequences(sheet)
    pause(sheet)
    votive(sheet)
    sheet.save(s)
