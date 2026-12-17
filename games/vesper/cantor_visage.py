"""The two leaves of the choir mask, with working eyes and eyelids."""
from math import asin, cos, exp, pi, sin, sqrt, tau

from cantor_glaze import width, eye
from cantor_gold import Shrine, path, add, sub, mul, bezier, unit, cross


def face_point(side,u,y,d=0):
    """The two sides meet along the same shallow, irregular break."""
    x=width(y)*sin(1.49*u)
    def spot(a,b,w,h):
        return exp(-((x-a)/w)**2-((y-b)/h)**2)
    centre=.0034*sin(27*y)+.0023*cos(61*y)-.0018*sin(94*y)
    seam=(centre+side*.0015)*max(0,1-x/.039)
    f=(y+.595)/1.19
    z=-.092-.339*cos(1.49*u)*(.713+.287*max(0,sin(pi*f)))
    # Raised cheek and canine fossa. Hollow beneath the brow but keep a
    # lip of porcelain around the lids. A flat cheek would lose the tears.
    z+=.051*spot(.182,.086,.121,.092)-.053*spot(.197,.181,.166,.057)
    z-=.041*spot(.089,.165,.078,.099)
    z-=.059*spot(.248,-.031,.109,.089)+.044*spot(.084,-.249,.137,.106)
    z+=.021*spot(.286,-.178,.097,.097)+.019*spot(.154,-.245,.033,.098)
    # The ridge flows through the centre of the brow into the nose.
    z-=.092*spot(0,.014,.056,.254)+.122*spot(0,-.116,.069,.077)
    z-=.062*spot(.062,-.143,.031,.038)+.039*spot(0,-.163,.019,.039)
    z+=.029*spot(.047,-.166,.021,.017)+.011*spot(.009,-.224,.013,.043)
    z-=.011*spot(.024,-.233,.017,.041)
    # Drooping corners, short upper lip and strong chin.
    z-=.028*spot(.036,-.268,.079,.014)+.029*spot(.018,-.302,.086,.021)
    z+=.023*spot(.038,-.285,.087,.009)+.014*spot(.044,-.342,.105,.023)
    z-=.085*spot(.021,-.428,.157,.088)
    return side*x+seam,y,z-d


def feature(side,x,y,d=0):
    return face_point(side,asin(min(.996,x/width(y)))/1.49,y,d)


def socket(side,a,b,d=0):
    u=.1+.425*a
    y,r=eye(u)
    return face_point(side,u,y+(2*b-1)*r,d)


def _ceramic(m,s):
    # The eye opening lies exactly on chart edges, avoiding a painted socket.
    # Redistribute rows locally over the bridge, the nostril and the mouth.
    n=40
    lower=(-.595,-.585,-.567,-.542,-.512,-.476,-.448,-.418,-.394,-.368,-.345,
           -.327,-.314,-.302,-.294,-.284,-.278,-.268,-.261,-.246,-.228,-.21,
           -.193,-.177,-.168,-.157,-.147,-.137,-.124,-.112,-.096,-.078,-.059,
           -.038,-.021)
    higher=(.192,.21,.23,.256,.286,.315,.345,.375,.403,.433,.464,.496,.524,.546,.566,.582,.595)
    def column(i):
        u=i/n
        y,r=eye(u)
        fade=max(0,min(1,min((u-.026)*13,(.678-u)*12)))
        lo=(1-fade)*.026+fade*(y-r)
        hi=(1-fade)*.155+fade*(y+r)
        rows=[*lower,.5*(lo+lower[-1])]
        rows.extend(lo+k*(hi-lo)/6 for k in range(7))
        rows.extend([.5*(hi+higher[0]),*higher])
        return rows
    ys=[column(i) for i in range(n+1)]
    count=len(ys[0])
    shell=[[face_point(s,i/n,y)for y in row] for i,row in enumerate(ys)]
    def normal(i,j):
        du=sub(shell[min(n,i+1)][j],shell[max(0,i-1)][j])
        dv=sub(shell[i][min(count-1,j+1)],shell[i][max(0,j-1)])
        return mul(unit(cross(dv,du)),s)
    ns=[[normal(i,j) for j in range(count)]for i in range(n+1)]
    for i in range(n):
        for j in range(count-1):
            if 4<=i<21 and len(lower)+1<=j<len(lower)+7:
                continue
            ids=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
            if s<0:ids.reverse()
            m.face([shell[k][l]for k,l in ids],"china",
                   [(.5+.5*s*k/n,.5-ys[k][l]/1.19)for k,l in ids],
                   [ns[k][l]for k,l in ids])
    # Dark backing and gilt return. Both remain visible while the halves
    # orbit the pipes. Leave the outside 2 cm of the seam pale and raw.
    def back(u,v):
        x,y,z=face_point(s,u,1.19*v-.595)
        return x*.956,.979*y,z+.079
    m.grid(back,19,30,"black",reverse=s>0)
    for u in (0,1):
        def wall(t,b):
            a=face_point(s,u,t*1.19-.595)
            return add(mul(a,1-b),mul(back(u,t),b))
        m.grid(wall,59,3,lambda i,j:("ivory","brass","black")[j],back=True)
        if u:
            m.tube(path(33,lambda t:face_point(s,.991,t*1.19-.595,.004)),.011,"edge",6)
    for end in (0,1):
        def cap(t,b):
            a=face_point(s,t,end*1.19-.595)
            return add(mul(a,1-b),mul(back(t,end),b))
        m.grid(cap,13,1,"brass",back=True)
    for j in (-1,1):
        a,b=(-.577,-.369)if j<0 else (.21,.547)
        m.tube(path(13,lambda t:face_point(s,.008,a+(b-a)*t,.003)),.0043,"gold",5)


def _orbit(m,s):
    # Matte well behind a real bevel. Luminous centres and eyelids are
    # separate pose links, so the opening can narrow before the face splits.
    def recess(u,v):
        return socket(s,u,v,-(.066+.048*sin(pi*u)*sin(pi*v)))
    m.grid(recess,17,5,"jet",reverse=s<0)
    for b in (0,1):
        def lip(u,t):
            return socket(s,u,b,.002-.067*t)
        m.grid(lip,17,2,lambda i,j:"brass" if j==0 else "jet",back=True)
        m.tube(path(20,lambda t:socket(s,t,b,.004)),
               [.003+(.006 if b else .003)*sin(pi*i/20)for i in range(21)],"jet",6)
        for k,r in enumerate((.007,.003)):
            def edge(t):
                x,y,z=socket(s,t,b)
                q=(.016+k*.009)*sin(t*pi)*(1 if b else -1)
                return face_point(s,.1+.425*t,y+q,.007 if k==0 else .004)
            m.tube(path(21,edge),[r*(.37+.63*sin(pi*i/21))for i in range(22)],
                   ("gold","lacquer")[k] if b else ("ivory","brass")[k],6)
    # A sequence of fine caught pins under the outer edge of the lid.
    for j in range(7):
        a=.559+.061*j
        p=socket(s,a,0,.009)
        m.bead(p,.004+.002*sin(j*.52),"edge",5)
    # The thinnest tears still touch the surface of the cheek as it turns.
    for n,(a,drop) in enumerate(((.235,.129),(.469,.297),(.747,.189))):
        x,y,z=socket(s,a,0)
        x=abs(x)
        drop+=s*(.017,-.036,.039)[n]
        def tear(t):
            dx=.0083*sin(6*t+n)+.003*cos(s*t*9+n)+.014*t
            return feature(s,x+dx,y-.009-drop*t,.005)
        m.tube(path(22,tear),[(.0034+.0061*(1-i/22))*(1+.183*sin(i*1.27))
                             for i in range(23)],"lacquer" if n!=2 else "brass",5)
        if n==1:
            m.rose(tear(1),.012,.025,.009,"garnet",7)
            m.bead(add(tear(.95),(-s*.003,.012,-.009)),.0038,"edge")
    for a in (.06,.9):
        m.bead(socket(s,a,.509,.005),.007,"brass")


def _expression(m,s):
    def p(x,y,d=.007):return feature(s,x,y,d)
    def nostril(t):
        return p(.018+.077*t,-.173+.014*sin(t*1.12*pi)+.002*t,.004)
    m.tube(path(10,nostril),[.002+.008*sin(i*pi/10) for i in range(11)],"black",6)
    m.tube(path(10,lambda t:p(.032+.052*t,-.172+.008*cos(pi*(t-.5)),.014)),
           [.001+.0025*sin(i*pi/10) for i in range(11)],"jet",5)
    m.tube(path(12,lambda t:p(.091+.009*sin(t*pi),-.192+.061*t,.003)),
           [.001+.003*sin(i*pi/12) for i in range(13)],"brass",5)
    # Three surfaces meet at the corners, leaving a narrow air slit at
    # the centre. The profile follows the raised lip in the fired piece.
    def mouth(u,v):
        x=.002+.149*u
        y=-.284-.034*u**2.25+.005*sin(2.16*pi*u)
        bulge=1-u**1.59
        a,b=((-1,.001),(-.54,.014),(-.196,.010),(.19,.012),(.58,.011),(1,.001))[round(v*5)]
        return p(x,y+a*.028*bulge,b+.006-.003*u)
    m.grid(mouth,21,5,lambda i,j:("tongue","lacquer","jet","lacquer","tongue")[j],
           reverse=s<0)
    m.tube(path(20,lambda t:mouth(t,.39)),[.002+.005*(1-i/20) for i in range(21)],"jet",5)
    m.tube(path(18,lambda t:mouth(t,.81)),[.002+.002*(1-i/18) for i in range(19)],"gold",5)
    # Two repairs cross the brow. The tiny bent tabs cast over the glaze.
    for y in (.273,.481,-.516):
        a=p(.011,y,.004)
        b=p(.043,y+.001,.005)
        m.wire(a,add(a,(s*.006,0,-.007)),add(b,(-s*.011,.003,-.008)),b,.0038,"brass",5,5)
        m.bead(b,.0054,"edge")
    # Gilt crown with a repeating cusped arch hammered into each temple.
    curves=[
      ((.029,.168),(.092,.216),(.221,.219),(.345,.172),.009),
      ((.056,.191),(.221,.273),(.281,.205),(.355,.224),.004),
      ((.012,.201),(.19,.288),(.068,.448),(.018,.541),.008),
      ((.045,.22),(.157,.367),(.048,.402),(.041,.475),.0035),
      ((.056,.239),(.115,.311),(.235,.229),(.222,.365),.006),
      ((.11,.283),(.148,.411),(.235,.39),(.183,.328),.004),
      ((.186,.235),(.277,.264),(.293,.348),(.288,.369),.004),
      ((.141,.272),(.274,.316),(.332,.11),(.371,.192),.004),
      ((.076,.224),(.175,.234),(.135,.348),(.203,.326),.0035),
    ]
    for j,(a,b,c,d,r) in enumerate(curves):
        wire=[p(x,y,.007)for x,y in bezier(a,b,c,d,15)]
        m.tube(wire,[.0015+r*sin(pi*i/15)**.67 for i in range(16)],
               "gold" if j%3!=1 else "brass",5)
    for k in range(6):
        x=.134+.03*k
        y=.216-.019*k/6+.004*cos(k*1.34)
        m.bead(p(x,y,.011),.0051,"edge",5)
    m.setting(p(.042,.349,.011),.021,.067,"garnet",10,.0048)
    m.rose(p(.178,.306,.009),.009,.019,.007)
    for k in range(3):
        q=p(.339,.144-.042*k,.012)
        m.bead(q,.008,"brass")
        m.bead(add(q,(0,0,-.006)),.004,"edge")


def _eye():
    m=Shrine()
    # Local +Z points into a dark, wet globe. A tilted, grooved gold rim
    # catches the same light as the exposed brass spindles.
    m.orb((0,0,0),(.074,.073,.079),"jet",18,11)
    for r,w,z,col in ((.046,.0035,-.062,"brass"),(.039,.002,-.067,"gold"),
                      (.031,.003,-.073,"glass")):
        m.circlet((0,0,z),r,w,col,n=21,sides=5)
    for i in range(15):
        a=tau*i/15
        c,s=cos(a),sin(a)
        m.tube([(.024*c,.024*s,-.073),(.041*c,.041*s,-.062)],
               [.0025,.001],"brass" if i%3 else "ember",4)
    m.orb((0,0,-.073),(.019,.035,.01),"glass",12,6)
    for side in (-1,1):
        m.tube([(0,-.039,-.069),(side*.012,-.017,-.083),
                (side*.013,.008,-.082),(0,.041,-.068)],
               [.001,.005,.004,.001],"honey",6)
    m.rose((0,0,-.083),.0084,.039,.006,"fire",7)
    m.bead((.022,.019,-.075),.0054,"glint",6)
    m.bead((-.014,-.017,-.082),.0031,"edge",5)
    m.save("lens","Black enamel eyeball and spindle of captive flame")

    m=Shrine()
    def lid(u,v):
        a=(u-.5)*2.806
        b=-.911+.074*cos(2*a)+1.851*v
        return (.086*sin(a),.086*sin(b)*cos(a),-.09*cos(b)*cos(a))
    m.grid(lid,19,8,"iron",back=True)
    m.tube(path(22,lambda t:lid(t,0)),.0052,"gold",6)
    m.tube(path(22,lambda t:lid(t,.068)),.0025,"edge",5)
    m.save("lid","Hinged upper eyelid of blued steel with a raised gilt lash")


def visage():
    for s in (-1,1):
        m=Shrine()
        _ceramic(m,s)
        _orbit(m,s)
        _expression(m,s)
        m.save("mask_"+("l" if s<0 else "r"),"Half of the broken porcelain likeness with kintsugi repairs")
    _eye()


def _chamber():
    m=Shrine()
    m.orb((0,0,.112),(.343,.53,.321),"jet",25,16)
    fire=Shrine()
    for j in range(3):
        m.tube(path(46,lambda t:((.263+.028*j)*sin(tau*t),
                                  (.457+.037*j)*cos(tau*t),-.117+.035*j)),
               (.022,.017,.024)[j],("iron","gold","brass")[j],7)
    for k in range(19):
        t=tau*k/19
        x,y=.305*sin(t),.492*cos(t)
        m.bead((x,y,-.089),.024,"brass",6)
        m.bead((x,y,-.112),.012,"edge",6)
    for s in (-1,1):
        for j in range(6):
            r=.026+.047*j
            z=-.274+.023*j
            wire=bezier((s*.005,.482-j*.014,z+.073),(s*r*1.28,.27,z-.037),
                        (s*r*1.23,-.279,z-.054),(s*.011,-.477+j*.019,z+.049),21)
            part=fire if j<4 else m
            part.tube(wire,[.01+.014*sin(pi*i/21)for i in range(22)],
                      ("honey","fire","ember","fire","lacquer","gold")[j],7)
            if j in (0,4):
                part.tube([add(p,(s*.014,0,-.013))for p in wire],.007,"edge",5)
        for k in range(6):
            h=k*.075
            t=.25+.055*sin(k*.93)
            wire=bezier((.319*s,.48-h,-.061),(.405*s,.183-h,-.131),
                        (.29*s,-.02-h,-.218),(s*t,-.067-h,-.108),9)
            m.tube(wire,[.009+.021*sin(j*pi/9)for j in range(10)],
                   "brass" if k%2 else "iron",6)
        # Exposed keyboards open on different beats of the unanswered chord.
        keys=Shrine()
        for j in range(9):
            y=(j-4)*.078
            a=.253-.099*abs(j-4)/4
            x=.059+.021*sin(j*2.7+.61*s)
            wire=bezier((a*s,y+.04,-.103),((a+.047)*s,y+.083,-.278),
                        ((x+.036)*s,y+.023,-.356),(x*s,y-.017,-.352),10)
            wire=[add(p,(-s*.208,0,.112))for p in wire]
            keys.tube(wire,[.022,.026,.031,.034,.034,.031,.025,.02,.018,.012,.008],
                      "ivory" if j%2==0 else "bone",8)
            keys.tube(wire[1:4],[.034,.041,.039],"brass",8)
            for i in (1,3,7):
                keys.tube(wire[i:i+2],(.041 if i<4 else .023),"gold"if i!=3 else "iron",7)
            keys.bead(add(wire[4],(0,0,-.029)),.012,"garnet",6)
            keys.bead(wire[-1],.011,"edge",6)
            fire.gem((s*(a+.012),y+.008,-.15),.015,.051,"ember")
        keys.save("keys_"+("l" if s<0 else "r"),"Half of the choir's small ivory keyboard")
    fire.rose((0,.027,-.305),.029,.146,.039,"fire")
    for j in range(8):
        y=-.328+j*.095
        fire.tube([(-.082,y+.032,-.207),(0,y,-.251),(.082,y+.032,-.207)],.007,"gold",6)
    m.save("choir","Black filigree round the chamber of voices")
    fire.save("furnace","Fifteen parallel tubes enclosing a captive flame")


def _veil():
    m=Shrine()
    # Ring folds pass behind the moving eyes. The bare outer return is
    # stiffened by three cords which cross only behind the head.
    def veil(u,v):
        a=.748+(tau-1.496)*u
        fold=1+.101*sin(14*a+.76*v)+.033*cos(26*a+.47*sin(11*v+a))
        radius=(.37+.192*sin(pi*v)+.142*(1-v))*fold
        return (radius*sin(a),-.56+v*1.22+.054*cos(a)*sin(v*pi),
                .144-radius*cos(a)+.11*v*v)
    m.grid(veil,91,19,"veil",back=True)
    for u in (0,1):
        s=1 if u==0 else -1
        def trim(t):
            return add(veil(u,t),(0,0,-.041))
        m.rope(trim,.033,"brass",33)
        for j in range(9):
            x,y,z=trim((j+.5)/9)
            tip=(x+s*.057,y-.116,z-.044)
            m.wire((x,y,z),(x+s*.095,y+.036,z-.032),
                   (x+s*.082,y-.061,z-.052),tip,.01,"gold",7,5)
            if j%2==1:
                m.gem(tip,.026,.057,"lacquer")
                m.bead(add(tip,(0,-.057,0)),.011,"edge")
            if j in (2,4,6,8):
                m.bead((x,y,z-.029),.014,"silver")
        m.wire(trim(1),(s*.247,.785,-.154),(s*.068,.746,-.196),
               (0,.538,-.249),.026,"gold",14)
        for j in range(3):
            offset=.021+.082*j
            m.tube(path(21,lambda v:veil(abs(u-offset),v)),.013,"brass" if j%2 else "silk",5)
        for j in range(2):
            anchor=trim(.419+.399*j)
            m.wire(anchor,add(anchor,(s*.205,.206,.068)),add(anchor,(s*.23,-.25,.04)),
                   add(anchor,(s*.125,-.099,-.059)),.006,"gold",11,5)
    m.setting((0,.591,-.26),.049,.101,"garnet",13,.009)
    m.save("veil","Fluted indigo cowl, gilt banding and garnet tears")


def head():
    visage()
    _chamber()
    _veil()
