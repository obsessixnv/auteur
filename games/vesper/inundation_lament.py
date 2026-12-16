"""The mourners. Votive sculptures at the two drowned watch courts."""
from math import cos, pi, sin, tau

from workshop import art
from inundation_copper import Carver
from inundation_swell import LEVEL


def patch(m,a,b,c,d,mat):
    m.face([a,b,c],mat)
    m.face([a,c,d],mat,uvs=((0,1),(1,0),(0,0)))


def drape(m,rows,mat,*,sweep=0,n=28):
    """Elliptical courses. Folds migrate as they fall from the waist to the shoe."""
    prev=None
    for j,(y,x,z,w,d,r,offset) in enumerate(rows):
        pts=[]
        for i in range(n):
            a=tau*i/n
            corrugation=r*(.73*sin(9*a+offset)+.51*sin(5*a+offset*.74)+.33*cos(3*a+1))
            amp=1+corrugation
            h=y+sweep*(.53*cos(3*a+j*.264)+.38*cos(a+.871))
            pts.append((x+w*amp*sin(a),h,z+d*amp*cos(a)))
        if prev:
            for i in range(n):
                patch(m,prev[i-1],prev[i],pts[i],pts[i-1],mat)
        prev=pts
    for i in range(n):
        m.face([(x,y,z),prev[i-1],prev[i]],mat)


def robes(m):
    # The leading knee breaks the rigid fall of the robe to the plinth.
    drape(m,[(1.116,-.18,.047,2.553,2.164,.146,1),
             (1.715,-.18,.01,2.166,1.816,.153,.87),
             (2.745,-.193,-.094,1.947,1.495,.177,.68),
             (3.446,-.116,.114,1.764,1.428,.127,.53),
             (4.883,.081,.033,1.58,1.177,.138,.14),
             (5.652,.008,.075,1.321,.949,.127,0),
             (6.206,-.065,.042,1.096,.848,.092,.03),
             (7.336,0,.026,1.237,.857,.127,.73),
             (8.028,0,.118,1.352,.935,.094,1.22),
             (8.419,.055,.094,1.603,.839,.073,1.72),
             (8.763,.017,.024,1.177,.666,.095,1.53),
             (8.874,.016,.119,.598,.533,.076,1.41)],'stone',sweep=.113,n=36)
    drape(m,[(5.796,.019,.101,1.264,.99,.044,0),
             (6.08,.031,.067,1.214,.939,.037,.119),
             (6.134,.028,.081,1.203,.932,.029,.141)],'copper',n=16)
    for s in (-1,1):
        # The loose outer stole hangs forward on one side and twists behind.
        rows=[(1.256,1.691,.977,.454),(2.513,1.458,1.078,.457),
              (3.858,1.397,.986,.403),(4.961,1.112,.834,.426),
              (6.271,.775,.743,.29),(7.653,.783,.851,.31),(8.629,1.064,.534,.417)]
        prev=None
        for y,x,z,r in rows:
            pts=[]
            for k in range(7):
                t=k/3-1
                pts.append((s*x+r*t,y+.121*s*sin(t),z+.106*cos(5.2*t)-.139*t*s))
            if prev:
                for k in range(1,len(pts)):
                    patch(m,prev[k-1],prev[k],pts[k],pts[k-1],
                          'copper' if k in (1,6) else 'shadow')
            prev=pts
        # The sleeves are hollow and long below the raised forearms.
        drape(m,[(3.962,s*1.758,.269,.291,.494,.129,.73),
                 (4.852,s*1.731,.437,.542,.607,.152,.39),
                 (5.78,s*1.742,.678,.593,.737,.164,.1),
                 (6.608,s*1.761,.654,.614,.774,.11,0),
                 (7.349,s*1.591,.348,.538,.724,.129,.46),
                 (8.073,s*1.382,.171,.596,.747,.106,.735),
                 (8.529,s*1.196,.148,.537,.581,.121,.984),
                 (8.737,s*1.144,.125,.203,.182,.052,1)],'stone',sweep=.122,n=18)
        elbow=(1.831*s,6.596,.473)
        cuff=(1.358*s,6.777,1.749)
        m.pipe(elbow,cuff,.531,'stone',10,tip=.443)
        m.pipe((1.412*s,6.761,1.554),cuff,.48,'gold',10,tip=.499)
        # Both carved hands support the underside of the dish.
        wrist=(1.182*s,6.754,2.14)
        palm=(.731*s,6.671,2.516)
        m.pipe(cuff,wrist,.283,'ivory',8,tip=.231)
        m.pipe((1.231*s,6.771,2.073),(1.095*s,6.744,2.219),.245,'ivory',8)
        m.pipe(wrist,palm,.22,'ivory',8,tip=.229)
        m.pipe((1.013*s,6.796,2.232),(.801*s,6.939,2.446),.123,'ivory',6,tip=.091)
        for k in range(4):
            a=(s*(.827-.046*k),6.683+.013*k,2.331+.123*k)
            b=(s*(.561-.061*k),6.761+.023*k,2.422+.13*k)
            m.pipe(a,b,.091,'ivory',6,tip=.069)


def veil(m):
    """A lowered hood with a carved face just inside the turned lip."""
    m.pipe((0,8.392,.239),(0,9.264,.631),.527,'shadow',10,tip=.464)
    # A deep inset behind the face leaves no sky gap at the top of the cowl.
    drape(m,[(8.731,0,.146,.792,.598,0,0),(9.469,0,.369,.824,.659,0,0),
             (10.068,0,.369,.672,.533,0,0),(10.461,0,.326,.298,.398,0,0)],
          'black',n=16)
    drape(m,[(8.731,0,.936,.157,.147,0,0),(8.874,0,.928,.376,.243,0,0),
             (9.204,0,.871,.529,.41,0,0),(9.498,0,.811,.624,.475,0,0),
             (9.806,0,.746,.611,.501,0,0),(10.039,0,.67,.491,.397,0,0),
             (10.182,0,.568,.349,.251,0,0)],'ivory',n=16)
    for s in (-1,1):
        m.span((.103*s,9.511,1.287),(.267*s,9.461,1.249),.039,.061,'shadow')
        m.span((.266*s,9.458,1.247),(.44*s,9.5,1.167),.045,.061,'shadow')
        m.span((.136*s,9.613,1.274),(.316*s,9.688,1.202),.054,.082,'stone')
        m.span((.302*s,9.687,1.204),(.496*s,9.659,1.107),.058,.084,'stone')
        m.span((.286*s,9.446,1.214),(.338*s,9.229,1.179),.036,.024,'gold')
        m.span((0,9.073,1.239),(.18*s,9.056,1.213),.047,.031,'shadow')
        m.face([(0,9.594,1.27),(.126*s,9.193,1.264),(0,9.211,1.421)][::-s],
               'ivory' if s>0 else 'stone')
    # Sweep cloth over the skull. The wide lower ends settle on the shoulders.
    arc=[(-1.442,8.328),(-1.361,8.574),(-.987,9.002),(-.869,9.668),
         (-.751,10.122),(-.443,10.491),(0,10.693),(.423,10.468),
         (.739,10.084),(.909,9.631),(.967,9.091),(1.256,8.61),(1.483,8.337)]
    edge=None
    for scale,depth,down in ((.481,-.746,.617),(.961,-.633,.298),(1.073,.161,0),
                             (.961,1.238,.073),(.863,1.518,.208),(.796,1.431,.246),
                             (.679,.74,.273)):
        ring=[(x*scale,y-down,depth-.373*x*x) for x,y in arc]
        if edge:
            for k in range(len(ring)-1):
                mat='gold' if depth==1.431 else ('shadow' if depth==.74 else 'stone')
                patch(m,edge[k],ring[k],ring[k+1],edge[k+1],mat)
        edge=ring
    for s in (-1,1):
        m.span((s*.986,8.972,.929),(s*.342,8.102,1.126),.206,.188,'shadow')
        m.span((s*1.217,8.479,.974),(s*.14,7.764,1.224),.164,.102,'gold')
    m.lathe(0,1.232,[(7.317,.033,'gold'),(7.668,.257,'copper'),
            (7.779,.241,'gold'),(7.933,.07,'copper')],6)


def corona(m,broken):
    y=9.338
    m.ring(0,y,[(1.881,-.409,'iron'),(1.889,-.273,'gold'),
           (2.022,-.247,'gold'),(2.121,-.334,'copper'),(2.162,-.437,'lead'),
           (1.887,-.409,'iron')],36)
    for i in range(24):
        a=tau*i/24
        def p(t,d=.412):
            return t*cos(a),y+t*sin(a),-d
        if broken and i in (0,1,3,7,9,10,19):
            continue
        extent=2.61+.387*(i%2)+.213*cos(6*a)
        m.pipe(p(2.01),p(extent),.129,'copper' if i%2 else 'gold',5,tip=.01)
        m.disk(*p(1.972,.223),.066,'gold',6)
        if i%3==0:
            m.span(p(.731),p(1.916),.081,.104,'copper')


def feather(m,s,i):
    a=1-i/11
    # The six upper primaries extend beyond the tip of the halo.
    start=(s*(1.371+.154*i),6.87-i*.104,-.867-.017*i)
    stop=(s*(4.195+.781*cos(i*.258)),8.524+4.918*a,-1.55-.079*i)
    if i>=7:
        stop=(s*(3.681+.359*cos(i*.65)),9.778-.838*(i-7),-1.773)
    prev=None
    for t,r in ((0,.323),(.227,.39),(.539,.371),(.843,.196),(1,.028)):
        x,y,z=art.lerp(start,stop,t)
        x+=s*.467*sin(t*pi)
        edge=[(x+s*u*r,y+v*r,z+w*r) for u,v,w in
              ((-.784,.209,-.181),(-.289,0,.398),(0,-.074,.527),(.791,-.331,-.064))]
        if prev:
            for j in range(3):
                quad=[prev[j],prev[j+1],edge[j+1],edge[j]][::s]
                patch(m,*quad,'gold' if j==1 else ('shadow' if i%3 else 'stone'))
        prev=edge


def watcher(wings):
    """The sisters and the single winged keeper of the tide."""
    m=Carver()
    m.offset=(0,-7.894,-2.671)
    m.lathe(0,0,[(-2.154,3.257,'shadow'),(.156,3.297,'moss'),
            (.467,3.147,'stone'),(.814,2.873,'shadow'),(1.116,2.947,'gold'),
            (1.297,3.029,'stone'),(1.563,2.741,'shadow')],12)
    robes(m)
    veil(m)
    corona(m,wings)
    if wings:
        for s in (-1,1):
            m.pipe((.851*s,7.932,-.447),(2.529*s,6.022,-1.229),.541,'shadow',8)
            for i in range(12):
                feather(m,s,i)
    # A covered lamp held aloft above the votary's hands.
    m.lathe(0,2.671,[(6.659,.298,'copper'),(6.835,.874,'gold'),(6.93,1.038,'lead'),
            (7.097,1.119,'copper'),(7.133,1.143,'gold'),(7.154,.547,'iron'),
            (7.351,.674,'moon'),(7.711,.722,'moon'),(8.019,.569,'moon'),
            (8.189,.346,'moon'),(8.274,.036,'moon')],12)
    for i in range(8):
        a=tau*i/8
        m.span((1.077*sin(a),7.061,2.671+1.077*cos(a)),
               (.806*sin(a),7.626,2.671+.806*cos(a)),.067,.071,'copper')
        m.pipe((.818*sin(a),7.581,2.671+.818*cos(a)),
               (.754*sin(a),7.779,2.671+.754*cos(a)),.081,'gold',5,tip=.012)
    return m


def court(s,place):
    for x,z,turn,wing in ((-43.567,12.216,.358,False),(-36.432,12.216,-.358,False),
                          (40,11.337,-.058,True)):
        pos=art.add((x,LEVEL,z),art.yaw(turn,(0,7.894,2.671)))
        place(s,'tide' if wing else 'sister',lambda:watcher(wing),*pos,turn,.744,
              (.542,.843,1,125000,14.407))
