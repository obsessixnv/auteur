"""The upper cistern. Open to the weather above the counting houses."""
from math import cos, sin, tau, pi

from seawall_catalogue import sea_batches
from seawall_coast import sea_banks,sea_terrace
from seawall_needles import sea_arch, sea_fork, sea_iris, sea_pin, sea_turret
from seawall_ships import sea_chain, sea_line, sea_wreck, sea_spilt
from seawall_lamps import sea_portlights
from seawall_wrack import sea_debris
from seawall_quays import sea_floors
from shoal import wreck


def sea_pump(m,broken):
    """The channel for a huge plunger is built into the rear of each buttress."""
    h=6.9 if broken else 12.6
    m.drum((0,0,0),[(-26,1.914),(-4.3,1.76),(-1.06,1.481),(.04,1.516),(.389,1.261),
           (1,.983),(1.151,1.23),(1.463,1.168),(1.668,1.012),(h-.848,.829),
           (h-.713,1.171),(h-.247,1.286),(h-.118,1.476),(h,1.421)],10)
    m.block((0,-8.768,1.571),(2.581,26.496,5.379),taper=.441,shift=(0,-1.088))
    for sign in (-1,1):
        m.block((sign*.678,h*.494,-.661),(.441,h-.411,.64),taper=.667)
        m.block((sign*.615,h-.773,-.647),(.44,.843,.644),taper=1.331)
        if not broken:
            sea_pin(m,sign*.714,h-.166,-.539,.528,4.089+.77*sign,.168)
    if not broken:
        sea_pin(m,0,h-.134,.273,1.378,7.159,.963)
    else:
        m.block((.317,h+.179,0),(.794,.517,.637),taper=.457,shift=(.1,.24))


def sea_linkage(m,broken):
    h=6.9 if broken else 12.6
    for sign in (-1,1):
        x=sign*.687
        m.pipe([(x,-4,-1.036),(x,.519,-1.036),(x,1.41,-.958),(x,h-.347,-.889)],
               [.202,.201,.147,.13],'verdigris',sides=6)
        for t in (1.51,2.214,h-.932):
            m.drum((x,t,-.969),[(0,.209),(.167,.209)],7,'iron',lids=False)
    m.ring((0,2.682,-.933),.517,.599,.107,'verdigris',n=16,sides=5)
    m.ring((0,2.682,-.941),.321,.408,.072,'iron',n=12,sides=5)
    m.pipe([(0,h-.1,-.963),(0,3.376,-.963),(0,3.161,-.963)],[.156,.128,.211],
           'iron',sides=6)
    if not broken:
        sea_chain(m,(1.276,12.631,.114),(.938,5.69,.258),.284,23)


def sea_between(m):
    """A rib of the round cloister outside the playable disk."""
    sea_arch(m,(0,0,0),3.29,5.85,.851,2.17,stones=8,seam=.016)
    for sign in (-1,1):
        sea_arch(m,(0,0,sign*1.07),3.324,5.91,.382,.457,stones=8,seam=.018)
        sea_pin(m,sign*3.812,1.37,0,.634,5.51,.116)
    sea_pin(m,0,6.412,0,.757,3.849,.324)
    m.block((0,6.001,0),(.798,1.462,2.849),taper=.83)


def sea_braid(m):
    """Two low retaining chains let the cistern breathe."""
    for side in (-1,1):
        x=3.765*side
        m.drum((x,0,0),[(-.41,.148),(.111,.193),(.853,.154),(.969,.217),(1.039,.176)],7,'iron')
    sea_chain(m,(-3.728,.843,0),(3.728,.843,0),.526,32)
    sea_line(m,(-3.731,.569,.1),(3.731,.569,.1),.093,.439,'verdigris')


def sea_throat(m):
    """One pressure mouth below the false horizon of the arena."""
    m.block((0,-6,0),(7.98,11.947,.786))
    m.block((0,.027,0),(8.094,.267,1.037),taper=.961)
    sea_arch(m,(0,-5.631,-.412),2.625,4.122,.971,1.08,stones=6)
    for sign in (-1,1):
        m.block((sign*3.329,-5.786,-.563),(1.224,11.172,1.267),taper=.881)


def sea_release(m):
    """The two sides carry the weight. The open centre frames the northern gate."""
    sea_arch(m,(0,0,0),7.183,8.819,1.176,2.833,stones=11,seam=.016)
    for side in (-1,1):
        sea_arch(m,(0,.037,side*1.433),7.136,8.863,.437,.497,stones=11,seam=.026)
        m.bar((side*7.489,1.166,0),(side*6.169,5.673,0),.613,.963)
    m.block((0,9.693,0),(1.072,2.611,3.588),taper=.831)


def sea_lookback(yard):
    """The wreck lies below the western lip. Match the actual hull, yard and crane."""
    x,z=-39,.25
    sea_wreck(yard,x,z)
    sea_portlights(yard,x,z,approach=True)
    sea_debris(yard,x,z)
    yard.set('return_mast','wreck',(x-3,4,z-9),sea_spilt,1.2,1.3,4)
    sea_floors(yard,wreck(),limit=3,offset=(x,z))


def sea_crown(yard):
    sea_lookback(yard)
    # The actual fork and hollow ring seen from the first beach loom over the
    # last discharge channel. The lower ring of piers is the playable chamber.
    yard.set('fork','lime',(0,11,-89),sea_fork,relief=.004)
    yard.set('iris','wreck',(0,11,-89),sea_iris)
    sea_terrace(yard,(-19,7,-93),-.814)
    sea_terrace(yard,(19,7,-93),.676)
    sea_banks(yard,[
        (0,-5,-112,0,.771),(39,-4,-81,0,.763),(-57,-9,-88,0,.168),
        (16,-6,-16,1,.495),(41,-11,11,0,1.11)])
    sea_banks(yard,[
        (-92,-8,-58,1,-1.338),(-113,-7,-43,0,.451),(-33,-7,44,2,.084),
        (-58,-8,89,4,.637),(40,-4,103,4,.136),
        (114,-19,-9,4,-.54),(-102,-16,-188,4,.459),
        (-94,-11,-7,0,.49),(-127,-8,-24,0,.738),(-126,-12,9,0,-.875),
        (-153,-22,27,4,.373),(-149,-14,49,0,-.37),(-143,-8,85,0,1.386),
        (-148,-14,123,4,.437),(-119,-9,151,0,-1.45),(-93,-10,119,1,.846),
        (-76,-11,94,0,.91),(-61,-6,32,1,.084),(-48,-4,26,2,1.051),
        (-53,-4.68,13,3,.747),(-78,-6.27,8,2,.699),(-51,-6,-16,3,.618)],outer=True)
    for p,k,a in (((-39,6,-76),3,.14),((34,6,-71),2,.583),((28,2,-13),0,-.477),
                  ((44,3,13),2,.666),((-103,2,-43),2,.077)):
        sea_turret(yard,p,k,a)
    yard.set('north_return','lime',(0,40.453,-77.191),sea_release)
    piers=[]
    mouths=[]
    for i in range(18):
        a=tau*i/18
        mid=tau*(i+.5)/18
        r=22.551
        if i not in (0,9,15,16):
            p=(r*sin(a),30,-56+r*cos(a))
            short=i in (1,3,6,11,13,17)
            piers.append((p,a,sea_pump,(short,)))
            yard.set('upper_lock_'+str(int(short)),'wreck',p,sea_linkage,short,yaw=a)
        if i not in (0,17):
            t=r*cos(pi/18)
            x,z=t*sin(mid),-56+t*cos(mid)
            mouths.append(((x,29.604,z),mid,sea_throat,()))
            if i in (4,7,12):
                yard.set('round_walk','lime',(x,40.421,z),sea_between,yaw=mid)
            if i in (2,5,6,10,14):
                yard.set('retaining','wreck',(x,30.08,z),sea_braid,yaw=mid)
    # Keep the mouths and pillars close in angle for frustum culling.
    for side in (-1,1):
        half='east' if side>0 else 'west'
        def select(parts):
            return [item for item in parts if (item[0][0]>0)==(side>0)]
        sea_batches(yard,'mouth_'+half,'lime',select(mouths),group=4)
        sea_batches(yard,'plungers_'+half,'lime',select(piers),group=4,relief=.004)
