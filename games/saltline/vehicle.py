"""North Reach 07 and the stranded ambulance. Local +Z points toward the tail."""
from math import cos, sin, tau, pi
from workshop import Part, X, Y, Z, art, shift


def wheel(label, radius, width, road=False):
    m=Part()
    hub=radius*.525
    # Draw a stepped sidewall and an inset steel rim on both sides.
    for side in (-1,1):
        for start,end,r,r2,material in [
            (-.08,.38,.966,.97,"tire"),
            (.36,.46,.969,.916,"tire"),
            (.45,.51,.925,.78,"tire"),
            (.50,.515,.72,.69,"pad"),
            (.51,.54,.674,.626,"tire"),
            (.53,.55,.615,.578,"alum"),
            (.546,.558,.575,.548,"edge"),
            (.55,.56,.543,.49,"frame"),
        ]:
            m.pipe((side*start*width,0,0),(side*end*width,0,0),radius*r,material,24,tip=radius*r2)
        m.pipe((side*width*.55,0,0),(side*width*.615,0,0),hub*.71,"alum" if road else "zinc",20,tip=hub*.52)
        m.pipe((side*width*.61,0,0),(side*width*.66,0,0),hub*.3,"frame",14)
        for i in range(8):
            a=tau*i/8
            y,z=cos(a),sin(a)
            m.pipe((side*width*.604,y*hub*.434,z*hub*.434),
                   (side*width*.658,y*hub*.434,z*hub*.434),.014,"edge",6)
            m.box((side*width*.573,y*hub*.78,z*hub*.78),(.014,.047,.068),
                  "dark",(X,(0,y,z),(0,-z,y)))
    for i in range(32):
        for side in (-1,1):
            a=tau*(i+.22*side)/32
            c,s=cos(a),sin(a)
            m.box((side*width*.246,c*radius*.966,s*radius*.966),
                  (width*.475,radius*.068,radius*.147),"pad",(X,(0,c,s),(0,-s,c)))
    m.export(label,"All-terrain radial with staggered tread, locking hub and eight lug nuts")


def profile(z,width,base,top,r=.046,cap=None):
    cap=width if cap is None else cap
    return [(-width+r,base,z),(width-r,base,z),(width,base+r,z),(cap,top-r,z),
            (cap-r,top,z),(-cap+r,top,z),(-cap,top-r,z),(-width,base+r,z)]


def box_section(m, start,end,w,y,h,finish,r=.046):
    m.shell([profile(z,w,y,y+h,r) for z in (start,end)],[finish],finish,finish)


def undercarriage(m,van):
    hx=.88 if van else .98
    az=1.46 if van else 1.63
    cy=-.515 if van else -.61
    for side in (-1,1):
        x=side*.51
        m.box((x,-.373,0),(.14,.226,az*2+.72),"frame")
        m.pipe((x,-.39,1.08),(x,-.48,az+.69),.043,"rust",9)
        for direction in (-1,1):
            z=az*direction
            m.pipe((x,-.234,z-.14),(hx*side*.73,cy,z),.055,"hose",9)
            m.box((x,-.44,z),(.15,.16,.41),"pad")
            # Four deep sills with close-fitting dark flares.
            d=.47 if van else .58
            x0=side*(hx-.075)
            cover=[(x0,cy+.04,z-d-.024),(x0,cy+.18,z-d-.024),
                   (x0,cy+d-.045,z-.38),(x0,cy+d+.065,z-.26),
                   (x0,cy+d+.065,z+.26),(x0,cy+d-.045,z+.38),
                   (x0,cy+.18,z+d+.024),(x0,cy+.04,z+d+.024)]
            for a,b in zip(cover,cover[1:]):
                m.span(a,b,.475,.09,"frame")
                m.span(shift(a,(X,side*.19)),shift(b,(X,side*.19)),.13,.052,"pad")
            m.box((side*hx,cy-.062,z+d+.082),(.32,.33,.035),"tire")
    for z in (-az,az):
        m.pipe((-.874*hx,cy,z),(.874*hx,cy,z),.081,"frame",12)
        m.pipe((-.18,cy,z),(.18,cy,z),.169,"zinc",14)
    m.box((0,-.285,0),(1.36,.346,az*2+.69),"dark")
    m.box((0,-.11,0),(1.58,.22,az*2+.79),"frame")


def cab(m):
    # Tapered hood and a windscreen rising rearward to the drip rails.
    z0,z1=-1.24,.47
    m.shell([profile(-2.282,.941,-.035,.316,.072),
             profile(-2.186,.996,-.08,.396,.063),
             profile(-1.37,1.012,-.067,.451,.065),
             profile(-1.26,1.01,-.064,.457,.058)],
            ["orange","hull","orange"],"hull","hull")
    box_section(m,-1.301,z1,1.013,-.092,.571,"hull")
    m.box((0,-.198,-.181),(1.93,.31,1.52),"hull")
    m.box((0,.477,-.369),(2.035,.069,1.75),"frame")
    m.shell([profile(z0,.913,.492,.539,.013),
             profile(-.866,.949,.483,1.177,.043,.903),
             profile(.298,.937,.483,1.171,.043,.884),
             profile(.397,.921,.503,1.133,.033,.867)],
             ["glass","glass","glass"],"frame","glass")
    # Two laminated front panes. A small depth offset keeps their gasket visible.
    m.face([(.921,.526,-1.265),(-.921,.526,-1.265),(-.888,1.172,-.897),(.888,1.172,-.897)],"glass")
    m.span((0,.49,-1.295),(0,1.18,-.909),.041,.039,"frame")
    for side in (-1,1):
        s=side
        m.span((s*.933,.501,-1.263),(s*.9,1.194,-.891),.109,.091,"hull")
        m.span((s*.935,.47,.401),(s*.877,1.184,.335),.142,.092,"hull")
        m.span((s*.948,.477,.004),(s*.891,1.199,.035),.067,.036,"frame")
        m.span((s*.93,.463,-.85),(s*.89,1.157,-.723),.042,.046,"frame")
        m.box((s*1.013,.292,-.387),(.017,.168,1.697),"stripe")
        m.box((s*1.025,.295,-.3),(.019,.151,.93),"label")
        m.box((s*1.024,.059,.18),(.026,.106,.157),"ident")
        m.box((s*1.032,.384,.182),(.043,.047,.23),"pad")
        m.box((s*1.055,.389,.166),(.038,.023,.174),"edge")
        for z in (-.911,.322):
            m.box((s*1.024,.117,z),(.012,.67,.014),"dark")
        for y in (.07,.359):
            m.box((s*1.031,y,-.929),(.065,.073,.086),"frame")
        m.box((s*1.01,-.218,-.12),(.063,.107,1.53),"pad")
        m.box((s*1.024,-.425,-.15),(.271,.08,1.383),"alum")
        m.box((s*1.024,-.375,-.15),(.228,.029,1.327),"mesh")
        # Snorkel and two mirror brackets.
        for y in (.558,.839):
            m.pipe((s*.938,y,-.879),(s*1.229,y+.06,-.828),.018,"frame")
        m.box((s*1.226,.758,-.847),(.187,.358,.094),"pad")
        m.box((s*1.226,.762,-.793),(.152,.302,.017),"glass")
        m.span((s*.119,.527,-1.289),(s*.671,.589,-1.256),.019,.022,"pad")
        m.pipe((s*.073,.501,-1.299),(s*.46,.568,-1.272),.008,"zinc",8)
        m.box((s*.711,.437,-1.571),(.297,.054,.217),"grate")
    m.tube([(.963,.32,-1.385),(1.06,.546,-1.253),(1.033,1.3,-.853)],.058,"pad")
    m.box((1.026,1.31,-.862),(.157,.135,.22),"frame")
    m.box((1.026,1.31,-.98),(.128,.094,.024),"grate")
    box_section(m,-.952,.453,.974,1.151,.062,"frame",.022)
    box_section(m,-.931,.407,.948,1.201,.082,"stripe",.031)
    for x in (-.57,-.28,0,.28,.57):
        m.box((x,1.285,-.247),(.051,.029,1.146),"ceramic")
    m.box((0,1.32,-.592),(1.78,.106,.26),"frame")
    m.box((0,1.402,-.592),(1.65,.066,.212),"rib")
    for i in range(10):
        m.box(((i-4.5)*.167,1.413,-.595),(.151,.106,.245),"lamp" if i<3 or i>6 else "head")
    m.box((0,1.48,-.592),(1.77,.035,.275),"frame")
    m.pipe((.68,1.27,.289),(.698,2.025,.354),.011,"frame",6,tip=.005)


def nose(m,hitch):
    # Recessed grille, two LED running lights, skid plate and cable fairlead.
    _,drum,lip=hitch
    m.box((0,.062,-2.279),(1.911,.47,.06),"frame")
    m.box((0,.133,-2.315),(1.006,.332,.03),"mesh")
    m.box((0,.142,-2.34),(.25,.189,.024),"ident")
    m.box((0,-.222,-2.324),(2.15,.22,.232),"zinc")
    m.box((0,-.312,-2.375),(1.987,.06,.18),"pad")
    m.box((0,-.409,-2.23),(.86,.2,.24),"alum")
    for x in (-.28,-.14,0,.14,.28):
        m.box((x,-.402,-2.357),(.057,.133,.029),"dark")
    for i in range(9):
        x=(i-4)*.105
        m.box((x,.128,-2.336),(.053,.302,.038),"pad")
    for s in (-1,1):
        m.box((s*.735,.117,-2.313),(.416,.334,.066),"dark")
        m.pipe((s*.693,.113,-2.328),(s*.693,.113,-2.364),.147,"edge",20)
        m.pipe((s*.693,.113,-2.357),(s*.693,.113,-2.384),.127,"frame",20)
        m.pipe((s*.693,.113,-2.374),(s*.693,.113,-2.396),.107,"head",20)
        m.box((s*.693,.117,-2.397),(.221,.024,.012),"alum")
        m.box((s*.89,.198,-2.35),(.062,.11,.041),"lamp")
        m.box((s*.89,.042,-2.35),(.062,.114,.041),"rib")
        m.box((s*.86,-.227,-2.394),(.344,.252,.18),"frame")
        m.box((s*.86,-.227,-2.488),(.176,.071,.036),"head")
        # Bed stakes, push bar and lash rings.
        x=s*.48
        m.tube([(x,-.366,-2.293),(x,-.134,-2.536),(x,.328,-2.444),(x,.382,-2.37)],
               .038,"frame",12)
        m.pipe((s*.351,-.226,-2.436),(s*.351,-.226,-2.555),.046,"hose",10)
        m.pipe((s*.286,-.248,-2.539),(s*.417,-.248,-2.539),.025,"orange",10)
        # Supports from the bumper to the raised winch.
        m.box((s*.276,(drum-.04)/2,lip+.086),(.05,drum+.23,.114),"edge")
        m.box((s*.279,drum-.008,lip+.017),(.025,.143,.05),"pad")
        m.pipe((s*.276,drum-.141,lip+.038),(s*.276,drum-.141,lip+.011),.017,"zinc",8)
    m.pipe((-.503,.326,-2.443),(.503,.326,-2.443),.034,"frame",12)
    m.pipe((-.248,drum,lip+.092),(.248,drum,lip+.092),.088,"rope",14)
    for y in (drum+.075,drum-.072):
        m.pipe((-.274,y,lip+.031),(.274,y,lip+.031),.026,"alum",12)
    m.box((0,drum,lip+.011),(.106,.092,.073),"zinc")


def bed(m):
    # Load-bearing rails, rear beam, chevrons and welded tool chests.
    m.box((0,-.03,1.379),(2.022,.222,1.855),"frame")
    m.box((0,.099,1.352),(1.991,.052,1.788),"rib")
    m.box((0,-.25,2.257),(2.054,.211,.242),"pad")
    m.box((0,-.288,2.39),(1.315,.112,.206),"alum")
    m.box((0,.209,2.259),(1.165,.449,.076),"hull")
    m.box((0,.151,2.306),(1.057,.278,.047),"chevron")
    m.box((0,.376,2.302),(1.124,.164,.073),"label")
    m.box((0,-.175,2.396),(.29,.146,.034),"ident")
    m.box((0,-.388,2.339),(.149,.154,.191),"frame")
    m.pipe((0,-.418,2.367),(0,-.418,2.57),.048,"zinc",9)
    m.pipe((0,-.426,2.536),(0,-.311,2.536),.048,"edge",10)
    for s in (-1,1):
        x=s*.788
        m.box((x,.343,1.392),(.439,.577,1.803),"hull")
        m.box((x,.642,1.392),(.472,.06,1.856),"frame")
        m.box((x,.679,1.392),(.45,.047,1.824),"alum")
        m.box((x,.163,2.311),(.369,.512,.061),"frame")
        m.box((x,.336,2.352),(.29,.093,.037),"lamp")
        m.box((x,.166,2.348),(.288,.174,.038),"tail")
        m.box((x,.018,2.35),(.29,.059,.044),"stripe")
        for i in range(3):
            m.box((x,.122+.048*i,2.372),(.294,.009,.017),"pad")
        m.box((x,.514,2.311),(.373,.144,.03),"chevron")
        m.box((x,-.236,2.369),(.25,.108,.042),"mesh")
        for dx in (-.119,.119):
            m.pipe((x+dx,.473,2.305),(x+dx,.473,2.339),.014,"edge",7)
        for z in (.815,1.372,1.932):
            m.box((s*1.01,.324,z),(.032,.5,.534),"orange")
            m.box((s*1.035,.297,z),(.039,.162,.52),"stripe")
            m.box((s*1.032,.5,z),(.029,.072,.169),"dark")
            m.box((s*1.053,.517,z),(.023,.026,.13),"alum")
            m.box((s*1.044,.121,z),(.043,.029,.183),"frame")
        m.tube([(s*.942,.673,.632),(s*.942,.833,.72),(s*.942,.833,2.066),(s*.942,.673,2.18)],
               .024,"edge",10)
        # Work rack behind the cabin.
        m.tube([(s*.825,.62,.632),(s*.804,1.306,.632),(s*.703,1.401,.632),(0,1.401,.632)],
               .047,"pad",12)
        m.span((s*.819,.62,1.34),(s*.799,1.248,.633),.063,.075,"frame")
        m.box((s*.581,1.395,.661),(.373,.182,.169),"zinc")
        m.box((s*.581,1.395,.752),(.316,.129,.036),"lamp")
    for y in (.72,.855,.99,1.125,1.26):
        m.pipe((-.789,y,.622),(.789,y,.622),.015,"frame",7)
    # A full-size spare, straps, an olive rescue pack and two fuel cans.
    m.pipe((-.077,.121,1.271),(-.077,.416,1.271),.456,"tire",24)
    m.pipe((-.077,.398,1.271),(-.077,.456,1.271),.422,"pad",24,tip=.38)
    m.pipe((-.077,.441,1.271),(-.077,.464,1.271),.276,"frame",20)
    m.pipe((-.077,.446,1.271),(-.077,.49,1.271),.217,"alum",16,tip=.13)
    for i in range(28):
        a=tau*i/28
        m.box((-.077+.449*cos(a),.291,1.271+.449*sin(a)),(.052,.272,.072),
              "pad",((cos(a),0,sin(a)),Y,(-sin(a),0,cos(a))))
    for s in (-1,1):
        m.span((s*.571,.38,1.271),(-.075,.519,1.271+s*.054),.057,.026,"hose")
        x=s*.331
        m.box((x,.398,1.992),(.308,.533,.248),"fuel")
        m.box((x,.536,1.992),(.321,.047,.259),"frame")
        m.pipe((x-.093,.694,1.992),(x+.093,.694,1.992),.024,"fuel",9)
        for j in (-1,1):
            m.box((x+j*.089,.654,1.992),(.044,.109,.04),"fuel")
            m.span((x-.121,.216+j*.127,2.125),(x+.121,.216-j*.127,2.125),.022,.022,"red")
    m.box((0,.388,1.994),(.268,.474,.226),"navy")
    m.box((0,.564,1.994),(.284,.069,.242),"pad")
    m.box((0,.51,2.113),(.044,.209,.017),"stripe")
    m.box((0,.51,2.124),(.204,.044,.017),"stripe")


def ambulance():
    m=Part()
    undercarriage(m,True)
    # A high-roof emergency van, white over a marine-blue collision band.
    m.shell([profile(-2.127,.873,-.043,.416,.064),
             profile(-2.014,.939,-.057,.513,.064),
             profile(-1.537,.96,-.053,.57,.046),
             profile(2.067,.956,-.047,.564,.052)],
            ["ceramic","stripe","stripe"],"stripe","ceramic")
    box_section(m,-.944,2.078,.933,.495,1.016,"stripe",.069)
    box_section(m,-.982,2.11,.94,1.47,.149,"ceramic",.051)
    box_section(m,-.861,2.01,.863,1.601,.11,"stripe",.04)
    m.shell([profile(-1.608,.927,.517,.587,.019),
             profile(-1.042,.897,.531,1.392,.023,.829),
             profile(-.866,.919,.533,1.491,.019,.872)],
             ["glass","glass"],"frame","ceramic")
    m.face([(.931,.55,-1.621),(-.931,.55,-1.621),(-.836,1.4,-1.06),(.836,1.4,-1.06)],"glass")
    m.span((0,.552,-1.627),(0,1.4,-1.077),.033,.021,"frame")
    m.box((0,1.475,-1.008),(1.754,.132,.197),"stripe")
    m.box((0,.025,-2.131),(1.842,.238,.137),"navy")
    m.tube([(-.09,.022,-2.183),(-.066,.022,-2.302),(0,.022,-2.31),
            (.066,.022,-2.302),(.09,.022,-2.183)],.034,"orange",10)
    m.box((0,.224,-2.126),(.924,.319,.09),"grate")
    m.box((0,-.179,-2.123),(1.942,.186,.182),"pad")
    m.box((0,.136,-2.179),(.316,.092,.032),"stripe")
    m.box((0,-.225,-2.164),(.572,.284,.121),"mesh")
    m.box((0,-.286,2.061),(1.513,.071,.38),"zinc")
    m.box((0,1.726,.527),(1.232,.057,.866),"alum")
    m.box((0,1.777,.527),(1.093,.082,.752),"grate")
    m.box((0,1.688,-.638),(1.466,.16,.286),"frame")
    m.box((0,1.763,-.638),(.74,.079,.253),"stripe")
    for s in (-1,1):
        m.span((s*.902,.53,-1.651),(s*.828,1.477,-1.044),.082,.071,"stripe")
        m.span((s*.556,.561,-1.648),(s*.077,.672,-1.571),.02,.023,"frame")
        m.box((s*.903,.969,-.643),(.094,.782,.635),"navy")
        m.box((s*.951,.97,-.648),(.018,.73,.583),"glass")
        m.box((s*1.107,.826,-1.217),(.194,.33,.138),"frame")
        m.pipe((s*.883,.697,-1.192),(s*1.117,.761,-1.217),.024,"zinc")
        m.box((s*.969,.163,0),(.059,.319,4.108),"navy")
        m.box((s*.952,-.138,-.098),(.03,.193,3.8),"navy")
        m.box((s*.95,.301,-.137),(.054,.093,3.91),"yellow")
        m.box((s*.953,.797,1.575),(.061,.882,.206),"blue")
        m.box((s*.95,.81,1.569),(.057,.197,.765),"blue")
        m.box((s*.95,.747,.378),(.04,.77,1.071),"glass")
        for z in (-.299,1.03):
            m.box((s*.977,.765,z),(.016,1.357,.023),"pad")
            m.box((s*.983,.414,z-.144),(.045,.054,.21),"frame")
        m.box((s*.76,.237,-2.132),(.397,.207,.097),"frame")
        m.box((s*.724,.243,-2.19),(.301,.144,.043),"head")
        m.box((s*.893,.244,-2.189),(.069,.129,.054),"lamp")
        m.box((s*.612,1.734,-.643),(.524,.149,.303),"blue")
        m.box((s*.686,1.623,1.823),(.277,.157,.21),"blue")
        m.box((s*.432,.997,2.079),(.779,.618,.024),"navy")
        m.box((s*.432,.986,2.096),(.706,.528,.032),"glass")
        m.box((s*.447,.221,2.077),(.806,.521,.063),"chevron")
        m.box((s*.878,.419,2.083),(.156,.78,.062),"pad")
        for index,color in enumerate(("tail","stripe","lamp","tail")):
            m.box((s*.878,.159+.158*index,2.126),(.11,.132,.041),color)
    m.export("ambulance","Coast station ambulance with a raised roof and twin rescue beacons")
