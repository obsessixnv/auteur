"""Tailored backs, plate harness, waistcoats and split storm cloth."""
from .tailor import *

def strap(m,mat,pts,width,thick=.008,edge=None):
    pts=ARRAY(pts)
    delta=units(np.gradient(pts,axis=0))
    u=units(np.cross(delta,Z))
    path=pts[:,None,:]+u[:,None,:]*ARRAY([-.5,.5])[None,:,None]*width
    panel(m,path,mat,thick,edge)

def stormcloth(m,d,side,lower):
    # The long panels remain continuous down to the frayed edge. A pair
    # of shorter, separately hinged pieces overlaps their top hems.
    ora=d.key=='ora'
    diver=d.key=='diver'
    n=39 if lower else 27 if d.hero else 15
    x=np.linspace(-1,1,n)
    out=x*side
    rng=np.random.default_rng(5451+side)
    chips=rng.normal(size=n)
    if lower:
        span=.879 if ora else .773-.043*side
        material='soot' if ora else 'shroud_r' if side>0 else 'shroud_l'
        rag=.009*chips+.015*np.sin(15.39*x-2.67*side)+.013*np.sin(8.81*x-.4)
        # Scars cut into the cloth at irregular stations.
        rag[5 if side>0 else 9]+=.077
        rag[14 if side>0 else 19]+=.044
        rag[28 if side>0 else 34]+=.061
        rag+=.046*out**2+.039*out
        if ora: rag*=.44
    else:
        span=.297+.047*side if d.hero else .596 if d.key=='pike' else .322
        material=d.sash if not ora else 'wool'
        rag=.044*x*x+.057*out+.009*chips+.025*np.sin(5.52*x+side)
    def row(t):
        # The upper corners tuck in beneath the shoulder straps. Folds
        # increase and shift away from the back toward the free edge.
        if lower:
            width=.111+.054*t+.017*np.sin(t*pi)
            if ora: width+=.059
            bias=.024+.046*t
            dep=.009+.016*t
            z=dep*(np.sin(8.12*x-1.6*t+.963*side)+.71*np.cos(14.316*x+.743*side-.63*t))
            z+=.018*t+.034*out*t+.025*np.sin(pi*t)+.019*out**2
            y=-span*t+rag*t**3+.013*np.sin(2.84*x+.239*t)
        else:
            throat=max(0.,1.-max(0,t)/.53)**1.39 if diver else 0
            width=.14+.029*t-.051*throat
            bias=.038+.009*t-.025*throat
            dep=.014+.01*t
            z=dep*(np.sin(9.46*x-.96*t+side)+.51*np.cos(15.21*x+.637*t))
            z+=.013-.043*out**2+.03*np.sin(t*pi)-(.074+.067*abs(out))*throat
            y=-span*t+rag*t+.013*np.sin(2.63*x+side)*(1.-throat)
        return column(x*width+side*bias,y,z)
    ts=np.linspace(-.062,1,18 if lower else 11 if d.hero else 7)
    grid=ARRAY([row(t) for t in ts])
    rim='fray' if lower and diver else d.trim
    panel(m,grid[::-1],material,.006,rim)
    if lower and diver:
        for i in [0,-1]:
            m.tube(rim,grid[:,i,:],.0023,5,hint=X)
        # Broken warp threads and open loops catch the light independently
        # of the darkened velvet. Each is tied into a real hem vertex.
        for j in range(35):
            t=rng.uniform(0,n-1.001)
            i=int(t)
            p=grid[-1,i]*(1.-(t-i))+grid[-1,i+1]*(t-i)
            length=.008+.041*rng.random()**2
            bow=.008*rng.normal()
            m.tube(rim,[p,p+ARRAY([bow*.5,-length*.49,.002]),p+ARRAY([bow,-length,.005])],
                  [.0019,.0013,.00051],4,hint=Z)
        for i in [7,11,15,22,30,35]:
            p=grid[-1,i]
            m.tube(rim,[p,p+ARRAY([.005,-.024,.004]),p+ARRAY([.012,-.026,.006]),grid[-1,i+1]],
                   .0011,4,hint=Z)
    else:
        for i in [0,-1]:
            m.tube(d.edge if d.hero else material,grid[:,i,:]+Z*.003,.003,5,hint=X)
        border=grid[-1]
        m.tube('bronze' if diver else d.edge,border+Z*.005,.0032,5,hint=Y)
        if d.hero:
            trim=ARRAY([border*(1.-t)+grid[-2]*t for t in [.0,.41,.843,1.]] )
            panel(m,trim+Z*.006,d.trim,.004,d.edge)
            if ora and lower:
                for i in [4,17,28]:
                    p=border[i]
                    m.shaft('silver',p,p-Y*.049,.006,5,r2=.002)

def mantle(m,d):
    hero=d.hero
    key=d.key
    ora=key=='ora'
    n=33 if hero else 17
    x=np.linspace(-1,1,n)
    def row(t):
        # A pleated shoulder yoke ending just below the back of the belt.
        width=.206+.04*t+.058*np.sin(t*pi)
        r=x*width
        dep=(.161*t+.211*(1-t)) if not ora else .251-.086*t
        dep+=.027*np.sin(pi*t)+(.014+.005*t)*np.sin(x*13.4-.8*t)
        dep+=.012*np.cos(22.5*x+t)+.008*np.sin(x*31.34)
        dep-=.064*abs(x)**2
        if key=='diver': dep-=.041*abs(x)**3*max(0.,1-t/.354)
        y=-.034+.492*t-.057*t*x*x+.016*np.sin(7.21*x+.83*t)
        return column(r,y,dep)
    grid=ARRAY([row(t) for t in np.linspace(0,1,12 if hero else 6)])
    mat=d.sash if not ora else 'wool'
    panel(m,grid,mat,.012,mat)
    for i in [0,-1]:
        corners(m,d.edge if hero else 'leather',grid[:,i,:]+Z*.006,X,.0049)
    if hero:
        # Gold binding across the raw lower edge.
        trim=grid[:2].copy()
        trim[1]=trim[0]*.329+trim[1]*.671
        panel(m,trim+Z*.009,d.trim,.004)
        corners(m,d.edge,grid[0]+Z*.009,Y,.0036)
        for i in [3,7,26,29]:
            points=grid[:,i,:]+Z*.004
            m.tube(mat,points,.0061,6,hint=X)
    # A broad shoulder wrap. The cloth falls further on the right, with a
    # series of ridges toward the underarm, then folds into the neck seal.
    def gather(r,t,i):
        r[:,1]+=.024*np.sin(t)-.049*np.cos(t)+.018*np.sin(3*t-.49)
        r[:,2]+=.012*np.cos(4*t+.64*i)
        return drape(8,.0048,.012,0)(r,t,i)
    m.loft(mat,[(.374,.28,.212),(.387,.286,.213),(.412,.27,.198),(.43,.244,.181),
                (.438,.219,.172),(.459,.194,.165),(.466,.163,.152)],32 if hero else 18,warp=gather)
    band(m,d.trim,.379,.29,.219,.022,32 if hero else 18,warp=gather)
    if hero:
        for i in range(2 if ora else 3):
            y=.384+i*.019 if ora else .413+i*.023
            def thread(r,t,j):
                r[:,1]-=.028*np.cos(t+.44*i)+.014*np.cos(t*3-.4*i)
                return drape(4,.0036,.013,.024)(r,t,j)
            with m.at(r=rz(.057 if i%2 else -.057)):
                cuff(m,mat,y,.259-i*.027,.199-.015*i,.044,28,warp=thread)
    if ora:
        cuff(m,'wool',.423,.168,.141,.04,24,warp=drape(5,.005,.012,-.018))
        band(m,'silver',.44,.162,.144,.009,24,warp=drape(3,.003,.013,-.012))
    else:
        cuff(m,mat,.466,.172,.158,.073,24 if hero else 16,warp=drape(4,.006,.003,-.014))
        cuff(m,d.metal,.484,.154,.148,.037,20 if hero else 14)
        band(m,d.edge,.497,.151,.146,.009,20 if hero else 14)

def backspool(m):
    # A bronze ratchet and coiled cable sit between the shoulder blades.
    # Clear the draped velvet with a leather pad and two broad straps.
    for sign in (-1,1):
        path=[(sign*.178,.001,.19),(sign*.143,.118,.238),(sign*.121,.207,.247),
              (sign*.146,.294,.236),(sign*.183,.377,.19),(sign*.17,.424,.129)]
        strap(m,'leather',path,.038,.013,'bronze')
        with m.at((sign*.164,.335,.216),ry(pi)@rz(-.437*sign)):
            fasten(m,ORIGIN,'brass',.027)
    with m.at((-.022,.239,.251),ry(pi)@rz(-.092),scale=.948):
        m.shaft('soot',(0,0,.082),(0,0,.015),.124,20,lip=.014)
        m.shaft('bronze',(0,0,.04),(0,0,-.013),.103,20,lip=.009)
        for i in range(4):
            m.hoop('iron',(0,0,.029-i*.013),.106-.004*abs(2-i),.0068,22,6,Z)
        m.shaft('iron',(0,0,-.013),(0,0,-.041),.108,24,lip=.006)
        m.hoop('brass',(0,0,-.041),.103,.0063,26,6,Z)
        sigil(m,(0,0,-.042),.092,'brass',None,9,True,True)
        m.hoop('bronze',(0,0,-.055),.044,.004,20,6,Z)
        for a in np.arange(10)*TAU/10:
            snap(m,(.095*sin(a),.095*cos(a),-.043),.0062,'silver',-Z)
        m.shaft('brass',(-.045,-.048,-.066),(.042,.039,-.069),.008,6)
    # A leather waist stay anchors all four cloth panels beneath the
    # ratchet. The articulated panels move behind its broad lower lip.
    def fall(q,t,i):
        q[:,1]+=.024*np.sin(t)+.024*(1.+np.cos(t))
        return q
    rows=radial_lame(m,'soot',[(.015,.312,.264,.021),(.036,.318,.266,.021),
            (.092,.313,.263,.021),(.117,.301,.256,.023)],pi,1.197,27,.013,'bronze',warp=fall)
    m.tube('bronze',rows[0],.0042,6,hint=Y)
    m.tube('leather',rows[-1],.006,6,hint=Y)
    for i in [3,6,9,16,19,23]:
        p=(rows[1][i]+rows[2][i])*.5
        u=units([p[0],0,p[2]-.021])
        snap(m,p+.007*u,.009,'brass',u)
    for j in [0,3]:
        for i in range(3,23):
            if i in (12,13,14) or (i+j)%9==3: continue
            a,b=rows[j][i],rows[j][i+1]
            q=(a+b)*.5
            v=units([q[0],0,q[2]-.021])*.009+Y*(.009 if j==0 else -.009)
            m.shaft('bronze',a*.8+b*.2+v,a*.26+b*.74+v,.0014,4)
    with m.at((-.022,.061,.302),ry(pi)@rz(.074)):
        m.block('bronze',ORIGIN,(.119,.074,.025),'brass',.006)
        m.block('iron',(0,0,-.013),(.102,.058,.013),bevel=.004)
        m.plate('brass',[(-.012,0),(0,.03),(.012,0),(0,-.03)],-.021,.006)
        for side in (-1,1):
            snap(m,(side*.039,0,-.019),.0075,'silver')
    # Thick ribbed intake climbing from the left-hand capstan.
    path=ARRAY([(-.117,.274,.251),(-.143,.286,.253),(-.185,.324,.247),
                (-.209,.402,.204),(-.191,.452,.152),(-.15,.473,.123),(-.108,.489,.111)])
    m.tube('soot',path,.019,10,hint=X)
    for j in range(len(path)-1):
        a,b=path[j:j+2]
        n=max(1,int(np.linalg.norm(b-a)/.015))
        for t in np.linspace(0,1,n,endpoint=False):
            m.shaft('bronze',a+t*(b-a),a+t*(b-a)+units(b-a)*.006,.021,8)
    chain(m,(.057,.211,.261),(.191,.116,.239),.037,8,.0037,'brass')

def harness(m,d):
    """Core measured from the point at the natural waist."""
    key=d.key
    hero=d.hero
    ora=key=='ora'
    n=24 if hero else 14
    r=d.weight
    if ora: r=.911
    with m.at(scale=(r,1,r)):
        # Padded gambeson and a flexible gorget.
        m.loft('mail' if key!='thrall' else 'wool',
               [(-.059,.151,.106),(.003,.149,.112),(.071,.145,.114),(.122,.153,.127),
                (.198,.171,.136),(.256,.184,.146),(.331,.213,.141),
                (.387,.218,.133),(.414,.183,.118),(.45,.113,.09)],n,.831,warp=drape(6,.0023,.001,.004))
        cuff(m,'mail',.462,.103,.096,.142,n)
        band(m,'soot',.019,.163,.122,.061,n,warp=drape(3,.003,-.011,.012))
        for j in range(3 if hero else 2):
            y=.074+.063*j
            rad=.168+.012*j
            front=.126+.016*j
            def row(q,t,i):
                q[:,1]-=.027*np.cos(t)**3
                return q
            m.loft(d.metal if key!='thrall' else 'leather',
                  [(y-.042,rad,front),(y-.016,rad,front),(y+.047,rad+.013,front+.012)],
                  n,.833,warp=row)
            band(m,d.edge,y-.036,rad+.003,front+.004,.013,n,p=.836,warp=row)
        def contour(q,t,i):
            q[:,1]-=.039*np.cos(t)**5
            q[:,2]-=.018*np.maximum(0,np.cos(t)**7)
            return q
        m.loft(d.metal if key!='thrall' else 'bronze',
               [(.187,.197,.159),(.211,.199,.163),(.282,.213,.169),
                (.328,.226,.157),(.38,.206,.141),(.403,.182,.123)],n,.83,warp=contour)
        band(m,d.edge,.193,.2,.165,.016,n,warp=contour)
        if key in ('diver','warden'):
            # Leather sash passes over the cuirass, underneath the shoulder wrap.
            path=[(.143,-.019,-.099),(.107,.081,-.131),(.028,.171,-.196),
                  (-.061,.278,-.199),(-.133,.347,-.152),(-.164,.415,-.071)]
            strap(m,'leather',path,.059,.013,'bronze')
            with m.at((.036,.163,-.213),rz(.713)):
                fasten(m,ORIGIN,'brass',.039)
            for x,y,z in path[1:-1]:
                snap(m,(x,y+.018,z-.012),.007,'brass')
        if key=='thrall':
            for j in range(4):
                path=[(-.153,.016+j*.055,-.069),(-.097,.052+j*.047,-.147),(.018,.073+j*.063,-.193),
                      (.139,.154+j*.049,-.148),(.178,.209+j*.048,-.087)]
                strap(m,'leather',path,.039,.013,'bronze')
                snap(m,(-.034,.061+j*.057,-.188),.012,'silver')
            cuff(m,'teal',.411,.172,.167,.089,16,warp=drape(3,.0075,.011,.036))
        if key=='pike':
            for sign in (-1,1):
                path=[(.058*sign,-.042,-.104),(.081*sign,.051,-.144),(.114*sign,.193,-.17),(.137*sign,.347,-.164)]
                strap(m,'pall',path,.069,.015,'brass')
                sigil(m,(.108*sign,.213,-.179),.039,'silver','iron',6)
        if ora:
            # Bone-white ribs against brushed black armour.
            for sign in (-1,1):
                for i in range(4):
                    p=[(sign*.014,.041+.072*i,-.153-.014*i),
                       (sign*.063,.095+.063*i,-.159-.013*i),
                       (sign*.157,.12+.064*i,-.094-.013*i),
                       (sign*.196,.131+.06*i,-.044)]
                    m.tube('silver',p,[.009,.013,.019,.008],7,hint=Y)
            m.plate('silver',[(-.022,.31),(0,.386),(.022,.31),(.016,.052),(0,-.022),(-.016,.052)],
                    -.189,.013,bevel=.004)
            m.dome('glass',(0,.238,-.207),(.039,.08,.028),12,8)
            m.hoop('silver',(0,.238,-.217),(.04,.04,.081),.0077,18,6,Z)
    if key!='thrall':
        mantle(m,d)
    if key=='diver':
        backspool(m)
        for side in (-1,1):
            with m.at((side*.174,.362+.017*side,-.173),ry(-side*.699)):
                sigil(m,ORIGIN,.048,'brass','iron',7)
        chain(m,(-.132,.359,-.192),(.137,.372,-.197),.092,13,.003,'brass')
    elif key=='ora':
        m.shaft('iron',(0,.283,.108),(0,.283,.363),.177,16,lip=.019)
        with m.at((0,.285,.368),ry(pi)):
            sigil(m,ORIGIN,.211,'silver','bronze',10,True,True)
        for j in range(2):
            chain(m,(-.198,.38,-.189),(.204,.374,-.174),.192+.085*j,16+j*4,.0051,'silver')
    elif key=='warden':
        sigil(m,(.065,.287,-.193),.084,'bronze','iron',8)

def scapular(m):
    # Front skirt between the two thigh guards. The vertical selvedges
    # curve over real pleats and the cutout hangs clear of the knees.
    u=np.linspace(-1,1,21)
    def row(t):
        span=.096+.062*t+.018*np.sin(t*pi)
        z=-.047-.022*np.sin(u*11.436+.415*t)+.061*u*u+.002*np.cos(9*u)
        ripple=.017*np.cos(6.237*u)+.014*np.cos(10.361*u)
        return column(span*u,-.784*t+(.167*abs(u)+ripple)*t*t,z)
    rows=ARRAY([row(t) for t in np.linspace(-.03,1,18)])
    panel(m,rows[::-1],'wool',.013,'silver')
    border=rows[-3:][::-1].copy()
    panel(m,border-Z*.009,'frieze',.005,'silver')
    for i in [0,-1]:
        m.tube('silver',rows[:,i,:]-Z*.006,.0044,5,hint=X)
    for i in [4,8,12,16]:
        m.tube('bronze',rows[4:-2,i,:]-Z*.007,.0031,5,hint=X)
    for i in [6,12]:
        r=rows[i]
        m.tube('silver',[r[4]-Z*.009,r[7]-Y*.059-Z*.036,r[10]-Y*.086-Z*.035,
                       r[13]-Y*.059-Z*.036,r[16]-Z*.009],.004,5,hint=X)
    with m.at((0,-.431,-.079)):
        sigil(m,ORIGIN,.054,'silver','iron',8)
        m.shaft('silver',(0,-.059,0),(0,-.162,0),.009,6,r2=.003)
