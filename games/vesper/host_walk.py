"""Hand-sewn shoes and ankle assemblies for the walking orders."""
from math import cos, pi, sin, tau

from host_art import Host, bead, path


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
        for i in (-1,1):
            bead(g,(i*w*.796,-h*.477,-toe*.618),.022,"gold")
    g.save("sabat" if heavy else "shoe","Turned sole, rolled heel and individually vaulted straps")


def legs(heavy):
    shoe(heavy)
    for j in range(2):
        g=Host()
        length=(.602,.581)[j] if heavy else (.457,.441)[j]
        width=(.157,.12)[j] if heavy else (.097,.069)[j]
        levels=([(-1.04,.502),(-.98,.653),(-.904,.796),(-.842,.743),(-.786,.861),
                 (-.634,.854),(-.59,.927),(-.553,.814),(-.47,.982),(-.377,1.062),
                 (-.283,1),(-.213,1.101),(-.108,1.05),(.022,.939),(.128,.586)] if j==0 else
                [(-1.087,.711),(-.981,.778),(-.886,.711),(-.8,.822),(-.733,.701),(-.624,.83),
                 (-.566,.973),(-.436,1.041),(-.396,1.126),(-.238,1.144),
                 (-.178,1.095),(-.131,.96),(-.088,.974),(-.059,.86),(.018,.833),(.148,.54)])
        cuts=[(length*t,r*width,r*width*1.076,.27*width*max(0,sin(-t*pi)))for t,r in levels]
        g.pleat(cuts,("iron"if j else "night") if heavy else ("leather" if j else "pall"),
                12,depth=.006 if heavy else .004)
        if j:
            for t,k in ((-.255,1.18),(-.763,.866)):
                g.ring(length*t,width*k,width*k*1.11,width*.435,"sutured",.011,12,
                       "brass" if heavy else "black")
            if heavy:
                def shell(u,v):
                    q=2*u-1
                    return (q*width*(1.015-.42*v),-.037-.318*v+.085*abs(q),
                            width*(-1.25+.43*q*q+.146*v))
                g.grid(shell,8,4,"iron",back=True)
                g.thread(path(8,lambda u:shell(u,.108)),.008,"gold")
                g.gem((0,-.153,-1.25*width),.042,.089,"brass")
            else:
                g.thread([(0,-.09,-.082),(.024,-.188,-.075),(-.016,-.254,-.062),
                          (0,-.336,-.048)],.005,"bound",4)
        g.save((("stock","greave") if heavy else ("knee","shin"))[j],
               "An articulated layer of the traveller's boots and wrinkled breeches")
