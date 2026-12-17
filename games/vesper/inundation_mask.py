"""The drowned ferryman. A corroded figurehead above the tide lock."""
from math import cos, exp, hypot, pi, sin, tau

from workshop import art
from inundation_copper import Carver, bezel


def crease(m,quad,mat):
    m.face(quad[:3],mat)
    m.face([quad[0],quad[2],quad[3]],mat,uvs=((0,1),(1,0),(0,0)))


def brow(m):
    """The socket and cheek are chased out of the same sheet of bronze."""
    # Chin to forehead. Separate polychrome fillets reinforce the eyelids.
    profile=((-1.764,.181,.644,.311),(-1.653,.557,.759,.416),
         (-1.432,.823,.851,.586),(-1.211,1.044,.819,.738),
         (-1.107,1.126,.809,.821),(-.887,1.246,.923,.937),
         (-.741,1.282,.946,.978),(-.516,1.331,.93,.983),
         (-.291,1.405,.927,.949),(-.088,1.485,.96,.936),
         (.072,1.488,.917,.896),(.218,1.466,.827,.891),
         (.381,1.462,.883,.879),(.594,1.417,.966,.891),
         (.861,1.373,.996,.829),(1.032,1.291,.97,.798),
         (1.362,1.134,.869,.679),(1.591,.823,.779,.581),
         (1.739,.347,.678,.346))
    grid=[]
    for y,w,base,depth in profile:
        row=[]
        for i in range(-14,15):
            a=i*pi/28
            x=w*sin(a)
            def boss(u,v,h,d):
                return exp(-((abs(x)-u)/h)**2-((y-v)/d)**2)
            orbital=.391*boss(.713,.174,.431,.261)
            cheek=.238*boss(.791,-.223,.397,.401)
            ridge=.183*boss(.581,.458,.516,.193)
            chin=.146*boss(.001,-1.34,.514,.237)
            brow=.151*boss(.133,.622,.254,.513)
            groove=.137*boss(.611,-.697,.147,.329)
            z=base+depth*cos(a)+cheek+ridge+brow+chin-orbital-groove
            row.append((x,y,z))
        grid.append(row)
    def soft(i,j):
        dx=art.sub(grid[j][min(28,i+1)],grid[j][max(0,i-1)])
        dy=art.sub(grid[min(len(grid)-1,j+1)][i],grid[max(0,j-1)][i])
        return art.unit(art.cross(dx,dy))
    for j in range(len(grid)-1):
        for i in range(28):
            for f in (((i,j),(i+1,j),(i+1,j+1)),((i,j),(i+1,j+1),(i,j+1))):
                tri=[grid[v][u] for u,v in f]
                # Chisel planes show on the cheek but do not divide the forehead.
                n=art.normal(*tri)
                normals=[art.unit(art.lerp(n,soft(u,v),.791)) for u,v in f]
                m.face(tri,'salt',normals=normals,
                       uvs=[(.5+x*.319,.503-y*.264) for x,y,z in tri])
    for s in (-1,1):
        # The broken eyes are laid in obsidian and gilded on their upper edge.
        line=[(.263,.227,1.955),(.491,.134,1.89),(.772,.109,1.841),
              (.994,.132,1.667),(1.189,.294,1.481)]
        for i,(p,q) in enumerate(zip(line,line[1:])):
            u,y,z=p
            v,h,w=q
            lip=(.012,.094,.116,.068,.011)
            m.face([(s*u,y-lip[i],z),(s*v,h-lip[i+1],w),
                    (s*v,h+lip[i+1],w),(s*u,y+lip[i],z)][::s],'black')
            m.span((s*u,y+lip[i],z+.017),(s*v,h+lip[i+1],w+.016),.081,.059,'gold')
            m.span((s*u,y-lip[i],z+.031),(s*v,h-lip[i+1],w+.039),.064,.051,'copper')
        m.span((.347*s,.431,1.979),(.877*s,.527,1.852),.147,.143,'shadow')
        m.span((.873*s,.527,1.844),(1.32*s,.391,1.279),.119,.141,'shadow')
        m.span((.703*s,.021,1.953),(.704*s,-.23,1.983),.044,.043,'gold')
        m.span((.704*s,-.218,1.973),(.767*s,-.657,1.832),.047,.048,'gold')
        m.disk(.768*s,-.664,1.843,.053,'gold',7)
        # The upper rim traps a thin seam of the lantern glass.
        m.span((s*.48,.194,1.914),(s*.769,.193,1.875),.023,.022,'ember')
        m.span((s*.768,.19,1.876),(s*.971,.187,1.714),.021,.019,'ember')
        m.disk(.768*s,-.664,1.857,.019,'ember',7)
        # Narrow dark nostrils, just below the projecting ridge.
        m.span((s*.139,-.484,2.127),(s*.302,-.468,2.104),.046,.058,'black')
        m.span((s*.31,-.457,2.117),(s*.261,-.528,2.131),.038,.052,'copper')
    # The long nose flares over a pair of concave nostrils. The stone ridge
    # emerges from the eye sockets and wraps beneath the tip.
    rows=((-.634,.119,1.658,1.929),(-.579,.213,1.68,2.132),
          (-.519,.302,1.663,2.238),(-.417,.381,1.679,2.346),
          (-.335,.336,1.694,2.377),(-.276,.249,1.718,2.343),
          (-.119,.201,1.764,2.279),(.194,.201,1.718,2.192),
          (.328,.224,1.674,2.116),(.574,.292,1.694,2.031),
          (.678,.31,1.723,1.89))
    prev=None
    for j,(y,w,base,peak) in enumerate(rows):
        row=[]
        for i in range(-6,7):
            a=i*pi/12
            lobe=.112*exp(-((abs(i)-3.64)/1.227)**2-((y+.413)/.119)**2)
            hole=.137*exp(-((abs(i)-2.94)/1.082)**2-((y+.516)/.059)**2)
            z=base+(peak-base)*cos(a)**1.318+lobe-hole
            row.append((w*sin(a),y,z))
        if prev:
            for i in range(12):
                mat='stone' if i in (5,6) else 'salt'
                crease(m,[prev[i],prev[i+1],row[i+1],row[i]],mat)
        prev=row
    # The closed lips are two curves cut in bronze. A dark line separates
    # their rolled edges and runs into the shadow on either cheek.
    for s in (-1,1):
        prev=None
        for i in range(9):
            u=i/8
            x=s*.581*u
            h=-.936+.026*sin(4.65*u)-.066*u
            w=(1-u*u)**.726+.021
            z=1.96-.314*u*u
            k=.016*cos(u*9.16)
            row=[(x,h+w*v,z+w*d) for v,d in
                 ((-.164,-.201),(-.101,-.024),(-.043,.088),(-.017,.023),
                  (0,.047),(.058,.093),(.114-k,.038),(.176,-.116))]
            if prev:
                for j,mat in enumerate(('salt','salt','copper','black','copper','copper','salt')):
                    crease(m,[prev[j],row[j],row[j+1],prev[j+1]][::s],mat)
            prev=row


def plume(m,points,mat,rim='gold'):
    """A rib of raised gilding divides the folded surfaces of a fin."""
    prev=None
    for i,(x,y,z,w) in enumerate(points):
        a,b=points[max(0,i-1)],points[min(len(points)-1,i+1)]
        dx,dy=b[0]-a[0],b[1]-a[1]
        scale=w/hypot(dx,dy)
        row=[(x-dy*scale*t,y+dx*scale*t,z+w*d) for t,d in
             ((-1,-.28),(-.141,.288),(.114,.273),(1,-.34))]
        if prev:
            for j in range(3):
                crease(m,[prev[j],row[j],row[j+1],prev[j+1]],rim if j==1 else mat)
        prev=row


def crown(m):
    """Water leaves sweep back to the rim of the tide indicator."""
    for s in (-1,1):
        for i in range(6):
            if s<0 and i==3:
                continue
            w=.309-i*.019
            x=s*(.11+i*.276)
            c=i*.216
            plume(m,[(x,1.131-.209*c,1.857-.246*c,w),
                 (x+s*.246,1.807-.209*c,1.733-.41*c,w*1.167),
                 (x+s*.379,2.479-.623*c,1.395,w*.782),
                 (x+s*(.197+.471*c),2.911-.671*c,1.113,w*.018)],
                 'copper' if i%2 else 'river')
        for i in range(5):
            r=i*.278
            plume(m,[(s*(1.231-.193*r),.558-.564*i,1.289,.331),
                     (s*(1.691-.124*r),.336-.464*i,1.543,.356),
                     (s*(2.069-.416*r),.417-.49*i,1.314,.27),
                     (s*(2.464-.671*r),.674-.592*i,1.176,.192),
                     (s*(2.767-.977*r),.516-.722*i,.997,.026)],
                  'copper' if i%3==0 else 'salt')
        for i in range(4):
            if i==2 and s>0:
                continue
            x=s*(.102+i*.246)
            plume(m,[(x,-1.469+.064*i,1.457-.061*i,.151),
                     (x+s*.171,-1.792,1.527,.202),
                     (x+s*.069,-2.131,1.411,.147),
                     (x+s*.377,-2.863+.171*i,1.127,.027)],'river')
    # The weather has eaten through one of the fillets. A loose length
    # survives, wound round the broken diadem.
    for i in range(4):
        t=i*.211
        m.span((-1.951+t,1.623+.477*t,1.427),
               (-1.949+t+.214,1.698+.481*t,1.417),.044,.037,'gold')
    for s in (-1,1):
        m.span((0,1.09,2.021),(s*.864,1.316,1.674),.161,.163,'gold')
        m.span((s*.846,1.317,1.697),(s*1.357,.924,1.332),.147,.147,'gold')
    bezel(m,0,1.457,[(.462,1.294,'iron'),(.453,1.903,'lead'),(.321,2.011,'gold'),
           (.277,2.108,'copper'),(.274,1.848,'iron')],12)
    m.disk(0,1.457,2.033,.33,'river',12)
    m.disk(0,1.457,2.044,.228,'moon',12)
    for k in range(8):
        a=tau*k/8
        m.span((.153*sin(a),1.457+.153*cos(a),2.058),
               (.327*sin(a),1.457+.327*cos(a),2.06),.039,.042,'gold')
    m.disk(0,1.457,2.065,.149,'river',16)
    m.disk(0,1.457,2.071,.103,'black',12)
    m.disk(-.039,1.512,2.078,.031,'moon',8)


def ferryman(height):
    """A luminous stone set into the face of the lock hangs below a storm light."""
    m=Carver()
    with m.at(0,9.331-height,-.671):
        m.disk(0,0,.594,2.78,'black',40)
        bezel(m,0,0,[(3.281,-.042,'iron'),(3.229,.656,'river'),
               (3.119,.826,'gold'),(2.951,.797,'lead'),(2.789,.843,'copper'),
               (2.692,.931,'gold'),(2.494,.918,'black'),(2.438,.761,'iron')],48)
        brow(m)
        crown(m)
        for k in range(24):
            a=tau*k/24
            def p(r,z):
                return r*cos(a),r*sin(a),z
            if k not in (2,11,15,16,19,21):
                m.pipe(p(3.141,.331),p(3.384+.613*(k%2),.338),.166,'copper',6,tip=.041)
            m.disk(*p(2.878,.868),.084,'gold',6)
    # The old hurricane lamp remains on the original lighting anchor.
    m.lathe(0,0,[(-.741,.137,'copper'),(-.417,.392,'iron'),(-.288,.461,'gold'),
           (.331,.437,'ember'),(.417,.513,'gold'),(.542,.544,'lead'),
           (.809,.191,'copper'),(1.217,.047,'gold')],8)
    for k in range(8):
        a=tau*(k+.5)/8
        m.span((.434*sin(a),-.336,.437*cos(a)),(.419*sin(a),.378,.419*cos(a)),
               .067,.071,'iron')
    m.pipe((0,.749,0),(0,4.319,0),.059,'iron',6)
    return m
