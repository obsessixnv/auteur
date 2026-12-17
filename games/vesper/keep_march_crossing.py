"""The broken transepts on either side of the processional bridge."""
from math import cos,pi,sin,tau
from random import Random

from keep_mesh import fleche,lancet,pointed
from keep_march_stone import Ashlar
from keep_march_patina import Patina
from keep_march_vigils import halo,cloth
from keep_march_ranges import vault,window,gable
from keep_march_foundry import gallery
from keep_march_clock import quatrefoil,chime


def transept(keep,group):
    x,y,z,yaw=group
    side=-1 if x<0 else 1
    intact=side==1
    wing='march_choir_'+('east' if intact else 'west')
    def part(label,h,as_stone,draw,spin=0,glow=0):
        def model():
            m=Ashlar() if as_stone else Patina()
            with m.at(0,0,0,-spin):
                with m.at(-side*1.944,0,1.748):
                    draw(m,intact)
            return m
        keep._emit(group,(0,h,0),wing+'_'+label,model,spin,glow)
    part('undercroft',0,True,bones)
    part('shrine',0,False,chantry,glow=.588)
    part('bay',19.8,True,drum)
    part('loft',19.8,False,loft,glow=.649)
    part('clerestory',27.2,True,altar)
    part('capital',27.2,False,reaches,pi/4,.532)
    part('peak',34.6,False,roof,glow=.558)


def bones(m,intact):
    vault(m,0,0,10.681,-24.056,-1.621,6.182,8.074)
    m.box((0,12.997,0),(10.682,13.631,8.074))
    for sign in (-1,1):
        m.box((sign*4.841,-1.299,.181),(1.707,40.615,10.254))
        m.box((sign*4.816,1.99,.284),(2.191,.481,10.631))
        for end in (-1,1):
            m.box((sign*2.844,13.126,end*4.071),(.956,13.101,1.473))
            m.box((sign*2.822,14.017,end*4.136),(1.144,.551,1.586))
    for y in (6.256,8.741,16.381,19.431):
        m.box((0,y,.091),(11.786,.394,9.091))
    # A retaining wall seals off the undercroft opposite the roadway.
    with m.at(0,0,0,pi/2):
        vault(m,0,0,8.751,-28.511,-5.631,4.914,9.676)
        m.box((0,5.598,0),(8.751,1.4,9.676))
    for sign in (-1,1):
        with m.at(0,0,0,sign*pi/2):
            m.box((0,16.501,5.322),(3.998,6.453,2.214))
            for s in (-1,1):
                m.span((s*1.734,10.693,5.329),(s*1.566,13.662,6.276),.682,.671)


def chantry(m,intact):
    for sign in (-1,1):
        with m.at(0,0,0,pi if sign<0 else 0):
            m.arch(0,-11.541,4.51,-1.621,6.182,
                [(0,3.713,'shadow'),(.127,4.357,'stone'),(.214,4.441,'ivory'),
                (.462,4.456,'stone'),(.725,4.131,'moss')],8)
            for x in (-1.213,0,1.213):
                window(m,x,9.657,4.039,.475,5.77,
                       'red' if x==0 else 'amber' if intact else 'black',1)
                m.box((x,12.174,4.313),(1.024,.126,.137),'iron')
            for s in (-1,1):
                x=s*2.82
                for y in (6.997,8.759,14.422,16.533,19.144):
                    m.box((x,y,4.697),(1.291,.209,.833),'stone')
                m.pipe((x,.437,4.969),(x,19.697,4.969),.107,'copper',6)
                for i in range(8):
                    y=3.478+i*2.159
                    m.pipe((x,y,4.969),(x,y+.136,4.969),.144,'lead',6)
                m.box((s*4.834,7.435,5.291),(1.938,.311,.684),'ivory')
                m.box((s*4.834,16.51,5.291),(1.844,.225,.553),'lead')
                window(m,s*4.849,8.576,5.314,.381,6.171,'black',0)
            for j in range(9):
                x=(j-4)*1.229
                m.span((x,18.112,4.131),(x,19.442,4.788),.274,.388,'shadow')
        with m.at(0,0,0,sign*pi/2):
            m.box((0,13.414,6.173),(4.516,.371,.884),'stone')
            m.box((0,13.592,6.323),(4.673,.168,.961),'ivory')
            for j in (-1,0,1):
                pane='black' if j==1 else 'red' if intact else 'moon'
                window(m,j*1.293,14.22,6.435,.481,4.506,pane,1)
                m.box((j*1.293,16.167,6.666),(.954,.101,.136),'iron')
            for s in (-1,1):
                m.lathe(2.033*s,6.119,[(12.978,.293,'moss'),(13.933,.291,'ivory'),
                        (14.163,.223,'stone'),(18.943,.218,'stone'),(19.768,.496,'shadow')])
                m.lathe(2.132*s,5.793,[(9.577,.238,'moss'),(9.926,.277,'stone'),
                        (12.492,.264,'shadow'),(13.38,.396,'stone')])
                window(m,s*2.658,7.498,5.353,.349,3.551,'black',0)
            window(m,0,7.229,5.353,1.143,4.831,'black' if sign<0 else 'moon',2)
            for y in (8.434,10.129,12.596):
                m.box((0,y,5.512),(3.031,.163,.327),'iron')
            if not intact and sign>0:
                gallery(m,0,12.929,6.248,3)
    for y in (6.582,16.714,19.696):
        m.box((0,y,.044),(11.991,.142,9.419),'ivory')


def drum(m,intact):
    for sign in (-1,1):
        with m.at(0,0,0,sign*pi/2):
            vault(m,0,3.768,8.993,.063,1.693,6.493,1.303)
            m.box((0,6.945,3.791),(9.281,.926,1.356))
            if sign>0:m.box((0,.112,0),(9.894,.614,10.174))
        for end in (-1,1):
            m.box((sign*4.669,3.777,end*4.263),(1.728,7.884,1.825))
            m.box((sign*4.667,6.833,end*4.289),(2.098,.494,2.156))
    m.box((0,7.034,0),(10.471,.688,9.571))


def loft(m,intact):
    for side in (-1,1):
        with m.at(0,0,0,side*pi/2):
            m.arch(0,.162,3.669,1.694,6.491,[(0,4.341,'shadow'),
                 (.086,4.531,'ivory'),(.253,4.629,'stone'),(.511,4.357,'moss')],8)
            for x in (-3.862,3.862):
                m.lathe(x,4.826,[(.157,.403,'moss'),(.746,.419,'stone'),
                    (1.721,.381,'stone'),(1.944,.487,'ivory'),(4.968,.315,'stone'),
                    (5.389,.471,'ivory'),(6.991,.411,'shadow')])
        with m.at(0,0,0,pi if side<0 else 0):
            for i in (-1,0,1):
                x=i*2.501
                m.arch(x,.306,1.054,4.362,6.27,[(0,3.289,'shadow'),
                       (.017,4.346,'stone'),(.131,4.491,'ivory'),
                       (.267,4.411,'stone'),(.296,3.269,'shadow')],6)
                m.box((x,6.396,3.891),(2.512,.837,1.266),'stone')
                if intact:
                    m.pane(x,3.372,.433,1.047,4.346,6.281,
                           'red' if i==0 else 'black',6)
                    for y in (1.821,3.401):
                        m.box((x,y,3.719),(2.31,.114,.312),'iron')
                else:
                    for s in (-1,1):
                        m.pipe((x+.943*s,1.927,3.531),(x+.219*s,1.131,3.547),.083,'wood',6)
            m.box((0,.491,4.141),(9.907,.327,1.348),'ivory')
            m.box((0,1.44,4.388),(9.311,.123,.336),'stone')
            for j in range(17):
                x=(j-8)*.527
                if not intact and j in (5,6,7):continue
                m.box((x,1.013,4.371),(.167,.979,.174),'stone')
    if not intact:
        chime(m,False)
    else:
        for i in range(8):
            with m.at(0,0,0,tau*i/8):
                m.lathe(0,1.724,[(.609,.231,'stone'),(.73,.251,'gold'),
                    (4.031,.199,'amber'),(4.257,.346,'lead'),(5.537,.084,'gold')],7)


def altar(m,intact):
    m.box((0,.312,0),(10.671,.811,9.892))
    if intact:
        m.lathe(0,0,[(.687,4.289,''),(6.691,4.127,''),(7.488,4.612,'')])
        for i in range(8):
            with m.at(0,0,0,tau*(i+.5)/8):
                m.box((0,3.745,4.213),(.517,6.391,.613))
    for x in (-4.615,4.615):
        for z in (-4.117,4.117):
            h=6.911 if intact else 4.141+1.504*sin(x+z)
            m.box((x,h*.5,z),(1.341,h,1.436))
            m.box((x,h-.311,z),(1.619,.368,1.661))
    if not intact:
        m.box((0,2.011,-4.223),(10.221,3.645,1.466))
        for s in (-1,1):
            m.box((4.563*s,1.298,0),(1.277,2.342,8.962))


def reaches(m,intact):
    m.box((0,.618,0),(10.713,.163,10.033),'stone')
    if intact:
        for i in range(8):
            with m.at(0,0,0,tau*i/8):
                window(m,0,1.492,3.943,.97,4.613,'amber' if i%3==0 else 'black',2)
        for y in (1.066,6.167,7.117):
            m.lathe(0,0,[(y,4.231,'shadow'),(y+.114,4.56,'stone'),
                (y+.333,4.612,'ivory'),(y+.393,4.254,'shadow')],caps=False)
    for x in (-4.615,4.615):
        for z in (-4.117,4.117):
            h=6.911 if intact else 4.141+1.504*sin(x+z)
            if intact or x+z<0:
                fleche(m,x,h-.265,z,1.251,7.44 if intact else 4.92)
            else:
                m.box((x,h+.044,z),(.729,.548,1.079),'moss')
                m.span((x-.312,h+.064,z),(x-.562,h+.931,z+.373),.086,.072,'iron')
    if not intact:
        # A short run of the arcade survived the fire.
        m.arch(-2.427,.588,1.961,3.442,6.381,[(0,-4.973,'shadow'),
             (0,-3.617,'moss'),(.296,-3.511,'ivory'),(.66,-3.712,'stone'),
             (.66,-4.996,'shadow')],8)
        m.box((0,2.536,-4.211),(1.061,4.906,1.224),'stone')
        for s in (-1,1):
            for i in range(8):
                z=(i-3.5)*1.117
                h=2.676+sin(7.138*z+s)
                m.box((4.624*s,h,z),(1.114,.611,1.131),'shadow' if i%3 else 'stone')
                m.box((4.624*s,h+.353,z),(.761,.194,.628),'moss')


def roof(m,intact):
    if intact:
        m.lathe(0,0,[(-.246,4.746,'stone'),(.231,4.874,'ivory'),(.573,4.586,'lead'),
            (1.664,3.946,'slate'),(3.683,2.736,'slate'),(3.827,2.857,'gold'),
            (4.033,2.731,'lead'),(6.328,1.31,'slate'),(6.501,1.574,'copper'),
            (8.932,1.269,'stone'),(9.167,1.542,'ivory')])
        for i in range(8):
            with m.at(0,0,0,tau*i/8):
                window(m,0,6.782,1.369,.273,1.721,'amber' if i%2 else 'red',0)
                m.span((0,.514,4.319),(0,6.407,1.204),.116,.104,'copper')
        fleche(m,0,8.982,0,2.01,8.231,'slate',8)
    else:
        # The roof collapsed onto the terrace. Blackened rafters still reach
        # for the missing ridge and an old hoisting chain hangs in the weather.
        rng=Random(8924)
        for i in range(9):
            x=-4.178+i*1.035
            h=rng.uniform(-2.23,2.661)
            m.span((x,-5.743,-4.213),(x-.512,h,-2.163),.163,.321,'wood')
            if i%3:
                m.span((x,-6.823,.771),(x+.452,-3.217,4.711),.312,.219,'wood')
            m.box((x,-6.531,.077),(.727,.697,2.168),'moss')
        m.span((-4.613,-2.071,-3.061),(-2.398,1.317,-3.126),.257,.295,'wood')
        m.span((-4.493,-.624,-3.173),(2.931,.891,-3.223),.164,.214,'wood')
        m.pipe((2.26,.842,-3.262),(2.319,-4.668,-2.939),.047,'iron',6)
        halo(m,2.324,-4.929,-2.924,.381,'copper')
    return m


def sanctuary(keep,group):
    x,y,z,yaw=group
    side=-1 if x<0 else 1
    name='march_'+('first' if side<0 else 'last')
    for label,draw,as_stone,h,glow in (('vault',ambulatory,True,0,0),
                                      ('screen',screen,False,0,.573),
                                      ('attic',attic,False,19.8,.446)):
        def model():
            m=Ashlar() if as_stone else Patina()
            with m.at(side*16,-2-y-h,6.412):
                draw(m,side)
            return m
        keep._emit(group,(0,h,0),name+'_'+label,model,glow=glow)


def ambulatory(m,side):
    vault(m,0,0,10.431,-28.413,-6.812,-2.163,7.711)
    m.box((0,-1.244,0),(10.631,1.976,7.712))
    m.box((0,-.169,-.374),(10.882,.412,9.212))
    # The stone approach broke off short of the bell a long time ago.
    for j in range(7):
        x=(j-3)*.959
        length=2.604+.821*sin(47.17*j+side)
        m.box((x,-.317,4.059+length*.5),(.952,.614,length))
    vault(m,0,1.72,10.431,-.328,5.435,12.531,4.271)
    m.box((0,13.118,1.716),(10.631,1.198,4.261))
    m.box((0,7.228,-3.491),(10.627,15.419,1.564))
    for sign in (-1,1):
        m.box((8.187*sign,-7.819,-.336),(6.073,38.126,6.416))
        m.box((5.211*sign,6.614,3.717),(1.667,15.164,2.846))
        m.box((5.211*sign,2.31,4.239),(2.293,6.68,3.261))
        m.box((5.211*sign,5.669,4.236),(2.501,.524,3.589))
        m.box((10.841*sign,-5.911,3.124),(1.596,36.788,2.076))
        for y in (1.052,7.926,10.941):
            m.box((8.176*sign,y,2.857),(6.664,.266,1.051))
        m.box((5.211*sign,13.866,3.667),(2.023,.599,3.031))
        m.box((7.728*sign,11.311,-.415),(7.27,.557,7.637))
    # A slate gable over the central opening.
    for z,o in ((3.845,1),(-4.297,-1)):
        m.face([(-5.628,13.672,z),(5.628,13.672,z),(0,19.381,z)][::o])


def screen(m,side):
    m.arch(0,-.26,4.386,5.435,12.531,[(0,-.443,'shadow'),(0,3.781,'moss'),
        (.16,4.118,'ivory'),(.258,4.287,'stone'),(.368,4.297,'shadow'),
        (.412,4.429,'stone'),(.599,4.464,'ivory'),(.711,3.716,'moss')],7)
    for s in (-1,1):
        x=5.211*s
        m.box((x,5.897,4.232),(2.621,.188,3.721),'ivory')
        for d in (-1,1):
            m.lathe(x+d*.569,5.093,[(5.93,.357,'shadow'),(6.221,.365,'ivory'),
                (6.457,.271,'stone'),(12.866,.197,'stone'),
                (13.213,.412,'ivory'),(13.661,.372,'shadow')])
        m.box((x,13.079,4.171),(1.696,.437,2.862),'stone')
        m.box((x,13.343,4.174),(1.919,.139,3.058),'ivory')
        m.box((x,.39,5.781),(2.464,.531,.443),'shadow')
        m.box((x,.732,5.781),(2.599,.181,.513),'stone')
        window(m,x,1.443,5.871,.666,3.511,'black',2)
        window(m,x,6.666,5.146,.391,4.454,'amber' if s==side else 'black',1)
        for j in range(3):
            u=s*(6.811+j*1.371)
            window(m,u,2.318,2.882,.504,4.68,'red' if j==1 else 'black',1)
            window(m,u,8.648,2.883,.314,1.718,'amber' if j%2 else 'black',0)
            m.box((u,1.691,2.997),(1.348,.321,.416),'moss')
        for y in (1.319,7.747,11.243):
            m.box((s*8.116,y,3.229),(6.816,.219,.612),'stone')
            m.box((s*8.116,y+.15,3.232),(6.931,.114,.683),'ivory')
        x=s*10.812
        for y in (1.119,8.028,11.764):
            m.box((x,y,3.689),(1.821,.374,1.636),'stone')
        m.pipe((x,.536,4.348),(x,11.613,4.348),.128,'copper',6)
        for j in range(4):
            h=j*2.813+1.516
            m.pipe((x,h,4.348),(x,h+.141,4.348),.15,'lead',6)
        # Embroidered veils part before dark stained lights.
        for j in range(3):
            x=s*(.638+j*1.327)
            lancet(m,x,-2.694,.438,.487,6.821,
                   'black' if j==2 else 'red' if side<0 else 'amber',True)
            for i in range(5):
                m.box((x,1.476+i*1.008,-2.578),(.961,.077,.102),'iron')
        m.pipe((0,10.137,1.926),(s*4.226,10.137,1.926),.091,'lead',6)
        fallen=side<0 and s>0
        def panel(u,t):
            taper=.468 if fallen else 1.
            drag=1.782*t*t if fallen else .126*sin(u*22)
            return (s*(.154+u*3.574+t*2.741*(1-u)+.177*t*sin(u*9)),
                    10.11-t*8.712*taper+.371*sin(u*pi)-drag+
                    t**5*(.226*sin(u*35)+.169*sin(u*17)),
                    1.938+.166*sin(u*24.616+t*2.441)+1.219*t*t)
        tears={(2,11),(3,12),(8,13)}
        if fallen:
            tears.update((i,j) for i in range(18) for j in range(5,14)
                         if i in (3,7,9,10,12,16) and j>6+(i*3)%5 or j>=12 and i<8)
        cloth(m,panel,19,14,holes=tears)
        for i in range(6):
            x=s*(.521+i*.588)
            m.pipe((x,10.437,1.942),(x,10.071,1.936),.046,'copper',6)
            m.disk(x,10.061,2.119,.061,'gold',7)
        for j in range(4):
            x=s*(1.212+.631*j)
            y=.37+.046*cos(j)
            m.lathe(x,4.617,[(0,.223,'moss'),(y,.217,'stone'),(y+.127,.163,'gold'),
                  (y+.538,.136,'ember' if j%2 else 'black'),(y+.611,.177,'copper'),
                  (y+.916,.041,'lead')],6)
    # The iron tracery on the wall behind, seen through the parted curtain.
    quatrefoil(m,0,8.838,-2.507,1.721,'red' if side>0 else 'amber')
    for j in range(3):
        m.box((0,.091+j*.173,-1.371-.113*j),(7.841-j*.33,.19,2.799-j*.325),'stone')


def attic(m,side):
    for s in (-1,1):
        with m.at(0,0,0,0 if s>0 else pi):
            m.face([(5.756,13.661,4.127),(5.756,13.661,-4.619),(0,19.539,-4.619),
                    (0,19.539,4.127)],'slate')
        m.span((s*5.673,13.669,3.974),(0,19.542,3.974),.397,.681,'stone')
        m.span((s*5.538,14.078,4.213),(0,19.726,4.213),.142,.218,'ivory')
        for j in range(6):
            x=s*(j+.478)*.841
            y=19.571-abs(x)
            m.lathe(x,4.074,[(y-.013,.203,'stone'),(y+.472,.153,'ivory'),
                (y+.678,.017,'gold')],5)
        fleche(m,s*5.186,14.026,3.861,1.227,8.629,'stone',7)
        fleche(m,s*10.817,12.212,3.41,1.497,7.287,'slate',8)
        m.span((s*5.473,14.673,3.811),(s*10.796,10.66,3.569),.207,.363,'stone')
        with m.at(8.168*s,11.481,-.31):
            gable(m,3.646,3.859,4.776,0)
    halo(m,0,15.647,3.971,1.749,'stone',24)
    quatrefoil(m,0,15.647,4.013,1.444,'black' if side<0 else 'red')
    fleche(m,0,19.261,4.071,.721,5.349,'copper',7)
