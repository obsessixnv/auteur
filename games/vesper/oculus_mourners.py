"""The mourners of the bell house. Folds, stone faces and censers in metres."""
from math import cos, pi, sin, tau

from workshop import art
from oculus_mesh import around, bezier, install


def robe(m,profile,mat,*,flutes=0,n=24):
    """Elliptical cross sections, fluted around a separate tapering centre."""
    rings=[]
    for i,(y,w,d,z) in enumerate(profile):
        ring=[]
        for j in range(n):
            t=tau*j/n
            dr=1+flutes*(sin(9*t+i*.31)+.46*cos(4*t-i*.51)+.38*sin(13*t-i*.24))
            ring.append((sin(t)*w*dr,y,z+cos(t)*d*dr))
        if rings:
            prior=rings[-1]
            for j in range(n):
                m.face([prior[j-1],prior[j],ring[j],ring[j-1]],mat)
        rings.append(ring)
    for k in (0,-1):
        y,_,_,z=profile[k]
        row=rings[k][::(-1 if k==0 else 1)]
        for j in range(n):
            m.face([(0,y,z),row[j-1],row[j]],mat)


def face(m):
    # The stone face inclines towards the little light in its hands.
    m.pane(0,.71,5.08,.56,6.01,6.53,"shadow",7)
    robe(m,[(5.34,.134,.119,.83),(5.4,.229,.16,.83),(5.52,.316,.25,.792),
            (5.75,.414,.335,.737),(5.89,.43,.331,.733),(6.09,.399,.35,.712),
            (6.24,.343,.315,.678),(6.38,.22,.21,.611),(6.46,.092,.11,.52)],
         "ivory",n=18)
    m.pipe((0,6.013,1.054),(0,5.727,1.118),.039,"ivory",8,tip=.062)
    m.pipe((-.066,5.732,1.089),(.067,5.732,1.089),.036,"ivory",6)
    m.pipe((-.106,5.586,1.057),(.106,5.586,1.057),.013,"nero",5)
    m.pipe((-.082,5.551,1.049),(.082,5.551,1.049),.019,"ivory",6)
    robe(m,[(4.78,.567,.539,.262),(4.94,.671,.603,.286),
            (5.16,.62,.573,.253),(5.33,.417,.541,.249)],
         "bone",flutes=.084,n=22)
    m.tube(bezier((-.621,5.08,.32),(0,4.417,1.42),(.621,5.08,.32),12),
           .061,"brass",6)
    for s in (-1,1):
        m.tube(bezier((s*.07,5.896,1.065),(s*.181,5.857,1.05),
                      (s*.298,5.919,.969),4),.026,"nero",6)
        m.tube(bezier((s*.063,5.993,1.054),(s*.178,6.037,1.018),
                      (s*.345,5.967,.951),4),.033,"ivory",6)
        m.pipe((s*.164,5.86,1.043),(s*.159,5.595,1.01),.009,"patina",5,tip=.003)
        m.tube([(s*.431,6.03,.878),(s*.381,5.761,.993),
                (s*.25,5.41,.917)],.027,"bone",5)
        trim=[(.92*s,4.52,.57),(.49*s,5.34,.868),(.51*s,5.86,.877),
              (.395*s,6.284,.944),(0,6.58,.861)]
        m.tube(trim,.088,"nero",8)
        m.tube([art.add(p,(0,.022,.071))for p in trim],.026,"brass",5)
        m.tube([(0,6.384,.84),(.137*s,6.203,.998),(.304*s,6.113,.978)],.019,"brass",5)
    # A bronze halo pinned to the pier.
    m.ring(0,5.92,[(.95,-.65,"shadow"),(.95,-.43,"bronze"),(1.043,-.377,"brass"),
           (1.123,-.44,"patina"),(1.21,-.37,"gold"),(1.34,-.53,"bronze"),
           (1.34,-.65,"iron"),(.95,-.65,"patina")],32)
    for j in range(-5,6):
        a=j*pi/9
        m.pipe((1.26*sin(a),5.92+1.26*cos(a),-.49),
               ((1.73+.18*cos(j*pi))*sin(a),5.92+(1.73+.18*cos(j*pi))*cos(a),-.49),
               .074,"brass",5,tip=.015)


def effigy(m):
    # Base of the shrine runs down into the outside of the clock house.
    m.lathe(0,0,[(-18,1.46,"nero"),(-2,1.486,"nero"),(-.34,1.82,"slate"),
            (-.08,1.96,"bone"),(.053,1.94,"bronze"),(.33,1.54,"slate"),
            (.49,1.73,"bronze"),(.61,1.76,"brass"),(.72,1.69,"nero")],10)
    m.box((0,-1.47,-1.223),(1.81,14.61,1.09),"nero")
    m.arch(0,.442,1.21,5.13,7.19,
           [(0,-.8,"shadow"),(0,-.47,"nero"),(.14,-.38,"bronze"),
            (.25,-.53,"patina"),(.43,-.41,"bone"),(.51,-.82,"slate")],8)
    robe(m,[(.613,1.21,.813,.086),(.778,1.24,.82,.055),(1.23,1.017,.752,0),
            (1.862,.887,.639,-.039),(2.24,.864,.638,-.085),
            (2.76,.72,.515,-.09),(3.25,.78,.62,-.016),(3.77,.845,.629,-.024),
            (4.38,1.064,.552,-.116),(4.757,1.153,.527,-.12),(5.15,.571,.507,-.07)],
         "bone",flutes=.084,n=32)
    robe(m,[(4.185,.879,.663,.033),(4.39,1.21,.638,.019),(4.64,1.18,.633,.032),
            (4.87,.971,.609,.026),(5.24,.731,.609,.067),(5.77,.696,.661,.126),
            (6.08,.733,.69,.113),(6.49,.62,.603,.079),
            (6.77,.321,.444,.12),(6.89,.091,.18,.074)],
         "slate",flutes=.071,n=28)
    face(m)
    for s in (-1,1):
        # The folds are caught under a pair of bronze clasps.
        m.tube([(s*.131,2.77,.447),(s*.063,3.54,.623),(s*.77,4.53,.61),
                (s*.52,5.04,.549)],.046,"brass",6)
        upper=(s*1.04,4.474,.102)
        elbow=(s*1.063,3.461,.493)
        wrist=(s*.503,3.83,1.304)
        m.pipe(upper,elbow,.379,"slate",10,tip=.299)
        m.pipe(elbow,wrist,.375,"bone",9,tip=.21)
        for t in (.63,.78):
            m.pipe(art.lerp(elbow,wrist,t),art.lerp(elbow,wrist,t+.083),
                   .367-.139*t,"bronze",8,tip=.346-.139*t)
        m.pipe(wrist,(s*.286,3.841,1.56),.162,"ivory",7,tip=.132)
        for j in range(4):
            q=(s*(.382+j*.022),3.761+j*.063,1.489)
            m.pipe(q,art.add(q,(-s*.253,.13,.176)),.046,"ivory",5,tip=.029)
        m.pipe((s*.517,3.881,1.391),(s*.451,4.069,1.572),.06,"bone",6,tip=.05)
        # Girdles return into iron staples on either side of the arch.
        for j in (0,1):
            m.tube(bezier((s*.867,4.6-.81*j,.526),
                          (s*1.668,3.81-.95*j,1.37),
                          (s*1.574,4.89-.92*j,-.454),8),.044,"iron",5)
            m.pipe((s*1.574,4.89-.92*j,-.53),(s*1.574,4.89-.92*j,-.24),
                   .123,"brass",6)
    for j in (0,1):
        m.tube(bezier((-.75,2.93+.26*j,.119),(0,2.25+.21*j,1.11),
                      (.75,2.93+.26*j,.119),12),.052,"bronze",6)
    m.lathe(0,1.399,[(3.27,.063,"bronze"),(3.43,.182,"brass"),
            (3.584,.107,"iron"),(3.956,.481,"bronze"),(4.041,.499,"patina"),
            (4.117,.612,"brass"),(4.193,.606,"gold"),(4.242,.422,"iron")],12)
    for j in range(-2,3):
        h=.475-.127*abs(j)+.057*sin(j*2.4)
        x=j*.154
        z=1.64-.142*abs(j)
        m.lathe(x,z,[(4.174,.071,"wax"),(4.224+h,.071,"wax"),
                (4.24+h,.052,"wax"),(4.262+h,.011,"shadow")],7)
        m.lathe(x,z,[(4.253+h,.036,"flame"),(4.307+h,.063,"flame"),
                (4.379+h,.039,"flame"),(4.528+h,.006,"flame")],6)


def banner(m,sign):
    # The hanging broadcloth is gathered at the pole. Several deep splits
    # run up from the damaged hem along the warp of the weave.
    def silk(u,t,h=0):
        ripple=sin(u*18.6+1.6*t)+.43*sin(u*32-1.6*t)
        ragged=(.61*abs(sin(23.8*u))+.38*cos(53.8*u)+1.55*abs(sin(7*u+sign))**9)
        x=(u-.5)*2.18+t**1.5*sign*(1.29+.36*sin(t*9.3)+.174*ripple)
        y=-t*(7.46+.47*sign)+t**2.48*ragged-.29*t*sin(u*pi)
        z=.132*ripple+.61*sin(t*3.1)+.224*sin(t*8.46+u)+h
        return x,y,z
    for j in range(18):
        for i in range(18):
            def cell(u,t):return silk((i+u)/18,(j+t)/18)
            p=[cell(0,0),cell(0,1),cell(1,1),cell(1,0)]
            for tri in ((p[0],p[1],p[2]),(p[0],p[2],p[3])):
                m.face(tri,"wine")
                m.face([art.add(q,(0,0,-.013)) for q in tri[::-1]],"wine")
    # Copper embroidery follows the cloth rather than a separate flat sign.
    def stitch(path,width):
        for (u,t),(v,b) in zip(path,path[1:]):
            m.face([silk(u-width,t,.024),silk(v-width,b,.024),
                    silk(v+width,b,.024),silk(u+width,t,.024)],"brass")
    for s in (-1,1):
        stitch([(.5+s*.439,j/18)for j in range(18)],.017)
        stitch([(.5+s*.278*sin(pi*j/18),.18+.317*j/18)for j in range(19)],.026)
        stitch([(.5+s*.138*sin(pi*j/18),.22+.24*j/18)for j in range(19)],.013)
    stitch([(.5,j/33)for j in range(1,25)],.022)
    m.pipe((-1.482,.042,.024),(1.482,.042,.024),.089,"bronze",7)
    for x in (-1.303,1.303):
        m.pipe((x,.056,-2.16),(x,.056,.091),.066,"iron",7)
        m.pipe((x,.047,-.169),(x,.047,.269),.166,"brass",7)


def mourners(s):
    for degrees,r,base in (
        (162,33.94,-.827),(198,33.94,-.137),
        (110,33.5,-1.6),(251,33.5,-.226),
        (49,34.4,-1.155),(311,34.4,-.538),
        (17,35.22,-1.83),(343,35.22,-1.17),
    ):
        a=degrees*pi/180
        install(s,"mourner",effigy,"A bound stone mourner holding a bronze censer",
                around(r,a,base),a+pi,glow=(9.07,4.121,1.44))
        # A small luminous bead above the bowl washes the stone face.
        s.emit(None,around(r-1.667,a,base+4.788),size=(.022,.028,.022),
               glow=(11,6.12,2.42,1),light=(1,.41,.168,21900,6.13))
