"""Station machinery. Origin and travel follow the physical pivot and stops."""
from math import sin, cos, tau
from workshop import Part
from station_works import stencil


def primer(lines):
    m=Part()
    m.box((0,-.489,0),(1.52,.142,.72),"tire")
    m.box((0,-.397,0),(1.45,.042,.685),"alum")
    m.box((0,-.01,0),(1.43,.79,.64),"hull")
    # A recessed channel through the cover leaves room for the spindle.
    m.box((0,.445,-.236),(1.52,.21,.248),"navy")
    m.box((0,.38,.127),(.376,.019,.466),"dark")
    m.pipe((-.213,.48,.035),(.213,.48,.035),.047,"alum",20)
    for sign in (-1,1):
        m.box((sign*.473,.445,.124),(.574,.21,.472),"navy")
        m.box((sign*.192,.47,.124),(.022,.174,.47),"zinc")
        x=sign*.678
        m.box((x,-.011,.32),(.11,.8,.049),"stripe")
        m.box((x,.45,0),(.07,.22,.728),"alum")
        for y in (-.32,.29,.45):
            m.pipe((x,y,.337),(x,y,.38),.024,"dark",6)
        for u in (.224,.678):
            for z in (-.30,.307):
                m.pipe((sign*u,.54,z),(sign*u,.569,z),.015,"edge",6)
        x=sign*.421
        m.box((x,.012,.327),(.322,.40,.021),"red")
        for i in range(8):
            m.box((x,.169-.043*i,.349),(.281,.026,.032),"rib")
            m.box((x,.171-.043*i,.365),(.281,.006,.003),"zinc")
        m.box((x,-.278,.332),(.367,.085,.025),"navy")
        stencil(m,"NORTH" if sign<0 else "REACH",(x,-.275,.347),.053,"stripe")
        m.box((x,.494,.362),(.37,.042,.008),"yellow")
        for i in range(12):
            u=x+.029*(i-5.5)
            m.span((u-.008,.473,.369),(u+.008,.514,.369),.008,.014,"frame")
        # External hydraulic feed and retaining clamps along the side panels.
        m.tube([(sign*.697,-.325,.034),(sign*.77,-.325,.034),(sign*.785,-.274,.064),
                (sign*.785,.185,.064),(sign*.76,.237,.034),(sign*.695,.237,.034)],.02,"tire")
        for y in (-.238,.124):
            m.box((sign*.754,y,.064),(.089,.035,.049),"alum")
    # A physical dial at eye level from the operating side.
    for z,radius,mat in ((.365,.174,"zinc"),(.381,.162,"tire"),(.384,.139,"ceramic")):
        m.pipe((0,.056,z-.034),(0,.056,z),radius,mat,32)
    for i in range(25):
        a=(i/24-.5)*4.7
        r=.095 if i%4==0 else .109
        m.span((r*sin(a),.056+r*cos(a),.388),
               (.127*sin(a),.056+.127*cos(a),.388),.009,.008,"red" if i<5 else "navy")
    m.pipe((0,.056,.38),(0,.056,.409),.018,"navy",12)
    m.box((0,-.235,.346),(.35,.114,.05),"navy")
    for x in (-.098,0,.098):
        m.box((x,-.235,.372),(.076,.063,.014),"dark")
    m.export("primer","Pump station with a spring lever and pressure gauge")
    lines.append("100.model models/primer.gltf")
    m=Part()
    m.box((0,.044,0),(.011,.136,.01),"fuel")
    m.box((0,-.024,0),(.025,.034,.013),"red")
    m.export("needle","Live pressure needle")
    lines+=["105.mount 100","105.model models/needle.gltf","105.position 0 .056 .399","105.rotate z dial"]
    m=Part()
    m.box((0,0,0),(.066,.054,.013),"aqua")
    m.export("charge","Blue glass pressure lamp")
    for i,value in enumerate(("lamp1","lamp2","powered")):
        key=106+i
        lines += [f"{key}.mount 100",f"{key}.model models/charge.gltf",
                  f"{key}.position {(i-1)*.098} -.235 .381",f"{key}.show {value}",f"{key}.emission 2 4 5 mask"]
    spindle(lines)
    grip(lines)


def spindle(lines):
    m=Part()
    m.pipe((-.167,0,-.27),(.167,0,-.27),.059,"tire",20)
    m.pipe((-.132,0,.27),(.132,0,.27),.049,"zinc",20)
    m.box((0,0,-.026),(.25,.049,.474),"alum")
    m.box((0,.028,-.091),(.184,.009,.256),"yellow")
    for sign in (-1,1):
        x=.117*sign
        m.box((x,0,0),(.03,.072,.544),"yellow")
        for z in (-.163,.169):
            m.pipe((x,.032,z),(x,.044,z),.013,"edge",6)
        m.box((sign*.07,.029,-.142),(.012,.012,.133),"frame")
    m.export("spindle","Forked spindle on a return spring")
    lines.append("103.model models/spindle.gltf")


def grip(lines):
    m=Part()
    m.pipe((-.59,0,0),(.59,0,0),.033,"yellow",16)
    for x in (-.332,.332):
        m.pipe((x-.156,0,0),(x+.156,0,0),.053,"tire",20)
        for i in range(-8,9):
            u=x+.018*i
            m.pipe((u-.004,0,0),(u+.004,0,0),.056,"pad",16)
    for x in (-.571,-.172,.172,.571):
        m.pipe((x-.017,0,0),(x+.017,0,0),.056,"stripe",16)
    for sign in (-1,1):
        m.pipe((sign*.584,0,0),(sign*.597,0,0),.038,"zinc",10)
    m.export("lever","Braided rubber grips on a yellow lever")
    lines.append("101.model models/lever.gltf")
