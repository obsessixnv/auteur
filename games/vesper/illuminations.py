"""Bake the game's interface as an engraved sheet of native panel crops.

The shipped sheet is ready for use. Only the rebuild command invokes librsvg.
"""
from functools import lru_cache
from html import escape
from math import cos, sin, tau
from pathlib import Path
from random import Random
import shutil
import subprocess

HERE=Path(__file__).resolve().parent
HEALTH_GAIN=8
SHEET_PIXELS=8*1024*1024
GOLD="#d6b17b"
IVORY="#fff1d2"
DULL="#9b7955"
BONE="#e1ceb2"
IRON="#120f17"
ASH="#beb8bc"
PEARL="#cde3da"
TYPE="P052"
SMALL="Nimbus Sans"
TOTAL=[2,2,3,2,1,1]
AREAS=["The Funeral Road","The Widow’s Ward","Reliquary of Names",
       "The Drowned Court","Ascent of the Condemned","The Last Vesper"]
SIGNS=["Ring the twin bells","Find the foundry bells","Wake the stained choir",
       "Silence the drowned","Reach the high bell","Return to the bell",
       "Pass through the gate","Defeat the last Beadle","Bell keeper",
       "Break the eastern seal","Break the western seal","Ring the silent bell"]
PROMPT={
    1:("E","Rest at the blue flame"),
    2:("","Lose your pursuers to rest"),
    3:("E","Ring the bell"),
    4:("","Defeat the bell’s keepers"),
    5:("","The bells still bind this gate"),
    6:("E","Take the offering"),
    7:("E","Cross the threshold"),
    8:("","The choir is listening"),
    9:("","E    Return the voices       /       Q    Keep her song"),
    10:("E","Face the keeper"),
}
MESSAGES={
    1:"Your breath returns.  The flame will remember you.",
    2:"A presence disturbs the flame.",
    4:"A keeper still guards this bell.",
    5:"The bell waits for its sisters.",
    20:"Press T again to return to the last flame.",
    22:"The breastplate turns your blows.  Circle behind or strike after it swings.",
    53:"At the last bell, choose whose voice will be heard.",
    60:f"Elian’s scarf     ·     +{HEALTH_GAIN} maximum health",
    61:"The west bell remembers her footsteps.",
    62:"The east bell remembers her laughter.",
    63:"A letter in your own hand.  Another draught, if you need it.",
    64:"The midwife’s vow.  The flask fills again.",
    68:"The first casting held a thousand voices.",
    69:"From the bronze, a child calls your name.",
    70:"A sliver of living bronze hardens your skin and your touch.",
    71:"The names of the lost steady your pulse.",
    76:f"A shard of the choir window     ·     +{HEALTH_GAIN} maximum health",
    77:"Elian sang first.  The other children followed.",
    78:"You taught her every note.",
    79:"The Cantor kept the silence after the last word.",
    80:"A prayer for a homecoming.  The flask fills again.",
    84:f"Your reflection is a year older.     +{HEALTH_GAIN} maximum health",
    85:"The ferryman’s gold hardens your skin and your touch.",
    86:"The sisters made a raft of the chapel doors.",
    87:"They pushed it out with one small passenger.",
    92:"The ash of the choir hardens your skin and your touch.",
    93:"A promise sealed in glass.  The flask fills again.",
    94:"Ten bells fall silent.  One voice remains.",
}
TIPS={
    1:"W A S D    Move      ·      Mouse    Look      ·      Shift    Run      ·      P    Pause",
    2:"F    Focus      ·      Left click    Quick rite      ·      Right click    Heavy rite      ·      Space    Evade",
    3:"F    Lock on      ·      Hold J    Chain strikes      ·      Space    Evade",
    4:"Evade through a red mark as it strikes to gather an echo.",
    5:"Turn onto either gold wing to reach a bell.",
    6:"Rest at the blue flame.  Look for gold just beyond it.",
    7:"Q    Drink a draught when the next attack is still far away.",
    8:"The echoes are full.  Use K to break a guard.",
    9:"Follow the gold needle back to the winged crossing.",
    10:"Step out of the marked circle before the voices descend.",
    11:"Follow the path around the foundry to reach the bell courts.",
    12:"Find both side chapels, then ring the bell beneath the high window.",
    13:"Find a way round the iron floodgate.",
    14:"Take the western ascent.  Cross the high bridge to the east.",
    17:"Turn to the gold needle.  The last guardian waits beyond the bridge.",
    18:"Walk up to the golden offering and press E to take it.",
    19:"When steel flashes silver, tap V or LT just before contact.",
    20:"Quick attack now   ·   Return the blow",
    21:"Two gold wings mark the crossing ahead.",
    22:"The crossing is behind you.  Turn back to the gold wings.",
    23:"Follow the lit wing to the other bell.",
}
COUNSEL={
    7:("Q    DRINK","Wait for a lull in his song."),
    15:("THE CANTOR","Strike as he recovers."),
    16:("THE CHOIR","Evade through the ring."),
    20:("RIPOSTE","Quick attack now."),
}
SPEECH={
    1:"The night my daughter stopped singing, every bell in Vesper rang.",
    2:"No one could tell me who had pulled the ropes.",
    3:"Then I heard her draw breath inside the bronze.",
    4:"Elian.  I have come to take you home.",
    5:"The foundry never closed.  It only grew quieter.",
    6:"Once we stood here together, and she sang above them all.",
    7:"They flooded the court.  Still the children sang.",
    8:"One more flight.  One more name.",
    9:"You have brought me back my choir.",
    10:"I want only one voice.",
    11:"Then you must take it from my mouth.",
    12:"Papa?",
    13:"There are so many of us.",
    14:"They are waiting for you to let us go.",
    15:"I knew the tune.  I had forgotten the words.",
    16:"I opened my hands.  The whole city breathed in.",
    17:"At dawn I heard a child singing down in the street.",
    18:"I kept her little song and carried it home.",
    19:"No other voice was heard in Vesper again.",
}
DEFS="""<defs>
<radialGradient id="veil" r=".5"><stop stop-color="#07070c" stop-opacity=".91"/>
<stop offset=".57" stop-color="#07070c" stop-opacity=".82"/>
<stop offset=".81" stop-color="#08070c" stop-opacity=".55"/>
<stop offset="1" stop-color="#07070c" stop-opacity="0"/></radialGradient>
<radialGradient id="edge" cx=".1" cy=".02" r=".9">
<stop stop-color="#08060c" stop-opacity=".82"/>
<stop offset=".56" stop-color="#08060c" stop-opacity=".59"/>
<stop offset="1" stop-color="#08060c" stop-opacity="0"/></radialGradient>
<linearGradient id="metal" x2="0" y2="1">
<stop stop-color="#997545"/><stop offset=".25" stop-color="#ffe4ae"/>
<stop offset=".56" stop-color="#c39364"/><stop offset=".7" stop-color="#816148"/>
<stop offset="1" stop-color="#f6da99"/></linearGradient>
<linearGradient id="type" x2="0" y2="1">
<stop stop-color="#fff5df"/><stop offset=".4" stop-color="#f2ddc2"/>
<stop offset=".75" stop-color="#c4ac92"/><stop offset="1" stop-color="#927356"/></linearGradient>
<radialGradient id="blood"><stop offset=".40" stop-color="#540021" stop-opacity="0"/>
<stop offset="1" stop-color="#960b13" stop-opacity=".85"/></radialGradient>
<radialGradient id="dark"><stop stop-color="#08070e"/>
<stop offset=".8" stop-color="#140f16" stop-opacity=".98"/>
<stop offset="1" stop-color="#08060b" stop-opacity="0"/></radialGradient>
</defs>"""


def text(x,y,font,line,tone=IVORY,tracking=0,style=TYPE,align="middle",weight=400,italic=False):
    return (f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{font}" '
            f'font-family="{style}" font-style="{"italic" if italic else "normal"}" '
            f'font-weight="{weight}" letter-spacing="{tracking}" xml:space="preserve" '
            f'fill="{tone}">{escape(line)}</text>')


def rect(x,y,w,h,tone,alpha=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" opacity="{alpha}" fill="{tone}"/>'


def arc(x,y,r,stroke=GOLD,w=1,tone="none",alpha=1):
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{tone}" stroke="{stroke}" '
            f'stroke-width="{w}" opacity="{alpha}"/>')


def ink(d,tone=GOLD,w=1,inside="none",alpha=1):
    return (f'<path d="{d}" fill="{inside}" stroke="{tone}" stroke-width="{w}" '
            f'opacity="{alpha}" stroke-linejoin="round"/>')


def gem(x,y,r=5,color=IVORY):
    return ink(f"M{x} {y-r}l{r*.52} {r}l{-r*.52} {r}l{-r*.52} {-r}Z",GOLD,.86,color)


def engraving(x,y,r,shade=True):
    out=arc(x,y,r+1.5,DULL,.6,IRON if shade else "none")
    for rad,weight,color in ((1,1,GOLD),(.857,.94,DULL),(.543,1.34,GOLD),(.386,1,DULL)):
        out+=arc(x,y,r*rad,color,weight)
    for i in range(32):
        a=tau*i/32
        dx=r*cos(a)
        dy=r*sin(a)
        length=.7 if i%4==0 else .831
        out+=ink(f"M{x+dx*length} {y+dy*length} L{x+dx*.94} {y+dy*.94}",GOLD,.78)
        if i%4==0:
            out+=arc(x+.624*dx,y+.624*dy,.225*r,DULL,.8)
    return out


def rule_line(width,y):
    mid=width*.5
    lines=""
    for sign in (-1,1):
        lines+=ink(f"M{mid+sign*16} {y}h{sign*(mid-24)}",DULL,.73)
        lines+=ink(f"M{mid+sign*14} {y-2}l{sign*(mid-38)} 2l{-sign*(mid-38)} 2",DULL,.54)
        lines+=gem(mid+sign*12,y,3)
    return lines+gem(mid,y,6)


def logo():
    rng=Random(235)
    group=rect(0,0,1064,242,"url(#dark)",.66)
    group+='<g transform="translate(62 0)">'+engraving(532,106,65,False)
    group+=arc(532,106,47,IVORY,1.2,"#300b12",.86)
    group+=arc(532,106,41,"#92382b",3,"#120e17")
    for i in range(128):
        a=i*tau/128
        dx=cos(a)
        dy=sin(a)
        r=72+rng.random()**3*44
        group+=ink(f"M{532+dx*66} {106+dy*66}L{532+r*dx} {106+r*dy}",
                   GOLD,.39,"none",rng.uniform(.24,.7))
    group+=ink("M532 5V182M481 106H583M521 32L532 12L543 32M521 163L532 181L543 163",GOLD,1.4)
    group+=gem(532,105,24,"#b84c29")+gem(532,105,11,IVORY)+"</g>"
    for i in range(2):
        inkcolor=IRON if not i else "url(#type)"
        dy=3 if not i else 0
        group+=text(281,151+dy,118,"VESPER",inkcolor,3)
        group+=text(846,151+dy,118,"KEEP",inkcolor,6)
    group+=rule_line(1064,206)
    return group


def flacon():
    out=engraving(46,45,33)
    out+=ink("M37 24H55V31L54 35Q68 48 59 59Q46 69 33 59Q24 48 38 35Z",GOLD,2,"#331623")
    out+=ink("M33 47Q47 42 60 47Q59 63 47 62Q34 61 33 47Z","#f48d4c",1,"#a62126")
    out+=rect(40,20,12,9,DULL)+rect(35,29,22,3,"url(#metal)")
    out+=ink("M38 43Q33 49 37 54",IVORY,2)+gem(47,51,5,IVORY)
    return out


def vital():
    p=rect(0,0,445,117,"url(#edge)",.82)
    for w,y,h in ((278,34,11),(227,51,6),(164,65,5)):
        p+=rect(77,y-2,w+16,h+4,"#21151b")
        p+=ink(f"M77 {y-1}h{w+13}l5 {h*.5+1}l-5 {h*.5+1}H75",DULL,1.4)
        p+=gem(w+88,y+h*.5,3.8,DULL)
    p+=engraving(54,52,36)
    p+=ink("M54 9L62 41L71 53L54 86L37 53L46 41Z","url(#metal)",2.1,IRON)
    p+=gem(54,52,17,"#882430")+gem(54,52,7,IVORY)
    p+=gem(54,94,5)
    return p


def level_bar(length,h,tone):
    p=rect(0,0,length,h,tone)+rect(0,0,length,1,IVORY,.67)
    p+=rect(0,1,length,h*.35,IVORY,.135)
    p+=rect(0,h-1,length,1,IRON,.61)
    return p


def directions():
    out=""
    for i in range(32):
        x=24+48*i
        out+=f'<g transform="translate({x} 24) rotate({-360*i/32})">'
        out+=ink("M0 -22L8 3L0 -1L-8 3Z","#53250e",1.3,"#ffcc52")
        out+=ink("M0 -19L0 -2L-5 1Z",IVORY,.8,IVORY)
        out+=ink("M0 19L-3 5L0 8L3 5Z",DULL,1,"#852832")
        out+=arc(0,0,2.6,GOLD,1,IRON)+"</g>"
    return out


def guide():
    out=rect(0,0,928,542,"#09090e",.94)
    out+=ink("M14 14H914V528H14Z",DULL,.96)+ink("M18 18H910V524H18Z",DULL,.53)
    out+=text(464,72,37,"Paused   ·   P to resume",IVORY,1.4)
    out+=rule_line(928,96)
    out+=text(464,134,22,"Return ten voices to the Keep.  The gold needle points to the next bell.",BONE)
    rows=[
        ("W A S D","Move","LMB  /  J","Chain up to three rites"),
        ("Mouse","Look  /  arrow keys","RMB  /  K","Heavy rite  /  spend echoes"),
        ("Shift","Run","Space","Evade through a blow"),
        ("F  /  C","Focus  /  change target","Q","Drink a draught"),
        ("R","Face forward","E","Take, rest or ring"),
    ]
    for j,(left,what,right,meaning) in enumerate(rows):
        for x,key,action in [(66,left,what),(489,right,meaning)]:
            y=191+j*39
            out+=text(x,y,18,key,GOLD,1,SMALL,"start",700)
            out+=text(x+113,y,21,action,IVORY,0,TYPE,"start")
    out+=rule_line(928,379)
    out+=text(464,416,20,"V or left trigger     Parry just after a silver flash.  Tap quick attack to answer.",BONE)
    out+=text(464,448,20,"Rest at a blue flame to heal and save.  Strike back quickly to regain lost life.",BONE)
    out+=text(464,493,17,"P    RESUME         H    HIDE DISPLAY         T  TWICE    RETURN TO FLAME",GOLD,1,SMALL)
    return out

FOES=["Votary of the Chain","Hollow Hound","The Voiceless","Iron Beadle",
      "The Cantor of Vesper","The Choir Within"]
UI_KEYS=("start strips lead ease caption area footnote ambient alert damage echo ward breath hp "
         "recovery phial enemies target stagger foe_hp boss onslaught compass heading keeper "
         "needle ready player glow counter flask total objective tutorial textfade toast "
         "hazy fallen fold controls win choice quiet risk skip menu lived marks glint "
         "prompt scene gold heal sigil tooth hold meter corner shadow release").split()


def heading(line,width,h,size):
    return text(width/2,h-19,size,line,IVORY,2)


def counsel(title,line):
    # Leave all of the central half of the picture for the Cantor's face.
    field='<g transform="translate(320 0) scale(-1 1)">'+rect(0,0,320,108,"url(#edge)")+'</g>'
    field+=ink("M79 40H287L294 36L301 40L294 44L287 40",DULL,.84)
    field+=gem(294,40,4,IVORY)
    field+=text(301,32,14,title,GOLD,2,SMALL,"end")
    field+=text(301,65,20,line,IVORY,.18,TYPE,"end")
    return field


def tiles():
    yield "logo",1064,242,logo()
    yield "hand",928,542,guide()
    yield "black",8,8,rect(0,0,8,8,"#040409")
    yield "dark",96,40,rect(0,0,96,40,"url(#dark)")
    yield "tint",96,40,rect(0,0,96,40,"url(#veil)")
    yield "blood",212,116,rect(0,0,212,116,"url(#blood)")
    yield "line",683,18,rule_line(683,9)
    yield "begin",482,54,(text(241,32,24,"ENTER     ·     BEGIN",IVORY,4)+rule_line(482,46))
    yield "skip",160,24,text(80,17,14,"ENTER   /   SKIP",BONE,2,SMALL)
    yield "vital",445,117,vital()
    yield "phial",92,92,flacon()
    yield "drink",94,26,text(4,17,18,"Q    Drink",BONE,0,TYPE,"start")
    yield "number",240,32,"".join(text(12+24*i,26,27,str(i),IVORY) for i in range(10))
    for label,tone,w,h in [("hp","#c63036",278,11),("recovery","#d89371",278,11),
            ("breath","#70ae9b",227,6),("echo","#ebac47",164,5),("runner","#d04638",676,9),
            ("foe","#cc5149",314,6),("fracture","#e7c889",314,3)]:
        yield label,w,h,level_bar(w,h,tone)
    yield "ready",160,24,text(3,18,16,"K     Unleash echo",IVORY,1,TYPE,"start")
    yield "aureole",74,74,engraving(37,37,30,False)+gem(37,37,13,"#ffdf85")
    yield "bowl",74,74,engraving(37,37,29)
    yield "needle",1536,48,directions()
    yield "dial",344,91,'<g transform="translate(344 0) scale(-1 1)">'+rect(0,0,344,91,"url(#edge)")+'</g>'
    for i,sign in enumerate(SIGNS):
        if i==8:
            yield "sign8",224,24,text(112,19,15,sign.upper(),GOLD,.9,SMALL)
        else:
            yield "sign"+str(i),224,32,text(220,23,20,sign,IVORY,.2,TYPE,"end")
    for i,line in enumerate(AREAS):
        yield "where"+str(i),258,24,text(254,19,15,line.upper(),GOLD,.9,SMALL,"end")
        width=556 if i==4 else 444
        yield "chapter"+str(i),width,58,heading(line,width,58,43)
    yield "death",554,76,heading("Your flame goes out",554,76,55)
    yield "deathnote",232,34,text(116,24,20,"The last bell still waits.",BONE,1,TYPE,italic=True)
    yield "choice1",440,76,heading("A City of Voices",440,76,54)
    yield "choice2",390,76,heading("The Last Song",390,76,54)
    yield "endnote",772,32,text(386,22,17,"VESPER KEEP       ·       END OF THE PILGRIMAGE",GOLD,3,SMALL)
    yield "leave",264,27,text(132,20,15,"ESC    /    LEAVE",IVORY,2,SMALL)
    yield "lock",390,84,(rect(0,0,390,84,"url(#dark)")+
        ink("M31 40H359L367 45L359 50H31L23 45Z",DULL,1,IRON)+gem(30,45,5)+gem(360,45,5))
    yield "throne",920,104,(rect(0,0,920,104,"url(#dark)")+
        ink("M108 43H812L826 50L812 57H108L94 50Z",DULL,1,IRON)+
        ink("M95 50L66 50L105 46M825 50L854 50L815 46",GOLD,.75)+
        gem(110,50,6)+gem(810,50,6))
    for i,line in enumerate(FOES):
        w,h=(296,38) if i>=4 else (208,30)
        yield "foe"+str(i),w,h,text(w/2,h-10,27 if i>=4 else 20,line,IVORY,1)
    yield "warning",110,26,text(55,18,16,"GUARDED",GOLD,2.1,SMALL)
    yield "stagger",170,26,text(85,18,16,"GUARD BROKEN",PEARL,2.1,SMALL)
    yield "locked",76,24,text(38,17,15,"FOCUS",GOLD,2,SMALL)
    yield "released",206,26,text(103,18,16,"VOICE RELEASED",GOLD,2.1,SMALL)
    for i,(button,line) in PROMPT.items():
        w=540 if i==9 else 320
        body=text(w/2,25,23,(button+"    ·    " if button else "")+line,
                  IVORY if button or i==9 else BONE,.45)
        yield "prompt"+str(i),w,36,body
    for i,words in COUNSEL.items():
        yield "counsel"+str(i),320,108,counsel(*words)
    for filename,collection in (("story",MESSAGES),("tip",TIPS),("caption",SPEECH)):
        for idn,line in collection.items():
            w=min(818,28+len(line)*10)
            size=22 if filename=="caption" else 19 if len(line)>62 else 21
            content=text(w/2,22,size,line,IVORY if filename!="tip" else BONE,.14,
                         TYPE,italic=filename=="caption")
            yield filename+str(idn),w,32,content


def density(name):
    # Draw the small combat lettering and engravings at 1440p. The
    # broader text lives on a 1080p grid. Panels still use logical units.
    family=name.rstrip("0123456789")
    if family in ("vital","phial","drink","aureole","bowl","number","prompt","sign",
                  "where","locked","stagger","warning","released","ready","skip","begin",
                  "counsel","deathnote","leave","endnote") or (name!=family and family=="foe"):
        return 2
    if family in ("story","tip","caption","chapter","needle","choice","death","logo","hand"):
        return 1.5
    return 1


def samples():
    for name,w,h,drawing in tiles():
        d=density(name)
        assert int(w*d)==w*d and int(h*d)==h*d
        if d!=1:
            drawing=f'<g transform="scale({d})">{drawing}</g>'
        yield name,int(w*d),int(h*d),drawing


def fit(width,sprites):
    # Keep maximal empty rectangles. Occupying one corner often splits
    # several overlapping candidates. Discard contained regions.
    free=[(2,2,width,4096)]
    min_w=min(s[1] for s in sprites)+2
    min_h=min(s[2] for s in sprites)+2
    out={}
    for name,w,h,drawing in sprites:
        dw,dh=w+2,h+2
        ranks=[]
        for x,y,r,b in free:
            a,c=r-x-dw,b-y-dh
            if a>=0 and c>=0:
                ranks.append((min(a,c),max(a,c),y,x))
        if not ranks:
            return None
        _,_,top,left=min(ranks)
        bottom,right=top+dh,left+dw
        remain=[]
        for x,y,r,b in free:
            if x>=right or r<=left or y>=bottom or b<=top:
                remain.append((x,y,r,b))
                continue
            if y<top: remain.append((x,y,r,top))
            if b>bottom: remain.append((x,bottom,r,b))
            if x<left: remain.append((x,y,left,b))
            if r>right: remain.append((right,y,r,b))
        free=[]
        for x,y,r,b in sorted(set(remain),key=lambda q: (q[0],q[1],-q[2],-q[3])):
            if r-x>=min_w and b-y>=min_h and not any(l<=x and t<=y and a>=r and c>=b for l,t,a,c in free):
                free.append((x,y,r,b))
        out[name]=(left,top,w,h,drawing)
    return width,max(y+h for _,y,_,h,_ in out.values())+2,out


@lru_cache(maxsize=1)
def pack():
    sprites=sorted(samples(),key=lambda item:(-item[1]*item[2],-item[1],-item[2]))
    widths=range(max(w for _,w,_,_ in sprites)+4,4097,32)
    results=(fit(width,sprites) for width in widths)
    best=min(filter(None,results),key=lambda t:t[0]*t[1],default=None)
    if not best or best[0]*best[1]>SHEET_PIXELS:
        raise ValueError(f"Oversize sheet with {len(sprites)} crops")
    return best


def bake():
    w,h,layout=pack()
    items="".join(f'<svg x="{x}" y="{y}" width="{width}" height="{height}" overflow="hidden">{content}</svg>'
                  for x,y,width,height,content in layout.values())
    art=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">{DEFS}{items}</svg>'
    subprocess.run(["rsvg-convert","-o",HERE/"illuminations.png"],input=art.encode(),check=True)
    print(f"{w} × {h}   {len(layout)} crops")


if __name__=="__main__":
    bake()


def build(s):
    """Native logical canvas is 640 × 360. Author in pixels at 720p."""
    atlas="illuminations.png"
    target=s.root/"models"/atlas
    if not target.exists():
        shutil.copyfile(HERE/atlas,target)
    _,_,sheet=pack()
    s.lines.append("world.atlas models/"+atlas)
    init={"ui_start":int(s.index==0),"ui_strips":int(s.index!=0),
          "ui_lead":1,"ui_ease":1,"ui_fold":int(s.index!=0)}
    s.lines.extend(f"value.ui_{key} {init.get('ui_'+key,0)}" for key in UI_KEYS)
    index=22100
    def draw(crop,x,y,show,width=None,height=None,mode=None,n=1,fade=None):
        nonlocal index
        index+=1
        a,b,w,h,_=sheet[crop]
        if crop=="black":
            a,b,w,h=a+2,b+2,4,4
        assert w%n==0
        d=density(crop)
        rect=[x,y,width or w/(d*n),height or h/d]
        if x is None:
            rect[0]=640-rect[2]*.5
        # Leave the centre over the road and the upper skyline visible.
        # Scale the artwork around fixed corners, including the fill masks.
        key = show.split()[0]
        if key in ("player","ready","meter","compass","objective","heading","keeper"):
            top = y<360
            sign = key in ("compass","objective","heading","keeper")
            anchor = (1268 if sign else 12, 8 if top else 712)
            scale = .94 if sign else .847
            rect = [anchor[i]+(rect[i]-anchor[i])*scale for i in range(2)]+[
                rect[2]*scale,rect[3]*scale]
        assert rect[0]+rect[2]<=1280 and rect[1]+rect[3]<=720,(crop,rect)
        s.lines.extend([f"{index}.panel "+" ".join(f"{p/2:.4f}" for p in rect),
                        f"{index}.crop {a} {b} {w//n} {h}",
                        f"{index}.show ui_{show}"])
        if mode:
            s.lines.append(f"{index}.{mode}")
        if fade:
            s.lines.append(f"{index}.opacity ui_{fade}")
    draw("blood",0,0,"risk",1280,720,fade="risk")
    draw("vital",0,0,"player")
    for key,y in (("recovery",34),("hp",34),("breath",51),("echo",65)):
        draw(key,89,y,"player",mode="fill ui_"+key+" x")
    draw("aureole",17,15,"ready",fade="glint")
    draw("ready",92,79,"meter")
    draw("dark",0,573,"player",189,147)
    draw("phial",11,602,"player")
    draw("drink",99,650,"player")
    draw("number",100,618,"player",n=10,mode="digits ui_flask 1")
    draw("dial",936,0,"compass")
    draw("bowl",1192,9,"compass")
    draw("needle",1205,22,"compass",n=32,mode="frame ui_needle 32")
    for i,sign in enumerate(SIGNS):
        draw("sign"+str(i),965,19 if i==8 else 43,"objective "+str(i+1))
    for i in range(4):
        draw("foe"+str(i),973,46,"keeper "+str(i+1))
    draw("where"+str(s.index),931,19,"heading")
    draw("lock",None,18,"enemies")
    draw("foe",483,60,"enemies",mode="fill ui_foe_hp x")
    draw("fracture",483,71,"enemies",mode="fill ui_stagger x")
    for i in range(4):
        draw("foe"+str(i),None,25,"target "+str(i+1))
    draw("locked",None,105,"sigil 1")
    draw("released",None,77,"release",fade="release")
    draw("locked",None,577,"sigil 2")
    draw("throne",None,607,"boss")
    draw("runner",302,653,"boss",mode="fill ui_foe_hp x")
    draw("fracture",302,669,"boss",676,3,mode="fill ui_stagger x")
    for i in range(2):
        draw("foe"+str(4+i),None,611,"ward "+str(i+1))
    for j,key in enumerate(["warning","stagger"]):
        draw(key,None,77,"marks "+str(j+1))
        draw(key,None,678,"tooth "+str(j+1))
    draw("tint",None,595,"prompt",731,62)
    for i in PROMPT:
        draw("prompt"+str(i),None,609,"prompt "+str(i))
    if s.index==5:
        for i in COUNSEL:
            draw("counsel"+str(i),960,0,"tutorial "+str(i),fade="boss")
    draw("tint",None,630,"toast" if s.index==5 else "quiet",1050,76,fade="textfade")
    for label,lines,value in (("story",MESSAGES,"toast"),("tip",TIPS,"tutorial")):
        if s.index==5 and label=="tip":
            continue
        for i in lines:
            if label=="story" and i>=60 and (i-60)//8!=s.index:
                continue
            draw(label+str(i),None,652,value+" "+str(i),fade="textfade")
    draw("tint",None,8,"area",544,74,fade="hazy")
    chapter="chapter"+str(s.index)
    draw(chapter,None,26,"area",sheet[chapter][2]/density(chapter)*.66,38,fade="hazy")
    draw("line",None,60,"area",428,11,fade="hazy")
    # Keep bars as physical crops. Only their opacity changes at a cut.
    draw("black",0,0,"strips",1280,59,fade="fold")
    draw("black",0,661,"strips",1280,59,fade="fold")
    draw("skip",1090,21,"skip",fade="fold")
    for i in SPEECH:
        draw("caption"+str(i),None,674,"caption "+str(i),fade="ease")
    draw("black",0,0,"shadow",1280,720,fade="shadow")
    draw("tint",None,271,"fallen",1280,184)
    draw("death",None,301,"fallen")
    draw("line",None,375,"fallen")
    draw("deathnote",None,399,"fallen")
    draw("dark",None,249,"win",1080,225)
    draw("choice1",None,292,"choice 1")
    draw("choice2",None,292,"choice 2")
    draw("line",None,372,"win")
    draw("endnote",None,396,"win")
    draw("leave",None,596,"win")
    draw("black",0,0,"start",1280,720,fade="menu")
    draw("logo",None,289,"start")
    draw("tint",None,534,"start",720,104)
    draw("begin",None,556,"start",fade="lead")
    draw("black",0,0,"controls",1280,720,fade="corner")
    draw("hand",None,89,"controls")
