"""Cast brass, enamel and engraved lettering for Shroudtide."""
from math import cos,sin,pi,tau
from sitecraft import DIVER_LIFE
from engraver import (PAPER,GOLD,ICE,SALT,INK,SERIF,ROMAN,SANS,SHADOW,
                      group,rect,line,ring,type_line,divider)


def tideclock(r,quiet=False):
    metal="url(#gold)"
    body=ring(0,0,14.4,SHADOW,1.9,INK if not quiet else "none",.79)
    body+=ring(0,0,14.57,GOLD,.47)+ring(0,0,13.43,GOLD,.76)+ring(0,0,11.06,GOLD,.34)
    for i in range(32):
        h=3.0 if i%4==0 else .7 if i%2 else 1.48
        body+=group(0,0,line(f"M0 -13.1 v{h}",PAPER if i%4==0 else GOLD,.48),angle=i*11.25)
    for j in range(4):
        body+=group(0,0,line("M-2.1 -13.4 L0 -18.3 L2.1 -13.4 L0 -14.2Z",GOLD,.49,INK)+
                    line("M0 -16.7V-11.4",PAPER,.68),angle=j*90)
    # A harpoon cuts the tide line above the two flukes.
    body+=line("M0 -12.9 L-3.1 -6.2 L-.86 -7.24 L-.73 7.72 L0 10.77 L.76 7.72 L.9 -7.24 L3 -6.2Z",
               "#664728",.37,metal)
    body+=line("M-8.1 -3.4 Q-4.1 -2.6 -3.4 .9 M8.1 -3.4 Q4.1 -2.6 3.4 .9",GOLD,.75)
    body+=line("M-9 .7L-6.1 3.4L-6.53 3.73L-6.5 4Q0 11.6 6.5 4L6.53 3.73L6.1 3.4L9 .7"
               "L8.47 5.38L7.64 4.65Q4.55 9.16 0 9.34Q-4.55 9.16 -7.64 4.65L-8.47 5.38Z",GOLD,.37,metal)
    body+=ring(0,-.65,2.164,"#dfc483",.618,"#142e34")
    body+=ring(0,-.65,.855,ICE,.43,ICE)
    return group(0,0,body,scale=r/15)


def finial(x,y,r=1):
    return group(x,y,line("M-7 0L-2.29 -.34 0 -2.13 2.29 -.34 7 0 2.29 .34 0 2.13 -2.29 .34Z",
                          GOLD,.39,"#976e43")+ring(0,0,.57,PAPER,.23,PAPER),scale=r)


def title(p):
    # Etched type, separated up close and joined by the moving tide line.
    b=rect(0,0,412,113,"url(#shade)")
    b+=divider(69,28,274)+divider(101,30,210)
    b+=finial(130,28)+finial(282,28)
    b+=group(206,28,tideclock(16.6))
    b+=type_line(206,86,"SHROUDTIDE",43,"url(#marble)",SERIF,weight=500,tracking=4.2)
    b+=divider(32,98,348)+finial(206,98,.87)
    p.center("masthead",25,412,113,b,show="title")
    first=rect(0,0,267,37,"url(#coal)")
    first+=divider(4,2,259)+divider(4,34,259)
    first+=type_line(133.5,23,"ENTER   /   START       Begin the crossing",10.2,
                     PAPER,SANS,weight=500,tracking=.43)
    p.center("begin",270,267,37,first,show="title",alpha="invite")
    p.center("monogram",326,184,16,type_line(92,11,"A U T E U R",6.91,SALT,SANS,
               weight=500,tracking=1.96),show="title")


def rim(y,r,h):
    path=f"M32 {y}h{r}l4.3 {h*.5}l-4.3 {h*.5}H32Z"
    return line(path,SHADOW,1.69,INK)+line(path,"#a68258",.51)+finial(36+r,y+h*.5,.564)


def gauge(extra):
    board=rim(21,163+extra,7)
    board+=line(f"M42 16.9L53 14.6H121L132 16.9H{196+extra}","#c49c71",.41,alpha=.72)
    board+=line("M41 18.2H172L180 16.91","#ecd39b",.48,alpha=.68)
    board+=finial(53,14.5,.57)+finial(121,14.5,.57)
    for x in range(60,195+extra,10):
        board+=line(f"M{x} 19.7v-1.6",GOLD,.42,alpha=.75)
    if extra:
        # Keep a bright marker where the original gauge ended.
        board+=line("M194 20V28.7",PAPER,.82)+finial(194,16.9,.88)
        board+=group(204+extra,24.5,
            line("M0 5L-4.1 .1C-7 -4.4 -1.6 -6.4 0 -2.7C1.6 -6.4 7 -4.4 4.1 .1Z",
                 GOLD,.81,"#8d2418")+line("M0 -2.6V3.4",PAPER,.51))
    return board


def meter(p):
    # The same loss of health removes the same length of enamel at either tier.
    board=rect(0,0,244,63,"url(#shadeout)",.57)
    board+=rim(30.75,142,4.7)+rim(38,100,2.75)
    board+=line("M9 33Q24 62 52 46.5L86 46.5","#9f774b",.7)
    p.panel("board",0,0,244,63,board,show="play")
    widths=[round(151*life/DIVER_LIFE[0]) for life in DIVER_LIFE]
    for i,w in enumerate(widths):
        extra=w-widths[0]
        p.panel(f"heartboard{i}",30,12,181+extra,19,group(-30,-12,gauge(extra)),show=f"heart {i+1}")
    for name,y,w,h,coat,key in [("loss",22,151,5,"#faa377","damage"),
                                ("pulse",22,151,5,"url(#blood)","hp"),
                                ("breath",31.5,130,3.2,"url(#air)","breath"),
                                ("link",38.5,88,1.8,"url(#lift)","line")]:
        p.die(name,w,6,rect(0,0,w,6,coat))
        if key in ("hp","damage"):
            for i,width in enumerate(widths):
                p.send(name,43,y,size=(width,h),show=f"heart {i+1}",control=f"fill ui_{key} x")
        else:
            p.send(name,43,y,size=(w,h),show="play",control=f"fill ui_{key} x")
    p.panel("clock",7,8,47,47,group(23.5,23.5,tideclock(16.62)),show="play")
    bottle=rect(0,0,87,46,"url(#shadeout)",.64)
    bottle+=group(26,21,line("M-9 -6L-2 -13H2L9 -6V5L5 12H-5L-9 5Z",SHADOW,1.41,INK)+
            line("M-10 -4L0 -16 10 -4 V6L0 16 -10 6Z",GOLD,.61)+
            line("M-2 -7V-3L-6 2 -5 7 -3 9H3L5 7 6 2 2 -3V-7Z",PAPER,.78,"#995032")+
            line("M-4 -1H4L5 3 3 7H-3L-5 3Z","none",0,"url(#gold)")+
            line("M-3 -7.6H3M-2 -9.1H2",GOLD,1.21)+ring(-2,1.7,.78,PAPER,.32,PAPER))
    bottle+=type_line(51.5,33.3,"Q / LB",6.34,GOLD,SANS,weight=500,tracking=.35)
    p.panel("flask",0,304,87,46,bottle,show="play")
    numbers="".join(type_line(i*18+9,16.3,str(i),16.7,PAPER,ROMAN,weight=550)for i in range(10))
    p.die("supply",180,20,numbers)
    p.send("supply",42,309,size=(18,20),show="play",control="digits flasks 1")
    p.die("scar",130,74,rect(0,0,130,74,"url(#cinder)"),2)
    p.send("scar",0,0,size=(640,360),show="play",alpha="scar")


def opponent(p):
    # The same inlays as the sight. Anchor the lock beside the life bar
    # so it is still visible against a bright ring or a moving target.
    seal=rect(0,0,58,16,"url(#coal)")
    for i in range(4):
        seal+=group(10,8,line("M-1.6 -5L0 -2L1.6 -5Z",SHADOW,.48,PAPER),angle=90*i)
    seal+=type_line(34,10.6,"LOCKED",6.92,GOLD,tracking=.49)
    p.die("lock",58,16,seal)
    for big,w,y in ((False,184,319),(True,344,308)):
        field="boss" if big else "duel"
        text=type_line(w/2,16,"The Widow in the Hull",12.41,PAPER,ROMAN,tracking=.42)if big else ""
        board=rect(0,0,w,39,"url(#shade)")
        board+=text+line(f"M12 22H{w-12}L{w-4} 25.5L{w-12} 29H12L4 25.5Z",GOLD,.65,INK)
        board+=finial(9,25.5,.77)+finial(w-9,25.5,.77)
        p.center(field,y,w,39,board,show=field)
        p.send("lock",(640-w)/2-56,y+17.5,show="lock 2" if big else "lock 1")
        p.die(field+"_bar",w-27,5,rect(0,0,w-27,5,"url(#blood)"))
        p.send(field+"_bar",(640-w)/2+13.5,y+23,size=(w-27,5),show=field,control="fill ui_enemy x")
    for i,label in enumerate(("Leadsman","Bell diver","Powder keeper")):
        p.center("enemy"+str(i),321,175,18,type_line(87.5,13.3,label,9.34,PAPER,ROMAN,
                      tracking=.46),show=f"rival {i+1}")
    for i,desc in enumerate(("LOW TIDE","HIGH TIDE")):
        ribbon=rect(0,0,143,13,"url(#coal)")
        ribbon+=type_line(71.5,9.3,desc,7.23,ICE if i else GOLD,tracking=1.67)
        p.center(f"high{i}",300,143,13,ribbon,show=f"phase {i+1}")


def pause(p):
    p.die("veil",32,32,rect(0,0,32,32,SHADOW,.791),1)
    p.send("veil",0,0,size=(640,360),show="pause")
    b=group(198,22,tideclock(13.4))
    b+=type_line(198,64,"Paused",21,PAPER,SERIF,tracking=1.1)
    b+=divider(16,76,364)
    columns=[("Move","W A S D","Left stick"),("Look","Mouse   /   arrows","Right stick"),
        ("Run","Shift","East button"),
        ("Evade","Space","South button"),("Lock on","F   /   middle mouse","Right stick click"),
        ("Change target","C","D-pad left or right"),("Light strike","J   /   left mouse","RB"),
        ("Heavy cut","K   /   right mouse","RT"),("Harpoon","R","LT"),("Drink","Q","LB"),
        ("Use or rest","E","North button"),("Find the way","Hold G","D-pad down")]
    for i,(what,key,button) in enumerate(columns):
        y=94+13.98*i
        b+=type_line(26,y,what,8.34,GOLD,align="start")
        b+=type_line(155,y,key,8.22,PAPER,align="start")
        b+=type_line(368,y,button,8.22,ICE,align="end")
    b+=divider(13,259,370)
    b+=type_line(198,276,"P  /  BACK     Resume       ·       H     Hide display       ·       Esc     Quit",8.13)
    b+=type_line(198,299,"Rest at a pump to save. Quitting discards later progress.",7.54,SALT)
    p.center("pause",18,396,310,b,show="pause")


def cinema(p):
    p.die("blind",8,8,rect(0,0,8,8,"#050709"),1)
    for y in (0,331):p.send("blind",0,y,size=(640,29),show="film",alpha="box")
    p.panel("skip",515,335,117,18,type_line(106,12,"ENTER  /  START     Skip",7.2,SALT,
            tracking=.21,align="end"),show="film",alpha="box")
    p.die("black",12,12,rect(0,0,12,12,"#050709"),1)
    p.send("black",0,0,size=(640,360),alpha="fade")
    p.die("caption",193,18,rect(0,0,193,18,"url(#coal)"),2)
    p.send("caption",72,284,size=(496,32),show="caption",alpha="voice")
    lines=[
        "The sea had climbed a hundred steps by morning.",
        "I went up to bring my sister home.",
        "She was the last of the lock-keepers.",
        "They rang the warning bell from the west.",
        "The hulls hung from the roof. Their crews still stood watch.",
        "There. The wreck where I came ashore.",
        "You took your time.",
        "If I let go, who holds back the sea?",
        "The lower lock has given way.",
        "I can still feel the chain.",
        "Cut it, and they drown.",
        "For a moment she was weightless.",
        "Then the tide took the lower streets.",
        "Give me the other end.",
        "By morning there were two keepers."
    ]
    for i,title in enumerate(lines,1):
        p.center("line"+str(i),289,420,22,type_line(210,15.3,title,10.06,PAPER,ROMAN),
                 show=f"caption {i}",alpha="voice")
    b=rect(0,0,520,82,"url(#wolf)")
    b+=divider(67,5,386)+finial(260,5)
    b+=type_line(260,24,"Who holds back the tide?",13,PAPER,ROMAN,tracking=.26)
    for x,key,phrase in [(140,"J   /   RB","Cut her free. Flood the harbour."),
                         (382,"E   /   Y","Share the chain. Hold the sea.")]:
        b+=type_line(x,43,key,8.93,GOLD,tracking=.89)
        b+=type_line(x,61,phrase,9.72,PAPER)
    p.center("choice",264,520,82,b,show="choice")
    for i,(key,phrase,sub) in enumerate([
        ("sink","Taken by the sea","ENTER   /   START       Return to the last landing"),
        ("cut","The drowned streets","The chain parts. Your sister is free."),
        ("hold","The second keeper","The harbour wakes to dry streets.")
    ]):
        b=rect(0,0,420,93,"url(#shade)")
        b+=type_line(210,39,phrase,22,"#e2af97"if i==0 else PAPER,SERIF,tracking=1.16)
        b+=divider(60,49,300)+finial(210,49,.92)
        b+=type_line(210,70,sub,9.43,PAPER,ROMAN)
        if i:b+=type_line(210,85,"Esc     Quit",7.83,SALT,tracking=.32)
        p.center(key,110 if i==0 else 189,420,93,b,show=f"end {i+1}",alpha="endfade")
