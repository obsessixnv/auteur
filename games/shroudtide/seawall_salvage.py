"""Boat breakers' gear and the wrack line along the upper tide."""
from math import cos, sin, tau, pi
from random import Random

from seawall_quays import SEA_BOARDS
from seawall_ships import sea_line, sea_chain, sea_torn
from seawall_wrack import sea_scraps, sea_coil, sea_kelp
from sitecraft import height


def sea_junk(m):
    """A smaller vessel jammed into the lee wall, with a snapped forestay."""
    dice=Random(9723)
    def skin(t,f,side):
        taper=1-.743*abs(t)**3
        return (side*(1.576+1.559*f)*taper+.311*f,
                -2.472+6.676*f+.674*abs(t)**2+side*.617,
                12.26*t+t*f)
    for side in (-1,1):
        for i in range(16):
            t=(i-7.5)/7.5
            top=dice.uniform(.843,1.254)
            m.bar(skin(t,.073,side),skin(t,top,side),.301,.367,'rib')
            if i==0:
                continue
            prev=(i-8.5)/7.5
            for j in range(10):
                if j>=7 and dice.random()<.33:
                    continue
                q=j/10
                corners=[skin(u,v,side) for u,v in
                         ((prev,q),(t,q),(t,q+.098),(prev,q+.098))]
                m.skin(corners,dice.choice(SEA_BOARDS),[(0,1),(0,0),(1,0),(1,1)],both=True)
                m.bar(corners[0],corners[1],.126,.102,'tar')
        for q in (.72,.98):
            line=[skin((i-6)/6,q,side) for i in range(13)]
            m.pipe(line,.17,'keel',sides=6)
    a=(.043,.061,-2.36)
    b=(1.824,17.73,2.847)
    m.pipe([a,b],[.435,.194],'spar',sides=9)
    for k in (.35,.39,.61,.787,.829,.931):
        x,y,z=(u+(v-u)*k for u,v in zip(a,b))
        m.drum((x,y,z),[(0,.487-.239*k),(.219,.476-.239*k)],9,'iron')
    fore=(-3.74,11.947,-.718)
    aft=(10.214,16.861,3.669)
    m.pipe([fore,(1.419,13.65,1.473),aft],[.089,.226,.081],'keel',sides=7)
    sea_line(m,fore,b,.104,.096)
    sea_line(m,aft,b,.114,.411)
    sea_line(m,fore,(-2.44,3.46,-6.59),.097,.613)
    sea_line(m,b,(.66,4.36,-11.33),.13,.53)
    for i in range(5):
        sea_line(m,(1.369,13.207,1.388),(2.488,5.136,7.36+i*.836),.071,.41)
    sea_torn(m,fore,(.781,13.41,.664),7.321,267,wind=1.644,coat='tar')
    sea_torn(m,(1.986,13.874,1.474),aft,10.368,538,wind=2.164,coat='hawser')
    sea_chain(m,(2.523,5.41,-5.636),(3.799,-.246,-5.872),.19,23)


def sea_tideworks(m):
    """A pair of heavy timber frames outside the quay, one racked by the sea."""
    for side in (-1,1):
        x=3.271*side
        m.bar((x+.317*side,-9,0),(x-.274*side,6.439,.236),.478,.543,'keel')
        m.bar((x,-4,-1.69),(x,4.183,.24),.354,.327,'spar')
        for h in (-.039,1.967,3.382,5.479):
            m.block((x-.194*side,h,.119),(.706,.243,.833),'iron')
        m.bar((x-.171*side,3.248,0),(.431*side,5.817,0),.237,.384,'stave')
        m.bar((x,-.4,0),(-x,-5.91,0),.331,.273,'strake')
        m.bar((x,2.906,-.311),(x,5.292,-4.336),.215,.347,'keel')
        sea_line(m,(x,5.94,.131),(x,5.299,-4.297),.143,.314)
        sea_chain(m,(x,5.323,-4.289),(x+.219,-1.531,-4.486),.076,27)
        m.ring((x+.22,-1.632,-4.479),.331,.451,.061,'iron',n=11,sides=5)
    m.bar((-3.917,5.369,0),(4.311,6.194,.062),.453,.547,'keel')
    m.bar((-3.47,2,.141),(3.412,2.486,.141),.149,.276,'spar')
    sea_torn(m,(-2.773,5.521,0),(1.682,5.971,.078),4.784,694,wind=.891)
    for i in range(4):
        sea_line(m,(-3.01,4.151+.206*i,.348),(3.11,4.245,.291),.061,1.217-.182*i)
    m.ring((1.721,3.98,.239),1.314,1.314,.117,'rib',n=23,sides=5)
    for i in range(5):
        a=tau*i/5
        m.bar((1.721,3.98,.239),(1.721+1.323*sin(a),3.98+1.323*cos(a),.24),.117,.106,'iron')


def sea_windlace(m):
    """The canvas was tied down by the western hoist after a storm."""
    a=(-13.677,6.187,.09)
    b=(-5.897,5.361,-.272)
    c=(-6.469,5.103,.561)
    m.bar((-6,4.176,-.27),(-6,5.573,-.272),.113,.119,'iron')
    m.bar((-6.501,4.155,.533),(-6.461,5.309,.557),.103,.101,'iron')
    sea_line(m,a,b,.141,.466)
    sea_line(m,a,c,.078,.561)
    sea_torn(m,(-13.546,6.133,.087),(-11.821,5.677,-.175),3.941,37,
             wind=.365,coat='tar',breadths=19)


def sea_stepsweep(m,width,length,slope,key):
    """Salt and shingle gather against the outside edge of each tread."""
    dice=Random(1703+key)
    for side in (-1,1):
        for k in range(round(9.31*length)):
            x=width*.5-.056-dice.uniform(.213,.937)*dice.random()**2
            z=dice.uniform(-.478,.478)*length
            if cos(z*.986+side)+sin(.729*z)>1.21:
                x-=dice.random()*.847
            h=slope*z+.011
            r=dice.uniform(.031,.153)
            thickness=dice.uniform(.219,.753)
            # Fractured, uneven crowns. The bottom is embedded in the step.
            heel=[]
            crown=[]
            angle=dice.uniform(.117,2.935)
            for i in range(5):
                a=angle+i*tau/5
                outer=1.135+.196*sin(i*3.13+angle)
                top=.661+.136*cos(i*4.29+angle)
                dx,dz=r*sin(a),r*cos(a)
                heel.append((x*side+outer*dx,h-.064+slope*dz,z+outer*dz))
                crown.append((x*side+top*dx,h+r*thickness+.007*cos(a*3),z+top*dz))
            m.between(heel,crown)
            m.close(crown)
        for i in range(round(length*.763)):
            z=(dice.random()-.5)*(length-1)
            x=(width*.5-dice.uniform(.112,.396))*side
            u=m.frame((x,slope*z+.026,z),dice.uniform(-.246,.31))
            u.block((0,0,0),(dice.uniform(.116,.377),.129,dice.uniform(.193,.472)),
                    taper=dice.uniform(.51,.91),shift=(.033,.071))


def sea_weeds(m,key):
    """Fronds and grit blown to one side of the capstan."""
    dice=Random(13538+key)
    sea_kelp(m,dice)
    for x,z in ((0,0),(-1.212,-.17),(.778,.418)):
        sea_scraps(m.frame((x,0,z),dice.uniform(-1.761,1.947)),dice,1.66,1.316,26,key%2==0)
    if key%2==0:
        sea_coil(m.frame((.831,0,.19),1.24),dice,.433,4)
        m.ring((.237,.044,.094),.267,.186,.033,'iron',n=14,sides=5,tilt=pi*.5)
    if key%3==1:
        sea_chain(m,(-1.151,.072,.054),(1.37,.061,.443),.014,15)


def sea_rubble(m,key):
    dice=Random(69117+key)
    for j in range(51):
        t=dice.uniform(-1,1)
        x=1.492*t+.239*sin(1.84*j)
        z=.537*sin(t*4.85)+dice.uniform(-.647,.617)
        h=dice.uniform(.023,.132)
        r=dice.uniform(.042,.189)
        m.drum((x,-.01,z),[(-.026,r),(.028,r*.952),(h,r*.62)],5,angle=.38*j)
    for j in range(12):
        x,z=dice.uniform(-.94,.97),dice.uniform(-.497,.733)
        m.frame((x,0,z),1.374*j).block((0,.042,0),(.267,.166,dice.uniform(.227,.681)),
                                         taper=.71,shift=(.026,.061))


def sea_fall(yard,layout):
    """Break every broad clean surface around the pier feet, far from the landing marks."""
    level=layout['level']
    for i,floor in enumerate(layout['floors']):
        if floor['style']!='steps':
            continue
        x=(floor['x0']+floor['x1'])*.5
        z=(floor['z0']+floor['z1'])*.5
        y=(floor['y0']+floor['y1'])*.5
        w=floor['x1']-floor['x0']
        d=floor['z1']-floor['z0']
        grade=(floor['y1']-floor['y0'])/d
        yard.set(level+'_sweep_'+str(i),'shale',(x,y,z),sea_stepsweep,w,d,grade,i)
    # The shoal is clean where a boat can come alongside. Debris occupies
    # the inside corners and the sides of each main stair.
    sets={
        'wreck': [(-7.641,-44.448),(-3.841,-55.27),(7.576,-48.727),(7.109,-59.969),
                  (-6.883,-60.987),(-6.14,-76.63),(6.818,-77.293),(7.15,-88.82),
                  (-6.712,-86.03),(-9.814,-120.91),(9.938,-124.877),(-1.468,-132.841),
                  (11.813,-131.673),(34.884,-134.478),(-7.872,-178.227),(6.119,-175.481)],
        'close': [(-19.271,-38.16),(-10.422,-31.215),(10.216,-35.89),(17.212,-23.741),
                  (-30.659,-61.883),(-37.447,-68.469),(-32.882,-88.246),(-31.643,-92.539),
                  (-9.771,-81.733),(-1.837,-72.516),(13.327,-79.717),(19.39,-96.297),
                  (21.073,-86.664),(38.721,-86.133),(34.496,-51.922),
                  (3.947,-137.134),(19.597,-135.437),(26.191,-130.779)],
        'dock': [(-12.944,-32.193),(11.271,-25.542),(18.763,-34.246),(-20.751,-78.391),
                 (-25.863,-72.023),(20.767,-78.688),(16.797,-80.118),
                 (18.147,-113.471),(-21.239,-110.686),(-11.341,-121.739),
                 (8.461,-119.087),(27.168,-127.474),(-8.447,-161.776),(8.731,-162.552)],
        'crown': [(-3.353,-4.847),(2.158,-16.861)]}
    for i,(x,z) in enumerate(sets[level]):
        y=height(layout,x,z)
        key=i%5
        turn=sin(21*i)*1.76
        yard.set('tangles_'+str(key),'wreck',(x,y,z),sea_weeds,key,yaw=turn)
        if i%2==0:
            yard.set('grit_'+str(key),'lime',(x+.732,y,z-.523),sea_rubble,key,yaw=turn-.817)


def sea_shelter(yard):
    yard.set('lost_foretop','wreck',(16.812,.2,-57.74),sea_junk,yaw=-.103)
    yard.set('lost_foretop','wreck',(-18.65,1.457,-89.677),sea_junk,yaw=.421)
    yard.set('salt_frame','wreck',(-13.734,5.812,-55.837),sea_tideworks,yaw=1.484)
    yard.set('salt_frame','wreck',(13.015,6.634,-85.328),sea_tideworks,yaw=-1.569)
    yard.set('salt_frame','wreck',(16.935,10,-119.136),sea_tideworks,yaw=-1.574)
    yard.set('wind_ties','wreck',(0,5.792,-56.07),sea_windlace)
