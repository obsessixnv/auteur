"""One fractured casting, its oak headstock and the stone the bell hangs from."""
from math import cos, sin, tau, pi
from random import Random

from keep_mesh import fleche, pointed
from keep_ward_finish import Dyer


def casting(m):
    """Cast in lobes, with a bright turned lip and a damaged lower sound bow."""
    profile=[
        (11.52,.144,'iron'),(11.45,.607,'umber'),(11.219,.881,'umber'),
        (10.036,1.091,'umber'),(9.116,1.308,'umber'),(8.725,1.484,'bronze'),
        (8.433,1.718,'bronze'),(8.218,1.837,'iron'),(8.139,2.105,'brass'),
        (8.215,2.169,'gold'),(8.273,2.179,'gold'),(8.344,2.11,'bronze'),
        (8.377,2.027,'iron'),(8.452,2.018,'gold'),(8.667,1.863,'engraved'),
        (8.747,1.825,'gold'),(8.804,1.757,'iron'),(9.185,1.529,'bronze'),
        (9.874,1.342,'bronze'),(10.49,1.202,'bronze'),(10.616,1.193,'brass'),
        (10.637,1.238,'gold'),(10.696,1.226,'gold'),(10.725,1.166,'iron'),
        (10.927,1.143,'engraved'),(10.946,1.192,'gold'),(10.994,1.177,'brass'),
        (11.107,1.079,'bronze'),(11.337,.929,'bronze'),(11.437,.734,'gold'),
        (11.54,.48,'iron'),(11.562,.149,'iron')]
    n=48

    def vertex(j,k):
        angle=tau*k/n
        y,r,_=profile[j]
        erode=max(0,1.22-(y-8.111)*1.463)
        if k%48 in (3,4):
            y+=erode*(.317 if k%48==4 else .237)
            r-=erode*(.249 if k%48==4 else .119)
        y+=.023*sin(angle*3.2+r)*erode
        return r*sin(angle),y,r*cos(angle)
    for j in range(len(profile)-1):
        mat=profile[j+1][2]
        for k in range(n):
            finish='verdigris' if mat=='bronze' and k in (3,10,27,42) else mat
            uv=[((k%6+a)/6,(j%4+b)/4) for a,b in ((0,1),(1,1),(1,0),(0,0))]
            if mat=='engraved':
                uv=[(0,1),(1,1),(1,0),(0,0)]
            m.face([vertex(j,k),vertex(j,k+1),vertex(j+1,k+1),vertex(j+1,k)],finish,uvs=uv)

    # Narrow cold-shut crack branches into the brilliant edge.
    def scar(y,t):
        i=16 if y<=9.185 else 17 if y<=9.874 else 18
        y0,r,_=profile[i]
        h,k,_=profile[i+1]
        radius=r+(k-r)*(y-y0)/(h-y0)+.025
        return radius*sin(t),y,radius*cos(t)
    for path in (((8.831,.424),(9.114,.378),(9.329,.476),(9.42,.373),(9.916,.51),
                  (10.042,.457),(10.329,.493)),
                 ((9.329,.476),(9.53,.614),(9.581,.601),(9.695,.701))):
        for j,((y,a),(v,t)) in enumerate(zip(path,path[1:])):
            d=.028-.016*j/len(path)
            m.face([scar(y,a-d),scar(y,a+d),scar(v,t+d),scar(v,t-d)],'pitch')

    # Round-arched little niches follow the changing radius of the casting.
    def curve(a,y,elevation=.039):
        r=1.529-(y-9.185)*.271 if y<9.874 else 1.342-(y-9.874)*.227
        return (r+elevation)*sin(a),y,(r+elevation)*cos(a)
    for i in range(-5,6):
        if i==1:
            continue
        a=i*tau/15
        for sign in (-1,1):
            t=a+.186*sign
            path=[(t,9.189),(t,9.894),(t-.023*sign,10.127),(t-.091*sign,10.268),
                  (a,10.434)]
            for j,((u,y),(v,h)) in enumerate(zip(path,path[1:])):
                m.span(curve(u,y),curve(v,h),.047,.062,'brass' if j<2 else 'gold')
            m.span(curve(t,9.361),curve(a,9.006),.041,.051,'gold')
            m.span(curve(a+.043*sign,9.806),curve(a,10.069),.055,.046,'brass')
            m.span(curve(a+.043*sign,9.806),curve(a,9.589),.062,.056,'gold')
        with m.at(0,0,0,a):
            m.disk(0,9.815,1.391,.095,'iron',10)
            m.disk(0,9.823,1.411,.063,'ivory',8)
            m.disk(0,9.031,1.663,.054,'gold',8)
    m.pipe((0,8.118,0),(0,11.629,0),.166,'iron',10)
    m.lathe(0,0,[(7.741,.074,'gold'),(7.823,.182,'bronze'),
            (8.071,.271,'iron'),(8.219,.209,'brass'),(8.284,.116,'iron')],12)


def cage(m,link):
    """Surviving struts bolt into a true forked oak headstock."""
    z=-.863
    with m.at(0,0,z):
        casting(m)
        for side in (-1,1):
            x=4.172*side
            m.box((x,9.681,0),(.556,4.236,.672),'pitch')
            m.box((x,7.901,0),(.738,.496,.844),'ash')
            m.span((x,8.303,0),(side*1.954,11.839,0),.376,.415,'oak')
            m.span((side*5.405,8.634,.054),(x,10.189,.137),.203,.292,'oak')
            m.span((side*4.881,7.703,.135),(x,9.722,.186),.176,.219,'ash')
            for h in (8.15,11.309,11.476):
                m.box((x,h,0),(.648,.133,.724),'iron')
                m.disk(x,h,.376,.051,'gold',7)
            m.box((x,11.67,0),(.943,.378,1.154),'oak')
            m.pipe((x-.229,11.973,.142),(x+.232,11.973,.142),.37,'bronze',10)
            for k in range(14):
                link(m,side*3.183,12.284+.394*k,.298,.19+.5*pi*k,.133)

        m.box((0,11.972,0),(10.94,.609,.733),'oak')
        m.box((0,12.364,0),(8.971,.21,.581),'ash')
        m.box((0,11.582,0),(2.711,.228,.618),'iron')
        for x in (-3.19,-1.333,-.76,-.28,.28,.76,1.333,3.19):
            m.box((x,11.953,0),(.163,1.133,.827),'iron')
            for h in (11.587,12.256):
                m.disk(x,h,.431,.057,'brass',7)
        for sign in (-1,1):
            m.span((sign*.837,11.368,.193),(sign*.841,12.112,.487),.186,.163,'gold')
            m.span((sign*.835,12.102,.477),(sign*2.664,12.276,.456),.112,.109,'brass')
            m.box((sign*2.915,12.271,.209),(.86,.202,.753),'rust')
            # The two timber collars bear against stone above the chains.
            m.span((sign*3.203,16.913,.247),(sign*4.679,14.61,.212),.162,.338,'pitch')
            m.span((sign*3.173,17.207,.378),(sign*4.468,15.148,.388),.187,.284,'oak')


def belfry(m):
    """A ring of tipped voussoirs and flanking recessed pinnacles."""
    m.arch(0,7.451,5.266,11.156,18.479,
          [(0,-.371,'ashlar'),(0,.107,'iron'),(.088,.217,'bronze'),(.162,.233,'stone'),
           (.346,.041,'soot'),(.417,.236,'ashlar'),(.771,.283,'stone'),
           (.852,.366,'lead'),(1.033,.136,'ashlar'),(1.061,-.224,'soot')],14)
    rng=Random(31121)
    a=pointed(5.266,11.156,18.479,.408,17)
    b=pointed(5.266,11.156,18.479,.793,17)
    for side in (-1,1):
        s=rng.uniform(-.041,.023)
        m.box((6.19*side,11.152,.075),(2.049,.39,.961),'ashlar')
        m.box((6.19*side,11.46,.134),(2.21,.233,1.114),'stone')
        for i in range(5):
            m.box((6.26*side,8.033+.669*i,.073),(.861,.624,.732),'ashlar')
        for i in range(1,17):
            def course(arc,z):
                (x,y),(u,v)=arc[i:i+2]
                return [(side*(x+t*(u-x)),y+t*(v-y),z) for t in (.03,.964)]
            finish=rng.choice(('stone','ashlar','ashlar','stone'))
            z=rng.uniform(.311,.439)
            m.face((course(a,z)+course(b,z+.013)[::-1])[:: -side],finish)
        x=7.141*side
        m.box((x,17.611,-.096),(1.389,3.571,1.148),'soot')
        m.box((x,16.331,-.053),(1.67,.372,1.435),'stone')
        m.pane(x,.499,16.722,.418,18.42,19.239,'black')
        m.arch(x,16.692,.419,18.42,19.239,
               [(0,.489,'iron'),(.069,.669,'stone'),(.192,.616,'ashlar')],6)
        m.box((x,17.69,.591),(.127,2.132,.172),'stone')
        m.box((x,19.492,.033),(1.657,.37,1.463),'stone')
        fleche(m,x,19.619,.057,1.043,7.313+side*2.2,'slate',8)
        m.box((x+1.106*side,16.432,-.833),(.72,.493,1.062),'ashlar')
        m.box((x+1.106*side,16.819,-.833),(.52,.393,.773),'stone')
        fleche(m,x+1.102*side,17.007,-.833,.461,3.176+s,'tiles',6)
        for i in range(6):
            q=side*(.759+i*1.036)
            h=23.634-i*.822
            if (side,i) in ((-1,1),(1,3)):
                h-=.829
            m.box((q,(h+18.47)*.5,-1.661),(1.046,h-18.47,3.261),'ashlar')
            m.box((q,h,-1.634),(1.132,.22,3.534),'stone')
            if i%2==0:
                fleche(m,q,h+.093,-.371,.358,2.08+(5-i)*.112,'slate',6)
            if i==0:
                continue
            m.span((q-side*.439,h+.139,.084),(q+side*.514,h-.512,.111),
                   .256,.28,'lead')
    m.box((0,20.629,-1.689),(.717,4.302,3.338),'ashlar')
    m.box((0,21.479,-.031),(1.651,4.823,.952),'soot')
    m.box((0,23.914,-.071),(2.061,.322,1.224),'stone')
    fleche(m,0,24.079,-.144,.848,8.573,'verdigris',8)
    for k in range(4):
        r=1.136-.199*k
        m.ring(0,21.199,[(r-.194,.411,'iron'),(r-.153,.667,'bronze'),
                       (r,.716,'stone' if k%2==0 else 'soot')],16)
    m.disk(0,21.199,.45,.593,'iron',16)
    m.lathe(0,.687,[(20.833,.019,'gold'),(21.227,.153,'gold'),(21.592,.019,'brass')],6)


def gallery(m):
    """The stone gallery becomes a deep shelter at the mouth of the furnace."""
    for side in (-1,1):
        for j in range(2):
            x=(5.186+1.934*j)*side
            z=1.284+.112*j
            m.box((x,7.238,.571),(.261,.296,1.784),'oak')
            m.box((x,7.241,z),(.333,.348,.206),'iron')
            m.span((x,5.686,.144),(x,7.201,z-.038),.206,.224,'pitch')
            m.span((x,6.775,.801),(x,7.144,.251),.124,.141,'ash')
        a=side*6.161
        m.box((a,7.443,.703),(3.322,.187,1.362),'boards')
        m.box((a,7.527,1.418),(3.517,.212,.211),'oak')
        m.box((a,8.499,1.391),(3.481,.089,.111),'lead')
        for j in range(12):
            q=side*(4.522+j*.299)
            if side<0 and j in (3,4):
                continue
            m.box((q,7.969,1.391),(.056,.981,.059),'iron')
        m.box((4.568*side,8.496,.358),(.116,.113,2.139),'lead')
        for i in range(3):
            m.box((4.568*side,8.011,.133+i*.433),(.069,.981,.069),'iron')
        m.span((7.229*side,7.673,1.192),(6.881*side,10.647,.349),.089,.091,'iron')
    m.box((0,7.657,.168),(8.597,.146,.904),'lead')
    for j in range(8):
        if j==1:
            continue
        x=-3.872+1.101*j
        m.box((x,7.31,.453),(.859,.395,.126),'soot')
        m.pane(x,.524,7.154,.258,7.229,7.476,'black',5)
        m.arch(x,7.152,.259,7.229,7.476,[(0,.516,'iron'),(.049,.596,'gold')],4)


def roof(link):
    m=Dyer()
    cage(m,link)
    belfry(m)
    gallery(m)
    return m
