"""Frame, two sleeves and ten separately hung lengths of silk for the Singer."""
from math import cos, pi, sin, tau

from host_art import Host, add, bead, bezier, palm, path, swing
from host_psaltery import psalteries
from host_veil import corona, lip, veil


def lattice():
    g=Host()
    # The waist comes to a narrow point between the six hanging
    # panels. A binding of slate silk follows the curve of the spine.
    g.pleat([(-.519,.169,.129,.024),(-.47,.19,.156,.016),
            (-.423,.187,.144,.009),(-.377,.146,.119,.021),
            (-.281,.123,.093,.05),(-.221,.084,.064,.071),
            (-.104,.063,.071,.089),(.031,.076,.056,.091),
            (.123,.124,.063,.077),(.228,.159,.107,.041),
            (.307,.152,.108,.021),(.389,.109,.084,.019),
            (.482,.089,.073,.017)],"night",27,depth=.009,lobes=7,twist=.26)
    g.cut([(-.494,.192,.15,.018),(-.463,.206,.161,.012),
           (-.427,.207,.158,.016),(-.398,.198,.164,.018),
           (-.377,.183,.156,.019),(-.364,.164,.117,.037)],
          ["gold","patina","brass","ivory","gold"],23,7)
    for k in range(6):
        x,z=swing(k*pi/3)
        g.thread([(x*w,y,d*z+.017) for y,w,d in
                  ((-.31,.109,.104),(-.401,.205,.168),(-.45,.223,.181),
                   (-.524,.176,.172),(-.586,.186,.187))],
                 [.011,.026,.032,.019,.002],"brass",6)
        g.gem((x*.221,-.451,z*.189+.017),.029,.058,"ivory")
        bead(g,(x*.236,-.45,z*.209+.017),.011,"edge")
    g.ring(.361,.136,.117,.049,"braid",.024,n=14,edge="gold")
    # Seven arched ribs on each side curve up from the back to frame
    # a real opening. Their ends are held apart by two narrow stays.
    for s in (-1,1):
        def p(x,y,z):
            return s*x,y,z
        stay=[]
        for j in range(7):
            y=.247-.068*j
            w=.336-.021*j-.005*max(0,j-3)**2
            end=p(.077+.048*sin(pi*j/6),y-.083-.023*sin(pi*j/6),-.171+.009*j)
            rib=bezier(p(.024,y,.121),p(w+.146,y+.067,.114),
                       p(w+.039,y-.04,-.184),end,11)
            r=.026 if j==0 else .015
            g.thread(rib,[r+.01*sin(pi*k/11)for k in range(12)],
                     "gold" if j in (0,6) else "ivory",7)
            g.thread([add(a,p(.003,.017,-.008))for a in rib[4:]],
                     .006 if j==0 else .004,"brass",4)
            g.gem(end,.021,.054,"patina")
            bead(g,add(end,p(0,0,-.015)),.009,"edge")
            stay.append(end)
        g.thread(stay+[p(.048,-.334,-.112),p(.006,-.422,-.146)],
                 [.012,.017,.011,.013,.01,.014,.016,.02,.026],"gold",6)
        # A jointed shoulder lies under a single fluted epaulet.
        g.thread([p(.043,.312,.019),p(.228,.279,.016),p(.281,.232,.016)],
                 [.084,.095,.102],"night",11)
        g.orb(p(.278,.244,.017),(.11,.084,.093),"patina",13,6)
        for k in range(5):
            d=(k-2)*.038
            g.thread([p(.131,.304,d+.02),p(.236,.361-abs(d)*.417,d+.017),
                      p(.333,.31-abs(d)*.328,d+.024),p(.407,.25-.041*sin(k*2),d+.026)],
                     [.018,.037,.025,.004],"brass" if k%2 else "ivory",6)
        g.circlet(p(.288,.237,-.064),.056,.011,"gold",n=13,sides=5)
        g.gem(p(.29,.241,-.069),.039,.078,"patina")
        bead(g,p(.288,.235,-.095),.019,"ember")
        # A fine chain crosses the space between ribs and apron.
        chain=bezier(p(.309,.158,-.047),p(.391,-.259,-.036),
                     p(.221,-.346,-.138),p(.049,-.369,-.127),12)
        g.chain(chain,.0046)
        g.gem(chain[5],.017,.043,"brass")
        # The axle is concentric with the shoulder psaltery.
        g.thread([p(.064,.196,.091),p(.149,.132,.119),p(.188,.102,.141)],
                 [.076,.069,.059],"brass",9)
        g.thread([p(.041,.276,-.051),p(.194,.317,-.087),
                  p(.137,.261,-.157),p(.022,.247,-.162)],
                 [.051,.041,.039,.037],"ivory",7)
        g.thread([p(.213,.29,-.081),p(.106,.212,-.167),p(.011,.248,-.17)],
                 [.014,.026,.021],"gold",6)
    # A row of graduated pipes sits across the back. The lower ends
    # are slit like a small organ and bound together with wire.
    for j in range(7):
        x=(j-3)*.035
        depth=.142+.039*j
        g.thread([(x,.21,.128),(x,.181,.164),(x,-depth+.032,.163),(x,-depth,.174)],
                 [.018,.011,.014,.019],"ivory" if j%2 else "patina",7)
        g.thread([(x,-depth+.022,.181),(x,-depth-.006,.184)],
                 [.014,.016],"brass",7)
        g.thread([(x,-depth+.071,.178),(x,-depth+.021,.18)],
                 [.004,.008],"jet",4)
        g.gem((x,.181,.18),.013,.044,"gold")
    for y in (.043,-.114):
        g.thread([(-.174,y,.103),(-.121,y-.016,.177),(0,y-.027,.19),
                  (.121,y-.016,.177),(.174,y,.103)],.011,"gold",6)
    g.gem((0,.027,.194),.028,.133,"gold")
    g.gem((0,.021,.214),.016,.087,"patina")
    # The front boss carries the hinged weight.
    g.thread([(0,.279,-.044),(0,.243,-.117),(0,.247,-.179)],
             [.069,.056,.049],"brass",11)
    g.circlet((0,.247,-.177),.056,.013,"gold",n=16,sides=6)
    g.gem((0,-.412,-.153),.064,.097,"gold")
    g.gem((0,-.419,-.179),.041,.071,"patina")
    bead(g,(0,-.414,-.205),.019,"ember")
    g.save("lattice","An open ivory rib cage with seven graduated pipes and a double yoke")


def sleeve(lower):
    g=Host()
    # The lower arm has two slender, separate reeds. A tassel at
    # the elbow falls from the rolled end of the upper sleeve.
    h=.548 if lower else .493
    if not lower:
        g.pleat([(-.359,.056,.047,.013),(-.294,.063,.059,.011),
                 (-.224,.073,.074,.009),(-.158,.085,.081,.005),
                 (-.091,.118,.111,.008),(-.032,.121,.113,.013),
                 (.029,.109,.094,.003),(.067,.091,.083,0)],
                "night",24,depth=.009,lobes=6,twist=.26)
        g.ring(-.156,.098,.091,.049,"braid",.007,n=16,edge="gold")
    for s in (-1,1):
        g.thread([(s*.034,.028,0),(s*.047,-.077,.009),
                  (s*.034,-.271,.012),(s*.036,-h+.081,0),(s*.023,-h,0)],
                 [.038,.031,.023,.032,.026],"ivory" if lower else "bone",7)
        g.thread([(s*.034,.007,-.032),(s*.046,-.091,-.029),
                  (s*.036,-.289,-.015),(s*.049,-h+.049,-.017)],
                 [.012,.009,.006,.013],"gold",5)
    if lower:
        g.cut([(-.103,.069,.067,.008),(-.077,.089,.081,.003),
               (-.044,.092,.084,.002),(.016,.076,.069,0),(.049,.041,.038,0)],
              ["gold","brass","patina","ivory"],13,5)
        g.ring(-.236,.074,.041,.041,"braid",.005,n=13,edge="gold")
        g.gem((0,-.232,-.039),.021,.067,"brass")
    for k in range(6):
        x,z=swing(tau*k/6)
        g.thread([(x*(.027 if lower else .047),-h+.196,z*.039),
                  (x*.079,-h+.09,z*.069),(x*.088,-h+.037,z*.081),
                  (x*.046,-h-.008,z*.049)],
                 [.004,.021,.018,.009],"ivory" if k%2 else "gold",5)
    g.cut([(-h-.029,.039,.037,0),(-h+.003,.072,.062,.002),
           (-h+.047,.087,.079,0),(-h+.065,.085,.074,0),
           (-h+.105,.067,.064,.002),(-h+.137,.052,.049,.004)],
          ["brass","patina","gold","brass","ivory"],14)
    g.gem((0,-h+.057,-.083),.026,.061,"brass")
    bead(g,(0,-h+.054,-.097),.014,"edge")
    g.save("reed" if lower else "arm","Double reeds with fluted cuffs" if lower else
           "A narrow sleeve of gathered silk under a ribbed brass cuff")


def silk(name,w,h,d,cloth):
    g=Host()
    # Each length of cloth starts gathered and twists apart towards
    # a ragged hem. A gilt thread traces the line of the selvedge.
    long=name=="caul"
    torn=name=="shred"
    def edge(u,v):
        x=2*u-1
        fold=.018*sin(19*u+2.037*v)+.009*cos(29*u-2.391*v)
        x*=w*(.47+.462*sin(pi*v*.73)+.173*v)
        loose=.039*sin(31*u)+.023*sin(63*u-.11)
        tear=.048+.04*cos(5.1*u-1.11)+loose
        if torn:
            tear+=.136*abs(u-.47)+.183*max(0,1-11*abs(u-.3125))
            x*=1-.146*v*v
        a=.219*sin(v*5.42)+(.911 if long else .631 if torn else -.422)*v*v
        y=-h*v+v**6*tear+.012*sin(6.56*v+6*u)
        z=d*v**1.51+.068*sin(5.183*v+u)*v
        return (x*cos(a)-fold*sin(a)+.045*v*sin(7.46*v),
                y,z+x*sin(a)+fold*cos(a))
    n=14 if long else 11
    g.grid(edge,16,n,cloth,back=True,uv=lambda u,v:(u,1-v))
    for k in (0,1):
        g.thread(path(n,lambda t:edge(k,t)),.006,"brass",4)
        g.strip(lambda u,v:add(edge(abs(k-u),v),(0,0,-.003)),
                .016,.119,n,2,"braid" if k else "selvedge",bool(k))
    for u in (.172,.829):
        g.thread(path(n,lambda t:edge(u,t)),.003,"gold",4)
    for u in (.056,.238,.641,.864,.988):
        p=edge(u,1)
        g.thread([p,add(p,(.008,-.032,.008)),add(p,(.019,-.074,.003))],
                 [.007,.004,.001],"silk",4)
    p=edge(.5,.819)
    for u in (.174,.824):
        g.thread([edge(u,.67),add(edge(u*.68+.16,.745),(0,0,-.006)),p],
                 [.004,.009,.006],"gold",5)
    if torn:
        # A double leaf is sewn on the shorter, dark lining pieces.
        for u in (.171,.831):
            g.thread([edge(.5,.317),edge(u,.449),edge(.5,.671),edge(u,.727)],
                     [.004,.011,.009,.003],"brass",5)
            g.gem(edge(u,.449),.013,.044,"ivory")
    g.gem(p,.027,.111,"brass")
    g.gem(add(p,(0,-.01,-.019)),.014,.067,"ivory")
    g.save(name,"Folded silk with a weighted hem and loose strands of gilt")


def singer():
    lattice()
    veil()
    lip()
    corona()
    psalteries()
    sleeve(False)
    sleeve(True)
    palm("psalm_l",-1,True)
    palm("psalm_r",1,True)
    silk("stole",.171,1.087,-.227,"brocade")
    silk("shred",.184,.942,-.159,"night")
    silk("caul",.149,1.55,.38,"night")
    silk("pennant",.133,.692,.131,"silk")
