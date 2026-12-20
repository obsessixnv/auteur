"""The house drains. Rain falls through two eyes into the sap channel."""

from random import Random

from .mason import block, bond, group, piece, turn

# The paired kerbs enclose the comb between the two iron eyes.
EDGE = .225
MOUTH = .108


def flags(t, w, e, n, s):
    """The channel is centred on the chain eyes. Its lip sits flush with the flags."""
    t.floor(w,e,n,s,0)
    width = e-w
    depth = (s-n)/2 - EDGE
    centre = ((w+e)/2,0,(n+s)/2)
    # Keep the existing floor bodies, even where replacement stone has
    # a different finish. The dressed flags take the lit path up to a
    # course or two from the gutter. The wet bed extends under each eye.
    dressed, wet = "soaked", "basalt"
    parts = [block("bed",(0,-.577,0),(width-.013,.706,s-n-.013)),
             block("bed",(0,-.137,0),(width,.194,EDGE*2))]
    bay = width/3
    for side in (-1,1):
        for i in (-1,0,1):
            # Leave dark beds of stone around each drain eye.
            wet_rows = 1 if i==0 else 3 if i==side else 2
            drain_edge = .844*wet_rows
            for stone, near, span, rows, split in [
                    (wet,EDGE,drain_edge,wet_rows,.123),
                    (dressed,EDGE+drain_edge,depth-drain_edge,9-wet_rows,.142)]:
                half = span/2
                paths = ([(0,half,0,-half,1.71)] if side<0 else
                         [(-bay/2,0,bay/2,0,2.1)])
                parts.append(bond(stone,(i*bay,-.116,side*(half+near)),
                                  (bay,span,.228),rows,5,.026,rotate=(-90,0,0),flush=True,
                                  joint=.014,wear=.975,variation=.437,recess=.005,
                                  fracture=split,traffic=paths))
        parts.append(bond("bed",(0,-.078,side*(MOUTH+EDGE)/2),
                          (width,MOUTH+.007,.15),1,19,.016,rotate=(-90,0,0),
                          joint=.011,flush=True,wear=.279,recess=.004))
    t.geometry("cellar",parts,at=centre,receives=True)
    t.assemblies[-1]["finishes"] = {dressed: "walk", wet: "soaked"}


def drain(width):
    """Pairs of crossbars pin a removable comb to its lead seats."""
    r = Random(158)
    x = width/2
    eye = width/3
    d = .569
    p = []
    for lo,hi in [(-x,-eye-d),(-eye+d,eye-d),(eye+d,x)]:
        length = hi-lo
        bays = round(length/1.26)
        step = length/bays
        p.append(block("shade",((lo+hi)/2,-.032,0),(length,.017,2*MOUTH)))
        for s in (-1,1):
            p.append(block("iron",((lo+hi)/2,-.013,s*(MOUTH-.009)),(length,.021,.027)))
        for b in range(bays):
            u = lo+b*step
            p.append(block("iron",(u+.021,-.016,0),(.043,.032,.234),.005))
            for s in (-1,1):
                p.append(turn("copper",(u+.021,0,s*.081),[(.012,-.007),(.013,.002)],6))
            for j in range(1,12):
                # Hammered replacements in different phases of oxidation.
                v = u+(j+.245)*step/12
                m = r.choice(("iron","iron","copper","iron","iron","iron"))
                p.append(block(m,(v,r.uniform(-.016,-.011),0),
                               (r.uniform(.022,.038),.019,.203),
                               rotate=(0,r.uniform(-4,4),0)))
    return p


def bloom(x, top, foot, depth, width, rng, count, rust=False):
    """Lamellae of precipitated lime run out of a bed joint. The edges
    disappear into the wall again, leaving a glint on the wet spine."""
    p = []
    ks = ("basalt","bed","slate","basalt","plinth","slate","nosing")
    for j in range(count):
        u = x if not j else x+rng.uniform(-width,width)
        v = top+rng.uniform(-.041,.025)
        d = (v-foot)*(1 if j<2 else rng.uniform(.14,.964))
        h = width*(.271 if j==0 else .19 if j==1 else rng.uniform(.021,.116))
        m = "verdigris" if j==3 and rust else ks[j%len(ks)]
        z = depth-rng.uniform(.003,.007)
        ridge = rng.uniform(.009,.015)
        p.append(piece("blade",m,(u,v,z),profile=[
            (.32*h,-.02*d),(.93*h,.086*d),(.71*h,.33*d),
            (h,.46*d),(.62*h,.58*d),(.574*h,.84*d),(.1*h,d)],
            rotate=(0,0,rng.uniform(178.9,181.1)),keel=ridge,
            curl=rng.uniform(-.004,.003)))
    return p


def coping(span, seed, *, worn=False):
    """Sections of folded sheet above a rough wall seat. The jars and
    root cradles rest on the original lip, 1.138 m above the floor."""
    rng = Random(seed)
    n = max(2,round(span/1.351))
    p = [block("bed",(0,.512,0),(span,.994,.88)),
         bond("plinth" if worn else "basalt",(0,.473,.431),(span,.934,.142),
              1,n,.028,wear=.279,variation=.34,joint=.014),
         block("plinth",(0,.996,.087),(span-.006,.157,1.022),.031,.91),
         block("bed",(0,1.095,.116),(span,.06,.997)),
         block("basalt",(0,.067,.447),(span,.149,.112),.017,.18)]
    for j in range(n):
        d = span/n
        u = (j+.5-n/2)*d
        colour = rng.choice(("iron","iron","copper","copper","verdigris"))
        p.append(block(colour,(u,1.109,.514),(d-.008,.058,.263)))
        if j%3!=1:
            p.append(block("iron",(u+.5*d-.025,1.087,.598),(.046,.124,.085)))
            p.append(turn("copper",(u+.5*d-.025,1.098,.637),
                          [(.012,-.003),(.014,.007)],6,rotate=(90,0,0)))
    return p


def stains(spec,seed):
    """Large wet seams above the lip, and narrower runs at the foot."""
    p = []
    rng = Random(seed)
    for i,(u,v,w) in enumerate(spec):
        p += bloom(u,v,1.041,.387,w,rng,6)
        if i%2==0:
            p += bloom(u+.03,.974,.074,.499,w*.62,rng,4,True)
    return p


def bank(t,name,a,b,c,height,*,seed,runs,details=(),worn=False,stop=0,**wall):
    from . import method
    parts = coping(b-a-stop,seed,worn=worn)
    if stop:
        # The turn into the apse clips the corner of the original ledge.
        # End it early, with a round return in the last bearing stone.
        u = stop-(b-a)/2
        parts = [group((stop/2,0,0),parts),
                 turn("plinth",(u,0,.423),[(.141,-.012),(.136,.172),
                      (.107,.227),(.102,.889),(.156,.947),(.161,1.063)],9),
                 turn("copper",(u,1.074,.423),[(.164,-.021),(.158,.009),
                      (.092,.064)],10)]
    parts += stains(runs,seed) + list(details)
    method.stone(t,name,a,b,c,0,height,skirt=False,details=parts,**wall)


def walk(t,w,e,z,half):
    """The broken central lane has been rubbed smooth by passing feet."""
    t.floor(w,e,z-half,z+half,0)
    width = e-w
    layer = bond("plinth",(0,-.116,0),(width,2*half,.228),5,17,.021,
                 rotate=(-90,0,0),flush=True,wear=.924,joint=.009,
                 variation=.432,recess=.003,fracture=.247,
                 traffic=[(-width/2,0,width/2,0,1.547)])
    base = block("basalt",(0,-.577,0),(width-.013,.706,2*half-.013))
    t.geometry("returning",[layer,base],at=((e+w)/2,0,z),receives=True)
    t.assemblies[-1]["finishes"] = {"plinth":"walk"}
