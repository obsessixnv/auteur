"""Anatomy, costume and metalwork. Models are authored to the same proportions as poses.ts."""
from atelier import *

def sew(m,points,r,col,n=5):
    for a,b in zip(points,points[1:]):m.rod(a,b,r,col,n)
def studs(m,p,r,y,col,n=12,s=.018):
    for i in range(n):
        a=ring(i,n)
        m.oval(add(p,(r*cos(a),y,r*sin(a))),s,col,6,3)
def star(m,p,r,w,d,col):
    for i in range(4):
        with m.at(p,rz(i*pi*.5)):
            m.profile((0,0,0),[(-w,0),(0,r if i%2==0 else .7*r),(w,0)],d,col)
def bones(big):
    name='abbot' if big else 'warden'
    k=1.61 if big else 1.
    cloth='teal' if big else 'red'
    shadow='pitch' if big else 'velvet'
    def save(m,n):
        if big:
            m.ps=[mul(p,k) for p in m.ps]
        m.write(name+n)

    # A cinched hourglass coat with a high turned collar.
    m=Mesh()
    m.lathe((0,0,0),[(-.052,.195,.133),(.03,.181,.121),(.13,.176,.124),(.28,.225,.146),(.397,.255,.145),(.47,.185,.126),(.53,.093,.09)],
            [shadow,cloth,cloth,cloth,shadow,shadow],20,True)
    m.lathe((0,0,0),[(-.071,.207,.142),(-.061,.208,.143),(-.004,.205,.138),(.004,.201,.137)],
            ['gold','leather','bronze'],20,True)
    for i in (-1,1):
        m.box((.124*i,.226,-.093),(.04,.44,.037),'leather',rz(.21*-i))
        m.box((.112*i,.226,.103),(.039,.44,.033),'leather',rz(.26*-i))
        m.box((.203*i,-.041,.033),(.083,.138,.119),'leather',rz(i*.22))
        m.box((.236*i,.005,.033),(.046,.032,.119),'gold',rz(i*.22))
    if big:
        m.lathe((0,.03,0),[(0,.18,.14),(.09,.193,.144),(.37,.269,.183),(.43,.248,.18)],
                ['bronze','iron','gold'],16)
        for j in range(6):
            y=.121+.051*j
            for i in (-1,1):
                m.rod((0,y-.06,-.177),((.185+j*.01)*i,y,-.093),.017,'gold',6)
                m.rod((0,y-.047,-.176),((.175+j*.01)*i,y+.018,-.095),.008,'fire',5)
        for j in range(4):
            m.lathe((0,0,0),[(.386+j*.056,.266+j*.019,.191+j*.01),(.43+j*.056,.279+j*.019,.21+j*.01)],
                    ['iron','gold','bronze','gold'][j],16)
        for i in (-1,1):
            for j in range(4):
                x=.13+.072*j
                m.rod((x*i,.52,-.025),((x+.087)*i,.94-j*.075,.11),.034,'gold',5,.004)
    else:
        m.lathe((0,.355,0),[(0,.254,.175),(.029,.278,.171),(.12,.217,.151),(.156,.163,.15),(.232,.165,.161)],
                ['bronze','red','velvet','red'],22,True)
        m.lathe((0,.485,0),[(0,.179,.157),(.018,.19,.162),(.05,.181,.14)],
                ['gold','velvet'],18,True,rot=rz(-.1))
        m.hoop((0,.264,.141),.09,.009,'gold',22,5,rx(pi*.5))
        star(m,(0,.27,.15),.14,.022,.018,'gold')
        m.rod((0,.274,.14),(0,.274,.178),.03,'teal',8)
        m.oval((0,.274,.184),.015,'ice',8,4)
        for i in range(7):
            m.oval((0,.036+i*.045,-.141),.0095,'gold',6,3)
    save(m,'body')

    m=Mesh()
    if big:
        m.lathe((0,0,0),[(-.139,.203),(-.113,.196),(.02,.144),(.174,.138),(.221,.092)],
                ['gold','bronze','pitch','gold'],16)
        m.lathe((0,0,0),[(-.142,.232),(-.101,.229),(-.088,.177),(.008,.142),(.04,.144)],
                ['gold','bronze','iron','gold'],20)
        m.lathe((0,0,0),[(.078,.151),(.09,.16),(.153,.156),(.185,.162),(.235,.071)],
                ['gold','bronze','gold','iron'],18)
        m.lathe((0,.014,0),[(0,.157),(.04,.159)],'fire',20)
        m.oval((0,.032,-.17),(.03,.043,.024),'pearl',10,5)
        for i in range(12):
            with m.at(r=ry(ring(i,12))):
                m.rod((0,.019,.167),(0,.164,.149),.011,'gold',5)
                m.rod((0,.134,.127),(0,.287+.078*(i%2),.201),.026,'gold',6,.003)
        m.hoop((0,.11,.203),.37,.018,'gold',36,6,rx(pi*.5))
        m.hoop((0,.11,.204),.321,.007,'fire',36,4,rx(pi*.5))
        for i in range(21):
            with m.at((0,.11,.204),rz(ring(i,21))):
                m.rod((0,.35,0),(0,.433+.067*(i%3),0),.014,'gold',6,.003)
    else:
        # Drawn-up hood bends back over the neck, leaving the bone beak exposed.
        m.lathe((0,0,0),[(-.135,.148,.135,0,.033),(-.01,.154,.178,0,.035),(.127,.147,.159,0,.019),
                          (.201,.111,.116,0,.028),(.235,.07,.068,0,.086),(.251,.013,.012,0,.184)],
                ['velvet','red','red','red','velvet'],18,True)
        m.oval((0,.023,-.082),(.122,.151,.093),'pitch',14,7)
        m.oval((0,.031,-.127),(.1,.122,.061),'ivory',14,7)
        m.rod((0,.012,-.166),(0,-.093,-.264),.043,'ivory',7,.006)
        for i in (-1,1):
            m.oval((.055*i,.035,-.173),(.036,.021,.012),'pitch',9,4,rz(.33*i))
            m.oval((.052*i,.037,-.183),.009,'ice',8,4)
            m.rod((.104*i,-.077,-.13),(.121*i,.112,-.124),.009,'gold',6)
            m.rod((.119*i,.11,-.125),(0,.169,-.15),.009,'gold',6)
            m.oval((.149*i,.024,-.006),.026,'gold',8,4)
            m.rod((.132*i,.034,-.006),(.198*i,.251,.107),.018,'gold',6,.002)
        m.lathe((0,-.068,0),[(-.073,.164,.16),(-.038,.171,.171),(-.013,.16,.17),(.008,.157,.15)],
                ['velvet','red','velvet'],18,True,rot=rz(.12))
        for i in range(5):m.oval((0,.025+i*.031,.21-.013*i),.007,'gold',6,3)
    save(m,'head')
    # Pelvis, split coat and rear pleats.
    m=Mesh()
    m.lathe((0,0,0),[(-.227,.254,.185),(-.214,.25,.185),(-.177,.236,.178),(-.07,.21,.147),(.018,.176,.124)],
            ['bronze',shadow,cloth,cloth],18,True)
    save(m,'belt')
    for hand,lr in [(-1,'l'),(1,'r')]:
        m=Mesh()
        def pleat(v,i,j,a):
            x,y,z=v
            return (x+hand*(-y)*.107,y+(sin(a*3)*.035+cos(a*5)*.032)*max(-y,0),z+sin(5*a)*.012)
        h=.93 if big else (.69 if hand>0 else .75)
        m.lathe((0,0,0),[(-h,.163,.071,0,.143),(-h+.016,.163,.071,0,.14),(-h+.063,.16,.07,0,.128),
                         (-h+.076,.158,.066,0,.122),(-h*.46,.14,.09,0,.042),(-.119,.12,.099,0,-.015),(.02,.105,.067,0,-.034)],
                ['gold',shadow,'bronze',cloth,cloth,shadow],18,True,flute=pleat)
        sew(m,[(.05*hand,-.083,.062),(.083*hand,-.4,.15),(.173*hand,-h+.065,.185)],.006,'gold')
        star(m,(.066*hand,-h+.158,.19),.076,.016,.009,'gold')
        save(m,'coat'+lr)

    m=Mesh()
    m.lathe((0,0,0),[(-.44,.073,.079),(-.35,.087,.089),(-.2,.11,.109),(-.056,.116,.11),(.025,.084,.085)],'pitch',10,True)
    m.lathe((0,-.252,0),[(-.05,.098,.104),(-.039,.102,.107),(.013,.109,.116)],['gold','leather'],12)
    save(m,'thigh')
    m=Mesh()
    m.lathe((0,0,0),[(-.434,.071),(-.41,.066),(-.289,.071),(-.14,.089),(-.07,.095),(-.041,.078),(.007,.077)],
            ['leather','pitch','leather','bronze','gold','iron'],12,True)
    m.lathe((0,-.18,-.045),[(-.183,.041,.046),(-.145,.052,.045),(.073,.081,.064),(.116,.042,.062)],
            ['bronze','iron','gold'],7)
    m.oval((0,-.012,-.073),(.083,.118,.059),'iron',9,5,smooth=False)
    m.oval((0,-.009,-.126),.028,'bronze',7,4)
    save(m,'shin')
    m=Mesh()
    m.lathe((0,0,0),[(-.105,.084,.156,0,-.063),(-.083,.085,.157,0,-.063),(-.055,.084,.155,0,-.061),(-.01,.075,.102,0,-.019),(.082,.069,.061)],
            ['pitch','leather','leather','pitch'],12,True)
    m.oval((0,-.053,-.167),(.076,.045,.089),'bronze',10,4,smooth=False)
    save(m,'boot')
    m=Mesh()
    m.lathe((0,0,0),[(-.34,.07),(-.28,.071),(-.254,.088),(-.101,.104),(.023,.096),(.073,.064)],
            ['iron','bronze',shadow,cloth,cloth],12,True)
    for i in range(3):
        q=.12+i*.009 if not big else .14+i*.018
        m.lathe((0,-.129+.064*i,0),[(-.042,q),(-.025,q+.001),(.038,q-.025),(.061,q-.073)],
                ['gold','iron' if i!=2 else 'bronze','iron'],12)
    m.oval((0,.058,0),(.11,.057,.127),'gold' if big else 'iron',12,4)
    if big:
        for i in range(-1,2):m.rod((.093*i,.034,.02),(.156*i,.186+.081*(1-abs(i)),.041),.029,'gold',6,.004)
    save(m,'arm')
    m=Mesh()
    m.lathe((0,0,0),[(-.315,.067),(-.246,.065),(-.216,.061),(-.159,.069),(-.069,.082),(-.041,.084),(.02,.053)],
            ['pitch','gold','bronze','iron','gold','pitch'],12)
    for i in range(3):
        m.lathe((0,-.08-.049*i,0),[(-.017,.084-i*.004),(.01,.082-i*.004)],'bronze',10)
    m.oval((0,-.313,0),(.069,.091,.069),'leather',10,5)
    save(m,'wrist')
    m=Mesh()
    if not big:
        m.rod((0,0,.194),(0,0,-.211),.028,'pitch',9)
        m.oval((0,0,.189),(.048,.048,.066),'gold',9,5)
        m.rod((-.171,0,-.11),(.171,0,-.11),.023,'gold',6)
        for i in (-1,1):
            m.rod((.15*i,0,-.11),(.204*i,0,-.207),.027,'gold',6,.005)
            m.rod((.097*i,0,-.117),(.028*i,0,-.229),.017,'bronze',6)
        m.hoop((0,0,-.129),.08,.014,'gold',16)
        m.oval((0,.026,-.15),.039,'ice',8,5)
        with m.at(r=rx(-pi*.5)):
            m.lathe((0,0,0),[(.143,.054,.021),(.24,.062,.021),(1.23,.041,.014),(1.43,.037,.012),(1.61,.003,.003)],
                    ['gold','silver','silver','ice'],4)
        for i in (-1,1):
            m.rod((0,.02*i,-.23),(0,.013*i,-1.47),.0064,'ice',5,.0037)
    else:
        m.rod((0,0,.61),(0,0,-1.28),.04,'bronze',10)
        m.rod((0,0,.609),(0,0,.837),.084,'gold',8,.004)
        for i in range(8):
            m.rod((0,0,-.1-i*.116),(0,0,-.137-i*.116),.054,'gold',9)
        with m.at((0,0,-1.021),rx(-pi*.5)):
            m.lathe((0,0,0),[(0,.064),(.051,.111),(.078,.158),(.119,.143),(.306,.169),(.394,.229),(.446,.276),(.49,.276)],
                    ['bronze','gold','bronze','iron','bronze','gold','bronze'],16)
            m.lathe((0,.161,0),[(0,.154),(.095,.167)],'fire',16)
            m.oval((0,.498,0),(.101,.123,.101),'fire',12,6)
            for i in range(9):
                with m.at(r=ry(ring(i,9))):m.rod((0,.035,.103),(0,.501,.254),.018,'gold',6)
    save(m,'weapon')

def placeActors(s):
    for big in [False,True]:
        id=200 if big else 100
        name='abbot' if big else 'warden'
        for i,k in enumerate(['body','head','belt','thigh','thigh','shin','shin','boot','boot','arm','arm','wrist','wrist','weapon','coatl','coatr']):
            args={}
            if k in ['body','head','weapon']:args['emission']='4 2.7 2 mask' if big else '2 3 4 mask'
            if k=='boot':args['capsule_shadow']='.164 .91 0 -.092 .046 0 -.092 -.284' if big else '.11 .94 0 -.067 0 0 -.067 -.16'
            if k=='belt':args['capsule_shadow']='.6 .7 -.22 -.42 0 .22 -.42 0' if big else '.34 .7 -.122 -.45 0 .122 -.45 0'
            s.body(id+i,(0,-50,0),name+k,**args)
