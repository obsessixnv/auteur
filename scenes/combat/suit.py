"""One articulated harness and one quilted jack for the motion proof."""
from math import sin, cos, pi, tau
from scenes.combat.forms import (
    Mesh, X, Y, Z, ORIGIN, IDENTITY, add, sub, scale, unit, frame, posed,
    around_x, around_y, around_z, compose, band, smooth, lin, spow,
    STEEL, DARK, BRASS, BRIGHT, VELVET, BLUE, COAT, LINEN, HIDE, BELT, CORD,
    MAIL, BLACK, SILVER, GILT, LACQUER,
)


def stud(mesh,center,normal,r=.007,mat=BRASS,n=6):
    mesh.lathe(mat,[(-r*.34,r),(r*.37,r),(r*.77,r*.59)],n,center,frame(normal),cap="top")


def row(mesh,h,w,d,count=13,mat=BRASS,r=.006,center=ORIGIN,phase=0):
    for i in range(count):
        a = phase+tau*i/count
        stud(mesh,add(center,(w*sin(a),h,d*cos(a))),(sin(a),.04,cos(a)),r,mat)


def rim_profile(mesh,mat,y,w,d,h=.011,n=18,**kwargs):
    mesh.lathe(band(mat),[(y,w-.003,d-.003),(y+.21*h,w,d),(y+.79*h,w,d),(y+h,w-.003,d-.003)],
               n,cap=False,**kwargs)


def overlap(mesh,from_bone,to_bone,span):
    def follow(p):
        sense = 1 if mesh.centres[to_bone][1]<mesh.centres[from_bone][1] else -1
        t = smooth(.5+sense*(mesh.centres[to_bone][1]-p[1])/span)
        return [(from_bone,1-t),(to_bone,t)]
    return follow


def fingers(m,k,side,jack):
    m.at(k).fit(.911,.927,.919)
    leather = BELT if jack else HIDE
    plate = DARK if jack else STEEL
    m.oval(leather,(-.031,0,0),(.049,.071,.053),10,6)
    m.oval(leather,(-.011,-.006,-.025*side),(.04,.062,.032),8,5)
    for i in range(4):
        h=.043-.027*i
        f=.044-i*.0015
        pts=[(-.036,h,-.037),(-.012,h,-.048),(.021,h,-f),(.043,h,-.02),
             (f+.002,h-.001,.01),(.032,h-.001,.028),(.012,h-.005,.033),(-.003,h-.004,.03)]
        m.tube(leather,[(x,y,z*side) for x,y,z in pts],.0152-i*.001,7,cap=True)
        for x,z,a in [(.028,-.044,-.593),(.046,-.016,-1.318)]:
            m.plate(plate,(x,h,z*side),(.029,.024,.012),around_y(a*side),.0025)
        stud(m,(.037,h,-.046*side),(.4,0,-side),.0037,BRIGHT,5)
    m.tube(leather,[(-.058,.044,.009*side),(-.037,.057,.032*side),(-.014,.055,.049*side),
                    (.019,.043,.053*side),(.038,.019,.036*side)],[.024,.023,.021,.017,.015],7,cap=True)
    m.plate(plate,(-.032,-.004,-.051*side),(.067,.097,.016),around_y(.234*side),.005)
    for yy in (-.032,.023):
        stud(m,(-.051,yy,-.058*side),(.1,0,-side),.0062)


def arm(m,k,side,jack):
    light = jack or side>0
    m.at(k).fit(.755 if jack else .841,1,.781 if jack else .853)
    def tuck(p,a,j):
        x,y,z=p
        scale=1+.031*sin(4*a+26*y)+.027*cos(7*a-19*y)
        return x*scale,y+.0083*cos(3*a+17*y),z*scale
    m.lathe(COAT if jack else BLUE,[
        (-.621,.042),(-.573,.054),(-.452,.072),(-.416,.081),(-.39,.077),(-.366,.084),
        (-.355,.079),(-.34,.087),(-.325,.078),(-.307,.073),(-.297,.083),(-.282,.08),
        (-.271,.087),(-.218,.09),(-.157,.101),(-.119,.095),(-.085,.103),
        (-.056,.099),(-.009,.105),(.041,.099),(.073,.089),(.092,.044)
    ],14,shape=tuck,skin=overlap(m,k,k+1,.164))

    # Riveted shoulder lames overlap from the top. The outer lip drops
    # almost to the elbow, while the armpit stays clear of the breastplate.
    def shoulder(p,a,j):
        x,y,z=p
        return x+.038*side,y-.049*side*sin(a)-.011*cos(a*2-.5),z
    domed = DARK if jack else STEEL
    for j in range(1 if light else 3):
        h=-.221+.058*j; w=.097+.009*j; d=.112+.008*j
        p=[(h,w-.013,d-.016),(h+.006,w,d),(h+.069,w-.008,d-.006),(h+.083,w-.021,d-.013)]
        m.lathe(DARK if j==0 else domed,p,15,angle=pi/2-side*1.302,arc=pi,shape=shoulder)
        rim_profile(m,BRASS if j==0 else SILVER,h+.007,w+.002,d+.003,.009,15,
                    angle=pi/2-side*1.302,arc=pi,shape=shoulder)
    if light:
        m.fit(.671 if jack else .756,1,.664 if jack else .763)
    def dome(p,a,j):
        x,y,z=p
        flute=1+.021*cos(10*a+.091)*max(.23,1-abs(y)*8)
        return x*flute+.032*side,y-.043*side*sin(a)-.019*cos(2*a+.19),z*flute
    bare = jack and side>0
    m.lathe(MAIL if bare else domed,[(-.121,.083,.101),(-.104,.126,.136),(-.078,.131,.14),
        (-.013,.129,.135),(.048,.116,.12),(.097,.096,.096),(.124,.064,.071),
        (.134,.029,.035),(.138,.013,.014)],24,shape=dome)
    for h,w,d,mat in [(-.107,.135,.144,BRASS),(-.081,.136,.146,GILT)]:
        rim_profile(m,HIDE if bare else mat,h,w,d,.012,21,shape=dome)
    for i in range(0 if bare else 6):
        a=.407+.469*i
        x,y,z=dome((side*.127*sin(a),-.051,.14*cos(a)),a*side,0)
        stud(m,(x,y,z),(side*sin(a),.135,cos(a)),.008,BRIGHT)
    if not jack:
        m.lathe(GILT,[(-.239,.091),(-.198,.099),(-.133,.108)],13,cap=False)
    m.at(k+1).fit(.716 if jack else .817,1,.773 if jack else .833)
    # Couters, buckled forearm pieces and a rolled glove cuff.
    m.oval(domed,(.012*side,.003,.022),(.096,.093,.092),11,6)
    axis=scale(X,side)
    m.lathe(BRASS,[(-.02,.049),(0,.055),(.011,.045)],10,
            (.091*side,0,.022),frame(axis))
    stud(m,(side*.102,0,.022),axis,.023,SILVER,8)
    m.lathe(BELT if jack else STEEL,[(-.314,.049),(-.296,.057),(-.265,.056),(-.202,.065),
             (-.133,.082),(-.074,.089),(-.055,.084),(-.042,.072)],14)
    for h,r in [(-.28,.064),(-.111,.089),(-.072,.093)]:
        rim_profile(m,BRASS if not jack else DARK,h,r,r,.016,13)
    for i in range(3):
        y=-.259+.046*i
        z=-.059-.009*i
        m.plate(DARK if jack else GILT,(0,y,z),(.079,.067,.016),around_x(-.213),.006)
        for s in (-1,1):
            stud(m,(s*.028,y-.018,z-.008),(.2*s,0,-1),.005,BRIGHT)
    m.lathe(DARK,[(-.327,.049),(-.318,.071),(-.286,.073),(-.258,.081),(-.243,.086)],
            13,cap="base")
    rim_profile(m,BRASS,-.249,.089,.089,.013,13)
    fingers(m,k+2,side,jack)


def ribs(m,jack):
    cut = (.837,1,.799) if jack else (.912,1,.863)
    m.at(1).fit(*cut)
    m.lathe(MAIL,[(-.109,.158,.131),(-.075,.184,.146),(.019,.181,.145),
        (.092,.173,.139),(.173,.179,.146),(.26,.207,.158),(.325,.223,.171),(.39,.211,.157),
        (.449,.164,.124),(.49,.068,.094)],22,skin=overlap(m,1,2,.271))
    for j in range(3):
        h=.012+.051*j
        w=.184+.0065*j; d=.151+.006*j
        def arch(p,a,k):
            x,y,z=p
            return x,y-.053*max(-cos(a),0)**3+.012*sin(2*a+j),z
        m.lathe(GILT if j==1 else (BELT if jack else DARK),
            [(h,w-.009,d-.012),(h+.012,w+.002,d+.003),(h+.056,w,d),(h+.075,w-.016,d-.011)],
            24,shape=arch,cap=False)
        rim_profile(m,BRASS,h+.01,w+.003,d+.005,.008,23,shape=arch)
    m.at(2).fit(*cut)
    if jack:
        def quilt(p,a,k):
            x,y,z=p
            d=1+.026*cos(16*a+3*y)+.008*sin(131*y+2*a)
            return x*d,y+.0062*sin(5*a+11*y),z*d
        m.lathe(COAT,[(-.208,.166,.137),(-.174,.187,.158),(-.154,.193,.162),
            (-.124,.197,.159),(-.116,.201,.166),(-.074,.209,.168),(-.027,.221,.173),
            (.047,.234,.181),(.111,.236,.163),(.139,.21,.157),(.158,.157,.128),
            (.173,.109,.106)],36,shape=quilt)
        for a in range(16):
            t=tau*a/16
            w,d=sin(t),cos(t)
            path=[(.193*w,-.165,.159*d),(.206*w,-.11,.171*d),(.219*w,-.04,.179*d),
                  (.238*w,.044,.187*d),(.237*w,.111,.169*d),(.201*w,.144,.151*d)]
            m.tube(band(BELT),path,.0047,5)
            if a%2:
                for x,y,z in path[1:-1]:
                    stud(m,(x,y,z),(w,.14,d),.0063)
    else:
        def flute(p,a,j):
            x,y,z=p
            front=max(0,-cos(a))
            rib=1+.027*(cos(a*20+.021)+1)*front+.009*cos(a*11)
            return x*rib,y-.068*front**6*(1-smooth((y+.14)/.2)),z*rib-.042*front**7
        m.lathe(STEEL,[(-.181,.153,.134),(-.161,.187,.151),(-.122,.194,.157),(-.06,.208,.164),
            (.011,.232,.17),(.069,.239,.167),(.106,.229,.152),(.141,.215,.133),(.17,.142,.118),
            (.178,.097,.105)],48,shape=flute)
        for h,w,d,mat in [(-.168,.193,.156,BRASS),(-.141,.196,.163,DARK)]:
            rim_profile(m,mat,h,w,d,.014,44,shape=flute)
        for side in (-1,1):
            path=[(.004*side,-.206,-.212),(.018*side,-.131,-.21),(.059*side,-.047,-.202),
                  (.103*side,.02,-.18),(.164*side,.071,-.141),(.182*side,.126,-.099)]
            m.tube(band(BRASS),path,.0091,7)
            m.tube(band(BRIGHT),[(x*.877,y+.022,z-.009) for x,y,z in path],.0042,5)
            for x,y,z in path[1:-1]:
                stud(m,(x,y,z-.007),(side*.32,0,-1),.0077,BRIGHT)
        # A perforated backplate. Parallel ribs carry two narrow straps.
        for side in (-1,1):
            m.tube(band(DARK),[(side*.059,-.15,.151),(side*.083,.01,.163),
                                (side*.108,.09,.151),(side*.13,.151,.093)],.015,7)
            for j in range(3):
                stud(m,(side*(.064+.017*j),-.116+.086*j,.164),Z,.0092,BRASS)
    strap=[(-.142,-.178,-.121),(-.094,-.126,-.169),(-.053,-.073,-.207),(.01,.004,-.231),
           (.072,.071,-.191),(.117,.134,-.143),(.143,.158,-.093),(.164,.159,-.018),
           (.149,.146,.091),(.117,.117,.136),(.018,.014,.19),(-.097,-.129,.151),(-.148,-.197,.114)]
    if not jack:
        strap=[(x, y, z-.004 if z<0 else z) for x,y,z in strap]
    for side in (-1,1):
        m.tube(band(BELT if jack else BLUE),[(x+side*.012,y-side*.009,z) for x,y,z in strap],.018,7)
    m.plate(BRASS,(.037,.031,-.23),(.074,.091,.022),around_z(-.636),.007)
    m.plate(DARK,(.037,.031,-.245),(.043,.061,.012),around_z(-.636),.003)
    stud(m,(.037,.031,-.254),scale(Z,-1),.021,BRIGHT,8)
    m.lathe(MAIL,[(.119,.138,.13),(.162,.143,.132),(.211,.111,.107),(.303,.096,.101)],16)
    m.lathe(DARK if jack else GILT,[(.105,.174,.159),(.137,.184,.167),(.159,.153,.145),
             (.187,.139,.129),(.217,.147,.138)],22,cap=False)
    rim_profile(m,BRASS,.206,.151,.144,.016,22)
    # The aventail falls from the coif onto the rolled collar.
    def net(p,a,k):
        x,y,z=p
        d=1+.027*sin(13*a+5*y)+.011*cos(24*a-13*y)
        return x*d,y-.091*max(-cos(a),0)**3*smooth((.291-y)/.211),z*d
    m.lathe(MAIL,[(.127,.213,.206),(.148,.196,.181),(.171,.164,.161),
                (.194,.143,.134),(.244,.119,.121),(.301,.118,.119)],31,shape=net)
    # The scarf rides asymmetrically over the near clavicle.
    for i in range(4):
        mat=VELVET if jack else BLUE
        def fold(p,a,j):
            x,y,z=p
            y += .043*sin(a+.271*i)+.0087*sin(3*a+i*.431)
            y -= .063*max(-cos(a-.09*i),0)**3
            return x,y,z
        y=.122+.0143*i
        m.lathe(mat,[(y,.223-.012*i,.209-.012*i),(y+.018,.236-.013*i,.216-.014*i),
                     (y+.029,.218-.012*i,.197-.011*i)],30,cap=False,shape=fold)
    for side in (-1,1):
        m.rim(band(GILT),(side*.179,.112,-.135),.037,.0054,17,5,
              compose(around_y(-.562*side),around_x(pi/2)))
        stud(m,(side*.183,.109,-.143),(.62*side,.193,-1),.019,BRASS,8)


def upper(centres,jack):
    m=Mesh(centres,[1,2,4,5,6,7,8,9])
    ribs(m,jack)
    arm(m,4,-1,jack)
    arm(m,7,1,jack)
    return m


def shoe(m,k,side,jack):
    m.at(k).fit(.858,.858,.966)
    def fit(p,a,j):
        x,y,z=p
        return x*(1-.073*cos(a)),y,z
    # The contact outline follows the exact pivots used for heel and toe roll.
    m.lathe(HIDE,[(0,.068,.1385,0,-.0125),(.008,.075,.142,0,-.012),
          (.028,.081,.142,0,-.012),(.041,.077,.14,0,-.009)],20,shape=fit,power=.643)
    m.lathe(BELT if jack else HIDE,[(.033,.077,.137,0,-.01),(.052,.074,.14,0,-.014),
            (.076,.073,.131,0,-.011),(.097,.066,.113,0,.009),(.123,.067,.095,0,.025),
            (.138,.061,.084,0,.035),(.149,.061,.073,0,.041),(.169,.071,.074,0,.039),
            (.183,.069,.076,0,.042),(.201,.062,.067,0,.044)],16,shape=fit,power=.731)
    for i in range(3):
        y=.029+.024*i
        w=.083-.006*i
        d=.144-.014*i
        m.lathe(DARK if jack else (STEEL if i!=1 else GILT),
                [(y,w-.006,d-.005),(y+.006,w,d),(y+.028,w-.002,d-.001),
                 (y+.039,w-.007,d-.012),(y+.044,w-.011,d-.019)],
                13,(0,0,-.019+.013*i),angle=pi-1.11,arc=2.22,power=.753,shape=fit)
    for y,r,d in [(.123,.071,.086),(.162,.069,.079)]:
        rim_profile(m,BELT,y,r,d,.026,14,center=(0,0,.036),power=.697)
        m.plate(BRASS,(side*r,y+.011,.017),(.016,.038,.042),around_x(-.213))
        m.plate(DARK,(side*(r+.009),y+.011,.017),(.006,.019,.023),around_x(-.213))
    for j in range(2):
        m.tube(HIDE,[(-.059,.083,-.044+.022*j),(0,.102,-.073+.024*j),
                     (.059,.083,-.044+.022*j)],.0052,6)
    for x in (-.039,.039):
        stud(m,(x,.051,-.156),(.216,0,-1),.0062)


def knee(m,k,side,jack):
    m.at(k).fit(.726 if jack else .795,1,.778 if jack else .842)
    # A hammered poleyn with a turned steel edge, wing and hinge cap.
    C=(0,.004,-.055)
    R=around_x(-pi/2)
    m.lathe(DARK if jack else STEEL,[(-.054,.077,.087),(-.019,.089,.113),(.011,.096,.119),
        (.024,.088,.11),(.044,.067,.092),(.063,.036,.067),(.072,.009,.031)],16,C,R)
    m.rim(band(BRASS),add(C,(0,0,-.013)),(.096,.117),.0076,18,6,R)
    m.tube(band(SILVER),[(0,-.11,-.073),(0,-.068,-.111),(0,0,-.13),
                         (0,.056,-.12),(0,.109,-.081)],.0078,6)
    axis=scale(X,side)
    plate=GILT if not jack else DARK
    m.lathe(plate,[(-.015,.064,.083),(.009,.058,.081),(.02,.049,.069)],
            11,(side*.076,.003,-.036),frame(axis))
    stud(m,(side*.097,0,-.035),axis,.027,BRASS,8)
    for x in (-.069,.069):
        stud(m,(x,.036,-.104),(x*5,0,-1),.0081)
    def shin(p,a,j):
        x,y,z=p
        return x,y,z-.018*max(-cos(a),0)**6
    m.lathe(BELT if jack else DARK,[(-.399,.051,.056),(-.356,.068,.071),(-.315,.065,.069),
        (-.263,.07,.081),(-.192,.081,.091),(-.127,.086,.092),
        (-.082,.081,.092),(-.059,.078,.084)],15)
    m.lathe(DARK if jack else STEEL,[(-.33,.069,.076),(-.303,.075,.081),
       (-.24,.076,.087),(-.178,.086,.091),(-.127,.09,.095),(-.078,.084,.093)],
       13,shape=shin,angle=pi-1.77,arc=3.54)
    for h,w,d in [(-.318,.082,.107),(-.213,.087,.112),(-.127,.096,.118)]:
        rim_profile(m,HIDE,h,w,d,.027,16,center=(0,0,-.008))
        m.plate(BRASS,(side*(w+.002),h+.014,.013),(.018,.04,.05),around_z(.09*side))
        m.plate(BELT,(side*(w+.013),h+.014,.013),(.007,.019,.028))
    m.tube(band(BRASS),[(0,-.308,-.108),(0,-.243,-.106),(0,-.16,-.116),
                         (0,-.076,-.111)],.0061,5)


def panels(m,k,side,jack):
    """Split the coat front and back. The hem follows the step while the
    top stays belted to the waist, leaving one loose vent over each knee."""
    m.at(k)
    height = (.427 if side<0 else .371) if jack else (.348 if side<0 else .286)
    def drape(u,t):
        a = -.593+4.388*u
        depth = .035+.061*t
        pleat = (sin(6*a+t*1.41)+.357*sin(11*a-t)+.167*cos(14*a+.654))*depth
        width = .107+.048*t if jack else .099+.031*t
        flare = max(cos(a),0)**3
        d = .139+.035*t+.033*t*flare if jack else .12+.033*t+.027*t*flare
        r = 1+pleat
        y = .036-height*t
        y += (.071*cos(a+.818)+.026*sin(3*a-t)+.029*side)*t**3
        y += .012*t**4*(sin(18*a-.31)+.75*sin(41*a+.438))
        x = side*width*r*sin(a)
        return x, y, d*r*cos(a)
    def skin(p):
        t = smooth((m.centres[k][1]-p[1]+.021)/.239)
        return [(0,1-t),(k,t)]
    def trim(u,v,gap):
        x,y,z = drape(u,1-v)
        return x*gap,y,z*gap
    def piece(mat,lo,hi,top,bot,layer,nu,nv):
        rows = [[trim(lo+(hi-lo)*u,bot+(top-bot)*v,layer)
                    for u in lin(nu)] for v in lin(nv)]
        m.surface(mat,rows,skin=skin,reverse=side<0)
    # Downward opening split leaves the inner mail readable on a lunge.
    piece(HIDE,0,1,1,0,.976,36,13)
    piece(COAT if jack else BLUE,0,1,1,0,1,36,18)
    piece(band(VELVET if jack else BLACK),0,1,.177,.019,1.022,36,5)
    for v in (.04,.144):
        piece(band(CORD),0,1,v+.009,v,1.047,36,2)
    for u in (.008,.975):
        piece(BELT if jack else BLUE,u,u+.017,.963,.027,1.043,3,14)
    # Welted seams, dyed a little darker in the seams, with a repair
    # crossing the lower part of the unshielded side.
    for u in (.18,.39,.61,.82):
        m.tube(band(BELT if jack else BLACK),
               [trim(u,v,1.01) for v in lin(17)],.0036,4,skin=skin)
    if side>0:
        patch = HIDE if jack else BLUE
        piece(patch,.519,.712,.51,.223,1.055,10,9)
        for i in range(6):
            v = .25+.042*i
            m.tube(band(CORD),[trim(.502,v,1.084),trim(.522,v+.01,1.107),
                                 trim(.545,v+.021,1.073)],.0021,4,skin=skin)


def leg(m,k,side,jack):
    m.at(k).fit(.819 if jack else .893,1,.849 if jack else .923)
    def crinkle(p,a,j):
        x,y,z=p
        d=1+.031*sin(5*a+11*y)+.027*cos(3*a+55*y)
        return x*d,y+.0091*sin(3*a+17*y),z*d
    m.lathe(HIDE,[(-.851,.053),(-.783,.064),(-.695,.071),(-.556,.082),(-.502,.084),
        (-.492,.077),(-.471,.082),(-.462,.087),(-.435,.078),(-.409,.085),(-.395,.094),
        (-.381,.09),(-.367,.093),(-.349,.088),(-.335,.099),(-.316,.099,.107),(-.294,.096,.101),
        (-.26,.101,.117),(-.221,.105,.114),(-.116,.118,.123),(-.057,.115,.12),(.042,.104,.119)],
        14,shape=crinkle,skin=overlap(m,k,k+1,.184))
    def waist(p):
        t = smooth((m.centres[k][1]-p[1]+.021)/.239)
        return [(0,1-t),(k,t)]
    if not jack:
        m.lathe(DARK,[(-.369,.089,.106),(-.34,.101,.116),(-.221,.114,.125),
                   (-.191,.112,.129)],16,cap=False)
        rim_profile(m,BRASS,-.343,.107,.121,.011)
    else:
        m.lathe(MAIL,[(-.307,.104,.119),(-.213,.117,.127),(-.077,.127,.135)],15,cap=False)
    panels(m,k,side,jack)
    m.at(k).fit(.962,1,1.082)
    for j in range(0 if jack else 3):
        y=-.243+.063*j
        w=.146-.008*j; d=.155+.005*j
        def drop(p,a,n):
            x,h,z=p
            return x,h-.062*side*sin(a)-.021*cos(2*a+.6*side),z
        def cut(y,w,d):
            return [(y,w-.01,d-.009),(y+.009,w,d),(y+.091,w-.007,d-.003),
                    (y+.102,w-.014,d-.013)]
        angle=pi/2-side*.88
        m.lathe(DARK,cut(y,w,d),16,shape=drop,angle=angle,
                arc=pi,skin=waist,power=.757)
        rim_profile(m,GILT if j==0 else STEEL,y+.006,w+.002,d+.003,.013,16,shape=drop,angle=angle,
                 arc=pi,skin=waist,power=.757)
        for t in (.11,.49,.87):
            a=angle+t*pi
            x,h,z=drop((w*spow(sin(a),.757),y+.027,d*spow(cos(a),.757)),a,0)
            m.lathe(BRASS,[(-.008,.01),(.005,.01),(.009,.006)],6,(x,h,z),
                     frame((x,0,z)),cap="top",skin=waist)
    knee(m,k+1,side,jack)
    shoe(m,k+2,side,jack)


def lower(centres,jack):
    m=Mesh(centres,[0,10,11,12,13,14,15])
    m.at(0).fit(.815 if jack else .877,1,.838 if jack else .887)
    m.lathe(MAIL,[(-.134,.197,.138),(-.105,.214,.158),(.018,.203,.157),
            (.103,.186,.149),(.166,.153,.136)],19)
    def sway(p,a,j):
        x,y,z=p
        return x,y-.027*sin(a+.45),z
    m.lathe(BELT if jack else BLUE,[(-.032,.221,.173),(-.008,.231,.181),
            (.041,.224,.182),(.077,.216,.175),(.129,.197,.158)],20,shape=sway)
    for j in range(3):
        h=.009+.031*j; w=.228-.006*j; d=.185-.005*j
        rim_profile(m,BELT if j!=1 else HIDE,h,w,d,.029,21,shape=sway)
    for i in range(11):
        a=tau*(i+.321)/11
        basis=around_y(a)
        c=(.219*sin(a),.054-.027*sin(a+.45),.176*cos(a))
        m.plate(BRASS if i%2 else DARK,c,(.063,.078,.028),basis,.006)
        stud(m,add(c,scale(basis[2],.013)),basis[2],.012,BRIGHT)
    m.plate(GILT,(0,.059,-.186),(.123,.118,.041),around_z(.082),.008)
    m.plate(HIDE,(0,.061,-.21),(.086,.076,.012),around_z(.082))
    m.plate(BRASS,(-.018,.067,-.218),(.072,.021,.022),around_z(.114))
    for side in (-1,1):
        m.rim(band(BRASS),(side*.132,.018,-.159),(.029,.044),.0061,12,5,
              compose(around_y(-.61*side),around_x(pi/2)))
    # Belt pouch and a small drinking horn at the back help locate the
    # turning pelvis from the follow camera.
    m.plate(BELT,(-.117,-.049,.171),(.16,.163,.079),around_y(-.421),.014)
    m.plate(HIDE,(-.128,-.021,.199),(.168,.102,.056),around_y(-.421),.012)
    stud(m,(-.136,-.039,.233),(-.438,0,1),.018,BRASS,7)
    m.lathe(CORD,[(-.149,.012,.014,.032,0),(-.129,.032,.031,.023,0),(-.063,.047),
             (.024,.038),(.051,.024)],11,(.121,0,.163),around_z(-.518))
    for j in (-1,1):
        m.rim(band(BRASS),(.102+j*.021,-.021+j*.046,.164),.045,.0072,12,5,around_z(-.518))
    for k,s in [(10,-1),(13,1)]:
        leg(m,k,s,jack)
    return m


def sallet(m):
    def shell(p,a,j):
        x,y,z=p
        cheek=max(0,-cos(a))
        return x*(1+.019*cos(16*a)),y-.012*cos(a*2),z-.027*cheek**6+.055*max(0,cos(a))**4*max(.1,1-y*16)
    m.lathe(STEEL,[(-.073,.125,.141),(-.057,.132,.148),(-.009,.135,.147),(.046,.133,.151),
        (.084,.126,.142),(.119,.112,.128),(.145,.094,.108),(.164,.065,.09),
        (.171,.047,.061),(.176,.021,.029)],36,shape=shell)
    # Flutes rise to a comb with two burnished edges.
    for i in (-2,-1,0,1,2):
        a=pi+i*.359
        base=[(.14,.047,.156),(.129,.092,.146),(.104,.132,.117),
              (.079,.157,.091),(.052,.17,.069),(.024,.177,.034)]
        points=[shell((w*sin(a),h,d*cos(a)),a,0) for w,h,d in base]
        m.tube(BRASS if i==0 else band(SILVER),points,.012 if i==0 else .0062,7)
    comb=[(0,.039,-.184),(0,.12,-.156),(0,.159,-.112),(0,.186,-.052),
          (0,.198,.018),(0,.188,.105),(0,.133,.163),(0,.05,.191),(0,-.026,.218)]
    m.tube(band(GILT),comb,[.012,.013,.018,.021,.022,.021,.018,.014,.009],9)
    m.tube(band(BRIGHT),[(x,y+.013,z) for x,y,z in comb],.0051,6)
    # The ocular slit is a deep, unlit gap bordered by separate visor leaves.
    def face(p,a,j):
        x,y,z=p
        t=max(0,-cos(a))
        return x,y+.013*cos(a*2),z-.055*t**6
    m.lathe(BLACK,[(-.034,.138,.152),(.012,.139,.154),(.056,.136,.153)],27,
            shape=face,angle=pi-1.42,arc=2.84)
    m.lathe(DARK,[(-.15,.101,.103),(-.126,.114,.125),(-.087,.122,.138),
                   (-.063,.132,.143),(-.044,.139,.159),(-.023,.141,.161),
                   (.001,.142,.159),(.006,.137,.148)], 30,
            angle=pi-1.637,arc=3.274,shape=face)
    for h,w,d,mat in [(-.124,.126,.135,BRASS),(-.046,.145,.164,STEEL),
                       (-.007,.145,.164,SILVER),(.036,.149,.166,BRASS)]:
        rim_profile(m,mat,h,w,d,.012,28,shape=face,angle=pi-1.641,arc=3.282)
    m.lathe(STEEL,[(.039,.146,.164),(.048,.151,.169),(.063,.145,.165),(.082,.126,.145)],
            31,shape=face,angle=pi-1.558,arc=3.116)
    for side in (-1,1):
        for j in range(7):
            a=pi+side*(.21+.139*j)
            x,y,z=face((.142*sin(a),-.021,.162*cos(a)),a,0)
            n=unit((-.44*side+sin(a),-.16,cos(a)))
            m.oval(BLACK,(x,y,z),(.0046,.014,.005),6,4,around_y(a+.371*side))
            x,y,z=face((.131*sin(a),-.076,.146*cos(a)),a,0)
            stud(m,(x,y,z),n,.0073,BLACK,7)
        m.tube(band(BRIGHT),[(side*.017,-.103,-.187),(side*.012,-.066,-.201),
                             (side*.007,-.009,-.216)],.0052,6)
        for j in range(4):
            a=pi+side*(.513+.241*j)
            p=face((.149*sin(a),.059,.166*cos(a)),a,0)
            stud(m,p,(sin(a),.43,cos(a)),.0068,BRIGHT)
    for j in range(3):
        h=-.143+.043*j; r=.143-.005*j; d=.24-.017*j
        m.lathe(DARK if j==1 else STEEL,[(h,r-.008,d-.011),(h+.006,r,d),
           (h+.041,r-.004,d-.027),(h+.058,r-.018,d-.054)],
           18,angle=-1.42,arc=2.84)
        rim_profile(m,BRASS,h,r+.002,d+.003,.008,18,angle=-1.42,arc=2.84)


def morion(m):
    # A kettle brim swept up on the left. The padded coif frames a
    # charcoal-dark mask and its hand-punched bronze noseguard.
    def hood(p,a,j):
        x,y,z=p
        r=1+.031*sin(11*a+y*14)+.008*cos(6*a-19*y)
        return x*r,y+.011*sin(3*a-.7),z*r
    m.lathe(MAIL,[(-.169,.167,.146),(-.147,.169,.149),(-.127,.149,.132),
        (-.088,.146,.143),(-.047,.139,.144),(-.024,.144,.151),(.029,.137,.15),
        (.067,.129,.143),(.094,.112,.123),(.131,.087,.107),(.144,.063,.078)],24,shape=hood)
    R=around_x(-pi/2)
    m.lathe(BLACK,[(-.076,.079,.119),(-.039,.111,.139),(.014,.104,.123),
        (.043,.074,.096),(.053,.038,.071)],21,(0,-.014,-.123),R)
    m.rim(band(CORD),(0,-.017,-.121),(.112,.129),.014,25,7,R)
    def brim(p,a,j):
        x,y,z=p
        return x,y+smooth((.174-y)/.106)*(.078*sin(a)*max(0,-sin(a))+.027*cos(a)+.012*sin(3*a)),z
    m.lathe(DARK,[(.017,.19,.201),(.026,.208,.219),(.034,.214,.224),(.041,.211,.218),
        (.067,.176,.172),(.096,.132,.139),(.132,.109,.119),(.161,.074,.08),
        (.179,.041,.049),(.189,.016,.02)],30,shape=brim)
    for h,w,d,pigment in [(.022,.215,.225,BRASS),(.044,.211,.218,STEEL),
                           (.088,.149,.16,GILT)]:
        rim_profile(m,pigment,h,w,d,.009,30,shape=brim)
    for i in range(18):
        t=tau*(i+.33)/18
        pos=brim((.174*sin(t),.069,.177*cos(t)),t,0)
        stud(m,pos,(sin(t),.597,cos(t)),.0082,BRIGHT)
    m.tube(band(BRASS),[(0,.013,-.156),(0,.081,-.161),(0,.135,-.109),
                          (0,.171,-.061),(0,.191,.011),(0,.184,.078),(0,.152,.136)],.012,8)
    m.plate(GILT,(0,-.031,-.182),(.043,.144,.026),around_x(.151))
    for side in (-1,1):
        m.oval(DARK,(side*.056,-.064,-.147),(.046,.058,.027),10,6,around_y(-side*.288))
        m.tube(BRASS,[(0,-.036,-.197),(side*.038,-.023,-.177),
                       (side*.084,-.014,-.158),(side*.104,.024,-.129)],.0082,7)
        for j in range(3):
            m.tube(band(STEEL),[(side*.014,-.057-j*.018,-.182),
                    (side*.052,-.049-j*.018,-.178),(side*.086,-.044-j*.018,-.159)],.0041,6)


def helm(jack):
    m=Mesh()
    # The 1.84 m bind spans 7.5 unarmoured heads of 245 mm each. The kettle brim and the sallet tail clear the padded coif.
    m.fit(*((.778,.797,.779) if jack else (.693,.771,.712)))
    m.lathe(MAIL,[(-.211,.113,.108),(-.172,.119,.124),(-.107,.11,.129),
             (-.093,.113,.128),(-.04,.115,.129),(.074,.106,.121)],18)
    if jack: morion(m)
    else: sallet(m)
    for side in (-1,1):
        axis=scale(X,side)
        c=(side*.134,-.008,-.006)
        m.lathe(DARK,[(-.016,.057),(0,.061),(.015,.056),(.022,.044)],13,c,frame(axis))
        m.rim(band(BRASS),add(c,scale(axis,.018)),.049,.0053,16,6,frame(axis))
        stud(m,add(c,scale(axis,.023)),axis,.024,BRIGHT,8)
        m.plate(DARK,add(c,scale(axis,.041)),(.004,.006,.034),around_x(.613))
        for j in range(6):
            a=j*pi/3
            stud(m,add(c,(side*.022,.036*cos(a),.036*sin(a))),axis,.0056,BRASS,5)
    return m


def blade(jack,edge,tip):
    m=Mesh()
    bottom=-.127 if jack else -.229
    m.lathe(HIDE,[(bottom,.019),(bottom+.019,.024),(.087,.025),(.102,.021)],12)
    points=[]
    for f in lin(128):
        a=tau*(10 if jack else 14)*f
        points.append((.023*sin(a),bottom+.022+(.057-bottom)*f,.023*cos(a)))
    m.tube(band(BELT if jack else BLUE),points,.0061,5,cap=True)
    for y in [bottom+.028,.075]:
        m.lathe(band(BRASS),[(y-.013,.026),(y-.009,.031),(y+.009,.031),(y+.013,.026)],12)
    m.lathe(GILT,[(bottom-.062,.016),(bottom-.055,.031),(bottom-.029,.044),
                  (bottom-.018,.046),(bottom+.012,.033),(bottom+.021,.028)],12)
    m.rim(band(BRASS),(0,bottom-.019,0),.044,.0041,12,5)
    for side in (-1,1):
        path=[(0,.103,0),(.077*side,.106,0),(.139*side,.087,0),
              (.188*side,.09,0),(.214*side,.119,0)]
        m.tube(DARK,path,[.026,.023,.017,.014,.009],9,cap=True)
        m.tube(band(BRIGHT),[(x,y,z+.014) for x,y,z in path],.0042,6)
        m.oval(BRASS,path[-1],(.017,.027,.014),8,5,around_z(-.518*side))
        stud(m,(0,.113,.036*side),scale(Z,side),.024,BRIGHT,8)
    m.plate(BRASS,(0,.109,0),(.118,.069,.056),bevel=.012)
    m.lathe(DARK,[(.107,.045,.02),(.126,.05,.023),(.146,.044,.019),
                 (edge-.017,.042,.016),(edge+.017,.035,.012)],10,power=.681)
    if jack:
        profile=[(edge-.023,.033,.014,0),(edge+.024,.049,.015,0),
            (edge+.18,.044,.013,.007),(tip-.281,.049,.014,.009),
            (tip-.139,.052,.011,.007),(tip-.097,.054,.009,.006),
            (tip-.064,.044,.007,.008),(tip-.017,.015,.006,.007),(tip,.001,.001,0)]
    else:
        profile=[(edge-.053,.04,.019,0),(edge-.006,.045,.017,0),
            (edge+.064,.043,.016,0),(edge+.355,.037,.014,0),(tip-.251,.029,.012,0),
            (tip-.112,.024,.01,0),(tip-.063,.017,.008,0),(tip,.001,.001,0)]
    section=[(-1.,0),(-.674,.741),(-.263,1.),(-.146,.71),(.146,.71),
             (.263,1.),(.674,.741),(1.,0)]
    for s in (-1,1):
        for i,mat in enumerate((SILVER,STEEL,SILVER,DARK,SILVER,STEEL,SILVER)):
            mesh=[[(shift+x*w,y,z*d*s) for x,z in section[i:i+2]] for y,w,d,shift in profile]
            m.surface(mat,mesh,reverse=s<0)
        m.tube(band(BRASS),[(offset,y,z*.76*s) for y,w,z,offset in profile[:-3]],.0021,5)
    return m


def shield():
    """An hourglass with its throat pinched shut, held by two hammered wings."""
    m=Mesh()
    def front(x,y,lift=0):
        return x,y,-.177+.731*x*x+.163*y*y-lift
    outline=[(-.466,.021),(-.443,.066),(-.417,.109),(-.347,.178),(-.268,.232),(-.137,.278),
             (.024,.306),(.161,.316),(.318,.319),(.368,.283),(.379,.212),(.384,.116),
             (.417,.051),(.433,.027)]
    panel=[[front((2*u-1)*width,y) for u in lin(17)] for y,width in outline]
    m.surface(LACQUER,panel,reverse=True)
    inner=[[add(p,(0,0,.051)) for p in row] for row in panel]
    m.surface(HIDE,inner)
    boundary=[row[-1] for row in panel]+[row[0] for row in reversed(panel)]+[panel[0][-1]]
    m.surface(DARK,[boundary,[add(p,(0,0,.051)) for p in boundary]],closed=True)
    m.tube(band(STEEL),[add(p,(0,0,.016)) for p in boundary],.024,7,loop=True,right=Z)
    for k,w,mat in [(.966,.012,BRASS),(.895,.006,BRIGHT)]:
        path=[front(x*k,y*k,.008) for x,y,z in boundary]
        m.tube(band(mat),path,w,7,loop=True,right=Z)
    for i,(x,y,z) in enumerate(boundary[:-1]):
        p=front(x*.937,y*.939,.013)
        axis=(x,.117*y,-1.)
        stud(m,p,axis,.011 if i%3 else .018,BRASS,8)
    # Behind the door, a vertical handle exactly through the hand centre.
    m.tube(BELT,[(0,-.153,-.136),(0,-.122,-.012),(0,-.113,0),
                 (0,.113,0),(0,.121,-.012),(0,.152,-.139)],.024,10,cap=True)
    for h in (.145,-.143):
        path=[front(.273*(2*u-1),h,-.058) for u in lin(11)]
        m.tube(DARK,path,.025,7,cap=True)
        for side in (-1,1):
            stud(m,front(.193*side,h,-.078),Z,.018,BRASS)
    # Pierced shell around the timepiece.
    ring=around_x(-pi/2)
    for j,r in enumerate((.143,.118,.089)):
        m.rim(band((DARK,BRASS,BRIGHT)[j]),(0,0,-.181-.013*j),r,.019-.004*j,26,7,ring)
    m.lathe(GILT,[(-.018,.132),(.009,.122),(.023,.104),(.029,.086)],22,(0,0,-.183),ring)
    for j in range(12):
        t=tau*j/12
        pos=(.131*sin(t),.131*cos(t),-.203)
        stud(m,pos,scale(Z,-1),.012 if j%3 else .019,BRIGHT,7)
    for s in (-1,1):
        m.plate(BRASS,(0,s*.067,-.218),(.117,.017,.024))
        m.tube(band(BRIGHT),[(-.052,s*.067,-.223),(-.041,s*.041,-.229),(0,0,-.234),
                     (.041,s*.041,-.229),(.052,s*.067,-.223)],.0084,7)
        for j in range(6):
            y=.119-.049*j
            tip=.334-.051*j
            x=.258-.021*max(0,j-2)
            path=[front(.123*s,y*.647,.034),front(.158*s,y+.025,.031),
                  front((x-.027)*s,tip-.062,.026),front(x*s,tip,.019)]
            m.tube(BRASS if j%2 else BRIGHT,path,[.014,.022,.021,.0041],7,cap=True)
            m.tube(band(STEEL),[(x,y,z-.018) for x,y,z in path],[.003,.005,.004,.002],5)
        p=[front(s*x,y,.022) for x,y in [(.084,-.127),(.13,-.221),(.083,-.301),(.021,-.369)]]
        m.tube(BRASS,p,[.013,.018,.012,.005],7,cap=True)
    for y in (.238,.031,-.256):
        if abs(y)<.1: continue
        p=front(0,y,.031)
        m.plate(GILT,p,(.085,.085,.033),around_z(pi/4))
        stud(m,add(p,(0,0,-.017)),scale(Z,-1),.022,SILVER,8)
    return m
