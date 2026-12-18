"""Common fitted pieces and fastenings shared by the seven Saltwake patterns."""
from dataclasses import dataclass
from .geometry import *

@dataclass(frozen=True)
class Pattern:
    key:str
    scale:float
    metal:str
    edge:str
    lining:str
    sash:str
    trim:str
    leg:str
    weight:float
    hero:bool=False

PATTERNS = {
    'diver': Pattern('diver',1.,'iron','brass','wool','red','trim','soot',1.,True),
    'thrall':Pattern('thrall',.96,'bronze','silver','soot','teal','frieze','wool',.9),
    'warden':Pattern('warden',1.12,'iron','bronze','teal','pall','frieze','mail',1.14),
    'pike':Pattern('pike',1.095,'iron','silver','wool','teal','frieze','wool',.959),
    'smith':Pattern('smith',.96,'iron','bronze','soot','leather','soot','soot',1.227),
    'cantor':Pattern('cantor',1.095,'iron','brass','teal','pall','frieze','wool',.891),
    'ora':Pattern('ora',1.465,'iron','silver','soot','pall','frieze','wool',.967,True)
}

def panel(m, grid, mat, thickness=.006, rim=None, back=None, vector=Z, u=None, v=None):
    """Press a sheet from a grid. Rows ascend and columns run left to right."""
    grid=ARRAY(grid)
    a=grid-ARRAY(vector)*(.5*thickness)
    b=grid+ARRAY(vector)*(.5*thickness)
    m._grid(mat,a,u=u,v=v)
    m._grid(back or mat,b,flip=True,u=u,v=v)
    for x,y,flip in [(a[0],b[0],True),(a[-1],b[-1],False),
                     (a[:,0],b[:,0],False),(a[:,-1],b[:,-1],True)]:
        m._grid(rim or mat,np.stack([x,y],axis=0),flip=flip)
    m._seal()

def corners(m, mat, pts, axis=Z, r=.01):
    m.tube(mat,pts,r,n=5,hint=axis)

def drape(freq,depth,tip=0,tilt=0,phase=0):
    """Cloth fluting. The lower edge bends in a shallow bias curve."""
    def shape(ring,t,i):
        fold=np.sin(freq*t+.17*i+phase)+.61*np.sin((freq+3)*t-.05*i+phase)
        ring[:,0]+=np.sin(t)*fold*depth
        ring[:,2]-=np.cos(t)*fold*depth
        ring[:,1]+=tip*np.cos(t)+tilt*np.sin(t)+depth*.418*fold
        return ring
    return shape

def snap(m,c,r=.006,mat='brass',normal=-Z,n=6):
    with m.at(c,frame(normal)):
        m.loft(mat,[(-.23*r,r),(.34*r,r),(.72*r,.636*r)],n=n,phase=pi/n)

def nailrow(m,center,rad,number,mat='brass',width=.005,start=0,end=TAU):
    a=np.linspace(start,end,number,endpoint=abs(end-start-TAU)>1e-5)
    for t in a:
        n=ARRAY([sin(t),0,-cos(t)])
        c=ARRAY(center)+rad*n
        snap(m,c,width,mat,n,5)

def sigil(m,center,r,bright='brass',well='bronze',rays=8,spindle=True,detail=False):
    """The broken tide wheel. Modelled as open rings, pins and a balance hand."""
    with m.at(center,scale=r):
        if well:
            m.shaft(well,(0,0,.18),(0,0,-.055),1.04,18,lip=.06)
            m.shaft('iron',(0,0,.022),(0,0,-.093),.903,18)
        m.hoop(bright,(0,0,-.116),.784,.078,n=26 if detail else 16,m=5,axis=Z,start=-pi+.77,end=pi-.77)
        for t in np.linspace(-2.317,2.317,rays):
            a=ARRAY([sin(t),cos(t),0])
            m.shaft(bright,.43*a-Z*.129,.929*a-Z*.129,.048,4,r2=.073)
        if spindle:
            m.shaft(bright,(0,-.939,-.178),(0,.709,-.178),.095,5,r2=.044)
            m.dome(bright,(0,0,-.204),(.218,.218,.173),7,4)
        if detail:
            m.hoop(bright,(0,0,-.167),.359,.044,16,5,Z)
            for t in np.linspace(-2.36,2.36,5):
                snap(m,(sin(t)*.953,cos(t)*.953,-.136),.062,'silver',-Z,5)

def fasten(m,center,mat='brass',radius=.033,normal=-Z):
    """Rounded rectangular buckle. A prong crosses the strap."""
    with m.at(center,frame(normal)@rx(-pi/2)):
        m.hoop(mat,ORIGIN,(radius,radius,radius*.79),radius*.134,14,5,Z,p=.48)
        m.shaft(mat,(radius,0,-radius*.056),(-radius*.29,0,-radius*.1),radius*.107,5)

def cable(m,mat,points,r,n=6):
    m.tube(mat,points,r,n=n)

def chain(m,start,end,drop,links,wire=.003,mat='silver',detail=False,bow=0):
    start,end=ARRAY(start),ARRAY(end)
    # Redistribute the links by actual arc length, including at the steep
    # ends of a heavy hanging chain, before twisting alternate links.
    samples=np.linspace(0,1,128)
    drape=Y*drop+Z*bow
    curve=start+(end-start)*samples[:,None]-drape*(4*samples*(1.-samples))[:,None]
    length=np.r_[0,np.cumsum(np.linalg.norm(np.diff(curve,axis=0),axis=-1))]
    d=length[-1]/links
    for i in range(links):
        t=np.interp((i+.5)*d,length,samples)
        a=start*(1-t)+end*t-drape*(4*t*(1-t))
        b=end-start-drape*(4*(1-2*t))
        norm=frame(b,Z)[:,0 if i%2 else 2]
        with m.at(a,frame(b,norm)):
            m.hoop(mat,ORIGIN,(d*.339,1,d*.707),wire,10 if detail else 8,5 if detail else 4,X,p=.824)

def band(m,mat,y,a,b,h,n=12,x=0,z=0,warp=None,p=1):
    m.loft(mat,[(y-h*.5,a,b,x,z),(y+h*.5,a,b,x,z)],n,p=p,warp=warp)

def cuff(m,mat,y,a,b,h,n=12,x=0,z=0,warp=None,p=1):
    m.loft(mat,[(y-h*.5,a*.921,b*.921,x,z),(y-h*.34,a,b,x,z),
                (y+h*.36,a,b,x,z),(y+h*.5,a*.963,b*.963,x,z)],n,p=p,warp=warp)

def radial_lame(m,mat,profile,front,extent,n=12,depth=.009,edge=None,p=1,warp=None):
    """Curved segment of a breastplate, greave, spaulder or divided coat."""
    a=np.linspace(front-extent,front+extent,n)
    rows=[]
    for i,(y,r,d,z) in enumerate(profile):
        ring=column(r*signed_pow(np.sin(a),p),y,z-d*signed_pow(np.cos(a),p))
        if warp: ring=warp(ring,a,i)
        rows.append(ring)
    vector=column(-np.sin(a),0,np.cos(a))
    panel(m,rows,mat,depth,edge,vector=vector)
    return rows

def breeches(m,d,side):
    hero=d.hero
    key=d.key
    r=d.weight
    n=16 if hero else 10
    with m.at(scale=(r,1,r)):
        m.loft(d.leg,[(-.435,.056,.053),(-.388,.069,.077,0,-.008),(-.348,.073,.075),
                    (-.324,.08,.082),(-.292,.075,.08),(-.218,.09,.093,0,.005),(-.118,.093,.106),
                    (-.033,.101,.116),(0,.095,.095),(.048,.072,.077)],n,warp=drape(4,.0032,.009,.006,side))
        if key in ('ora','pike','cantor'):
            length=.683 if key=='ora' else .657 if key=='cantor' else .54
            flare=.179 if key=='ora' else .184 if key=='cantor' else .147
            # Open skirts hang from the outside of each thigh. The
            # inner knee can come forward under the central scapular.
            def cut(ring,t,i):
                ring[:,0]+=.019*side
                ring[:,1]+=.082*np.cos(t)+.031*np.sin(3*t+side)
                if key=='ora':
                    # A split and shortened back hem clears the folded calf
                    # in the opening vigil and the final kneeling pose.
                    seam=np.maximum(0,-np.cos(t))**2.5
                    ring[:,1]+=seam*(.124 if side>0 else .049)*np.clip((-ring[:,1]-.34)/.26,0,1)
                return drape(6,.011,phase=.3*side)(ring,t,i)
            profile=[(-length,flare,.194,0),(-length+.076,flare-.01,.189,0),
                     (-.348,.14,.181,0),(-.226,.124,.163,0),(-.074,.12,.143,0),(.053,.081,.114,0)]
            sector=side*1.614
            n=24 if hero else 15
            cloth='wool' if key=='ora' else d.sash
            rows=radial_lame(m,cloth,profile,sector,1.485,n,.011,d.edge,warp=cut)
            for i in (0,-1):
                m.tube(d.edge,[q[i] for q in rows],.0042,5,hint=X)
            radial_lame(m,d.trim,[(-length+.008,flare+.006,.204,0),
                       (-length+.058,flare,.199,0)],sector,1.485,n,.006,d.edge,warp=cut)
            if hero:
                def bind(row,t,i):
                    row[:,1]-=.078*np.sin(t)**2
                    return drape(3,.003,-.04,.014)(row,t,i)
                for j in range(3):
                    y=-.221+.079*j
                    row=radial_lame(m,'iron',[(y,.154,.195,0),(y+.05,.149,.181,0),
                              (y+.138,.14,.16,0)],side*1.39,1.083,14,.014,'silver',warp=bind)
                    m.tube('silver',row[0],.0047,5,hint=Y)
                    for i in [3,7,10]:
                        a=row[1][i]
                        snap(m,a,.009,'silver',units([a[0],0,a[2]]))
        else:
            cuff(m,'leather',-.287,.088,.09,.042,n,warp=drape(1,.001,-.017,.009*side))
            band(m,'soot',-.346,.077,.081,.024,n,warp=drape(2,.001,.004,.004))
            if key=='thrall':
                band(m,'teal',-.12,.105,.122,.115,n,warp=drape(3,.004,.037,.018))
                for j in range(2):
                    band(m,'pall',-.17-j*.035,.101,.115,.008,n,warp=drape(2,.001,-.015,.009))
            else:
                for j in range(3 if hero else 2):
                    low=-.225+j*.073
                    mat=d.metal if j!=1 else 'iron'
                    q=(2-j)*.003
                    rows=radial_lame(m,mat,[(low,.106+q,.116+q,0),(low+.013,.105+q,.121+q,0),
                            (low+.084,.107+q,.119+q,0),(low+.098,.102+q,.112+q,0)],
                            side*.68,1.08,11 if hero else 7,.009,d.edge,warp=drape(1,.001,-.015,-side*.016))
                    if hero:
                        corners(m,d.edge,rows[0],Y,.0036)
                        for i in (1,-2):
                            p=rows[1][i]
                            snap(m,p,.006,d.edge,units([p[0],0,p[2]]))
                if hero:
                    with m.at((side*.084,-.292,-.028),ry(-side*1.14)):
                        fasten(m,ORIGIN,'brass',.021)

def greave(m,d,side):
    n=16 if d.hero else 10
    r=d.weight
    with m.at(scale=(r,1,r)):
        m.loft('soot',[(-.452,.048,.053),(-.388,.055,.061),(-.343,.049,.05),
            (-.327,.057,.058),(-.281,.052,.056),(-.171,.066,.079,0,.012),
            (-.134,.074,.079,0,.013),(-.07,.066,.068,.0,.006),(.004,.058,.06)],n,
            warp=drape(3,.002,.001,-.004))
        m.dome('mail',(0,-.006,-.007),(.072,.081,.078),n,6)
        for j in range(2):
            cuff(m,'leather',-.122-.16*j,.079-.016*j,.09-.025*j,.032,n,z=.009-.006*j)
        if d.key=='thrall':
            for j in range(5):
                y=-.334+.048*j
                band(m,'pall' if j in (0,3) else 'soot',y,.069+j*.003,.067+j*.006,.036,n,
                      warp=drape(1,.002,.016*sin(j),.02*cos(4*j)))
        else:
            # Raised centre ridge running from knee to instep.
            def keel(row,a,i):
                row[:,2]-=.014*np.exp(-a*a*8)
                row[:,1]-=.014*np.cos(a*2)
                return row
            rows=radial_lame(m,d.metal,[(-.357,.058,.068,0),(-.309,.065,.067,0),(-.19,.079,.077,0),
                    (-.149,.085,.081,.007),(-.086,.076,.078,.0),(-.041,.079,.075,0)],
                    0,1.58,13 if d.hero else 9,.01,d.edge,p=.849,warp=keel)
            corners(m,d.edge,[q[len(q)//2]-Z*.005 for q in rows],X,.003)
            if d.hero:
                corners(m,d.edge,rows[0],Y,.0039)
                for i in [1,-2]:
                    for j in [1,3,4]:
                        pt=rows[j][i]
                        snap(m,pt,.0058,d.edge,units([pt[0],0,pt[2]]),5)
        # Poleyn, positioned on the knee hinge so that it travels with the shin.
        with m.at((0,-.007,-.048)):
            m.dome(d.metal if d.key!='thrall' else 'leather',ORIGIN,(.08,.085,.067),n,6,.86)
            if d.hero:
                m.hoop(d.edge,(0,0,-.039),(.074,.05,.083),.005,16,5,Z,p=.797)
                m.plate(d.edge,[(-.014,.054),(0,.076),(.014,.054),(.007,-.062),(0,-.082),(-.007,-.062)],
                        -.061,.012,bevel=.0017)
                for sign in (-1,1):
                    snap(m,(sign*.039,.013,-.055),.0075,d.edge,-Z)
        cuff(m,'leather',-.389,.068,.072,.051,n,warp=drape(1,.0023,.003,.006))
        band(m,d.edge,-.377,.069,.074,.009,n)

def boot(m,d,side):
    n=16 if d.hero else 10
    mat='soot' if d.key!='thrall' else 'leather'
    cap=d.metal if d.key!='thrall' else 'soot'
    with m.at(scale=(.96+.44*(d.weight-1),1,1)):
        m.loft('soot',[(-.099,.062,.129,0,-.051),(-.087,.069,.139,0,-.052),(-.061,.069,.136,0,-.05)],n,.53)
        m.loft('leather',[(-.076,.071,.139,0,-.052),(-.064,.072,.137,0,-.052)],n,.52)
        m.loft(mat,[(-.069,.068,.134,0,-.049),(-.036,.068,.132,0,-.045),(-.012,.063,.112,0,-.035),
                 (.012,.061,.084,0,-.013),(.033,.06,.073,0,.0),(.066,.055,.063)],n,.62)
        m.loft(cap,[(-.065,.071,.072,0,-.123),(-.04,.071,.069,0,-.122),
                   (-.022,.066,.058,0,-.121),(-.016,.056,.042,0,-.118)],n,.67)
        band(m,d.edge,-.058,.072,.073,.009,n,z=-.122,p=.64)
        if d.hero:
            for j in range(3):
                with m.at((0,-.019+.013*j,-.076+.025*j),rx(.399)):
                    band(m,'iron',0,.069,.024,.021,12,p=.569)
                    band(m,d.edge,.009,.067,.024,.004,12,p=.56)
            for sign in (-1,1):
                snap(m,(sign*.063,-.043,-.156),.0055,d.edge,sign*X)
        cuff(m,'soot',.023,.065,.072,.039,n,warp=drape(2,.003,.01,-.002))

def arm(m,d,side):
    n=14 if d.hero else 10
    with m.at(scale=(d.weight,1,d.weight)):
        m.loft('mail' if d.key in ('diver','warden','ora') else d.lining,
               [(-.332,.049,.056),(-.295,.055,.058),(-.274,.064,.066),(-.241,.062,.063),
                (-.192,.072,.078),(-.145,.077,.081),(-.089,.079,.083),(-.043,.08,.078),
                (.001,.077,.074),(.048,.042,.044)],n,warp=drape(4,.002,.008,.003))
        cuff(m,'leather',-.226,.074,.075,.043,n,warp=drape(2,.001,.007,-.009*side))
        band(m,d.edge,-.218,.075,.076,.009,n,warp=drape(2,.001,.007,-.009*side))
        if d.key in ('thrall','pike','cantor'):
            cuff(m,d.sash,-.164,.084,.085,.072,n,warp=drape(2,.003,.013,.008))
            band(m,d.trim,-.136,.084,.086,.029,n,warp=drape(2,.0015,.013,.009))
        else:
            radial_lame(m,d.metal,[(-.21,.084,.087,0),(-.179,.083,.086,0),(-.057,.082,.084,0)],
                        side*1.38,1.552,n,depth=.009,edge=d.edge,warp=drape(2,.001,.012,.007))
        cuff(m,'soot',-.295,.063,.064,.022,n)
        if d.key!='thrall' or side<0:
            # Upper lames move with the humerus underneath the shoulder
            # cap. No flat disk is exposed when the weapon goes overhead.
            def lap(q,t,i):
                q[:,1]-=.012*np.cos(2*t)+.014*side*np.sin(t)
                return q
            for j in range(2 if d.hero or d.key in ('warden','smith') else 1):
                y=-.152+.057*j
                r=.096+.008*j
                rows=radial_lame(m,d.metal,[(y,r+.008,r+.01,0),(y+.02,r+.008,r+.01,0),
                         (y+.073,r,r+.007,0),(y+.092,r-.009,r-.004,0)],
                         side*pi/2,2.127,16 if d.hero else 10,.011,d.edge,warp=lap)
                m.tube(d.edge,rows[0],.0058,5,hint=Y)
                if d.hero:
                    for idx in [2,-3]:
                        a=rows[1][idx]
                        snap(m,a,.007,d.edge,units([a[0],0,a[2]]))

def armguard(m,d,side):
    n=14 if d.hero else 10
    with m.at(scale=(d.weight,1,d.weight)):
        m.loft('soot',[(-.351,.036,.034),(-.311,.046,.048),(-.255,.047,.049),
               (-.212,.055,.056),(-.114,.062,.064),(-.082,.064,.064),(-.016,.058,.057),(.015,.039,.037)],n)
        m.dome('mail',ORIGIN,(.064,.069,.064),n,6)
        m.dome(d.metal,(.008*side,.0,.032),(.064,.061,.051),n,5,.88)
        cuff(m,'leather',-.24,.058,.059,.044,n)
        cuff(m,d.edge,-.072,.069,.071,.025,n)
        cuff(m,d.metal,-.288,.057,.058,.051,n)
        if d.key=='thrall':
            for j in range(4):
                band(m,'pall' if j%2 else d.sash,-.109-j*.043,.072-j*.003,.073-j*.003,.036,n,warp=drape(2,.001,.008,.012))
        else:
            rows=radial_lame(m,d.metal,[(-.27,.063,.064,0),(-.229,.065,.067,0),(-.118,.074,.076,0),
                         (-.078,.074,.079,0),(-.057,.07,.07,0)],side*1.57,2.24,n,.008,d.edge)
            if d.hero:
                corners(m,d.edge,rows[0],Y,.0038)
                corners(m,'silver',rows[-1],Y,.0034)
                for p in (rows[1][2],rows[2][2],rows[1][-3],rows[2][-3]):
                    snap(m,p,.006,d.edge,units([p[0],0,p[2]]))
        if d.key=='diver' and side<0: launcher(m)

def launcher(m):
    # The upper run sits outboard of the glove. Its nozzle is also the
    # origin used by the chain code, including during recoil and recovery.
    with m.at((-.069,0,-.012)):
        m.loft('bronze',[(-.393,.026),(-.34,.029),(-.193,.034),(-.177,.043),
                (-.088,.043),(-.071,.032),(-.056,.023)],14)
        for j in range(6):
            a=j*TAU/6
            m.shaft('brass',(.027*cos(a),-.372,.027*sin(a)),(.033*cos(a),-.184,.033*sin(a)),.0045,6)
        for j in range(4):
            cuff(m,'iron',-.195-.039*j,.039-.002*j,.039-.002*j,.014,14)
        cuff(m,'brass',-.377,.037,.037,.035,16)
        m.shaft('soot',(0,-.385,0),(0,-.397,0),.021,12)
        m.hoop('silver',(0,-.396,0),.023,.004,16,5)
        m.hoop('brass',(0,-.118,0),.048,.013,16,6)
        for j in range(5):
            band(m,'iron',-.091-j*.018,.047,.047,.009,16)
        m.shaft('brass',(0,-.148,0),(-.053,-.148,0),.043,14,lip=.006)
        with m.at((-.056,-.148,0),ry(pi/2)):
            sigil(m,ORIGIN,.034,'brass','iron',6)
        cable(m,'leather',[(-.023,-.212,.018),(-.041,-.204,.029),(-.051,-.162,.041),
                         (-.043,-.092,.047),(-.028,-.069,.031),(.001,-.067,.021)],.012,8)

def shell(m,d,side):
    hero=d.hero
    key=d.key
    n=24 if hero else 16
    large=key=='warden' or key=='diver' and side<0
    with m.at((.02*side,.019,0),rz(.167*side),scale=(d.weight*(1.042 if large else 1.),1,d.weight)):
        if key=='thrall' and side>0:
            m.dome('teal',ORIGIN,(.1,.092,.098),14,7)
            cuff(m,'leather',-.054,.104,.109,.04,14,warp=drape(3,.003,.022,-.012))
            return
        def wave(row,t,i):
            a=side*np.sin(t)
            row[:,1]+=(-.023*a+.011*np.cos(2*t))*(1-i*.069)
            row[:,0]+=.011*side
            return row
        q=.964 if large else .89
        with m.at(scale=(q,.974,q)):
            # An arched cap with a recessed underside. The border follows
            # the lowered outside of the pauldron and is separately forged.
            levels=[(-.089,.154,.157),(-.068,.151,.159),(-.017,.148,.154),
                    (.031,.134,.148),(.077,.101,.121),(.107,.059,.073),(.115,.023,.046)]
            m.loft(d.metal,levels,n,warp=wave,capmat='soot')
            a=np.arange(n)*TAU/n
            path=wave(column(.154*np.sin(a),-.084,-.157*np.cos(a)),a,0)
            m.tube(d.edge,path,.009,6,loop=True,hint=Y)
            if hero:
                band(m,'rim',-.053,.155,.16,.037,n,warp=wave)
                band(m,'silver',-.031,.153,.16,.006,n,warp=wave)
                for t in np.linspace(-1.26,1.26,7)+side*pi/2:
                    v=ARRAY([sin(t),0,-cos(t)])
                    p=wave(ARRAY([[.155*sin(t),-.052,-.16*cos(t)]]),ARRAY([t]),0)[0]
                    snap(m,p,.0076,d.edge,v,6)
            if large:
                cuff(m,'bronze',.046,.134,.151,.035,n,warp=wave)
                band(m,d.edge,.057,.131,.15,.008,n,warp=wave)
            with m.at((side*.151,.011,.0),ry(-side*pi/2)):
                if hero:
                    m.shaft('iron',(0,0,.033),(0,0,.004),.046,16,r2=.051,lip=.004)
                    m.hoop('bronze',(0,0,.004),.048,.0036,18,5,Z)
                    sigil(m,ORIGIN,.048,d.edge,'bronze',7)
                else:
                    snap(m,ORIGIN,.032,d.edge,-Z,7)
                    m.hoop(d.edge,(0,0,-.013),.036,.005,12,5,Z)
            if key=='ora' or key=='pike':
                for i in range(3 if hero else 2):
                    z=-.08+i*.076
                    m.tube(d.edge,[(side*.061,.052,z),(side*.109,.108,z+.026),
                           (side*(.167+.025*i),.197-.027*i,z+.079),
                           (side*(.191+.025*i),.271-.047*i,z+.118)],
                           [.034,.031,.016,.002],8,hint=Z)
                    m.dome('bronze',(side*.091,.071,z+.006),(.029,.032,.031),8,4)
            if key=='warden':
                for i in range(3):
                    m.shaft('bronze',(side*.086,.016,-.097+i*.087),
                            (side*.159,.171,-.088+i*.084),.024,6,r2=.005)
def grip(m,d,side=1):
    """Fist clasping a staff or hilt along local -Z."""
    hero=d.hero
    with m.at(scale=(side*d.weight,d.weight,d.weight)):
        m.dome('soot',(.013,.014,0),(.047,.046,.069),12 if hero else 8,6 if hero else 4,p=.675)
        for j in range(4):
            z=-.039+.026*j
            path=[(.036,.024,z),(.041,-.014,z),(.018,-.033,z),(-.021,-.026,z),(-.032,-.005,z)]
            m.tube('leather' if d.key=='thrall' else 'soot',path,[.016,.015,.014,.013,.012],
                   n=7 if hero else 5,hint=Z)
            if hero:
                m.shaft(d.metal,(.043,.012,z),(.043,-.021,z),.015,7,p=.665)
                snap(m,(.058,-.004,z),.0047,d.edge,X,5)
        m.tube('soot',[(-.006,.033,-.006),(-.028,.018,-.037),(-.038,-.007,-.049),(-.021,-.028,-.046)],
                    [.027,.023,.019,.016],7,hint=Z)
        m.dome(d.metal,(.028,.043,.004),(.033,.023,.056),10,4,p=.675)
        if hero:
            m.shaft(d.edge,(-.027,.023,-.042),(-.042,-.005,-.05),.021,7,p=.798)
            band(m,d.edge,.049,.03,.046,.009,10,x=.033,p=.684)

def diver_glove(m):
    # The thumb and four curled digits form an open C around the bronze rod.
    m.loft('soot',[(-.059,.014,.032,-.021),(-.044,.022,.047,-.019),
        (-.033,.025,.052,-.017),(-.021,.028,.052,-.016),(-.012,.03,.052,-.011),
        (.003,.038,.053,-.006),(.031,.038,.053,-.005),(.058,.031,.042,-.005),
        (.074,.017,.025,-.005)],14,.775)
    m.dome('iron',(-.031,.02,0),(.023,.055,.051),10,5,.75)
    for j in range(4):
        z=-.034+.023*j
        y=.005*abs(j-1)
        path=[(-.014,-.018+y,z),(-.017,-.057+y,z*1.12),
              (.011,-.087+y,z*1.09),(.046,-.074+y,z),(.0494,-.063+.2*y,z)]
        m.tube('soot',path,[.015,.014,.013,.012,.009],7,hint=Z)
        m.shaft('iron',path[0],path[1],.015,7,p=.742)
        m.shaft('brass',path[2],path[3],.013,6,r2=.01)
        m.dome('soot',path[4],(.0094,.0093,.0095),8,4)
        snap(m,(.024,-.095+y,z),.004,'silver',-Y,5)
    thumb=[(.0,.043,-.024),(.032,.024,-.054),(.056,.013,-.048),(.069,.005,-.031)]
    m.tube('soot',thumb,[.028,.023,.017,.012],8,hint=Z)
    m.shaft('bronze',thumb[1],thumb[2],.021,8,r2=.016,p=.772)
    m.dome('soot',thumb[3],(.012,.012,.012),9,5)
    snap(m,(.051,.023,-.067),.004,'brass',-Z)

def hand(m,d):
    """Free hand. The keeper opens a bright hollow in her palm."""
    if d.key=='diver':
        diver_glove(m)
        return
    ora=d.key=='ora'
    hero=d.hero
    with m.at(scale=1.054 if ora else 1):
        m.dome('soot',(-.004,.012,0),(.039,.065,.052),10,6,.698)
        m.dome(d.metal,(-.031,.02,0),(.023,.055,.051),10,5,.75)
        for j in range(4):
            z=-.034+.023*j
            y=.011*abs(j-1)
            path=[(-.014,-.018+y,z),(-.017,-.057+y,z*1.12),
                  (.011,-.087+y,z*1.09),(.046,-.074+y,z),(.053,-.048+y,z)]
            if ora:
                path=[(-.014,-.018+y,z),(-.017,-.057+y,z*1.44),(-.008,-.096+y,z*2.08),
                      (.017,-.129+y,z*2.32),(.041,-.142+y,z*2.37)]
            m.tube('soot',path,[.015,.014,.013,.012,.009],7 if hero else 5,hint=Z)
            if hero:
                m.shaft(d.metal,path[0],path[1],.015,7,p=.742)
                m.shaft(d.edge,path[2],path[3],.013,6,r2=.01)
                if ora: m.shaft('silver',path[3],path[4],.011,6,r2=.002)
        m.tube('soot',[(.0,.043,-.024),(.032,.016,-.054),(.056,-.005,-.048),(.064,-.037,-.031)],
               [.028,.023,.017,.012],7,hint=Z)
        if ora:
            with m.at((-.051,.018,0),ry(pi/2)):
                sigil(m,ORIGIN,.043,'silver','iron',8)
                m.dome('glass',(0,.0,-.013),(.029,.034,.02),10,6)

def belt(m,d):
    n=20 if d.hero else 12
    key=d.key
    with m.at(scale=(d.weight,1,d.weight)):
        m.loft(d.lining,[(-.092,.147,.101),(-.048,.17,.126),(.024,.174,.129),(.118,.151,.117),
                       (.172,.14,.108)],n,p=.815,warp=drape(4,.0031,.002,.003))
        if key in ('diver','warden','thrall','smith'):
            m.loft('mail' if key!='thrall' else 'teal',[(-.142,.214,.164),(-.098,.213,.162),(.004,.184,.131),(.083,.164,.125)],
                   n,p=.816,warp=drape(5,.005,.042,.017))
            band(m,d.edge,-.122,.218,.168,.017,n,p=.819,warp=drape(5,.005,.042,.017))
        cuff(m,'leather',.063,.193,.151,.084,n,p=.826,warp=drape(2,.0014,-.01,-.007))
        for y in (.022,.091):
            band(m,'soot',y,.192,.149,.009,n,p=.834,warp=drape(2,.001,.005,-.007))
        if d.hero:
            nailrow(m,(0,.059,0),(.194,0,.155),20,d.edge,.0067)
        with m.at((.018,.055,-.157),rz(-.104)):
            if key=='ora':
                sigil(m,ORIGIN,.058,d.edge,'iron',9)
            else:
                m.block('soot',ORIGIN,(.114,.067,.018),bevel=.004)
                fasten(m,(0,0,-.013),d.edge,.042)
                snap(m,(.047,.0,-.01),.006,d.edge,-Z)
        # Belt pouch, overstitched flap and keeper.
        for side in (-1,1):
            if key=='diver' and side<0: continue
            with m.at((.178*side,-.018,.071),ry(-side*1.937)@rz(.094*side)):
                m.loft('leather',[(-.088,.041,.027),(-.067,.064,.043),(.022,.067,.044),
                                (.088,.059,.028)],12 if d.hero else 8,.561)
                m.block('soot',(0,.045,-.022),(.13,.066,.059),bevel=.011)
                snap(m,(0,.026,-.058),.012,d.edge)
                if d.hero:
                    m.block('leather',(0,.003,-.047),(.028,.087,.013),bevel=.003)
                    fasten(m,(0,-.022,-.053),d.edge,.019)
        if key=='diver':
            chain(m,(.146,.053,-.112),(.211,.018,.073),.073,8,.0038,'brass')
            with m.at((-.169,-.012,-.056),rz(-.217)):
                m.hoop('brass',(0,.069,0),.049,.009,13,5,Y)
        if key=='ora':
            chain(m,(-.158,.048,-.11),(.164,.044,-.111),.228,14,.004,'silver')
            for j in range(3):
                with m.at(((j-1)*.056,-.068,-.142)):
                    m.plate('silver',[(-.021,.096),(.021,.096),(.031,-.084),(0,-.176),(-.031,-.084)],0,.013,bevel=.003)

def bottle(m):
    m.loft('glass',[(-.073,.023),(-.061,.035),(-.042,.041),(.0,.04),(.028,.031),(.043,.02),(.066,.019)],16)
    cuff(m,'brass',-.055,.043,.043,.023,16)
    cuff(m,'brass',.041,.029,.029,.031,16)
    for i in range(6):
        a=TAU*i/6
        m.shaft('bronze',(.041*sin(a),-.051,.041*cos(a)),(.032*sin(a),.037,.032*cos(a)),.0043,6)
    cuff(m,'leather',.075,.022,.022,.029,12)
    m.hoop('brass',(0,.087,0),.014,.0038,14,5,Z)
