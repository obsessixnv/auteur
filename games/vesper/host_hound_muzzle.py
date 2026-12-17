"""Burial ivory, paired incandescent pupils and an articulated canine jaw."""
from math import cos, exp, pi, sin, tau

from cantor_art import offset
from host_art import add, cross, path, unit
from host_hound_form import Hound, patch


def orbit(g,s):
    # Recessed flame set back within a chipped orbit. The upper and lower
    # lids follow a slant, opening towards the outside corner.
    origin=(s*.103,.057,-.159)
    forward=unit((s*.673,.113,-.785))
    x=unit(cross(forward,(0,1,0)))
    y=cross(x,forward)
    levels=[(.001,.002,.003),(.002,.009,.005),(.005,.011,.003),
            (.009,.014,.001),(.014,.017,-.003),(.024,.018,-.008),
            (.033,.019,-.009),(.042,.023,.001),(.048,.026,.008),
            (.051,.032,.011),(.058,.04,.007),(.062,.052,-.007),(.059,.057,-.023)]
    mats=["jet","fire","ember","gum","jet","jet","coal","horn",
          "bone","ivory","bone","bone"]
    def section(u,v):
        j=round(v*(len(levels)-1))
        w,h,d=levels[j]
        a=tau*u
        side=s*sin(a)
        vertical=h*cos(a)*(1-.217*side**2)
        arch=.002*cos(3*a+.9*s)+.0017*cos(5*a)
        if j>=6:
            # Thin dark undercut around the lid, with a pronounced
            # supraorbital ridge at the back of the eye.
            d+=.008*cos(a)+.0023*sin(4*a)
            vertical+=arch
        return offset(origin,(x,w*sin(a)),(y,vertical+.309*w*side),(forward,d))
    n=24
    rows=g.grid(section,n,len(mats),lambda i,j:mats[j],wrap=True)
    for a,b in zip(rows[0],rows[0][1:]):
        g.face([offset(origin,(forward,.003)),a,b],"jet")
    # Lay the lids across the eye itself. The lacrimal ridges trail
    # downward towards the narrowest part of the cheek.
    for sign in (-1,1):
        curve=[]
        for j in range(10):
            t=j/9
            a=2*t-1
            crest=sin(pi*t)**.768
            q=(.016*sign-.003)*crest+.012*a
            curve.append(offset(origin,(x,s*.047*a),(y,q),(forward,.008+.005*crest)))
        g.sweep(curve,[.002,.005,.006,.007,.006,.006,.005,.004,.004,.002],
                [.003,.005,.006,.005,.004,.004,.004,.005,.005,.003],
                patch("bone" if sign>0 else "horn",s,.301,.71),6,forward)
    inner=offset(origin,(x,-s*.038),(y,-.016),(forward,.012))
    g.thread([inner,add(inner,(s*.014,-.006,.003)),add(inner,(s*.019,-.013,.002)),
              add(inner,(s*.023,-.019,.008))],[.002,.003,.001,.0006],"brass",5)
    # The arch runs back into the outer cheek bar, leaving a hollow
    # at the temple when the head turns into profile.
    g.sweep([(s*.038,.067,-.207),(s*.058,.083,-.193),(s*.089,.106,-.177),
             (s*.119,.119,-.15),(s*.141,.121,-.117),(s*.157,.106,-.082),
             (s*.154,.076,-.049),(s*.143,.043,-.043)],
            [.013,.019,.022,.023,.024,.021,.016,.009],
            [.011,.014,.017,.022,.024,.021,.014,.009],patch("ivory",s,.793,.729),9,(0,1,0))
    g.sweep([(s*.057,.002,-.241),(s*.072,.006,-.208),(s*.096,.001,-.181),
             (s*.127,-.007,-.151),(s*.149,-.005,-.113),(s*.156,.007,-.072),
             (s*.154,.023,-.043),(s*.142,.031,-.018),(s*.113,.023,.014)],
            [.009,.014,.019,.023,.019,.019,.021,.023,.011],
            [.01,.019,.021,.02,.018,.016,.014,.017,.01],
            patch("bone",s,.837,.846),9,(0,1,0))
    # A thin stain runs through the lacrimal canal. Three small metal
    # staples hold one fractured cheek together.
    g.thread([(s*.086,.028,-.197),(s*.091,.017,-.196),(s*.104,.011,-.187),
              (s*.106,.001,-.188),(s*.099,-.019,-.183)],
             [.002,.004,.003,.002,.0008],"seal",6)
    if s<0:
        for i in range(3):
            p=(s*(.154+.004*i),.003+.003*i,-.133+.013*i)
            g.thread([add(p,(.004,.006,-.003)),add(p,(-.003,0,-.001)),
                      add(p,(-.003,-.012,.003)),add(p,(.004,-.02,.005))],
                     .0023,"brass",5)


def pinna(g,s):
    # One ear is folded where its tip was lost. Both form a cupped
    # surface between the helix, concha and the longer hair behind it.
    def ear(u,t):
        a=2*u-1
        tear=(.027*exp(-((t-.674)/.066)**2)*max(0,a)**2 if s<0 else
              .019*exp(-((t-.382)/.078)**2)*max(0,-a)**2)
        w=(.059+.023*sin(pi*t))*(1-.937*t**1.4)
        brim=w*a-tear*s
        x=.089+.103*t+.008*sin(3*t-.6*s)+brim
        y=.071+(.222 if s>0 else .19)*t-.024*a*a*(1-t)+.014*sin(4*t+.7*s)
        z=-.048+.173*t+.068*(1-a*a)*sin(pi*t)+.64*brim
        if s<0:
            y-=.024*t**4
            z+=.053*t**4
        return s*x,y,z
    g.grid(ear,10,12,lambda i,j:"coal" if abs(i-4)<3 and j<6 else "pelt",
           reverse=s<0,back=True)
    for u in (0,1):
        g.thread(path(12,lambda t:ear(u,t)),[.016,.016,.015,.013,.012,.012,
                 .011,.01,.009,.008,.006,.004,.002],patch("ash",s+u),7)
    for j in (0,1):
        g.thread(path(8,lambda t:add(ear(.294+j*.366+.133*t,.071+.671*t),
                                      (0,0,-.005))),
                 [.009,.011,.009,.007,.006,.005,.004,.003,.001],"sinew",6)
    for i in range(7):
        a=i/6
        p=ear(.981,.07+.426*a)
        g.lock(p,(s*.014,.031,.021),(s*(.019+.013*sin(9*a)),.059,.064+.034*a),
               .021,.012,patch("ash" if i%3==0 else "pelt",i,.113,.436))
    if s>0:
        g.circlet(add(ear(1,.423),(.002,-.017,0)),.019,.0032,"gold",n=14,sides=5)


def nose(g):
    # A single piriform aperture with a broken inner septum. The upper
    # edge recedes into the bridge, the broad lower part overhangs the incisors.
    levels=[(.07,.013),(.341,.011),(.657,.007),(.772,.000),
            (.844,-.006),(.971,-.008),(1.074,-.005),(1.21,.009),(1.29,.032)]
    mats=["jet","jet","jet","coal","bone","ivory","bone","bone"]
    def opening(u,v):
        a=tau*u
        f,d=levels[round(v*(len(levels)-1))]
        x=.037*f*sin(a)*(1-.31*cos(a))
        y=.044*f*cos(a)+.0017*cos(3*a+.34)
        z=-.409+.476*y+.067*abs(x)+d
        return x,y-.009,z
    rows=g.grid(opening,22,len(mats),lambda i,j:mats[j],wrap=True)
    for a,b in zip(rows[0],rows[0][1:]):
        g.face([(0,-.009,-.396),a,b],"jet")
    g.sweep([(0,-.006,-.405),(0,-.023,-.415),(0,-.036,-.426),
             (0,-.048,-.431),(0,-.056,-.422),(0,-.062,-.409)],
            [.002,.003,.004,.005,.007,.012],[.002,.004,.005,.007,.008,.009],
            "bone",7,(1,0,0))
    for s in (-1,1):
        g.thread([(s*.024,-.006,-.405),(s*.019,-.015,-.407),
                  (s*.022,-.021,-.411),(s*.027,-.029,-.414)],
                 [.002,.002,.002,.001],"horn",5)
        g.thread([(s*.029,.013,-.393),(s*.03,.027,-.368),(s*.039,.043,-.322),
                  (s*.047,.051,-.274),(s*.039,.074,-.219),(s*.051,.089,-.185),
                  (s*.059,.103,-.154)],[.006,.008,.011,.013,.011,.014,.009],
                 patch("ivory",s),8)
        g.thread([(s*.047,-.022,-.368),(s*.057,.001,-.351),
                  (s*.063,.011,-.322),(s*.066,.017,-.271)],
                 [.01,.007,.005,.003],patch("bone",s),6)


def fang(g,root,w,h,n,sign=1,mat="ivory"):
    """Widen the root, bend at its neck and slightly recurve the tip."""
    x,y,z=root
    curve=[(x,y,z),(x*1.024,y-.201*h,z-.176*w),(x*1.041,y-.42*h,z-.304*w),
           (x*1.063,y-.647*h,z-.223*w),(x*1.071,y-.839*h,z+.123*w),
           (x*1.046,y-h,z+.599*w)]
    g.sweep(curve,[m*w for m in (.69,.827,.673,.562,.31,.069)],
            [m*w for m in (1,1.091,.883,.74,.47,.091)],patch(mat,n,.271,.54),8,(sign,0,0))


def upper(g):
    g.sweep([(0,-.007,-.069),(0,-.024,-.14),(0,-.027,-.191),
             (0,-.041,-.251),(0,-.057,-.317),(0,-.061,-.376)],
            [.061,.071,.061,.048,.045,.033],[.029,.026,.021,.017,.013,.009],
            "gum",13,(1,0,0))
    for s in (-1,1):
        g.sweep([(s*.091,-.019,-.103),(s*.086,-.021,-.149),(s*.078,-.027,-.197),
                 (s*.069,-.041,-.26),(s*.058,-.049,-.321),(s*.056,-.056,-.354),
                 (s*.037,-.053,-.385),(s*.014,-.061,-.397),(0,-.057,-.399)],
                [.013,.022,.024,.021,.016,.019,.017,.011,.008],
                [.018,.017,.014,.013,.012,.016,.014,.014,.009],
                patch("bone",s,.612,.902),8,(0,1,0))
        for i,(x,y,z,w,h) in enumerate((
              (.093,-.035,-.138,.018,.042),(.085,-.037,-.176,.021,.047),
              (.079,-.04,-.211,.019,.069),(.075,-.048,-.243,.014,.041),
              (.064,-.048,-.267,.012,.033),(.059,-.053,-.291,.011,.041),
              (.056,-.054,-.346,.018,.094),(.034,-.061,-.381,.011,.047),
              (.021,-.064,-.397,.009,.032),(.007,-.063,-.402,.008,.026))):
            if (i,s)==(4,-1):
                continue
            root=(x*s,y,z)
            fang(g,root,w,h*(.681 if (i,s)==(3,1) else 1),2*i+s,s)
            g.orb(root,(w*.97,w,w*1.121),patch("bone",i*s,.231,.436),7,4)
        # Recessed premolar and the paired rear cusp on the carnassial.
        fang(g,(s*.079,-.041,-.193),.011,.043,s,s,"bone")
        fang(g,(s*.087,-.034,-.155),.009,.036,s+2,s,"bone")


def jaw():
    g=Hound()
    for s in (-1,1):
        curve=[(s*.103,.053,.026),(s*.108,.028,.004),(s*.103,-.004,-.008),
               (s*.09,-.038,-.023),(s*.074,-.059,-.063),(s*.063,-.061,-.118),
               (s*.051,-.061,-.176),(s*.039,-.068,-.226),(s*.031,-.068,-.273),
               (s*.014,-.066,-.295),(0,-.066,-.296)]
        # The old sinew at the hinge wraps over the condyle. Its
        # fringe breaks up the exposed edge against the dark cheek.
        g.sweep([(s*.089,.047,.034),(s*.106,.018,.018),(s*.113,-.019,.006),
                 (s*.111,-.037,-.016),(s*.093,-.059,-.042),(s*.083,-.063,-.086),
                 (s*.067,-.062,-.116)],
                [.023,.033,.031,.034,.029,.019,.009],
                [.016,.022,.021,.022,.018,.014,.01],
                patch("pelt",s,.552,.524),8,(0,0,1))
        for k in range(6):
            p=(s*(.121-.004*k),-.024-.007*k,.011-.011*k)
            g.lock(p,(s*.013,-.012,.013),(s*.019,-.026,.041+.017*sin(k)),
                   .014,.009,patch("ash" if k%4==0 else "pelt",k,.13,.376),(0,1,0))
        # A long shallow mandible keeps the tooth row inside the upper arch.
        g.sweep(curve,[.013,.018,.022,.027,.02,.016,.014,.013,.013,.011,.009],
                [.016,.032,.039,.037,.029,.026,.024,.022,.021,.017,.015],
                patch("bone",s,.78,.967),10,(1,0,0))
        g.thread([(s*.117,.024,.013),(s*.113,-.015,.009),(s*.101,-.048,-.012),
                  (s*.084,-.069,-.056),(s*.071,-.081,-.114),(s*.052,-.081,-.174),
                  (s*.039,-.084,-.236),(s*.018,-.081,-.291)],
                 [.01,.012,.015,.014,.009,.007,.006,.004],patch("ivory",s),7)
        g.thread([(s*.072,-.037,-.056),(s*.064,-.041,-.107),
                  (s*.053,-.046,-.173),(s*.043,-.052,-.223),
                  (s*.033,-.052,-.269),(s*.018,-.054,-.287)],
                 [.012,.014,.013,.012,.01,.009],"gum",7)
        for i,(x,z,w,h) in enumerate(((.068,-.064,.015,.039),(.061,-.093,.014,.049),
               (.057,-.127,.014,.038),(.051,-.161,.012,.043),(.043,-.194,.011,.039),
               (.037,-.218,.009,.039),(.034,-.268,.012,.066),(.019,-.287,.008,.031),
               (.007,-.294,.007,.029))):
            if (i,s)!=(3,1):
                fang(g,(s*x,-.041+.061*z,z),w,-h,2*i+s,s)
    g.sweep([(0,.003,.015),(0,-.024,-.049),(0,-.045,-.125),
             (0,-.06,-.197),(0,-.067,-.251),(0,-.073,-.287)],
            [.074,.071,.057,.044,.032,.021],[.033,.026,.022,.019,.014,.01],
            "gum",12,(1,0,0))
    g.sweep([(0,.014,-.018),(0,-.004,-.068),(0,-.019,-.124),(.003,-.023,-.156),
             (.006,-.029,-.197),(.012,-.04,-.241),(.009,-.052,-.274)],
            [.034,.042,.037,.029,.026,.021,.011],[.011,.019,.016,.014,.012,.009,.005],
            "sinew",8,(1,0,0))
    g.save("jaw","Hinged lower jaw with paired carnassials and an inset canine row")


def skull():
    g=Hound()
    cuts=[(-.392,-.051,.023,.01),(-.388,-.044,.039,.015),(-.379,-.034,.051,.029),
          (-.366,-.021,.055,.041),(-.348,-.01,.061,.054),(-.324,-.009,.062,.059),
          (-.295,-.004,.063,.062),(-.259,.003,.068,.064),(-.223,.012,.073,.069),
          (-.194,.022,.084,.078),(-.173,.031,.093,.092),(-.147,.044,.109,.106),
          (-.119,.05,.121,.119),(-.088,.051,.135,.131),(-.054,.049,.142,.137),
          (-.018,.046,.139,.138),(.018,.044,.134,.127),(.049,.041,.119,.114),
          (.084,.032,.098,.094),(.117,.022,.078,.073),(.143,.019,.053,.047)]
    def temple(p,a,j):
        x,y,z=p
        orbital=.044*exp(-((z+.139)/.047)**2-((y-.058)/.068)**2)
        temporal=.025*exp(-((z+.069)/.057)**2-((y-.048)/.054)**2)
        crest=.012*exp(-((abs(x)-.038)/.024)**2-((z+.147)/.092)**2)
        rough=.0014*sin(a*7+j*.81)+.0012*sin(a*11-.71*j)
        return x-(orbital+temporal-rough)*sin(a),y+rough+crest*max(0,cos(a)),z
    g.barrel(cuts,"crown",34,temple)
    for s in (-1,1):
        orbit(g,s)
        pinna(g,s)
        # Hair grows across the broken seam of the temporal bone.
        g.sweep([(s*.079,.119,-.013),(s*.124,.093,-.029),(s*.143,.047,-.034),
                 (s*.139,.008,-.041),(s*.121,-.017,-.056),(s*.089,-.026,-.074)],
                [.043,.051,.049,.043,.033,.026],[.016,.023,.021,.019,.017,.011],
                patch("pelt",s,.493,.751),8)
        g.thread([(s*.083,.108,-.136),(s*.099,.143,-.089),
                  (s*.082,.159,-.047),(s*.05,.177,-.003),(s*.024,.16,.054)],
                 [.012,.018,.016,.012,.008],patch("ivory",s),9)
        for j in range(4):
            p=(s*(.112+.007*j),.063+.017*j,-.021+.014*j)
            g.lock(p,(s*.019,.041,.024),(s*(.041+.009*sin(j)),.058+.016*j,.123),
                   .029,.017,patch("pelt" if j%2 else "ash",s*j,.089,.42))
    nose(g)
    upper(g)
    # A length of votive wire pinned into the sagittal crest.
    g.thread([(0,.113,.109),(0,.161,.051),(0,.188,-.017),(0,.184,-.068),
              (0,.162,-.117),(0,.135,-.155),(0,.098,-.191)],
             [.011,.013,.012,.011,.01,.008,.004],"brass",7)
    for s in (-1,1):
        g.thread([(0,.187,-.019),(s*.031,.182,-.034),(s*.051,.17,-.058),
                  (s*.041,.158,-.103),(0,.134,-.156)],
                 [.004,.005,.004,.005,.004],"gold",6)
    g.seal((0,.166,-.099),(0,.861,-.509),.034,24)
    g.save("snout","Fissured burial ivory over two deep eye sockets, ears and upper fangs")
    jaw()
