"""Hand-sewn shoes and ankle assemblies for the walking orders."""
from math import cos, pi, sin, tau

from host_art import Host, bead, path


def _sabat(g,last):
    # The first three lames overlap as the boot bends. Their bright
    # lower lips curl back in towards the darker plate at each side.
    for i in range(3):
        def lame(u,v):
            a=last(.31*(u-.5),.4+i*.1)
            b=last(.31*(u-.5),.5+i*.1)
            x,y,z=[x+(y-x)*v for x,y in zip(a,b)]
            q=abs(2*u-1)
            return x*1.11,y+.022*(1-q*q)-.012*i*q,z-.017+.005*v
        g.grid(lame,12,4,"iron",back=True)
        g.thread(path(12,lambda t:lame(t,.063)),.009,"brass",5)
        for t in (.067,.933):
            bead(g,lame(t,.38),.009,"edge")
    for s in (-1,1):
        g.thread([(s*.125,-.099,-.22),(s*.142,-.071,-.167),
                  (s*.126,-.035,-.106),(s*.111,.074,.014)],
                 [.022,.018,.011,.029],"brass",6)
        g.thread([(s*.103,-.041,.033),(s*.108,-.083,.116),
                  (s*.044,-.1,.166)],[.034,.024,.014],"iron",7)
        bead(g,(s*.133,-.061,-.19),.018,"gold")
        bead(g,(s*.112,-.084,.124),.014,"brass")


def _cuisses(g):
    g.ring(-.217,.193,.21,.115,"sutured",.028,20,"brass")
    for s in (-1,1):
        # Skirt plates hang from external hinge discs on the thigh.
        def shell(u,v):
            a=s*(.646+1.771*u-.336*v)
            depth=.192+.022*v+.011*sin(9*u+3*v)
            return (depth*sin(a),-.111-.285*v+.063*v*cos(tau*u),
                    -.042+.063*v-depth*cos(a))
        g.grid(shell,11,7,"iron",back=True)
        for v in (.04,.92):
            g.thread(path(12,lambda t:shell(t,v)),.016,"brass",6)
        for u in (.088,.437,.82):
            g.thread([shell(u,.074),shell(u,.288),shell(u,.572),shell(u,.94)],
                     [.008,.019,.016,.005],"brass" if u==.437 else "patina",6)
            bead(g,shell(u,.775),.016,"edge")
        g.thread([(s*.158,-.149,-.041),(s*.221,-.149,-.041)],.051,"iron",11)
        bead(g,(s*.221,-.149,-.041),.029,"gold")
    g.ring(-.467,.144,.146,.069,"braid",.024,14,"brass")


def _shins(g):
    # A point over the kneecap feeds into five deep flutes and an
    # overlapping ankle cuff. Leave clear space under the knee bend.
    def shell(u,v):
        q=2*u-1
        radius=.164+.017*sin(4*v)-.031*v**3
        a=1.392*q
        y=.026-.463*v+.093*(1-v)*(1-abs(q))+.048*abs(q)*v
        z=.019-(radius+.022+.012*cos(5*pi*q))*cos(a)
        return radius*sin(a),y,z
    g.grid(shell,21,9,"iron",back=True,reverse=True)
    for k in range(5):
        u=.112+.194*k
        g.thread(path(8,lambda t:shell(u,t)),.011,"brass" if k%2==0 else "patina",6)
    for v in (.038,.12,.934):
        g.thread(path(16,lambda t:shell(t,v)),.014 if v!=.12 else .006,
                 "gold" if v==.038 else "brass",6)
    for s in (-1,1):
        g.thread([(s*.133,-.042,.002),(s*.177,-.038,.002)],
                 [.075,.051],"brass",13)
        bead(g,(s*.178,-.038,.002),.029,"iron")
        for j in range(4):
            bead(g,shell(.5+s*.476,.183+j*.204),.012,"edge")
    g.gem((0,-.091,-.181),.042,.109,"brass")
    g.gem((0,-.088,-.199),.024,.069,"lacquer")
    g.ring(-.474,.121,.137,.071,"iron",z=.012,n=18,edge="gold")
    for s in (-1,1):
        g.thread([(s*.071,-.059,.128),(s*.056,-.208,.194),
                  (s*.044,-.303,.179),(s*.026,-.461,.136)],
                 [.024,.017,.011,.021],"brass",6)
        for k in range(3):
            y=-.201-.044*k
            g.thread([(s*.065,y,.186),(-s*.044,y+.036,.186)],
                     .009,"leather",5)


def shoe(heavy):
    g=Host()
    w=.142 if heavy else .069
    toe=.347 if heavy else .207
    heel=.165 if heavy else .085
    h=.168 if heavy else .096
    # A level welt, sloping instep and round heel. The matching support
    # measurements in host.ts are taken relative to this ankle pivot.
    levels=[
        (-1,.86,.97,.94),(-.935,1,1,1),(-.819,.992,1,1),(-.761,.949,.986,.94),
        (-.629,.974,.989,.94),(-.488,.969,.876,.946),(-.294,.888,.662,.929),
        (-.014,.836,.418,.881),(.227,.861,.347,.797),(.463,.801,.293,.693),
        (.628,.872,.318,.71)
    ]
    def last(u,v):
        j=round(v*(len(levels)-1))
        y,r,f,b=levels[j]
        angle=tau*u
        a,c=sin(angle),cos(angle)
        depth=.5*(heel*b+toe*f)
        z=heel*b-depth-depth*c
        rise=.053*sin(5*angle+.28*j) if j>=4 else 0
        return (w*r*a*(1+.124*c),h*(y+rise),z)
    def leather(i,j):
        if j==0:return "black"
        if j==1:return "brass" if heavy else "sutured"
        if j==2:return "night"
        return "iron" if heavy else "leather"
    rows=g.grid(last,14,len(levels)-1,leather,wrap=True)
    for i in range(14):
        g.face([(0,-h,0),rows[0][i],rows[0][i+1]],"black")
    for j in range(4 if heavy else 3):
        t=(4+j)/(len(levels)-1)
        def strap(u):
            x,y,z=last(.396*(u-.5),t)
            return x*1.022,y+.36*h*(1-abs(u-.5)*2),z-.003
        g.thread(path(7,strap),.008 if heavy else .005,"gold" if heavy else "bound",5)
    g.ring(.383*h,w*.889,.81*heel,.281*h,"sutured",edge="brass")
    if heavy:
        _sabat(g,last)
    g.save("sabat" if heavy else "shoe","Turned sole, rolled heel and individually vaulted straps")


def legs(heavy):
    shoe(heavy)
    for j in range(2):
        g=Host()
        length=(.602,.581)[j] if heavy else (.457,.441)[j]
        width=(.177,.139)[j] if heavy else (.097,.069)[j]
        levels=([(-1.04,.502),(-.98,.653),(-.904,.796),(-.842,.743),(-.786,.861),
                 (-.634,.854),(-.59,.927),(-.553,.814),(-.47,.982),(-.377,1.062),
                 (-.283,1),(-.213,1.101),(-.108,1.05),(.022,.939),(.128,.586)] if j==0 else
                [(-1.087,.711),(-.981,.778),(-.886,.711),(-.8,.822),(-.733,.701),(-.624,.83),
                 (-.566,.973),(-.436,1.041),(-.396,1.126),(-.238,1.144),
                 (-.178,1.095),(-.131,.96),(-.088,.974),(-.059,.86),(.018,.833),(.148,.54)])
        cuts=[(length*t,r*width,r*width*1.076,.27*width*max(0,sin(-t*pi)))for t,r in levels]
        g.pleat(cuts,("iron"if j else "night") if heavy else ("leather" if j else "pall"),
                12,depth=.006 if heavy else .004)
        if heavy and not j:
            _cuisses(g)
        if j:
            for t,k in ((-.255,1.18),(-.763,.866)):
                g.ring(length*t,width*k,width*k*1.11,width*.435,"sutured",.011,12,
                       "brass" if heavy else "black")
            if heavy:
                _shins(g)
            else:
                g.thread([(0,-.09,-.082),(.024,-.188,-.075),(-.016,-.254,-.062),
                          (0,-.336,-.048)],.005,"bound",4)
        g.save((("stock","greave") if heavy else ("knee","shin"))[j],
               "An articulated layer of the traveller's boots and wrinkled breeches")
