"""Kestrel R-07. Local glTF fixture for the Rift rescue service."""
import math
import random

# Distances in world units. The two effects start just behind the nozzle lips.
ENGINE_X = .62
EXHAUST_Z = 1.01
EXHAUST_RADIUS = .159

# Atlas name, dry colour, roughness, metallic.
PAINT = {
    'coal': ('24272b', 164, 120), 'jet': ('0c0e10', 213, 112),
    'steel': ('58616a', 107, 172), 'silver': ('b3b7b7', 97, 185),
    'chrome': ('e2dedd', 66, 207), 'heat': ('8f6853', 146, 173),
    'hull': ('464d50', 165, 104), 'bone': ('d7d2c0', 162, 34),
    'ash': ('878983', 187, 95), 'rust': ('b4370e', 172, 49),
    'orange': ('ff5109', 150, 42), 'foil': ('ff931c', 142, 25),
    'glass': ('163144', 47, 159), 'vent': ('25282d', 172, 124),
    'slats': ('bfc5bf', 119, 130), 'stripe': ('e59930', 177, 88),
    '07': ('232729', 159, 61), 'mark': ('ff5109', 151, 59),
    'arrows': ('ebdfbd', 156, 95), 'deck': ('363b3e', 144, 145),
    'ice': ('f9ffff', 225, 0), 'blue': ('0062f4', 193, 0),
    'cyan': ('57f5ff', 240, 0), 'amber': ('ff2504', 243, 0),
    'signal': ('51ff9b', 243, 0),
}
TILE, COLS = 96, 5
LETTERS = {
    '0': ('01110', '11011', '11011', '11011', '11011', '11011', '01110'),
    '7': ('11111', '11111', '00011', '00110', '00110', '01100', '01100'),
    'S': ('111', '100', '111', '001', '111'),
    'A': ('111', '101', '111', '101', '101'),
    'R': ('111', '101', '110', '101', '101'),
}


def stencil(x, y, text, step, width, height):
    if not 0 <= y < height * step or not 0 <= x < (width + 1) * step * len(text):
        return False
    letter, col = divmod(x // step, width + 1)
    return col < width and LETTERS[text[letter]][y // step][col] == '1'


def print_plate(name, x, y, base, rng, wear):
    """Stamp lettering, countersunk rivets, grime and exposed aluminium."""
    if name in ('ice', 'cyan', 'blue', 'amber', 'signal'):
        return base, 0, 0
    edge = min(x, y, 95-x, 95-y)
    noise = rng.gauss(0, 7)
    if name == 'glass':
        shade = 50 * (1 - y/96)**3 + noise*.12
        return [v + shade for v in base], 0, 0
    if name == 'vent':
        if 9 < x < 86 and 9 < y < 86:
            base = (11, 12, 14) if y % 10 < 7 else (91, 94, 94)
    if name == 'slats' and x % 16 < 5:
        base = (42, 43, 41)
    if name == 'stripe' and (x + y//2) % 32 < 17:
        base = (28, 27, 24)
    if name == 'arrows' and (x - abs(y-48)//2) % 40 < 22:
        base = (45, 50, 55)
    if name == '07' and stencil(x-15, y-27, '07', 6, 5, 7):
        base = (255, 246, 213)
    if name == 'mark':
        if stencil(x-15, y-33, 'SAR', 6, 3, 5) or abs(y-48) in (22, 23):
            base = (255, 248, 229)
    if name == 'deck' and 28 < x < 67 and 19 < y < 76:
        base = (10, 11, 13) if x % 8 < 6 else (102, 106, 107)
    # Noise elongated along the direction of airflow and accumulating in seams.
    age = math.sin(17*x + y*.05) * 3 + math.sin(3*x + y*.11) * 2 + noise
    factor = .43 if edge <= 3 else 1 - .26 * math.exp((4-edge)/7)
    if wear > 1:
        base, factor = ((39, 40, 42), .8) if wear == 2 else ((182, 180, 163), .85)
    if name not in ('07', 'mark', 'stripe') and y in (16, 17) and 12 < x < 36:
        factor *= .53
    if 3 < edge < 7 and rng.random() < .18:
        base, factor = (165, 163, 156), 1
    bolt = (min(x, 95-x)-9)**2 + (min(y, 95-y)-9)**2
    if bolt <= 6:
        factor = .29 if bolt > 2 else 1.5
    bevel = (49 if edge == 4 else -23 if edge == 5 else 0)
    return [v*factor + age for v in base], bevel, int(age*1.6)


def paint(art):
    lists = [[], [], []]
    names = list(PAINT)
    rng = random.Random(art.SEED)
    damage = {}
    for name in names:
        # Pit the enamel, with larger chips near metal edges.
        chips = damage[name] = [bytearray(TILE) for _ in range(TILE)]
        for _ in range(90):
            x = rng.randrange(2, TILE-3)
            y = rng.randrange(2, TILE-3)
            length = rng.randrange(1, 10) if min(x,y,95-x,95-y) < 14 else 2
            for i in range(y, min(TILE, y+length)):
                chips[i][x] = rng.randrange(1, 4)
                chips[i][x+1] = rng.randrange(1, 4)
    for row in range(COLS):
        for y in range(TILE):
            colour, normal, finish = (bytearray() for _ in lists)
            for name in names[row*COLS:row*COLS+COLS]:
                rgb, roughness, metal = PAINT[name]
                base = bytes.fromhex(rgb)
                for x in range(TILE):
                    tint, rim, wear = print_plate(name, x, y, base, rng, damage[name][y][x])
                    colour.extend(max(0, min(255, round(v))) for v in tint)
                    normal.extend((128+rim*((x>90)-(x<6)), 128+rim*((y<6)-(y>90)), 255))
                    finish.extend((0, max(0, min(255, roughness+wear)), metal))
            for rows, line in zip(lists, (colour, normal, finish)):
                rows.append(line)
    for name, rows in zip(('plate', 'normal', 'finish'), lists):
        art.png('kestrel-'+name, TILE*COLS, TILE*COLS, rows)


class Kestrel:
    def __init__(self, art):
        self.art = art
        self.mesh = art.Mesh('kestrel-plate')
        self.side = 1

    def face(self, points, name, *, flip=False):
        row, col = divmod(list(PAINT).index(name), COLS)
        corners = [(0, 1), (1, 1), (1, 0), (0, 0)]
        uv = [((col + .03+.94*(1-u if flip else u))/COLS, (row+.03+.94*v)/COLS)
              for u, v in corners[:len(points)]]
        if name == 'mark':
            uv = uv[2:] + uv[:2]
        if name in ('ice', 'cyan', 'blue'):
            # Stay off the neighbouring tile even on the tiny radial wedges.
            uv = [((col+.35+.3*u)/COLS, (row+.35+.3*v)/COLS) for u, v in corners[:len(points)]]
        if self.side < 0:
            points = [(-x, y, z) for x, y, z in reversed(points)]
            uv.reverse()
        # A continuous bright ceramic diffuser covers the hot core. The
        # fixture material has no emission, so keep its normal facing skylight.
        if name == 'ice' and min(p[2] for p in points) > .94:
            self.mesh.face(points, uv=uv, normals=[self.art.unit((.25,.78,1))]*len(points))
        elif len(points) == 4:
            # Even mildly twisted panels on a tapered wing need their own normals.
            self.mesh.face(points[:3], uv=uv[:3])
            self.mesh.face([points[i] for i in (0, 2, 3)], uv=[uv[i] for i in (0, 2, 3)])
        else:
            self.mesh.face(points, uv=uv)

    def shell(self, profiles, colours, ends=None):
        """Loft sections ordered CCW as seen from the positive end of the axis."""
        n = len(profiles[0])
        assert len(profiles) == len(colours)+1
        for a, b, names in zip(profiles, profiles[1:], colours):
            for i in range(n):
                j = (i+1) % n
                name = names if isinstance(names, str) else names[i]
                flip = name == '07' and self.side < 0
                self.face([a[i], a[j], b[j], b[i]], name, flip=flip)
        if ends:
            for loop, name in zip((profiles[0][::-1], profiles[-1]), ends):
                if name:
                    center = tuple(sum(axis)/n for axis in zip(*loop))
                    for i in range(n):
                        self.face([loop[i-1], loop[i], center], name)

    def hull(self):
        # z, half-beam, keel depth, shoulder level, roof level, roof half-width.
        profiles, paint = [], []
        for z, w, d, h, top, cap, skin, roof in [
            (-1.47,.05,.038,.023,.047,.03,'',''),
            (-1.36,.104,.082,.04,.078,.067,'coal','bone'),
            (-1.12,.166,.126,.089,.125,.11,'hull','bone'),
            (-1.07,.177,.14,.091,.132,.113,'orange','coal'),
            (-.81,.238,.174,.117,.257,.122,'bone','glass'),
            (-.79,.245,.178,.118,.262,.122,'ash','coal'),
            (-.56,.283,.193,.133,.281,.124,'bone','glass'),
            (-.48,.29,.206,.143,.275,.125,'orange','coal'),
            (-.32,.314,.223,.142,.258,.139,'hull','bone'),
            (.12,.344,.239,.147,.224,.141,'bone','deck'),
            (.27,.341,.245,.141,.196,.134,'hull','orange'),
            (.51,.322,.234,.13,.177,.123,'ash','hull'),
            (.73,.286,.187,.109,.143,.124,'coal','vent'),
            (.80,.238,.142,.087,.116,.127,'steel','coal'),
            (.88,.206,.113,.067,.088,.131,'coal','orange'),
        ]:
            path = [(w,0), (.91*w,h), (.72*w,h+.011), (cap,top),
                    (-cap,top),(-.72*w,h+.011),(-.91*w,h),(-w,0),
                    (-w*.87,-.71*d),(-w*.54,-d),(w*.54,-d),(w*.87,-.71*d)]
            profiles.append([(x,y,z) for x,y in path])
            if skin:
                side = [skin, 'steel' if skin == 'hull' else skin, roof]
                paint.append(side+['mark' if z == .27 else roof]+side[::-1]+['coal','hull','jet','hull','coal'])
        self.shell(profiles, paint, ('jet',None))
        # Recessed rear hatch, port and starboard light clusters.
        def bezel(w,h,z):
            path = [(w,0),(w,h*.64),(w,h),(.88*w,h),
                    (-.88*w,h),(-w,h),(-w,.64*h),(-w,0),
                    (-w,-h),(-.88*w,-h),(.88*w,-h),(w,-h)]
            return [(x,y,z) for x,y in path]
        frame = [profiles[-1],bezel(.172,.084,.912),bezel(.163,.082,.922),
                 bezel(.136,.072,.922),bezel(.133,.07,.917)]
        lamps = ['amber','coal','coal','jet','coal','coal','amber','jet','coal','stripe','coal','jet']
        self.shell(frame, ['hull','steel',lamps,'jet'])
        a = frame[-1]
        self.face([a[9],a[10],a[3],a[4]], '07')
        for side in ([11,0,1,2,3,10],[5,6,7,8,9,4]):
            for i in range(4):
                self.face([a[side[-1]], a[side[i]], a[side[i+1]]], 'coal')

    def deck(self):
        # Exposed hydraulics for the cargo hatch.
        sections, paint = [], []
        for z, x, y, w, h, skin in [
            (.27,.134,.196,.032,.006,''),
            (.32,.151,.183,.043,.033,'steel'),
            (.45,.155,.171,.042,.032,'vent'),
            (.51,.156,.163,.039,.037,'orange'),
            (.53,.153,.161,.037,.036,'steel'),
            (.722,.145,.132,.029,.026,'coal'),
            (.766,.143,.124,.026,.023,'silver'),
            (.81,.141,.112,.024,.021,'jet'),
        ]:
            path = [(1,0),(.71,1),(-.78,1),(-1,0),(-.89,-1),(.89,-1)]
            sections.append([(x+w*u,y+h*v,z) for u,v in path])
            if skin:
                paint.append(['hull',skin,'coal','jet','jet','jet'])
        # Root of the actuator cover meets the engine deck.
        sections[0][1] = (.134,.196,.27)
        self.shell(sections,paint,(None,'amber'))
        # Twin return pipes. Each flares into a coupler at the deck.
        for anchor in (1,2):
            x0,y0,z0 = sections[4][anchor]
            rings = []
            for z, r in [(z0,.012),(.558,.012),(.561,.008),(.682,.008),
                         (.688,.011),(.72,.011),(.748,.008)]:
                t = (z-z0)/(.748-z0)
                x = x0-.008*t
                y = y0-.045*t+r
                rings.append([(x+r*math.sin(math.tau*i/8),y-r*math.cos(math.tau*i/8),z)
                              for i in range(8)])
            self.shell(rings,['coal','silver','heat','chrome','hull','steel'],(None,'jet'))

    def fairing(self):
        # Box spars run from the canopy sills into the intake shoulders.
        # The inset heat exchangers sit below two long enamel panels.
        sections, paint = [], []
        for z, x, y, w, h, skin, inset in [
            (-.81,.238,.052,.022,.035,'',''),
            (-.68,.289,.067,.049,.043,'steel','ash'),
            (-.625,.306,.075,.069,.056,'orange','orange'),
            (-.412,.348,.084,.093,.088,'bone','vent'),
            (-.17,.355,.101,.132,.102,'hull','steel'),
            (-.137,.355,.101,.136,.105,'jet','jet'),
            (.17,.359,.099,.149,.112,'bone','deck'),
            (.225,.359,.098,.148,.108,'ash','coal'),
            (.396,.363,.092,.146,.11,'orange','slats'),
            (.628,.359,.067,.133,.091,'coal','heat'),
            (.694,.349,.052,.121,.081,'steel','steel'),
            (.78,.328,.04,.089,.056,'hull','jet'),
        ]:
            path = [(1,-.82),(.91,.65),(.64,1),(.2,1),(.11,.87),
                    (-.32,.81),(-.42,.91),(-.81,.92),(-1,.38),(-.98,-1),(0,-1)]
            sections.append([(x+w*u,y+h*v,z) for u,v in path])
            if skin:
                paint.append(['hull','steel',skin,'coal',inset,'coal',skin,'ash','coal','coal','jet'])
        sections[0][10] = (.238,0,-.81)
        self.shell(sections,paint,('steel','vent'))

    def wing(self):
        sections, paint = [], []
        # Vary chord and dihedral independently. Narrow outer control surfaces.
        for x, y, leading, trailing, thick, skin, flap in [
            (.29,0,-.48,.66,.102,'',''),
            (.36,0,-.34,.698,.098,'steel','jet'),
            (.88,0,-.08,.762,.084,'hull','coal'),
            (.96,-.007,.014,.783,.075,'coal','steel'),
            (1.094,-.029,.208,.804,.062,'bone','hull'),
            (1.129,-.034,.254,.815,.058,'coal','jet'),
            (1.245,-.058,.416,.856,.042,'orange','rust'),
            (1.272,-.061,.451,.865,.037,'bone','ash'),
            (1.313,-.064,.51,.873,.031,'orange','rust'),
            (1.35,-.056,.586,.899,.018,'coal','coal'),
        ]:
            cross = [(0,0),(.09,.74),(.36,1),(.74,.58),(.76,.38),(.79,.48),
                     (.96,.23),(1,0),(.92,-.21),(.31,-.82),(.09,-.58)]
            sections.append([(x,y+thick*h,leading+u*(trailing-leading)) for u,h in cross])
            if skin:
                paint.append(['silver',skin,skin,'jet','steel',flap,'chrome','jet','coal',skin,'hull'])
        self.shell(sections, paint, ('jet','jet'))
        # Streamlined housings for navigation lamps.
        lamp = 'amber' if self.side < 0 else 'signal'
        pods = []
        for z,r in [(.44,.008),(.51,.028),(.55,.032),(.65,.037),(.68,.036),
                    (.83,.034),(.866,.032),(.894,.028),(.92,.026),(.93,.02)]:
            pods.append([(1.313+r*math.sin(math.tau*i/10),-.036-r*math.cos(math.tau*i/10),z)
                         for i in range(10)])
        self.shell(pods,['coal','silver','hull',lamp,'orange','ash','coal','silver',lamp],('steel',lamp))

    @staticmethod
    def polar(z, r, step):
        angle = step*math.tau/32
        return (ENGINE_X+r*math.cos(angle), r*math.sin(angle), z)

    def engine(self):
        sections, paint = [], []
        # Trace from intake hub, over compressor and insulated cowling, then
        # back down inside the vectored nozzle to its luminous ceramic core.
        for z, radius, skin in [
            (-.435,.035,''),(-.36,.063,'steel'),(-.35,.067,'jet'),
            (-.345,.176,('coal','silver')),(-.493,.19,'jet'),
            (-.518,.202,'steel'),(-.518,.222,'silver'),(-.478,.246,'bone'),
            (-.456,.248,'coal'),(-.34,.26,'orange'),(-.321,.26,'rust'),
            (-.08,.26,('hull','hull','vent','coal')),
            (-.041,.263,'coal'),(.032,.268,'bone'),(.04,.265,'jet'),
            (.31,.271,('bone','bone','bone','bone','bone','ash','ash','bone')),
            (.325,.27,'coal'),(.478,.259,'orange'),(.506,.258,'bone'),
            (.53,.256,'steel'),(.555,.236,'jet'),(.583,.238,'heat'),
            (.614,.244,'silver'),(.646,.244,('coal','slats')),
            (.674,.237,'jet'),(.695,.244,'steel'),(.716,.243,'chrome'),
            (.733,.234,'heat'),(.83,.226,('steel','coal')),
            (.847,.227,'jet'),(.867,.228,'silver'),
            (.98,.20,('coal','steel')), (EXHAUST_Z,.192,'chrome'),
            (EXHAUST_Z,.183,'jet'),(1.007,.174,'silver'),
            (1.007,EXHAUST_RADIUS,'blue'),(.982,.152,'cyan'),
            (.979,.139,('ice','ice','ice','cyan')),(.977,.129,('steel','blue')),
            (.964,.118,'blue'),
            (.96,.107,'cyan'),(.958,.096,'ice'),(.958,.03,'ice')
        ]:
            sections.append([self.polar(z,radius,i) for i in range(32)])
            if skin:
                paint.append([skin[i % len(skin)] for i in range(32)] if isinstance(skin, tuple) else skin)
        self.shell(sections, paint, ('silver','ice'))
        for step in range(0,32,2):
            # Two-stage turbine actuators wrap around the thrust collar.
            rails = []
            for z, r, width, height in [
                (.53,.256,.52,.008),(.58,.253,.54,.017),
                (.728,.242,.53,.019),(.746,.241,.52,.011),
                (.86,.227,.43,.01),(.982,.201,.35,.006)
            ]:
                rails.append([self.polar(z,r,step),self.polar(z,r+height,step+.1),
                              self.polar(z,r+height,step+width-.1),self.polar(z,r,step+width)])
            self.shell(rails,['coal','steel','silver','heat','steel'],('jet','jet'))

    def fin(self):
        # A raked rudder on each nacelle. Its lower root sits inside the cowling.
        x0,y0,_ = self.polar(.032,.268,4)
        profiles, paint = [], []
        for y, center, leading, trailing, w, skin in [
            (y0,x0,.032,.651,.044,''),
            (.256,.851,.108,.693,.041,'coal'),
            (.301,.883,.178,.729,.038,'steel'),
            (.489,1.005,.489,.849,.026,'hull'),
            (.519,1.025,.554,.878,.023,'bone'),
            (.59,1.067,.693,.93,.018,'orange'),
            (.613,1.08,.734,.943,.014,'coal'),
        ]:
            path = [(0,0),(-1,.24),(-.82,.81),(-.43,1),(.43,1),(.82,.81),(1,.24)]
            profiles.append([(center+w*u,y,leading+v*(trailing-leading)) for u,v in path])
            if skin:
                panel = '07' if skin=='hull' else skin
                paint.append(['silver',panel,skin,'orange' if skin=='hull' else skin,skin,panel,skin])
        self.shell(profiles, paint, ('jet', 'silver'))


def build(art):
    paint(art)
    craft = Kestrel(art)
    craft.hull()
    for craft.side in (1, -1):
        craft.fairing()
        craft.deck()
        craft.wing()
        craft.engine()
        craft.fin()
    craft.mesh.export('kestrel','Kestrel R-07 twin turbine rescue interceptor in chipped civil service livery',
                      normal_map='kestrel-normal', finish_map='kestrel-finish')
    return ['kestrel']
