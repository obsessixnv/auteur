"""A miniature Alpine railway poster printed in layers behind the cable car."""
from math import cos, pi, radians, sin, tan
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "fixtures" / "moonwell"))
from printshop import Press, art

SEED = 247


def mix(a, b, t):
    return bytes(art.blend(a, b, t)).hex()


class Valley(Press):
    """The camera frames 960 by 540 points. Leave bleed around the edges."""
    def __init__(self):
        super().__init__(1024, 576, "191f40", 2)
        self.rng = Random(SEED)
        self.tops = None

    def fill(self, points, ink):
        if self.tops is None:
            super().fill([(x+32, y+18) for x,y in points], ink)
            return
        # The close trees are physical silhouettes. Collect their top edge
        # every half point, including overlapping branches from neighbours.
        for (x,y),(u,v) in zip(points,points[1:]+points[:1]):
            if x > u:
                x,y,u,v = u,v,x,y
            if u > x:
                for i in range(max(0,round((x+32)*2)),min(2049,round((u+32)*2)+1)):
                    h = y+(v-y)*min(1,max(0,(i*.5-32-x)/(u-x)))
                    self.tops[i] = min(self.tops[i], h)

    def band(self, x, y, w, h, ink):
        self.fill([(x,y), (x+w,y), (x+w,y+h), (x,y+h)], ink)

    def wash(self, top, bottom, hi, lo):
        for j in range((top+18)*self.s, (bottom+18)*self.s):
            t = ((j+.5)/self.s-18-top)/(bottom-top)
            self.rows[j][:] = bytes(art.blend(hi, lo, t))*(self.w*self.s)

    def sky(self):
        stops = [(-18,"132350"), (38,"414f87"), (82,"a9709b"), (130,"ff9482"),
                 (175,"ffcb7a"), (206,"ffe0ad"), (262,"ffb18e")]
        for (u,a),(v,b) in zip(stops, stops[1:]):
            self.wash(u,v,a,b)
        r = self.rng
        for _ in range(90):
            x,y = r.randrange(960), r.randrange(90)
            self.round(x,y,r.uniform(.36,1),r.choice(["bdb8db","ffddba","9fb6da"]))
        for x,y,s in [(269,45,3.8),(361,69,2),(666,22,2.4),(884,39,4),(43,27,2)]:
            self.star(x,y,s,"ffeac1")
        # Halo of the last light through ice crystals.
        cx = (720+32)*self.s
        for j in range((145-91+18)*self.s, (145+91+18)*self.s):
            row = self.rows[j]
            y = j*.5-18
            for d in range(91,41,-2):
                if abs(y-145) >= d:
                    continue
                dx = round(2*(d*d-(y-145)**2)**.5)
                c = bytes(row[:3]).hex()
                warm = mix("ff8650","fff798",(91-d)/50)
                row[3*(cx-dx):3*(cx+dx)] = bytes(art.blend(c,warm,((91-d)/50)**1.35))*(2*dx)
        self.round(720,145,42,"fffadc")
        # Long lenticular cloud banks trailing over the pass.
        for x,y,w,h,top,edge in [
            (-28,73,170,11,"66598e","ee918d"), (210,104,121,5,"df7b88","ffb778"),
            (264,115,176,3,"e88988","ffd997"), (512,87,125,5,"a96694","ed948f"),
            (657,130,165,5,"ffad74","ffce80"), (734,110,266,16,"bd6690","ffb878"),
            (558,160,169,3,"ffbf6a","ffe690"), (6,145,79,6,"e27886","ffb282")]:
            self.fill([(x,y),(x+.27*w,y-.4*h),(x+.39*w,y-.26*h),(x+.55*w,y-h),
                       (x+.70*w,y-.75*h),(x+.83*w,y-.8*h),(x+w,y),(x+.6*w,y+h*.17)],top)
            self.fill([(x,y),(x+.6*w,y+.28*h),(x+w,y),(x+.56*w,y+.06*h)],edge)
            self.band(x-.13*w,y+h*.5,w*.31,1,edge)
        for x,y,w in [(572,111,12),(599,117,6),(613,109,8),(632,100,5),(603,92,5)]:
            self.fill([(x-w,y-3),(x-.4*w,y-2),(x,y),(x+w*.53,y-5),(x+w,y-6),
                       (x+w*.56,y-4),(x,y+2),(x-.5*w,y-1)],"543762")

    def backdrop(self):
        self.sky()
        self.wash(246,558,"f9b9a2","083254")
        for x,y,w in [(350,155,166),(470,183,123),(563,138,122),(654,184,99),
                      (839,149,189),(280,125,142)]:
            def patch(pts, ink):
                self.fill([(x+u*w,y+v*w) for u,v in pts],ink)
            patch([(-1,.74),(-.74,.44),(-.55,.42),(-.3,.24),(-.23,.25),(-.1,.07),
                   (0,0),(.11,.15),(.22,.2),(.26,.26),(.42,.27),(.51,.42),(.76,.55),
                   (1,.83),(1,1.3),(-1,1.3)],"e28690")
            patch([(-.35,.31),(-.29,.24),(-.23,.25),(-.07,.05),(0,0),(.22,.2),
                   (.11,.17),(.07,.17),(.13,.25),(0,.12),(-.05,.2),(-.03,.1),
                   (-.2,.35),(-.16,.22),(-.27,.28)],"ffd8a4")
            patch([(0,.1),(.1,.22),(.27,.31),(.43,.5),(.12,.34),(.23,.48)],"c07995")
            patch([(-.42,.51),(-.05,.2),(-.23,.48),(-.22,.35)],"ca7191")


    def haze(self, start, end, tint, density):
        for j in range((start+18)*2, (end+18)*2):
            t = density*((j*.5-18-start)/(end-start))**1.8
            for k, c in enumerate(bytes.fromhex(tint)):
                ramp = bytes(round(i*(1-t)+c*t) for i in range(256))
                self.rows[j][k::3] = self.rows[j][k::3].translate(ramp)

    def alps(self):
        # The near horn catches the last orange light on its south face.
        self.fill([(-32,137),(11,165),(54,118),(62,115),(69,102),(91,123),(120,97),
                   (133,76),(155,62),(171,39),(186,55),(194,70),(207,77),(216,99),
                   (231,112),(233,126),(261,147),(279,151),(307,172),(323,169),
                   (342,190),(366,195),(388,218),(451,253),(546,287),(592,305),(619,402),(-32,402)],"525388")
        self.fill([(171,39),(164,80),(175,104),(169,116),(188,161),(187,184),(231,243),
                   (154,187),(138,198),(77,252),(-32,244),(-32,137),(11,165),(54,118),
                   (69,102),(91,123),(120,97),(133,76),(155,62)],"303b70")
        self.fill([(171,39),(152,78),(149,99),(111,158),(127,114),(99,142),
                   (76,180),(91,141),(53,161),(120,97),(133,76),(155,62)],"716399")
        self.fill([(171,39),(147,69),(133,76),(121,97),(104,113),(121,105),(128,107),
                   (117,131),(146,91),(145,81),(155,77)],"c792b1")
        self.fill([(171,39),(165,68),(176,84),(170,83),(189,111),(197,137),(215,152),(210,136),
                   (229,149),(243,151),(267,172),(242,142),(261,147),(233,126),
                   (231,112),(216,99),(207,77),(194,70),(186,55)],"f69c91")
        self.fill([(171,39),(178,65),(189,80),(189,87),(209,111),(200,89),(212,105),
                   (207,77),(194,70),(186,55)],"ffdfb6")
        self.fill([(69,102),(61,120),(25,174),(59,141),(62,144),(69,130),
                   (80,135),(74,120),(91,123)],"8782b4")
        self.fill([(175,104),(172,119),(197,174),(195,165),(223,207),(245,227),
                   (214,171),(186,138)],"8070a6")
        self.fill([(229,149),(251,159),(279,151),(307,172),(280,164),(296,197),
                   (273,176),(264,185)],"d68295")
        self.fill([(279,151),(307,172),(323,169),(351,198),(326,180),(313,181),(316,193)],"ffae8b")
        self.fill([(302,189),(331,198),(339,213),(362,218),(385,242),(344,223),
                   (304,226),(325,214)],"96679d")
        self.fill([(992,85),(952,99),(942,114),(938,111),(903,149),(880,141),(851,166),(839,165),
                   (799,195),(783,189),(757,199),(729,194),(708,216),(681,222),
                   (655,244),(607,249),(584,270),(539,286),(532,392),(992,392)],"8f6496")
        self.fill([(952,99),(934,145),(919,159),(925,160),(907,173),(873,186),
                   (881,175),(824,208),(838,204),(798,227),(783,219),(731,247),(710,254),
                   (733,223),(707,231),(646,271),(585,302),(992,402),(992,98)],"504e85")
        self.fill([(952,99),(942,109),(903,149),(880,141),(851,166),(839,165),
                   (799,195),(847,175),(851,183),(880,149),(872,167),(901,156),
                   (931,128),(933,134)],"ffad8b")
        self.fill([(729,194),(708,216),(681,222),(659,244),(705,224),(711,231)],"f39e89")
        self.haze(130,318,"eb9d9a",.85)

    def fir(self, x, y, h, color):
        lean = self.rng.uniform(-.06,.06)*h
        for a,b,w in [(0,.45,.092),(.2,.62,.135),(.4,.8,.165),(.6,.94,.18)]:
            center = x+lean*(1-b)
            self.fill([(x+lean*(1-a),y+h*(a-1)),(center-h*w,y+h*(b-1)),
                       (center,y+h*(b-1.08)),(center+h*w,y+h*(b-1))],color)
        if h>40:
            self.band(x-.016*h,y-.27*h,h*.032,.27*h,color)

    def forest(self, ridge, ink, height, floor=558):
        self.fill([*ridge,(ridge[-1][0],floor),(ridge[0][0],floor)],ink)
        x = ridge[0][0]
        for (u,y),(v,z) in zip(ridge,ridge[1:]):
            while x < v:
                h = self.rng.uniform(.25,1.3)*height
                self.fir(x,y+(x-u)*(z-y)/(v-u)+.28*h,h,ink)
                x += h*.15

    def lake(self):
        r = self.rng
        for y,ink,h,ridge in [
              (213,"796797",4,[(-32,-12),(35,1),(102,39),(188,55),(310,85),(403,96),
                                  (555,76),(648,80),(775,37),(870,22),(992,-34)]),
              (215,"564f85",10,[(-32,-34),(58,-1),(119,12),(140,32),(202,43),(227,53),
                                   (298,67),(319,84),(461,99),(505,119),(642,96),(730,74),
                                   (797,70),(861,35),(932,28),(992,-15)]),
              (264,"433f72",13,[(-32,-55),(63,-27),(128,34),(193,53),(324,72),(466,91),
                                   (592,76),(717,43),(765,46),(898,-12),(992,-24)])]:
            self.forest([(x,y+z) for x,z in ridge],ink,h)
            self.haze(y,351,"edabb5",.65)
        self.wash(348,391,"f78873","a573a3")
        self.wash(391,558,"a573a3","0a3268")
        for _ in range(520):
            x,y = r.randrange(960), r.randrange(349,540)
            self.band(x,y,r.uniform(3,60),r.uniform(.35,2.4),
                      mix("ffa990","143866",(y-348)/188+r.uniform(-.16,.2)))
        for _ in range(155):
            y = r.uniform(349,532)
            spread = (y-336)*.45
            x = r.gauss(718,spread)
            self.band(x,y,r.uniform(3,23),r.uniform(.6,2.5),
                      mix("ffb365","fff3bf",r.random()))
        for x,y,w in [(203,344,117),(368,343,114),(657,342,83),(779,333,122)]:
            for _ in range(40):
                u = x+r.gauss(0,w*.51)
                self.band(u,y+r.uniform(-5,5),r.uniform(1,4),r.uniform(1,3),"ffda86")
                self.band(u,353+r.uniform(0,7),r.uniform(1,5),1,"fba875")

    def chalet(self, x, y, h, painted=False):
        r = self.rng
        w = h*r.uniform(.65,1.22)
        front, side, roof = r.choice([
            ("86506d","392d57","28284f"),("473960","272947","181e3b"),
            ("604168","303056","211d41"),("77506b","44355c","302451")])
        if painted:
            front, side, roof = "e39671","85536a","603050"
        self.band(x-.5*w,y-h*.62,w,h*.62,side)
        self.fill([(x-.5*w,y),(x-.5*w,y-.62*h),(x-.18*w,y-h),
                   (x+.14*w,y-.62*h),(x+.14*w,y)], front)
        self.fill([(x-.2*w,y-h),(x+.25*w,y-h),(x+.62*w,y-.57*h),
                   (x+.13*w,y-.57*h)],roof)
        self.band(x+.25*w,y-.97*h,.12*w,.22*h,roof)
        self.path([(x-.62*w,y-.55*h),(x-.18*w,y-h),(x+.19*w,y-.56*h)],h*.11,roof)
        self.line((x-.61*w,y-.6*h),(x-.2*w,y-1.03*h),h*.05,"ffb67f")
        for a,b in [(-.19,.67),(-.32,.42),(-.04,.42),(.28,.42),(-.32,.19),(-.04,.19),(.28,.19)]:
            if r.random() < .72:
                self.band(x+(a-.065)*w,y-b*h,w*.13,h*.155,r.choice(["fff8af","ffaa42","ffcc61"]))

    def abbey(self):
        # Clock at five to six. A gold finial above a steep copper roof.
        tower = "352343"
        self.band(806,319,74,55,"ab6068")
        self.fill([(801,330),(824,300),(865,300),(886,330)],tower)
        self.band(805,278,27,105,"e4876d")
        self.band(822,278,10,105,"714260")
        self.fill([(799,281),(807,266),(818,218),(829,266),(838,281)],"211e3b")
        self.fill([(799,281),(816,261),(818,218),(807,265)],"e05953")
        self.band(817,212,2,11,tower)
        self.round(818,214,3,"ffda74")
        for x in (811,818,826):
            self.band(x-1.4,286,3,11,tower)
            self.band(x-1,286,2,7,"fff5a2")
        self.band(805,301,27,2,tower)
        self.round(815,315,8,tower)
        self.round(815,315,6.1,"ffe88c")
        self.path([(813,311),(815,315),(815,319)],1.4,tower)
        for x in (813,827,840,853,866):
            self.band(x-2,342,4,12,"ffcc61")
            self.round(x,342,2,"fff79e")

    def town(self):
        r = self.rng
        self.forest([(689,402),(762,371),(808,357),(847,358),(916,305),(992,280)],"34305e",37,413)
        self.fill([(650,419),(729,383),(858,348),(992,337),(992,465),(749,443),
                   (741,440),(700,437),(696,426)],"171d3d")
        self.abbey()
        for x,y in [(906,345),(961,330),(994,340),(815,372),(773,378),(729,397),
                    (700,405),(873,374),(796,385),(938,363),(979,372),(844,391),
                    (828,393),(890,402),(919,399),(966,390)]:
            self.chalet(x,y,r.uniform(18,34),x in [729,873,890])
        for x in (728,827,893,973):
            self.fir(x,404,r.randrange(33,68),"171e3c")
        for x,y in [(743,408),(770,405),(801,419),(853,413),(873,422),(911,417)]:
            self.chalet(x,y,r.uniform(24,36),x in (770,853))
        for x in range(673,945,9):
            y = 417+.114*(x-675)
            self.round(x,y,r.uniform(.7,1.8),"ffd367")
            for _ in range(3):
                self.band(x+r.uniform(-4,4),y+r.uniform(20,35),r.uniform(2,7),1,"f6a167")

    def viaduct(self):
        # Four arches, a raised cornice and slate piers on the deep side.
        dark = "151830"
        stone = "2c2650"
        self.band(-32,366,377,14,stone)
        self.band(-32,369,377,3,"ca6571")
        for x in (-30,59,148,237):
            self.band(x,380,14,160,stone)
            self.band(x+9,380,5,160,dark)
            for ink,y in [(dark,428),(stone,421)]:
                arch = [(x+51.5+37.5*cos(t*pi/28),y-37.5*sin(t*pi/28)) for t in range(29)]
                self.fill([(x+14,379),(x+89,379),*arch],ink)
                if ink == stone:
                    self.path(arch,1.5,"64416d")
            self.band(x-1,421,16,5,dark)
            self.band(x-1,420,17,2,"885074")
        self.band(326,380,18,107,stone)
        self.band(-32,364,378,3,dark)
        # The last local, steam catching the light as it rounds the bend.
        for i in range(20):
            x,y = 232-6*i,342-i*2-6*sin(i*.24)
            radius = self.rng.uniform(3.2,6.1)+.14*i
            self.round(x,y,radius,mix("ffdc9b","5a4680",i/20))
            self.round(x+1.6,y-radius*.5,radius*.66,mix("ffebbf","5a4680",i/20))
        for x in (11,70,129):
            self.band(x,345,56,17,"a82b4b")
            self.band(x+1,359,54,4,dark)
            self.band(x-1,343,58,4,dark)
            for u in range(5,54,8):
                self.band(x+u,349,5,7,"ffe577")
                self.band(x+u,349,5,2,"ffad4d")
        for x in range(197,241,13):
            self.round(x,359,6,dark)
        self.band(190,343,19,17,"932646")
        self.band(187,342,25,4,dark)
        self.band(195,347,8,7,"ffdc7f")
        self.band(209,349,38,10,dark)
        self.band(228,342,7,8,dark)
        self.band(226,340,11,3,dark)
        self.round(247,353,2,"ffec71")
        self.star(247,353,5,"fffbb9")

    def shoreline(self):
        self.viaduct()
        self.forest([(267,518),(303,424),(322,387),(353,374),(368,392),(413,416),
                     (442,458),(523,537)],"283058",33)

    def forest_layers(self):
        self.tops = [557.0]*2049
        self.forest([(-32,296),(19,335),(35,390),(51,420),(87,448),(157,462),(210,471),
                     (342,448),(408,471),(427,507),(533,498),(574,528),(618,532),
                     (703,502),(748,499),(798,493),(846,462),(947,421),(992,388)],"1b2445",40)
        yield "blackwood",23,"172245","211635"
        self.tops = [557.0]*2049
        self.forest([(-32,347),(26,410),(91,476),(160,528),(275,519),(396,552),
                     (615,558),(846,529),(930,434),(992,404)],"0d172e",58)
        for x,y,h in [(63,489,168),(95,511,148),(126,513,81),(31,427,224),(163,545,74),
                      (878,545,119),(918,513,136),(953,493,227),(977,566,245)]:
            self.fir(x,y,h,"0d152b")
        yield "pines",20,"00122b","080a22"
        self.tops = None


def plane(name, i, d, top):
    k = d*tan(radians(20))/270
    mesh = art.Mesh(name)
    # Angle the print's normals towards the warm sky light.
    normals = [art.unit((.45,.88,.62))]*4
    for (x,y),(u,v) in zip(top,top[1:]):
        quad = [(x,y),(x,558),(u,558),(u,v)]
        mesh.face([((a-480)*k,(270-b)*k,0) for a,b in quad],
                  normals=normals,
                  uv=[((a+32)/1024,(b+18)/576) for a,b in quad])
    mesh.export(name, "A miniature Alpine railway framed by firs in the blue hour")
    return [f"{i}.body static",f"{i}.shape box .1 .1 .1",
            f"{i}.position 0 0 {12-d}",f"{i}.model valley/{name}.gltf"]


def build(dest: Path) -> str:
    """Place the scenery behind a 40° vertical camera at (0,0,12)."""
    dest.mkdir(parents=True, exist_ok=True)
    old = art.MODELS, art.SEED
    art.MODELS, art.SEED = dest, SEED
    try:
        for name, rgb in [("normal",(128,128,255)), ("matte",(0,245,0))]:
            art.png(name,2,2,[bytes(rgb)*2]*2)
        p = Valley()
        p.backdrop()
        p.alps()
        p.lake()
        p.town()
        p.shoreline()
        # Deep cobalt ink in shadow and vermilion against the sky.
        for k,g in enumerate((1.21,1.36,1.19)):
            curve = bytes(round(255*(i/255)**g) for i in range(256))
            for row in p.rows:
                row[k::3] = row[k::3].translate(curve)
        p.export("sunset")
        lines = plane("sunset",2000,26,[(-32,-18),(992,-18)])
        for i,(name,d,hi,lo) in enumerate(p.forest_layers(),2001):
            art.png(name,2,16,[bytes(art.blend(hi,lo,j/15))*2 for j in range(16)])
            crest = [(.5*j-32,h) for j,h in enumerate(p.tops)
                     if j in (0,2048) or abs(2*h-p.tops[j-1]-p.tops[j+1])>1e-6]
            lines.extend(plane(name,i,d,crest))
    finally:
        art.MODELS, art.SEED = old
    return "\n".join(lines)+"\n"
