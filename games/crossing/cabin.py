"""Build the Sonnenpass night car in metres. The pivot sits at local (0, 2.95, 0)."""
from copy import deepcopy
from tempfile import TemporaryDirectory
from pathlib import Path
from random import Random
import sys

LOOK = Path(__file__).resolve().parents[2]/"scenes/look"
sys.path[:0] = [str(LOOK/"depot"), str(LOOK/"realistic")]
from solids import Prop, FINISH
from issue import add_part, join
from printing import Press
import forms
import paint


# Sides of each baked enamel have a light lip and a deeper lower edge.
# Each swatch is top, bottom, roughness, metalness.
COATS = {
    "red": ("ff542f", "b51026", 93, 12),
    "oxblood": ("ab2330", "610e26", 128, 12),
    "ivory": ("fffddd", "ffcc91", 124, 9),
    "rail": ("2c5666", "0e1e37", 106, 52),
    "black": ("152a41", "080e23", 122, 34),
    "brass": ("ffe797", "d88327", 98, 91),
    "frost": ("e6fcff", "8ccbd6", 164, 8),
    "teal": ("2ec4bb", "00637c", 134, 11),
    "lamp": ("fffde1", "ffdf71", 149, 0),
    "glass": ("075586", "73d7db", 92, 22),
    "copper": ("ff9743", "da482a", 161, 0),
    "peach": ("ffe4ae", "ffa67d", 196, 0),
    "ink": ("372735", "190e22", 178, 0),
    "glove": ("455277", "161f41", 198, 0),
    "gold": ("ffd64d", "f9751a", 181, 0),
    "glow": ("ffe78e", "d87335", 179, 0),
}


class Cabin(Prop):
    def __init__(self):
        super().__init__()
        self.coats=[]

    def part(self, coat, *args, **kwargs):
        # Use the first depot tile as a UV template for a larger palette.
        super().part(FINISH[0], *args, **kwargs)
        self.coats.append(coat)


def paintwork():
    sign = Press(512,80)
    sign.text("SONNENPASS",256,40,41,forms.RGB("fff9d6"),8,space=9.4)
    for x in (23,489):
        sign.stroke((x,40),(x,40),12,forms.RGB("ffbb3c"))
    colors,finish=[],[]
    for y in range(512):
        row,gloss=[],[]
        for col in range(4):
            coat=list(COATS)[4*min(3,y//96)+col]
            a,b,rough,metal=COATS[coat]
            t=(y%96)/95
            rgb=forms.mix(forms.RGB(a),forms.RGB(b),t)
            for x in range(128):
                v=rgb
                if coat=="glow":
                    v=forms.mix(v,(35,73,91),min(.9,abs(x-64)**2/5100 + .5*t*t))
                if coat=="glass":
                    k=x+.42*(y%96)
                    if 66<k<78 or 83<k<87:v=forms.mix(v,(215,250,255),.51)
                if 404<=y<484:
                    v=sign.colour(128*col+x,y-404,forms.RGB("092e46"))
                row.append(v)
                gloss.append((0,rough,metal) if y<384 else (0,145,8))
        colors.append(row)
        finish.append(gloss)
    paint.picture("cabin",512,512,colors)
    paint.picture("cabin-finish",512,512,finish)
    paint.picture("cabin-relief",512,512,([(128,128,255)]*512 for _ in range(512)))


def shell(p):
    # Rolled base pan, deep pressed sides and flared eaves.
    p.box("rail",(0,-1.215,0),(4.05,.23,1.55),.09)
    p.box("black",(0,-1.326,0),(3.54,.133,1.21),.056)
    p.prism("red",[(-2.20,-.13),(-2.17,-.89),(-1.92,-1.21),(1.92,-1.21),
                   (2.17,-.89),(2.20,-.13)],-.775,.775)
    p.box("oxblood",(0,-1.118,0),(4.065,.104,1.58),.041)
    p.box("brass",(0,-1.065,0),(4.129,.052,1.584),.024)
    p.box("rail",(0,.39,-.35),(4.275,1.285,.88),.104)
    p.box("ivory",(0,-.183,0),(4.436,.208,1.625),.063)
    p.box("brass",(0,-.293,0),(4.398,.052,1.606),.022)
    p.box("black",(0,-.095,0),(4.36,.057,1.617),.025)
    p.box("ivory",(0,.949,0),(4.41,.231,1.623),.068)
    p.box("red",(0,1.109,0),(4.46,.237,1.66),.082)
    p.box("rail",(0,1.228,0),(4.6,.128,1.80),.056)
    p.box("brass",(0,1.172,0),(4.52,.04,1.719),.016)
    p.prism("frost",[(-2.28,1.261),(-2.13,1.355),(-1.83,1.4),
                     (1.83,1.4),(2.13,1.355),(2.28,1.261)],-.839,.839)
    for s in (-1,1):
        # The two main windows are recessed. The riders stand between the
        # far glass and the front handrail, clear of the door mullions.
        p.box("glow",(1.38*s,.391,.078),(1.38,1.035,.086),.036)
        for x in (.675,2.095):
            p.box("ivory",(x*s,.391,.685),(.162,1.172,.208),.044)
            p.box("brass",(x*s,.391,.782),(.035,1.12,.029))
        p.box("red",(2.139*s,.36,0),(.098,1.097,1.492),.043)
        p.box("teal",(2.181*s,.385,0),(.036,.838,1.198),.016)
        p.rod("brass",(.68*s,.038,.739),(2.086*s,.038,.739),.023)
        p.box("rail",(1.373*s,.822,.685),(1.375,.057,.127),.023)
        p.box("ivory",(1.34*s,-.41,.771),(1.532,.052,.045),.018)
        p.box("brass",(1.28*s,-.488,.768),(1.49,.029,.045))
        for x in (1.51,1.773,2.03):
            p.disc("rail",(x*s,-.949,.775),.024,.019,"z",8)
        # Recessed headlamps, trim and end bumpers.
        for mat,z,r in (("oxblood",.778,.195),("rail",.795,.168),
                        ("brass",.829,.134),("lamp",.858,.099)):
            p.disc(mat,(1.89*s,-.692,z),r,.048,"z",20)
        p.box("rail",(1.65*s,-1.246,.689),(.467,.171,.221),.06)
        p.box("brass",(1.65*s,-1.257,.788),(.306,.047,.051),.015)
    # Flush opening doors with glazed upper panels and a brass sill.
    p.box("red",(0,.369,.403),(1.369,1.181,.697),.045)
    p.box("rail",(0,-.124,.783),(1.35,1.957,.079),.031)
    for s in (-1,1):
        x=.327*s
        p.box("red",(x,-.12,.792),(.627,1.888,.084),.036)
        for mat,z,w,h in [("brass",.842,.506,.815),("black",.859,.466,.781),
                          ("glass",.876,.406,.714)]:
            p.box(mat,(x,.374,z),(w,h,.033),.013)
        p.tube("brass",[(s*.127,y,z) for y,z in
                       [(-.09,.814),(-.09,.872),(-.257,.872),(-.257,.814)]],.023,8)
    p.box("rail",(0,-1.233,.769),(1.57,.14,.245),.053)
    p.box("brass",(0,-1.182,.865),(1.519,.056,.046))
    p.box("brass",(0,1.035,.822),(2.17,.339,.121),.041)
    p.box("sign",(0,1.035,.871),(2.075,.271,.054),.013)


def crest(p):
    # The winged seal uses raised enamel peaks and a brass setting sun.
    for s in (-1,1):
        for i in range(3):
            p.box("ivory" if i else "brass",((.8-.075*i)*s,-.618-.101*i,.806),
                  (1.04-.15*i,.061,.099),.027,(0,0,.097*s))
    for mat,z,r in (("oxblood",.83,.369),("brass",.847,.334),("rail",.862,.282)):
        p.disc(mat,(0,-.685,z),r,.048,"z",32)
    p.prism("ivory",[(-.225,-.806),(-.064,-.555),(.023,-.695),(.108,-.63),(.227,-.806)],.874,.898)
    p.disc("gold",(.091,-.54,.884),.066,.032,"z",18)


def passenger(p,s):
    x=1.35*s
    coat="teal" if s<0 else "copper"
    hat="gold" if s<0 else "teal"
    scarf="red" if s<0 else "gold"
    def ball(mat,dx,y,z,rx,ry,rz,n=10):
        p.ball(mat,(x+dx*s,y,z+(.077 if y>.12 else 0)),(rx,ry,rz),n)
    ball(coat,0,-.079,.438,.392,.358,.268,14)
    ball("ink",.015,.407,.409,.267,.289,.219,14)
    ball("peach",-.027,.381,.527,.218,.221,.162,14)
    ball(scarf,0,.159,.521,.298,.092,.218,14)
    p.box(scarf,(x+.155*s,.064,.651),(.12,.22,.076),.032,(0,0,.19*s))
    for sign in (-1,1):
        ball("ink",-.045+sign*.085,.399,.671,.025,.039,.037,8)
        ball("copper",-.041+.133*sign,.34,.649,.041,.021,.022,8)
    ball("peach",-.046,.353,.676,.038,.033,.036,8)
    p.tube("ink",[(x+dx*s,y,.751) for dx,y in [(-.097,.307),(-.045,.289),(.008,.309)]],.012,6)
    ball(hat,.028,.591,.45,.285,.164,.246,14)
    ball(hat,.108,.744,.436,.07,.07,.076)
    ball("ivory",.007,.574,.492,.292,.061,.217,14)
    ball(hat,.226,.399,.497,.089,.129,.124)
    # A hand on the rail and a wave toward the platform.
    ball(coat,-.273,.018,.58,.094,.107,.157)
    ball("glove",-.239,.062,.719,.083,.069,.08)
    if s<0:
        p.rod(coat,(x-.28,.012,.443),(x-.43,.22,.602),.095)
        ball("glove",.442,.308,.542,.093,.132,.096)
        ball("glove",.37,.314,.56,.05,.058,.054)
    else:
        ball(coat,.271,.018,.58,.094,.107,.157)
        ball("glove",.244,.066,.722,.083,.069,.078)


def hanger(p):
    # Four stays carry the roof cradle. The bogie belongs to the cable,
    # leaving this fork free to swing about the Z pin at y = 2.95 m.
    p.box("rail",(0,1.43,0),(2.46,.163,.83),.045)
    p.box("brass",(0,1.438,.409),(2.3,.058,.046),.014)
    for s in (-1,1):
        for z in (-.299,.299):
            p.rod("rail",(1.026*s,1.437,z),(.177*s,2.243,z),.094,10)
            p.rod("rail",(.19*s,2.15,z),(.103*s,2.90,z),.125,10)
        p.rod("brass",(.972*s,1.463,.371),(.169*s,2.23,.371),.038)
        p.rod("brass",(.183*s,2.204,.409),(.112*s,2.85,.409),.031)
        p.rod("rail",(1.768*s,1.361,0),(.29*s,1.94,0),.057)
        p.box("rail",(.314*s,1.939,0),(.176,.13,.644),.031)
        p.disc("brass",(.39*s,1.894,.373),.072,.066,"z",14)
        p.rod("frost",(1.665*s,1.386,.046),(.30*s,1.924,.046),.022,8)
    p.box("teal",(0,2.19,0),(.621,.164,.755),.04)
    p.disc("brass",(0,2.19,.385),.102,.062,"z",16)
    p.box("rail",(0,2.834,0),(.47,.232,.754),.04)
    p.box("brass",(0,2.876,.38),(.404,.049,.045),.009)


def save(dest:Path, p:Cabin, name:str):
    """Weld one prop and export only its glTF, sharing the cabin's three maps."""
    dest.mkdir(parents=True,exist_ok=True)
    p=deepcopy(p)
    join(p)
    mesh=forms.Mesh()
    rng=Random(735)
    for part,coat in zip(p.parts,p.coats,strict=True):
        first=len(mesh.positions)
        add_part(mesh,part,rng)
        tile=list(COATS).index(coat if coat!="sign" else "rail")
        for i in range(first,len(mesh.positions)):
            u,v=mesh.uv[i]
            x,y,z=mesh.positions[i]
            if coat=="sign" and mesh.normals[i][2]>.99:
                mesh.uv[i]=(.5+x/2.09,(444-(y-1.035)*286)/512)
            else:
                if coat in ("glass","glow") and mesh.normals[i][2]>.99:
                    lo,hi=part.limits
                    u=(.09+.82*(x-lo[0])/(hi[0]-lo[0]))/3
                    v=(.09+.82*(hi[1]-y)/(hi[1]-lo[1]))/2
                mesh.uv[i]=((tile%4+3*u)/4,(tile//4+2*v)*96/512)
    # The depot writer always makes a default recipe. Keep it private so
    # a shared prop cannot overwrite its own authored recipe.
    before=forms.MODELS
    try:
        with TemporaryDirectory(dir=dest) as folder:
            forms.MODELS=Path(folder)
            mesh.save(name,"cabin")
            (forms.MODELS/f"{name}.gltf").replace(dest/f"{name}.gltf")
    finally:
        forms.MODELS=before
    return len(mesh.indices)//3


def build(dest:Path):
    p=Cabin()
    shell(p)
    crest(p)
    for s in (-1,1):
        passenger(p,s)
    hanger(p)
    triangles=save(dest,p,"cabin")
    before=paint.MODELS
    try:
        paint.MODELS=dest
        paintwork()
    finally:
        paint.MODELS=before
    (dest/"cabin.recipe").write_text("provider fixture\nprompt Sonnenpass night service, vermilion and gold, two riders\n"
        f"seed 735\nscale 1\ntriangles {triangles}\ncost 0\n")
