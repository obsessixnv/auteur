"""Small-scale elaboration of processional floors, channels and windows."""
from math import cos,sin,pi,tau
from castle.stonework import O,Y,Z,X,add,sub,mul,offset
from castle.gothic import wheel,pier,band,lancet
from castle.rigging import spar,canvas,line,lantern


UP=(X,(0,0,-1),Y)


def compass(g,c,r,*,metal="bronze",dark="cold",broken=True,points=24,order=2):
    """A tide gauge inlaid into the floor. The long point faces the main lock."""
    with g.frame(c,axes=UP):
        start=-pi*.31 if broken else 0
        end=pi*1.31 if broken else tau
        for rr,width,mat,z in ((1.02,.148,dark,.001),(.93,.026,metal,.006),(1.095,.019,metal,.007),
                                (.712,.139,dark,.001),(.649,.025,metal,.005),(.799,.019,metal,.007)):
            g.ring(mat,(0,0,z),rr*r,width*r,.021,steps=points*2,flush=True)
        for i in range(points):
            a=i*tau/points
            u,v=cos(a),sin(a)
            lo=.822*r
            hi=(1.181 if i%6==0 else .927)*r
            w=(.047 if i%6==0 else .024)*r
            with g.frame(axes=((u,v,0),(-v,u,0),Z)):
                g.prism(metal,[(lo,0),((lo+hi)*.5,-w),(hi,0),((lo+hi)*.5,w)],.006,.021)
                if i%2==0:
                    g.box(metal,(.73*r,0,.012),(.073*r,.009*r,.018),omit="n")
        if order:
            g.ring(metal,(0,0,.003),.497*r,.039*r,.024,steps=points*2,start=start,end=end,flush=True)
            g.ring(dark,(0,0,-.002),.441*r,.069*r,.022,steps=points*2,start=start,end=end,flush=True)
            g.ring(metal,(0,0,.004),.16*r,.023*r,.022,steps=points*2,flush=True)
        if order>=2:
            for j in range(12):
                a=j*pi/6
                if broken and 8<=j<=10:
                    continue
                u,v=cos(a),sin(a)
                with g.frame(axes=((u,v,0),(-v,u,0),Z)):
                    g.prism(metal,[(.227*r,0),(.438*r,-.033*r),(.562*r,0),(.438*r,.033*r)],.009,.024)


def channel(g,p,length,width=.38,*,turn=0,m="iron",slots=0,wet=True):
    """Longitudinal floor drain in local Z. Lip, wet black throat and grate."""
    with g.frame(p,turn=turn):
        g.box("brine" if wet else "black",(0,.001,0),(width,.012,length),omit="b")
        for s in (-1,1):
            g.box(m,(s*width*.5,.014,0),(.067,.041,length),omit="b")
        if slots:
            for i in range(slots):
                z=((i+.5)/slots-.5)*length
                g.box(m,(0,.02,z),(width,.043,.043),omit="b")


def cascade(g,c,w,h,*,m="sluice",lip=.29,section=12):
    """Vertical discharge with a turning lip and broken overfall at the foot."""
    with g.frame(c):
        def p(i,j):
            x=(i/section-.5)*w
            s=sin(i*2.7)*.036*w
            y=(0,.07*h,.46*h,.91*h,.994*h,h)[j]
            inc=(.22,.11,.053,.041,.016,0)[j]
            x*=1+inc
            z=(.28,.25,.13,.083,.045,0)[j]*lip*3.4+s
            return x,y,z
        for i in range(section):
            for j in range(5):
                a,b,c1,d=p(i,j),p(i+1,j),p(i+1,j+1),p(i,j+1)
                g.tri(m,a,b,c1)
                g.tri(m,a,c1,d)
        for i in range(7):
            x=cos(1.38*i)*w*.36
            k=sin(i+.78)*.074
            g.pole("surf",(x,h*.19,.28*lip),(x+k,.04,lip*.92),w*.0092,
                   r2=w*.023,sides=5,cap=False)


def ribbed_vault(g,c,span,run,rise,*,bands=3,cover="wall"):
    """Battered barrel vault over Z. Rib feet can land in the side walls."""
    from castle.gothic import arch_points
    with g.frame(c):
        r=span*.5
        a=arch_points(r,rise,.23,10)
        for s in (-1,1):
            for (x,y),(u,v) in zip(a,a[1:]):
                g.quad(cover,(x*s,y,-run*.5),(u*s,v,-run*.5),(u*s,v,run*.5),(x*s,y,run*.5),flip=s<0)
        for j in range(bands+1):
            z=(j/bands-.5)*run
            with g.frame((0,0,z)):
                band(g,"stone",r,rise,.31,-.24,.24,steps=9)
                band(g,"stone",r-.09,rise-.09,.13,-.126,.126,steps=9)
