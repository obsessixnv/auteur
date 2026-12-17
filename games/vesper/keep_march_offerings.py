"""Memorial wall, flower sellers and a discarded plague mask on the slope."""
from math import cos, pi, sin, tau
from random import Random

from keep_march_biers import taper
from keep_march_posies import bouquet, leaf
from keep_march_wake import bed, line, swallowtail


def flower(m,x,y,z,r,phase,tone):
    """Press a paper rose open towards the players on the bridge."""
    for k in range(6):
        a=k*tau/6+phase
        def p(u,v,h):
            return x+r*(u*cos(a)-v*sin(a)),y+r*(u*sin(a)+v*cos(a)),z+r*h
        root=p(0,0,0)
        left=p(.616,-.317,.124)
        lip=p(1.02,.024,.291+.212*sin(3*a+phase))
        right=p(.748,.416,.439)
        ridge=p(.563,0,.132)
        points=[root,left,lip,right]
        uv=[(.5,1),(0,.224),(.5,0),(1,.273)]
        for j in range(4):
            q=[points[j-1],points[j],ridge]
            m.face(q,tone,uvs=(uv[j-1],uv[j],(.42,.581)))
    m.pipe((x,y,z-.19*r),(x,y,z+.443*r),r*.212,'straw',5,tip=r*.154)


def garland(m,path,count,seed):
    """Asymmetric tangles of rosemary held to a thicker braid."""
    rng=Random(311+seed)
    m.cable(path,.047,'leaf',count,5)
    for i in range(count):
        u=(i+rng.random()*.37)/count
        x,y,z=path(u)
        for k in (-1,1):
            t=rng.uniform(-.91,.73)+2.21*i+.931*k
            tip=x+.261*cos(t),y+.243*sin(t),z+.098
            leaf(m,(x,y,z),tip,rng.uniform(.041,.078))
        r=rng.uniform(.086,.186)
        a,b=x+.052*cos(17*u),y+.069*sin(38*u)
        m.pipe((x,y,z),(a,b,z+.114),.022,'leaf',4)
        flower(m,a,b,z+.096,r,u*28,('petal','mallow','petal','straw','petal')[i%5])


def list_of_names(m,x,y,z,w,phase,tear=None):
    def surface(u,v):
        q=w*(u-.5)
        edge=0 if tear is None else (.028+.116*abs(sin(tear+25*u)))*v**5
        r=w*1.41*(.5-v+edge)
        lift=.029*v**3*(1+.748*sin(6*u+phase))+.013*sin(13*u+phase)*v
        return x+q*cos(phase)-r*sin(phase),y+q*sin(phase)+r*cos(phase),z+lift
    holes={(0,3)} if tear==1 else {(3,3)} if tear in (6,9) else set()
    m.billow(surface,4,4,'ledger',holes=holes,back=False)
    if tear in (2,4,8):
        def strip(u,v):
            a,b,c=surface(.631+.231*u,.074+v*.977)
            return a,b,c+.019+.031*sin(4*v)
        m.billow(strip,2,4,'wine' if tear==4 else 'ivory')
        x0,y0,z0=strip(.521,.062)
        m.pipe((x0,y0,z-.226),(x0,y0,z0+.027),w*.071,'gold',6)
        a,b,c=strip(.428,.342)
        m.pipe((a,b,c-.043),(a,b,c+.027),w*.125,'wine',7)
    for u in (.192,.8):
        a,b,c=surface(u,.07)
        m.pipe((a,b,c-.197),(a,b,c+.019),.016,'gold',5)


def stand(m):
    """A slatted civic register above the stone walk. New sheets cover the old."""
    rng=Random(8071)
    # Fix the wall to the gallery. The camera can swing through the open
    # air just behind the bridge grille during a fight.
    with m.at(-11.116,-3.126,137.631,.38):
        m.box((0,-.116,-.591),(3.61,.214,2.14),'oak')
        m.box((0,-.213,-.321),(3.691,.158,1.821),'ash')
        for side in (-1,1):
            x=1.473*side
            m.span((x,-1.553,-1.814),(x,-.213,.336),.189,.216,'ash')
            m.span((x,2.531,-1.716),(x,2.781,.041),.144,.174,'oak')
            m.box((x,-.131,.513),(.229,.276,.214),'copper')
        for x in (-1.473,-.682,.81,1.473):
            h=3.176 if abs(x)>1 else 2.826
            m.box((x,h*.5-.219,-.047),(.178,h+.375,.178),'oak')
            for y in (.238,1.239,h-.322):
                m.box((x,y,-.041),(.205,.131,.211),'iron')
            if h>3:
                m.lathe(x,-.047,[(h-.237,.132,'iron'),(h-.078,.131,'lead'),
                        (h+.066,.067,'gold'),(h+.335,.018,'iron')],5)
        for i in range(11):
            x=(i-5)*.241
            h=2.664+.592*(1-abs(x)/1.344)
            m.box((x,(.711+h)/2,-.051),(.232,h-.711,.103),'oak' if i%4==0 else 'ash')
        for side in (-1,1):
            a,b=(side*1.744,2.597,.013),(0,3.519,.013)
            m.span(a,b,.938,.145,'ash')
            m.span((a[0],a[1]+.077,.026),(0,b[1]+.077,.026),1.054,.116,'slate')
            m.span((a[0],a[1]+.03,.537),(0,b[1]+.03,.537),.047,.07,'gold')
            m.span((a[0]*.838,2.257,.069),(side*.734,2.989,.02),.115,.133,'oak')
            m.box((side*1.366,2.781,.048),(.217,.193,1.124),'ash')
        for y in (1.019,1.424,2.574):
            m.box((0,y,.034),(3.174,.132,.11),'oak')
            m.box((0,y-.047,.096),(3.211,.019,.016),'copper')
        for j in range(2):
            for i in range(6):
                x=(i-2.5)*.406+rng.uniform(-.065,.051)
                y=1.617+.579*j+rng.uniform(-.08,.099)
                list_of_names(m,x,y,.113+.011*i,rng.uniform(.329,.52),rng.uniform(-.361,.237),j*6+i)
        with m.at(0,2.847,.191):
            m.disk(0,0,0,.266,'copper',12)
            m.ring(0,0,[(.213,.004,'iron'),(.253,.041,'gold'),(.277,-.099,'ash')],13)
            for k in (-1,1):
                m.span((-.111,.114*k,.029),(.111,-.114*k,.029),.053,.03,'gold')
            m.pipe((0,0,-.196),(0,0,.063),.051,'gold',7)
        m.box((0,1.136,.273),(3.537,.107,.641),'ash')
        m.box((0,1.106,.554),(3.541,.031,.128),'gold')
        for j in (-1,1):
            m.span((j*1.443,.627,-.012),(j*1.44,1.116,.467),.121,.105,'oak')
        for j in range(13):
            x=-1.569+.253*j
            if j in (3,4,9,10):
                continue
            taper(m,x,1.183,rng.uniform(.262,.48),rng.uniform(.139,.452),
                  rng.uniform(.038,.061),j%4!=3)
        for side in (-1,1):
            a,b=(0,2.986,.212),(side*1.469,2.341,.124)
            m.span((side*1.469,2.341,-.019),b,.067,.079,'iron')
            garland(m,line(a,b,.31,.069),7,714+side)
            swallowtail(m,b,.713+.139*side,'wine',1.714*side,.147)
        bouquet(m,(.931,1.179,.413),(.478,1.212,.449),57,n=4,r=.089)


def wreath(m):
    """The remaining mourners have tied a wreath behind the western bier."""
    z=121.301
    with m.at(-5.948,bed(z),z,pi*.5):
        m.box((0,1.127,-.02),(.169,2.689,.184),'ash')
        m.box((0,1.934,0),(1.572,.143,.15),'oak')
        m.box((0,1.475,.014),(.718,.747,.119),'ash')
        list_of_names(m,0,1.69,.13,.406,-.118)
        for x in (-.591,0,.591):
            m.box((x,1.933,.031),(.128,.182,.193),'gold')
        m.lathe(0,-.023,[(2.296,.132,'ash'),(2.411,.17,'copper'),(2.526,.101,'gold'),
                (2.646,.114,'iron'),(2.969,.023,'gold')],6)
        def hoop(t):
            r=.637+.031*sin(11*tau*t)
            return r*cos(tau*t),1.772+r*sin(tau*t),.211
        m.ring(0,1.772,[(.568,.049,'cord'),(.558,.208,'leaf'),
               (.647,.249,'leaf'),(.699,.064,'cord')],24)
        garland(m,hoop,26,969)
        for i in range(5):
            p=hoop(.696+.031*i)
            swallowtail(m,p,.547+.417*sin(31*i)**2,'wine' if i%2 else 'ivory',i,.112)
        for k in (-1,1):
            m.span((0,.332,0),(k*.599,1.947,.054),.127,.124,'ash')


def basket(m,x,y,z,r):
    """Interleaved willow strips around the hoops of a shallow carrier."""
    with m.at(x,y,z):
        m.lathe(0,0,[(0,r*.822,'ash'),(.047,r*.832,'oak'),(.264,r,'oak'),
                    (.291,r*.979,'cord'),(.291,r*.913,'ash'),(.057,r*.74,'ash')],11)
        for i in range(11):
            a=tau*i/11
            m.pipe((r*.812*cos(a),.023,r*.812*sin(a)),
                   (r*cos(a),.293,r*sin(a)),.021,'cord',4)
        for i in range(4):
            def weave(t):
                a=t*tau
                d=r*(.829+.049*i+.045*sin(11*a+i*pi))
                return cos(a)*d,.063+.057*i,sin(a)*d
            m.cable(weave,.017,'oak' if i%2 else 'cord',22,3)
        def hoop(t):
            return .941*r*cos(t*pi),.223+.437*sin(t*pi),.033*sin(t*pi)
        m.cable(hoop,.032,'oak',12,5)


def barrow(m):
    """An abandoned flower carrier sits at the head of the first coffin."""
    with m.at(7.452,-5,152.728,-.134):
        basket(m,0,-.011,0,.223)
        bouquet(m,(-.072,.048,0),(.066,.364,0),106,n=9,r=.094)
        for j in (-1,1):
            swallowtail(m,(j*.21,.289,0),.267,'wine',.413*j,.077)


def counter(m):
    """A small candle shelf at the open end of the east grille."""
    z=143.792
    with m.at(5.974,bed(z),z,-pi*.5):
        m.box((0,.741,.183),(2.242,.086,.639),'ash')
        m.box((0,.731,.497),(2.291,.052,.045),'lead')
        for i in (-1,1):
            m.box((i*.943,.522,-.053),(.151,1.437,.132),'oak')
            m.span((i*.95,.133,-.031),(i*.948,.721,.411),.111,.131,'ash')
            m.span((i*.943,.91,-.054),(i*.943,.891,.419),.068,.071,'iron')
        for i in range(5):
            taper(m,.214+.187*i,.779,.424-.152*sin(i),.134+.226*sin(i*2.7)**2,.048,i%3!=0)
        p,q=(-.933,.897,.428),(.977,.897,.413)
        garland(m,line(p,q,.471,.05),11,1129)
        bouquet(m,(-.122,.782,.213),(-.726,.826,.319),78,n=7,r=.092)
        for i in (-1,1):
            swallowtail(m,(.937*i,.904,.402),.561,'ivory' if i<0 else 'wine',i,.106)


def mask(m):
    """Dark glass lenses and a stitched herb-filled beak, left on a peg."""
    # A finite stack of oval sections keeps the leather edges sharp.
    profile=[(-.213,.121,.137,.087,'ash'),(-.116,.191,.226,.069,'ash'),
             (.051,.182,.204,.014,'ivory'),(.123,.127,.144,-.031,'ivory'),
             (.21,.096,.104,-.112,'ivory'),(.332,.049,.058,-.249,'ivory'),
             (.397,.011,.013,-.367,'gold')]
    for j,(z,xr,yr,y,mat) in enumerate(profile):
        rings=[(xr*cos(i*tau/12),y+yr*sin(i*tau/12),z) for i in range(12)]
        if j:
            for i in range(12):
                m.face([prev[i-1],prev[i],rings[i],rings[i-1]],mat)
        else:
            m.face(rings[::-1],'ash')
        prev=rings
    m.face(prev,'gold')
    for s in (-1,1):
        with m.at(.112*s,.079,.098,.538*s):
            m.pipe((0,0,-.122),(0,0,.034),.082,'ash',9)
            m.ring(0,0,[(.054,.028,'copper'),(.057,.053,'iron'),(.079,.065,'gold'),
                        (.087,.024,'ash')],11)
            m.disk(0,0,.055,.057,'black',11)
            m.pipe((-.021,.021,.053),(-.021,.021,.059),.011,'lead',6)
        for k in range(4):
            v=k*.032
            x=s*(.096-.421*v)
            m.pipe((x*.687,-.121-v,.206+v),(1.007*x,-.121-v,.206+v),.014,'copper',5)


def discarded(m):
    z=131.683
    with m.at(5.933,bed(z),z,-pi*.5):
        m.box((0,.764,0),(.181,2.061,.177),'oak')
        for y in (.226,1.118,1.682):
            m.box((0,y,.001),(.207,.124,.223),'iron')
        m.box((0,1.519,.191),(.087,.084,.524),'oak')
        m.box((0,1.541,.398),(.096,.159,.091),'copper')
        m.span((0,.957,0),(0,1.519,.277),.101,.113,'oak')
        with m.at(-.041,1.191,.306,.552):
            mask(m)
            for i in (-1,1):
                m.cable(line((i*.153,.136,-.078),(-.021,.397,.086),-.053),.019,'wine',6)
            m.pipe((-.021,.397,.086),(-.153,.127,-.12),.027,'wine',4)
            swallowtail(m,(-.153,.127,-.122),.537,'wine',4.174,.089)
        m.box((-.441,.694,.014),(.956,.731,.186),'ash')
        list_of_names(m,-.382,.686,.114,.398,.183)
        list_of_names(m,-.596,.623,.134,.221,-.337)
