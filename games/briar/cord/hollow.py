"""Charred inner plates and blind roots below the amber.

These are drawn on the new garden floor. From the last stretch of the
path they make a dark backing for the two metal edges under the face.
"""

from random import Random

from authoring.architecture.space import add
from grove.carve import RIND, SHOOT, stem
from grove.offerings import cinch, votive
from grove.shell import face_angle
from grove.spurs import sprig

from .roots import rind, strand
from .shared import BLOODWOOD, COAL, CORK, SHELL, THORN, UMBRA


def install(t,at):
    # The shoulders rise right out of this solid stump. Lower individual
    # steps follow the heavier exposed roots. Keep a lane between the idol
    # and this stock as well as a passage behind the back of the tree.
    for west,east,north,south,height in [
            (-2.21,2.104,-4.57,-3.246,3.126),
            (-1.229,1.235,-3.37,-2.978,2.528),
            (-2.395,-1.471,-3.987,-3.081,1.63),
            (1.573,2.486,-3.743,-3.032,1.404),
            (-1.381,.025,-4.772,-4.491,2.919),
            (-.342,2.572,-5.071,-4.51,2.91),
            (-3.671,-2.149,-4.731,-3.979,1.928),
            (-4.488,-3.532,-4.967,-4.838,1.989),
            (-4.336,-3.554,-4.879,-4.568,1.684),
            (-3.027,-2.224,-3.995,-3.511,.583),
            (2.083,3.112,-4.673,-3.739,.795),
            (2.501,3.352,-5.319,-4.675,2.758),
            (3.245,4.624,-5.611,-5.088,2.41),
            (4.62,4.948,-5.669,-5.26,1.236),
            (3.22,3.727,-5.188,-4.256,1.115)]:
        centre=add(at,((west+east)/2,height/2,(north+south)/2))
        t.box(centre,(east-west,height,south-north),'wood')


FOLDS = [
    (CORK,[
        (-.93,-.126,-3.843,.35),(-.682,.293,-3.711,.482),
        (-.244,.644,-3.824,.674),(.064,1.237,-3.788,.678),
        (-.138,1.887,-3.77,.598),(-.118,2.345,-3.689,.479),
        (.197,2.814,-3.628,.316),(.126,3.193,-3.573,.095)]),
    (UMBRA,[
        (-1.334,-.099,-3.293,.179),(-1.133,.466,-3.414,.368),
        (-.94,.828,-3.494,.474),(-.882,1.298,-3.344,.382),
        (-.637,1.918,-3.461,.352),(-.526,2.369,-3.503,.263),
        (-.72,2.746,-3.774,.215),(-1.108,2.869,-3.987,.162)]),
    (CORK,[
        (.685,-.191,-3.684,.293),(.771,.328,-3.433,.378),
        (.64,.776,-3.524,.462),(.677,1.244,-3.533,.514),
        (.796,1.813,-3.543,.414),(.638,2.255,-3.469,.371),
        (.331,2.524,-3.448,.285),(.216,2.861,-3.584,.157)]),
    (UMBRA,[
        (.871,-.106,-3.703,.162),(1.219,.352,-3.531,.248),
        (1.134,.771,-3.427,.294),(1.038,1.388,-3.498,.263),
        (1.172,1.889,-3.584,.276),(1.527,2.031,-3.824,.194),
        (1.733,2.264,-3.869,.086)]),
    (SHELL,[
        (-1.807,.59,-3.886,.142),(-1.561,.79,-3.534,.131),
        (-1.429,1.277,-3.279,.152),(-1.198,1.87,-3.372,.198),
        (-1.198,2.31,-3.324,.101),(-1.33,2.736,-3.234,.053),
        (-1.419,2.863,-3.189,.026)]),
    (THORN,[
        (1.026,2.943,-3.581,.055),(1.279,2.57,-3.458,.113),
        (1.216,2.127,-3.267,.183),(1.148,1.811,-3.258,.098),
        (1.353,1.434,-3.381,.12),(1.398,1.097,-3.216,.094),
        (1.272,.831,-3.051,.032),(1.182,.407,-3.332,.023)]),
    # Deeply sunk buttresses below the western votive.
    (SHELL,[
        (-2.543,3.816,-4.772,.136),(-2.893,3.179,-4.73,.227),
        (-3.031,2.492,-4.609,.326),(-3.256,1.883,-4.491,.393),
        (-3.198,1.431,-4.338,.407),(-2.66,.934,-4.283,.398),
        (-2.219,.559,-4.109,.276),(-2.242,-.078,-3.819,.188)]),
    (RIND,[
        (-3.654,2.941,-4.916,.103),(-3.79,2.448,-4.895,.157),
        (-3.88,1.923,-4.827,.252),(-4.18,1.436,-4.86,.22),
        (-4.123,1.01,-4.725,.227),(-3.79,.641,-4.662,.214),
        (-3.585,.377,-4.31,.172),(-3.552,.041,-4.209,.101),
        (-3.821,-.161,-4.287,.032)]),
    (THORN,[
        (-4.422,1.401,-4.926,.084),(-4.07,1.209,-4.723,.143),
        (-3.618,.999,-4.487,.161),(-3.27,1.051,-4.373,.144),
        (-2.985,.791,-4.233,.144),(-2.949,.412,-3.912,.104),
        (-2.763,.165,-3.857,.08),(-2.652,-.059,-3.732,.041)])
]


def lanterns(yard):
    """Two offerings here use the same crimped irons as the Mother."""
    for sign,drop,size,path in [
            (-1,.908,.238,[
                (-2.827,3.713,-4.786,.131),(-3.114,3.793,-4.461,.173),
                (-3.263,3.968,-4.247,.151),(-3.461,3.858,-4.001,.103),
                (-3.515,3.816,-3.791,.077),(-3.682,3.893,-3.702,.043),
                (-3.745,4.047,-3.713,.017),(-3.817,4.084,-3.716,.004)]),
            (1,.741,.181,[
                (3.686,3.604,-5.356,.113),(3.886,3.821,-5.191,.148),
                (3.867,3.882,-4.923,.129),(3.926,3.633,-4.569,.086),
                (4.083,3.646,-4.221,.067),(4.192,3.771,-4.096,.045),
                (4.211,3.872,-4.052,.017),(4.383,3.946,-3.997,.009)])]:
        rng=Random(8823+sign)
        p=path[4][:3]
        branch=rind(yard,rng,path,sides=15,material=RIND,pitch=.057,
                    fray=0,name='bearer')
        cinch(branch,p,size)
        strand(yard,branch,rng,29,.38,.16,.71,THORN,.014)
        votive(yard,branch,p,drop,size,.42*sign)
        for i in [3,5]:
            sprig(yard,rng,path[i][:3],(.52*sign,.837,-.221),.384,.024,1,
                  red=.326,size=.71)


def cambium(yard):
    lanterns(yard)
    for i,(mat,path) in enumerate(FOLDS):
        rng=Random(50112+i)
        sleeve=rind(yard,rng,path,material=mat,pitch=.109,fray=0,
                    sides=23 if i<4 else 17,name='old bark')
        for k in range(7 if not yard.draft else 3):
            start=rng.uniform(.028,.496)
            end=start+rng.uniform(.183,.474)
            j=round(.5*(start+end)*(len(sleeve.skin)-1))
            a=face_angle(sleeve.stations[j])+rng.uniform(-.212,.225)
            strand(yard,sleeve,rng,18,a,start,end,
                   rng.choice((COAL,COAL,THORN,BLOODWOOD)),rng.uniform(.011,.024))
    for sign,offset in [(-1,-.161),(1,.042)]:
        for i in range(4):
            rng=Random(5645+i+sign*2049)
            x=sign*(.677+i*.233)
            z=-3.37+offset
            stretch=1 if i==0 else rng.uniform(.497,.897)
            drift=sign*rng.uniform(.041,.359)
            path=[(x,1.53,z-.49,.068),(x+.291*sign,1.063,z-.233,.133),
                  (x+.167*sign,.648,z-.16,.157),(x,.287,z-.047,.163),
                  (x-.131*sign,.147,z+.38,.123),(x+.114*sign,.093,z+.608,.083),
                  (x+.201*sign,.051,z+stretch,.061),(x+drift,.067,z+stretch+.35,.047),
                  (x+drift+.04,.031,z+stretch+.497,.024),
                  (x+drift-.066,-.071,z+stretch+.551,.011)]
            sleeve=rind(yard,rng,path,material=SHELL if i%2 else UMBRA,
                        sides=13,pitch=.098,fray=0,name='toes')
            strand(yard,sleeve,rng,21,.41,.13,.913,THORN,.014)
            for k in range(3):
                x,y,z=path[4+k][:3]
                d1=rng.uniform(-.423,.411)
                d2=rng.uniform(-.498,.44)
                h=min(-1.743,z+rng.uniform(.587,1.15))
                stem(yard,[(x,y,z,.021),(x+d1,.08,z+.163,.033),
                           (x+d1,.057,h-.146,.024),(x+d2,.031,h,.017),
                           (x+d2+.05,-.042,h+.054,.007)],
                     6,SHOOT if k==1 else CORK,'rootlet',step=.083,flutes=.844)
