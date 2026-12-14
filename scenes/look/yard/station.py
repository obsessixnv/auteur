"""Join the landing and the bonded store. All sizes in metres."""
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
from shutil import copyfile
import subprocess
import sys

HERE = Path(__file__).resolve().parent
RAIL = HERE.parent/"crossing"
sys.path.insert(0, str(RAIL))
import workshop as shop
from workshop import Bench, RGB, turn_x, turn_y, turn_z, vec, mix, mul
from printing import Press
from coats import maps

SEED = 51029
# Main timbers, framing, painted shutters, dark metal, roof, brass, trim.
COATS = {
    "stylised": ("2499A6", "14405B", "F44534", "17354C", "DE3929", "FFC149", "FFF1CE"),
    "semi-realistic": ("B47B43", "533227", "307576", "24383C", "A4422A", "E6A947", "F8DFAB"),
    "realistic": ("805333", "412920", "305461", "213037", "55372C", "BA823B", "E3CA9C"),
}


def signboards(out, style):
    labels = dict(row.split(" ", 1) for row in (HERE/"station.strings").read_text().splitlines()
                  if row and row[0] != "#")
    ink, brass = RGB(COATS[style][6]), RGB(COATS[style][5])
    base = RGB({"stylised":"C6201F", "semi-realistic":"943623", "realistic":"1A3A46"}[style])
    for name, width, height in [("station", 864, 156), ("gate", 312, 406)]:
        pen = Press(width, height)
        if name == "station":
            for y in (10, height-10):
                pen.stroke((8, y), (width-8, y), 5, brass)
            pen.text(labels["name"], 432, 80, 68, ink, 11.5, space=9.6)
            for x in (47, width-47):
                pen.circle(x, 78, 28, 4, brass)
                pen.path([(x-19, 86), (x-8, 70), (x, 81), (x+8, 62),
                          (x+20, 86), (x-19, 86)], 4.5, ink)
        else:
            for x in (11, width-11):
                pen.stroke((x, 0), (x, height), 12, brass)
            for y in (23, 236, 381):
                pen.stroke((0, y), (width, y), 15, brass)
            for x in (79, 156, 233):
                for y in (89, 169):
                    pen.stroke((x, y-15), (x, y+15), 42, ink)
                    pen.stroke((x, y-15), (x, y+15), 36, RGB("4C7280"))
                    pen.stroke((x-8, y+10), (x+6, y-14), 3, RGB("BCE6EF"))
            pen.text(labels["freight"], 156, 300, 59, ink, 9.5)
            pen.text(labels["height"], 156, 350, 15, ink, 2.8)
            pen.stroke((284, 208), (284, 261), 18, RGB("242C36"))
            pen.stroke((281, 218), (281, 250), 6, ink)

        def paint(u, v):
            grain = shop.N(u,v,173,101)
            chip = max(0, grain-.63) * (0 if style == "stylised" else 1.8)
            c = pen.colour(int(u*width), int(v*height), base)
            return mix(mul(c, 1+.067*grain), brass, chip), .17*float(c != base)-.3*chip, 94+42*chip, 0
        maps(name, width, height, paint, .9)
    subprocess.run(["node", HERE/"deck.mjs", out, style, str(SEED)], check=True)


def cedar():
    # Weathered boards for the cabin, at a coarser scale than the surveyor's
    # desk. Cut each tongue and groove into both the pigment and the relief.
    from coats import bark
    def board(u, v):
        row = int(v*6)
        course = (v*6)%1
        edge = min(course, 1-course)
        seam = min(1., edge*29)
        cut = min(1., edge*7)
        hue = shop.N(row/6,.311,6,9)
        grain, f, split = bark((u+.3*row)%1,v)
        fade = .4*shop.N(u,v,11,45)+.3*shop.N(u,v,3,7)
        rgb = mix((174,103,63),(164,158,142),.21+.46*fade-.18*hue)
        value = (.41+.59*seam)*(1+.175*hue+.58*grain+.077*f+.092*fade)
        h = .46*seam+.053*cut+.18*hue+.53*grain+split
        return mul(rgb,value), h, 173+8*f-19*grain+18*fade, 0
    maps("siding",512,256,board,1.03)


def finishes(out, style):
    shop.MODELS = shop.forms.MODELS = shop.paint.MODELS = out
    shop.SEED = SEED
    shop.EXTENT.update(deck=(20,15), timber=(2.84,.731), siding=(4.5,1.3),
                       roof=(2.4,1.8), paintwork=(1.34,.51))
    # Material assignments never affect the collision shape or body count.
    if style == "stylised":
        for tag in ("timber","siding","roof","paintwork"):
            for suffix, rgb in [("", (255,255,255)), ("-relief", (128,128,255)),
                                ("-finish", (0,167,0))]:
                shop.paint.picture(tag+suffix, 4, 4, [[rgb]*4]*4)
    else:
        for tag, src in [("timber","wood"), ("siding","worn"), ("roof","tile"),
                         ("paintwork","wood")]:
            if style == "realistic" and tag == "siding":
                cedar()
                continue
            for suffix in ("", "-relief", "-finish"):
                if style == "semi-realistic" or tag == "roof":
                    source = HERE.parent/"semi-realistic"/"models"/(src+suffix+".png")
                else:
                    ext = {"":"-colour", "-relief":"-normal", "-finish":"-finish"}[suffix]
                    stem = "lacquer" if tag == "paintwork" else "timber"
                    source = HERE.parent/"realistic"/(stem+ext+".png")
                copyfile(source, out/(tag+suffix+".png"))
    for name in ("cherry", "brass", "steel", "pane", "ivory", "granite", "sunrise"):
        for suffix in ("", "-relief", "-finish"):
            f = name+suffix+".png"
            copyfile(RAIL/"models"/f, out/f)
    signboards(out, style)


def roof(w, timber, red, ivory):
    # Low metal half roofs cover the two ticket halls. A centre gable
    # protects the sign and leaves light above the freight door.
    w.plank((0,3.98,-8.84),(18,.16,3.99),"roof",red,turn_x(.069),.02)
    w.plank((0,3.79,-6.85),(18,.25,.19),"cherry")
    w.plank((0,3.693,-6.735),(18,.071,.036),"ivory")
    for x in range(-8,9):
        w.plank((x,3.646,-7.41),(.135,.138,1.58),"timber",timber,turn_x(.069))
    for side in (-1,1):
        a,b = (0,4.96,-6.75),(side*3.06,3.85,-6.75)
        w.post(a,b,.19,1.98,"roof",red,.019)
        w.post((0,4.84,-5.75),(side*3.02,3.74,-5.75),.18,.1,"cherry")
        w.post((0,4.94,-5.69),(side*3.02,3.84,-5.69),.049,.054,"ivory")
        for i in range(7):
            x = .19+i*.382
            h = 1.095-.364*x
            w.plank((side*x,3.75+h/2,-6.37),(.38,h,.116),"siding",timber)
        w.post((side*2.7,3.69,-6.14),(side*1.1,4.32,-6.14),.125,.11,"ivory",ivory)
    w.plank((0,4.18,-6.04),(2.14,.58,.076),"sunrise")
    w.plank((0,3.41,-6.33),(5.72,.972,.178),"station",bevel=.031)
    for x in (-2.67,2.67):
        w.plank((x,3.584,-6.96),(.126,.13,1.39),"steel")


def windows(w, x, trim, shutter, metal):
    hall = w.child((x,2.13,-7.76))
    hall.plank((0,0,.03),(2.31,1.46,.11),"steel",metal)
    hall.plank((0,0,.095),(2.22,1.36,.043),"pane")
    for t in range(-2,3):
        hall.plank((t*.556,0,.151),(.082 if abs(t)==2 else .045,1.41,.1),"ivory",trim)
    for t in (-1,0,1):
        hall.plank((0,t*.686,.151),(2.31,.063 if t else .042,.105),"ivory",trim)
    hall.plank((0,-.766,.175),(2.55,.092,.35),"ivory",trim)
    for s in (-1,1):
        panel = hall.child((s*1.44,.0,.072),turn_y(.13*s))
        panel.plank((0,0,0),(.49,1.41,.067),"paintwork",shutter)
        for t in (-1,1):
            panel.plank((0,t*.597,.051),(.5,.103,.052),"steel",metal)
        panel.plank((0,0,.06),(.212,.212,.04),"ivory",trim,turn_z(pi/4))
    # A short, striped sun shade, with a matching valance.
    for i in range(-4,5):
        tone = "cherry" if i%2==0 else "ivory"
        hall.plank((i*.31,1,.445),(.31,.054,.78),tone,q=turn_x(.347))
        hall.plank((i*.31,.804,.815),(.31,.142,.037),tone,bevel=.013)


def fence(w, pos, yaw, bays, trim, metal):
    rail = w.child(pos,turn_y(yaw))
    extent = 2*bays
    for i in range(bays+1):
        rail.plank((-bays+2*i,.573,0),(.148,1.156,.156),"timber",trim)
        rail.plank((-bays+2*i,1.159,0),(.194,.095,.189),"cherry")
    for h in (.34,.669,1.046):
        rail.plank((0,h,0),(extent,.096,.112),"steel" if h<1 else "cherry",metal if h<1 else None)


def architecture(style):
    w = Bench()
    wood, dark, shutters, metal, red, brass, cream = COATS[style]
    timber = dark if style=="stylised" else "E3D0B9"
    cladding = wood if style=="stylised" else ("FFDCBA" if style=="semi-realistic" else "FFEEE0")
    trim = cream if style=="stylised" else "FCEDDD"
    # One uninterrupted contact surface below all four walkers.
    w.plank((0,-.107,-.5),(20,.214,15),"deck",bevel=0)
    w.plank((0,.28,-8.35),(17.65,.56,4.9),"siding",cladding)
    for n in range(4):
        h = .14*(n+1)
        w.plank((-4.5,h/2,-4.5-.4*n),(2.45,h,.4),"timber",timber)
    slope = atan2(.56,2.4)
    w.plank((4.5,.28-.065*cos(slope),-4.7-.065*sin(slope)),
            (2.43,.13,hypot(.56,2.4)),"siding",cladding,turn_x(slope))
    # Slim edge rails and a bright nosing below the walking surface.
    for side in (-1,1):
        for centre, near, far, h in [(-4.5, -4.31, -5.93, .12), (4.5, -3.51, -5.93, 0)]:
            x = centre+side*1.206
            for z, level in ((near,h),(far,.56)):
                w.plank((x,(level+.94)/2,z),(.075,level+.94,.083),"steel")
                w.pin((x,level+.962,z),.067,.105,"brass",q=turn_x(pi/2))
            w.post((x,h+.928,near),(x,1.488,far),.091,.085,"cherry",bevel=.012)
            w.wire((x,h+.492,near),(x,1.052,far),.015,"steel")
    for n in range(4):
        w.plank((-4.5,.14*(n+1)-.027,-4.302-.4*n),
                (2.31,.048,.009),"ivory",brass,bevel=.002)
    for s in (-1,1):
        x = 4.5+s*1.119
        w.plank((x,.28-.003*cos(slope),-4.7-.003*sin(slope)),
                (.093,.009,hypot(.56,2.4)),"ivory",brass,turn_x(slope),bevel=.002)
    # Room to push through the door, including a real room behind it.
    w.plank((0,2.15,-10.65),(17.16,3.2,.26),"siding",cladding)
    for s in (-1,1):
        w.plank((s*8.46,2.15,-9.29),(.26,3.2,2.71),"siding",cladding)
        w.plank((s*4.74,2.15,-7.93),(7.7,3.2,.34),"siding",cladding)
        for x in (1.016,4.66,8.36):
            w.plank((s*x,2.13,-7.686),(.234,3.26,.32),"timber",timber)
        for x in (2.829,6.478):
            windows(w,s*x,trim,shutters,metal)
        for h in (.75,3.41):
            w.plank((s*4.73,h,-7.723),(7.69,.2,.24),"timber",timber)
        # Porch supports sit behind the edge of the landing.
        for x in (1.61,7.53):
            w.plank((s*x,2.088,-6.63),(.197,3.05,.219),"timber",timber)
            w.plank((s*x,.746,-6.63),(.297,.352,.335),"granite")
            for t in (-1,1):
                w.post((s*x,3.02,-6.655),(s*x+t*.695,3.646,-6.655),.124,.142,"timber",timber)
        fence(w,(s*9.65,0,-.5),pi/2,7,trim,metal)
        fence(w,(s*1.505*4,0,6.759),0,3,trim,metal)
    w.plank((0,3.3,-7.95),(1.78,.86,.29),"timber",timber)
    fixed = w.plank((-.986,1.73,-7.585),(.179,2.34,.206),"steel")
    # A 50 mm leaf clears the inner beam at x = -.885 throughout its swing.
    door = w.plank((0,1.702,-7.57),(1.70,2.235,.05),"gate",bevel=.013)
    roof(w,timber,red,trim)
    return fixed, door


def build(out, style):
    dest = out/"models"
    dest.mkdir()
    finishes(dest, style)
    fixed, door = architecture(style)
    lines = []
    def owner(i):
        return 1 if i==1 else 1000+i
    for line in shop.world:
        if not line or not line[0].isdigit():
            continue
        key, field = line.split(".",1)
        key = int(key)
        if key == door and field == "body static":
            field = "body dynamic"
        lines.append(f"{owner(key)}.{field}")
    lines += [f"{owner(door)}.mass 21", f"1900.joint revolute {owner(fixed)} {owner(door)}",
              "1900.anchor1 .136 -.028 .015", "1900.anchor2 -.85 0 0", "1900.axis 0 1 0",
              "1900.limits -1.51 1.51"]
    for recipe in dest.glob("*.recipe"):
        recipe.write_text(recipe.read_text().replace("Cima Alta,", f"Sonnenpass {style},"))
    print(f"{style} ticket hall and deck {len(shop.bodies)} parts, hinged door {owner(door)}")
    return lines
