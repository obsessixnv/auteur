"""Cast gates, mooring chain and the brine that rises around the oar."""
from math import cos, sin, tau

from foundry import X,Y,Z,angle_at,plus


def portcullis(m,width):
    """Double-sided running slab in the 70 cm clear channel at each gate."""
    r=.5*width+.123
    count=round(width/.53)
    for i in range(-count//2,(count+1)//2+1):
        x=i*r/((count+1)//2)
        outer=abs(i)==(count+1)//2
        y=.32-(.062 if i%2 else 0)
        m.beam("patina" if outer else "wrought",(x,y,0),(x,5.732,0),.215 if outer else .132,.199)
        m.bowl("edge",[(-.128,.014,.014,x,0),(y-.097,.128,.124,x,0),
                       (y,.106,.114,x,0),(y+.075,.079,.086,x,0)],6,smooth=False)
        if i%2==0:
            for z in (-.11,.11):
                m.beam("brass",(x,.951,z),(x,4.889,z),.023,.024)
            for y in (1.182,4.6):
                m.torus("patina",(x,y,0),Y,.126,.024,10,5)
    for k,y in enumerate((.559,.844,2.411,4.918,5.386)):
        for s in (-1,1):
            z=s*.154
            m.beam("wrought" if k!=1 else "brass",(-r-.12,y,z),(r+.12,y,z),.137,.085,Y)
            for i in range(-count//2,(count+1)//2+1):
                x=i*r/((count+1)//2)
                m.pin("edge" if k%2 else "brass",(x,y,z),(x,y,s*.228),.042,.031,6,smooth=False)
    for s in (-1,1):
        z=.242*s
        # The teeth of a tide clock are the same device as the wheel's index.
        for name,radius,bar in (("patina",.964,.066),("brass",.801,.021),
                                 ("wrought",.443,.097),("coal",.346,.022)):
            m.torus(name,(0,2.639,z),Z,radius,bar,32,5)
        for i,a in enumerate(angle_at(12)):
            v=(cos(a),sin(a),0)
            p=(0,2.639,z)
            m.beam("brass",plus(p,v,.519),plus(p,v,1.207 if i%3==0 else .914),.051,.045,Z)
            q=plus(p,v,.978)
            m.pin("edge",q,plus(q,Z,.092*s),.051,.032,n=6,smooth=False)
        m.beam("brass",(0,2.363,z),(0,3.184,z),.125,.094)
        m.beam("coal",(0,2.443,z+.051*s),(0,3.027,z+.051*s),.031,.016)
        for j in (-1,1):
            m.beam("patina",(j*.707,3.352,z),(j*(r-.076),5.429,z),.091,.084,Z)
            m.beam("patina",(j*.793,2.02,z),(j*(r-.087),.516,z),.094,.083,Z)
            m.tube("brass",[(j*x,y,z) for x,y in
               ((.12,2.661),(.201,2.685),(.341,2.846),(.311,3.032))],[.036,.051,.041,.013],7)


def links(m,n=4):
    """One unit of span. Four links meet across every division."""
    for k in range(n):
        coat="edge" if k%2==0 else "patina"
        # Link length and wire section account for the nominal .52 m
        # world length of a whole span. Only its Z component will scale.
        v=Y if k%2 else X
        axis=X if k%2 else Y
        path=[]
        for side in (-1,1):
            for i in range(9):
                angle=(i/8+.5*(1+side))*tau/2
                z=-(k+.5-.381*side+.254*sin(angle))/n
                path.append(plus((0,0,z),v,.033*cos(angle)))
        m.tube(coat,path,.0097,7,prefer=axis,cycle=True)
    m.pin("brine",(0,0,0),(0,0,-1),.0053,n=5)


def crest(m):
    """Thin curling brine span, used on the foam front and the warning well."""
    for k in range(10):
        z0=-k/10;z1=-(k+1)/10
        a=.293+.137*sin(1.7*k)+.053*sin(.87*k)
        b=.293+.137*sin(1.7*(k+1))+.053*sin(.87*(k+1))
        m.sheet("patina",(-.113,-.132,z0),(-.113,-.132,z1),(.029,b,z1),(.029,a,z0),double=True)
        m.sheet("brine",(.028,a-.054,z0),(.028,b-.054,z1),(.047,b+.036,z1),(.047,a+.036,z0),double=True)
        m.sheet("brine",(.087,.009,z0),(.087,.009,z1),(.213,.004,z1),(.213,.004,z0),double=True)
        if k%3==0:
            m.sheet("tallow",(.021,a,z0),(.034,b,z1),(.149,a+.139,z0-.031),double=True)


def spark(m,hot):
    m.tube("coal" if hot else "brine",[(0,0,z)for z in (0,-.17,-.87,-1)],
           [.002,.013,.009,.001],6)


def threshold(m):
    for radius,coat,d in ((.502,"brass",.021),(.626,"wrought",.056),(.696,"coal",.008)):
        m.torus(coat,(0,.032,0),Y,radius,d,32,6)
    m.beam("brass",(0,.084,.359),(0,.084,-.437),.052,.049)
    for s in (-1,1):
        m.beam("coal",(0,.091,-.424),(.233*s,.091,-.107),.035,.035,Y)
        for i in range(9):
            a=s*(.137+i*.328)
            p=(sin(a),0,cos(a))
            m.pin("patina",plus((0,.027,0),p,.612),plus((0,.027,0),p,.909 if i%2 else .837),.043,.006)
