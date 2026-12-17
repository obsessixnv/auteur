"""Wave-cut quayside piers, pressure doors and the ribbed exit tunnels."""
from math import cos, pi, sin, tau

from seawall_catalogue import sea_batches
from seawall_needles import sea_arch, sea_halfarc, sea_pin
from seawall_ships import sea_cargo, sea_spilt
from sitecraft import height
from seawall_shapes import SeaJoin


SEA_OCTAGON = ((-.723,1),(.723,1),(1,.723),(1,-.723),
               (.723,-1),(-.723,-1),(-1,-.723),(-1,.723))


def sea_support(m,w,d,sections):
    for i,(y,scale) in enumerate(sections):
        current=[(.5*w*a*scale,y,.5*d*b*scale) for a,b in SEA_OCTAGON]
        if i:
            m.between(previous,current)
        else:
            m.close(current[::-1])
        previous=current
    m.close(previous)


def sea_column(m,w,d,h):
    """Octagonal pier with a heavy wave break, ashlar shaft and a tooth-cut cap."""
    foot=min(1.37,h*.246)
    cap=h-min(.853,h*.159)
    sea_support(m,w,d,[(-.162,.97),(.046,1),(.228,1),(.34,.959),
                        (foot*.83,.908),(foot*.93,.773),(foot*.964,.871),
                        (foot*1.04,.869),(foot*1.12,.695),(cap,.635),
                        (cap+.194,.798),(cap+.218,.907),(cap+.32,.913),
                        (h-.24,.841),(h-.216,.999),(h-.094,.999),(h,.923)])
    for i in range(4):
        side=m.frame((0,0,0),i*pi*.5)
        a,b=(w,d) if i%2==0 else (d,w)
        for sign in (-1,1):
            x=sign*a*.201
            side.block((x,foot*.47,b*.407),(a*.164,.94*foot,b*.184),taper=.68,
                       shift=(-sign*.027*a,-.048*b))
            low=foot*1.09
            side.block((x,(low+cap)*.5,b*.35),(.111*a,cap-low,.123*b),
                       taper=.722,shift=(-sign*.006*a,-.041*b))
            side.block((x,cap+.054,b*.336),(.105*a,.25,.147*b),taper=1.44)
            side.block((x,low,b*.354),(.13*a,.173,.172*b),taper=.892)
        spring=cap-.44*a
        sea_arch(side,(0,spring,.338*b),.131*a,.217*a,.053*a,.092*b,stones=4,seam=.016)
        if h>8:
            side.block((0,h*.57,.32*b),(.448*a,.228,.114*b),taper=1.29)
            side.block((0,h*.57+.162,.32*b),(.57*a,.094,.137*b))
        for j in (-1,0,1):
            side.block((.219*j*a,h-.271,.46*b),(.096*a,.223,.126*b),taper=1.108)


def sea_recess(m,w,d,h):
    foot=min(1.37,h*.246)
    cap=h-min(.853,h*.159)
    for i in range(4):
        side=m.frame((0,0,0),i*pi*.5)
        a,b=(w,d) if i%2==0 else (d,w)
        spring=cap-.44*a
        base=foot*1.147
        outer=b*.351
        side.block((0,(base+spring)*.5,.341*b),(.267*a,spring-base,.026*b),'hollow',
                   taper=.994,shift=(0,-.013*b))
        side.skin(((-a*.132,spring,.342*b),(a*.132,spring,.342*b),
                   (0,spring+.224*a,.342*b)),'hollow')
        side.bar((0,base,outer+.021),(0,spring-.026,outer-.023),.037,.048,'verdigris')
        side.ring((0,spring-.07*a,outer-.023),.078*a,.097*a,.022,'iron',n=10,sides=4)
        side.bar((-.203*a,base-.097,outer+.081),(.203*a,base-.097,outer+.081),.049,.057,'iron')
    for y,k in ((.4,.986),(cap+.096,.863)):
        for lo,hi in zip(SEA_OCTAGON,SEA_OCTAGON[1:]+SEA_OCTAGON[:1]):
            m.bar((lo[0]*w*k*.5,y,lo[1]*d*k*.5),(hi[0]*w*k*.5,y,hi[1]*d*k*.5),
                  .056,.074,'iron')


def sea_barriers(yard,layout):
    stone=[]
    metal=[]
    salvage=[]
    for i,wall in enumerate(layout['walls']):
        x=(wall['x0']+wall['x1'])*.5
        z=(wall['z0']+wall['z1'])*.5
        p=(x,height(layout,x,z),z)
        dims=(wall['x1']-wall['x0'],wall['z1']-wall['z0'],wall['h'])
        if wall['style']=='pier':
            stone.append((p,0,sea_column,dims))
            metal.append((p,0,sea_recess,dims))
        elif wall['style']=='cargo':
            salvage.append((p,0,sea_cargo,(*dims,i)))
        elif wall['style']=='mast':
            salvage.append((p,0,sea_spilt,dims))
        else:
            raise ValueError(f'Unknown fortress obstacle {wall}')
    level=layout['level']
    sea_batches(yard,level+'_supports','lime',stone,group=6,relief=.0061)
    sea_batches(yard,level+'_niches','wreck',metal,group=6)
    sea_batches(yard,level+'_salvage','wreck',salvage,group=5,relief=.0013)


class SeaPressureDoor(SeaJoin):
    """The approach opens into a broader court two metres in front of the door."""
    def point(self,x,y,z):
        if z>.923:
            z=.923+(z-.923)*.263
        return super().point(x,y,z)


def sea_gateway(m,r,mode):
    """Ribbed pressure chamber with deeply staggered columns and alternating wedges."""
    m=SeaPressureDoor(m.kind,m.cloth)
    rise=r*1.332
    for side in (-1,1):
        m.block(((r+2.142)*side,2.1,0),(3.621,9.43,5.575),taper=.939)
        m.block(((r+2.142)*side,6.77,0),(3.94,.37,5.852),taper=1.19)
        m.block(((r+2.142)*side,7.094,0),(4.533,.31,6.94),taper=.945)
        m.block(((r+2.671)*side,9.353,0),(3.312,4.257,4.798),taper=.832)
        for depth in (-1,1):
            for i in range(3):
                x=side*(r+.327+i*.43)
                z=depth*(1.233+i*.821)
                m.drum((x,0,z),[(-1,.383),(.148,.433),(.201,.388),(.787,.374),
                       (1.052,.286),(1.173,.315),(1.276,.292),(1.32,.216),
                       (5.316,.206),(5.457,.256),(5.511,.354),(5.676,.377)],8)
            x=(r+3.073)*side
            m.block((x,1.083,depth*3),(1.59,6.55,3.54),taper=.59,shift=(-.124*side,-.66*depth))
            m.block((x,4.64,depth*2.661),(1.082,.718,1.77),taper=.741)
            m.block((x,8.543,depth*2.368),(1.12,7.294,1.538),taper=.813)
            sea_pin(m,x,11.86,depth*2.368,1.285,4.86,.513)
            for k in (-1,1):
                sea_pin(m,x+k*.691,10.53,depth*2.15,.496,2.911,.212)
        for z in (-1.88,0,1.88):
            sea_pin(m,(r+1.699)*side,10.646,z,.918,3.228+1.373*sin(z+mode),.417)
    for i in range(4):
        edge=(.495,.342,.82,1.335)[i]
        inset=(.023,.473,.791,1.574)[i]
        sea_arch(m,(0,5.573,0),r+inset,rise+inset,edge,2.19+i*1.34,
                 stones=10,seam=.014)
    for depth in (-1,1):
        sea_arch(m,(0,5.631,depth*3.189),r+1.671,rise+1.681,.277,.373,
                 stones=10,seam=.021)
        sea_arch(m,(0,5.617,depth*3.227),r+2.436,rise+2.446,.358,.426,
                 stones=10,seam=.024)
    m.block((0,5.66+rise+1.67,0),(1.271,2.491,6.936),taper=.741)
    sea_pin(m,0,5.596+rise+2.34,0,.891,3.547,.273)


def sea_filigree(m,r):
    m=SeaPressureDoor(m.kind,m.cloth)
    rise=r*1.332
    # A stone channel hides the gate when it lifts. Allow 0.70 m for the
    # decorated slab plus clear running room in front and behind it.
    for depth in (-1,1):
        z=.86*depth
        mid=5.583+.437*rise
        for sign in (-1,1):
            for i in range(12):
                a,b=sea_halfarc(r+.051,rise+.048,i/12)
                c,d=sea_halfarc(r+.051,rise+.048,(i+1)/12)
                rim=((sign*a,5.487,z),(sign*a,5.573+b,z),
                     (sign*c,5.573+d,z),(sign*c,5.487,z))
                if sign==depth:
                    rim=rim[::-1]
                m.skin(rim,'hollow')
                if i%2==0:
                    m.bar((0,mid,z),(sign*a,5.573+b,z),.096,.18,'iron')
            m.bar((sign*r,5.813,z),(sign*r*.121,mid,z),.124,.142,'verdigris')
        for u in (.172,.296,.351):
            m.ring((0,mid,depth*.926),u*r,u*r,.082,'verdigris',n=24,sides=5)
        for i in range(8):
            a=i*tau/8
            x,y=.235*r*sin(a),mid+.235*r*cos(a)
            m.ring((x,y,depth*.919),.063*r,.063*r,.037,'brass',n=8,sides=4)
        m.block((0,5.587,depth*.593),(2*r+.117,.978,.294),'iron')
        m.bar((-r,5.147,depth*.754),(r,5.147,depth*.754),.183,.093,'verdigris')
        for side in (-1,1):
            x=side*(r+.062)
            m.block((x,2.567,.59*depth),(.827,5.711,.277),'iron')
            m.bar((x-.336*side,-.206,.752*depth),(x-.336*side,5.384,.752*depth),
                  .091,.088,'verdigris')
        for i in range(-10,11):
            m.drum((i*r*.095,5.184,.815*depth),[(0,.054),(.128,.057)],5,'iron')
    for sign in (-1,1):
        for depth in (-1,1):
            x=sign*(r+3.063)
            m.block((x,8.93,depth*3.037),(.62,2.768,.174),'hollow')
            m.bar((x,7.459,depth*3.131),(x,10.449,depth*3.131),.077,.137,'verdigris')
            m.ring((x,10.51,depth*3.069),.336,.572,.087,'iron',n=13,sides=5)
            for dx in (-.337,.337):
                m.bar((x+dx,7.513,depth*3.062),(x+dx,10.461,depth*3.062),.121,.164,'iron')
            for i in range(3):
                x=sign*(r+.327+i*.43)
                z=depth*(1.233+i*.821)
                for y in (1.281,4.766,5.247):
                    m.drum((x,y,z),[(0,.249),(.094,.246)],8,'iron',lids=False)
            x=sign*(r+3.129)
            m.ring((x,3.201,depth*3.912),.327,.415,.088,'iron',n=12,sides=6)
            m.bar((x,3.6,depth*3.923),(x,3.895,depth*3.12),.191,.278,'iron')
    for depth in (-1,1):
        z=3.295*depth
        sea_arch(m,(0,5.615,z),r+2.023,rise+2.03,.256,.14,'verdigris',stones=10,seam=.038)
        m.ring((0,rise+7.396,3.489*depth),.431,.727,.092,'verdigris',n=16,sides=5)
        m.drum((0,rise+7.267,3.493*depth),[(0,.209),(.361,.189)],8,'iron')


def sea_passage(m,span):
    """The last passage narrows beyond the playable threshold."""
    for side in (-1,1):
        m.block((side*(span+2.44),1.6,-7.42),(4.7,15.2,15.5),taper=.991)
        for i in range(5):
            z=-3.02*i
            x=side*(span+.09)
            m.drum((x,0,z),[(-.052,.457),(.118,.483),(.603,.414),(.873,.296),
                    (6.368,.277),(6.613,.446),(6.76,.513)],8)
    for i in range(5):
        sea_arch(m,(0,6.63,-3.02*i),span-.261,span*1.14,.49,1.188,stones=7)
    sea_arch(m,(0,6.83,-7.11),span+.1,span*1.14+.256,2.7,15.3)
    m.block((0,-.403,-7.655),(2*span+.3,.794,15.31))
    m.block((0,7.249,-15.96),(2*span+1,17.42,1.237))


def sea_gates(yard,layout):
    for gate in layout['gates']:
        x,z=gate['x'],gate['z']
        p=(x,height(layout,x,z),z)
        r=gate['w']*.5+.393
        variant=str(round(100*r))
        yard.set('pressure_'+variant,'lime',p,sea_gateway,r,gate['key'],relief=.0052)
        yard.set('locks_'+variant,'wreck',p,sea_filigree,r)
    if layout['level']!='crown':
        x,z=layout['exit']
        y=height(layout,x,z)
        yard.set('passage','lime',(x,y,z-4),sea_passage,5.41,relief=.004)
