"""The wake passes through the archivolts into the lantern court of the ward."""
from math import cos,pi,sin,tau

import keep_portal
from keep_mesh import fleche,lancet,pointed
from keep_march_stone import Ashlar
from keep_march_patina import Patina,quarries
from keep_march_ranges import vault,window


def narthex():
    """Coursed stone continuous through the tunnel and onto the rising street."""
    m=Ashlar()
    # The outer jambs surround the full five-metre opening of the grille.
    arc=[(2.5,-.32)]+pointed(2.5,4,8,n=14)
    for sign in (-1,1):
        for (u,y),(v,h) in zip(arc,arc[1:]):
            for z,side in ((0,1),(-4,-1)):
                edge=[(sign*u,y,z),(sign*6.4,y,z),(sign*6.4,h,z),(sign*v,h,z)]
                m.face(edge[::sign*side])
        m.face([(sign*6.4,-.32,0),(sign*6.4,-.32,-4),(sign*6.4,8,-4),(sign*6.4,8,0)][::sign])
    m.arch(0,4,2.5,4,8,[(0,-4,''),(0,0,'')],14)
    for sign in (-1,1):
        with m.at(sign*2.5,0,-2,-sign*pi/2):
            # Leave each panel recessed behind the unobstructed five-metre reveal.
            m.box((0,.176,-.352),(4,.992,.704))
            m.box((0,3.763,-.352),(4,.474,.704))
            for j in (-1,1):
                m.box((j*1.791,2.078,-.352),(.418,2.962,.704))
            m.box((0,2.077,-.528),(3.274,3.062,.484))
    m.box((0,11.67,-2),(12.8,7.34,4))
    for z,side in ((0,1),(-4,-1)):
        m.face([(-6.4,15.34,z),(6.4,15.34,z),(0,19.5,z)][::side])
    for sign in (-1,1):
        m.face([(sign*6.4,15.34,0),(sign*6.4,15.34,-4),
                (0,19.5,-4),(0,19.5,0)][::sign])
    # The choked street beyond the chapter boundary is seen through the grille.
    # The first slab abuts the far end of the actual walkable floor at -4.
    m.box((0,-.42,-6.11),(11,.84,4.22))
    for j in range(13):
        m.box((0,.069+j*.138,-8.411-j*.388),(8.44,.138,.419))
    m.box((0,1.121,-16.9),(9.287,1.346,7.32))
    m.box((0,7.291,-20.47),(12.211,14.993,1.763))
    for sign in (-1,1):
        m.box((sign*5.168,7.2,-11.308),(1.945,15,15.12))
        for j in range(5):
            z=-4.57-j*3.59
            m.box((sign*4.242,5.977,z),(.932,12.511,.721))
            m.box((sign*4.172,3.239,z),(.976,.376,.861))
        for y in (6.636,11.313):
            m.box((sign*4.102,y,-11.474),(.868,.323,15.216))
    vault(m,0,-13.751,8.925,1.15,5.72,10.717,1.139)
    m.box((0,11.461,-13.765),(9.12,1.541,1.173))
    return m


def lantern(m,x,y,z):
    m.lathe(x,z,[(y-.991,.027,'gold'),(y-.861,.23,'iron'),
        (y-.783,.225,'gold'),(y-.233,.298,'ember'),(y-.197,.321,'gold'),
        (y-.143,.376,'iron'),(y,.054,'lead')],6)
    for j in range(6):
        a=tau*(j+.5)/6
        m.pipe((x+.227*sin(a),y-.82,z+.227*cos(a)),
               (x+.315*sin(a),y-.188,z+.315*cos(a)),.028,'iron',5)


def court(m):
    """Lantern-lit galleries behind the portcullis and a glimpse of the ascent."""
    for side in (-1,1):
        for j in range(4):
            with m.at(side*4.174,0,-6.163-j*3.562,-side*pi/2):
                foot=.46+(.0,.58,1.68,1.79)[j]
                lancet(m,0,0,foot,.949,5.711-foot,'amber' if j==2 else 'black')
                m.box((0,foot-.271,.09),(3.222,.227,.427),'stone')
                for i in (-1,1):
                    lancet(m,i*.692,0,7.174,.472,2.818,'red' if i+j==0 else 'amber',False)
            x=side*3.64
            z=-5.017-j*3.593
            m.pipe((x,4.517,z),(x-side*.639,4.263,z),.061,'iron',6)
            m.pipe((x,3.71,z),(x-side*.513,4.29,z),.054,'iron',6)
            lantern(m,x-.593*side,4.273,z)
    m.arch(0,1.534,3.627,5.72,10.717,[(0,-13.277,'black'),
        (.143,-12.945,'stone'),(.287,-12.968,'ivory'),(.392,-13.301,'shadow')],7)
    for sign in (-1,1):
        for j in range(7):
            x=2.651*sign
            y=.17+j*.276
            z=-8.284-j*.776
            m.lathe(x,z,[(y-.291,.238,'shadow'),(y+.041,.238,'stone'),
                (y+.179,.177,'ivory'),(y+.904,.129,'stone'),(y+1.013,.217,'ivory')],6)
        m.span((x,1.134,-8.126),(x,2.881,-13.278),.376,.224,'stone')
        lantern(m,x,2.13,-8.284)
        m.lathe(x,-8.284,[(1.132,.271,'stone'),(1.283,.228,'ivory')],6)
    # A covered turn into town. The street continues around it to either side.
    for j in range(5):
        h=(4.86,6.192,7.611,6.192,4.86)[j]
        x=(j-2)*1.712
        mat=('black','amber','red','amber','black')[j]
        lancet(m,x,-19.575,2.542,.599,h,mat)
        if j not in (0,4):
            quarries(m,x,-19.545,2.542,.599,2.542+h-1.031,mat)
            for k in range(5):
                y=2.936+k*1.127
                m.box((x,y,-19.42),(1.205,.039,.096),'gold' if k%2 else 'lead')
            for sign in (-1,1):
                m.pipe((x+.472*sign,2.635,-19.462),(x+.48*sign,h+1.516,-19.443),.043,'iron',6)

    for y,h,mat in ((1.85,.211,'shadow'),(2.059,.208,'stone'),(2.291,.184,'ivory')):
        m.box((0,y,-19.455),(9.366,h,.65),mat)


def screen():
    m=keep_portal.gable()
    court(m)
    return m


def archivolts():
    """Ventilation grilles and a procession of engraved leaves around the key."""
    m=keep_portal.passage()
    for sign in (-1,1):
        with m.at(sign*2.5,0,-2,-sign*pi/2):
            for i in (-1,0,1):
                x=.954*i
                m.pane(x,-.275,.78,.342,2.38,3.051,'black')
                m.arch(x,.79,.346,2.388,3.053,[(0,-.274,'shadow'),
                       (.022,-.145,'gold'),(.061,-.136,'lead'),(.086,-.094,'stone'),
                       (.131,-.127,'ivory'),(.148,-.311,'moss')],7)
                for j in range(5):
                    a=x+(j-2)*.124
                    m.pipe((a,.893,-.193),(a,2.752-.046*(j-2)**2,-.191),.019,'iron',5)
                for j in range(5):
                    m.box((x,1.121+j*.303,-.193),(.682,.037,.051),'lead')
                halo_y=1.896 if i else 1.666
                m.ring(x,halo_y,[(.197,-.143,'iron'),(.197,-.051,'gold'),
                       (.246,-.05,'gold'),(.25,-.138,'iron')],16)
                for s in (-1,1):
                    m.span((x+.181*s,halo_y+.146,-.081),(x,halo_y-.36,-.082),.036,.039,'stone')
                for j in (-1,1):
                    x0=x+.448*j
                    m.lathe(x0,-.129,[(.794,.086,'shadow'),(.922,.089,'ivory'),
                        (1.016,.053,'stone'),(2.248,.053,'stone'),
                        (2.329,.078,'ivory'),(2.436,.071,'shadow')],6)
            for y,h,mat in ((.681,.098,'shadow'),(.778,.09,'ivory'),
                            (3.381,.134,'stone'),(3.488,.127,'moss')):
                m.box((0,y,-.149),(3.245,h,.27),mat)
            m.box((0,.743,-.066),(3.373,.071,.103),'gold')
        # Hood crockets are stone forms with a dark copper stem and gilt bud.
        for j,(u,v) in enumerate(pointed(2.5,4,8,1.724,14)[:-1]):
            if j<2:continue
            base=(sign*u,v,1.168)
            a=sign*(u+.191)
            tip=(a,v+.442,1.412)
            m.pipe(base,tip,.079,'moss',5,tip=.041)
            m.pipe((sign*u,v+.104,1.23),(a,v+.178,1.488),.078,'stone',5,tip=.019)
            m.pipe((sign*u,v+.194,1.233),(a-sign*.227,v+.374,1.512),.077,'ivory',5,tip=.016)
            if j%2:m.disk(a,v+.443,1.452,.053,'gold',6)
        for j in range(4):
            x=sign*(2.792+.394*j)
            y=3.538+.034*j
            z=.634+.249*j
            for k in (-1,0,1):
                m.pipe((x,y,z),(x+.078*k,y+.189,z+.183),.042,'stone',5,tip=.013)
            m.disk(x,y+.094,z+.172,.054,'gold',7)
    return m


def reliquary():
    m=keep_portal.pier()
    # Hanging stone baldachin with a pierced frontal arcade.
    for y,h,d,mat in ((5.314,.198,1.333,'shadow'),(5.487,.134,1.541,'stone'),
                      (5.583,.079,1.674,'ivory'),(5.704,.159,1.532,'lead')):
        m.box((0,y,2.451),(d,h,1.372),mat)
    for j in (-1,0,1):
        x=j*.467
        m.arch(x,4.728,.183,4.858,5.251,[(0,2.727,'moss'),(0,3.163,'stone'),
           (.043,3.201,'ivory'),(.097,3.151,'stone'),(.109,2.691,'shadow')],5)
        m.lathe(x-.234,3.067,[(4.391,.012,'gold'),(4.606,.089,'lead'),
             (4.693,.074,'stone'),(4.841,.093,'ivory')],6)
    for sign in (-1,1):
        x=sign*.617
        m.lathe(x,2.716,[(-.037,.196,'moss'),(.333,.193,'stone'),
              (.497,.132,'ivory'),(.934,.107,'stone'),(1.194,.153,'lead')],6)
        m.span((x,5.628,3.081),(0,6.901,3.079),.094,.239,'stone')
        m.span((x,5.84,3.177),(0,7.067,3.17),.053,.089,'ivory')
        fleche(m,x,5.698,3.093,.204,2.06,'stone',6)
    m.pane(0,3.043,5.767,.471,5.884,6.743,'black',6)
    m.ring(0,6.073,[(.171,3.022,'shadow'),(.182,3.153,'lead'),
        (.214,3.155,'gold'),(.256,3.033,'moss')],16)
    fleche(m,0,6.771,3.061,.203,1.524,'stone',6)
    return m
