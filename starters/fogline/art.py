"""Paint a new layered harbor. Reuse only the generic canvas and mesh writer."""
from math import tan, radians, sin
from random import Random
from starters.comet.paint import Sheet, png, blend

NIGHT = "141833"
ROSE = "f8675d"
AMBER = "ffbd5b"
MINT = "55efd0"
WHITE = "fff2c2"


def horizon():
    p = Sheet(640, 360)
    rng = Random(707)
    for y in range(360):
        sky = blend("0d1d45", "663a75", min(1, y/124)) if y<124 else blend("663a75", "ff9e74", min(1, (y-124)/70))
        p.rect(0, y, 640, 1, sky if y<190 else blend("3b5279", "0b1936", min(1, (y-190)/140)))
    p.glow(293, 155, 148, "ffc98a", .8)
    for _ in range(160):
        u, v = rng.randrange(640), rng.randrange(130)
        r = rng.choice([0, 0, 0, 1, 2])
        p.line(u-r, v, u+r, v, "caabdd")
        p.line(u, v-r, u, v+r, WHITE)
    p.oval(293, 148, 49, 49, "ffd38f")
    p.oval(293, 146, 49, 47, "ffe8ad")
    for j in [154, 161, 171, 174, 182]:
        p.rect(244, j, 98, 1 if j<170 else 2, "ffb67c")
    for _ in range(27):
        u, v = rng.randrange(640), rng.randrange(77, 149)
        col = blend("604973", "f4a087", rng.random()*.65)
        for t in range(rng.randrange(2, 5)):
            p.oval(u+rng.randrange(-37, 32), v+rng.randrange(-3, 4), rng.randrange(14, 41), rng.randrange(1, 4), col)
    for level, hue in enumerate(["705080", "463c69", "242b50"]):
        for x in range(640):
            u = x+49*level
            height = 12+26*abs(320-x)/320+12*sin(u*.044)+6*sin(u*.077)+10*sin(u*.014)+rng.randrange(4)
            lower = int(186+level*5-height*(.85**level))
            p.rect(x, lower, 1, 191-lower, hue)
    # Chimneys, terraced homes and window light on the two promontories.
    for u in list(range(3, 211, 12))+list(range(400, 641, 11)):
        y = 177-rng.randint(0, 16)
        p.rect(u, y, 11, 190-y, NIGHT)
        p.poly(NIGHT, (u-2, y), (u+6, y-6), (u+12, y))
        if rng.random()<.42:
            p.rect(u+6, y-8, 3, 7, NIGHT)
        for t in range(y+2, 189, 6):
            if rng.random()>.4:
                p.rect(u+3, t, 3, 3, AMBER)
    # Pier and striped lighthouse.
    p.poly(NIGHT, (438, 190), (454, 178), (504, 163), (567, 179), (617, 192))
    p.poly("d74157", (490, 170), (496, 98), (515, 98), (524, 170))
    for j in range(3):
        y = 103+j*24
        p.poly(WHITE, (496-j*2, y), (516+j*2, y), (518+j*2, y+12), (494-j*2, y+12))
        p.rect(505, y+3, 4, 7, NIGHT)
    p.rect(487, 96, 38, 5, NIGHT)
    p.rect(494, 76, 23, 20, NIGHT)
    p.rect(497, 79, 17, 14, AMBER)
    p.rect(503, 78, 4, 16, WHITE)
    p.poly(NIGHT, (487, 77), (506, 62), (524, 77))
    p.line(506, 65, 506, 46, NIGHT, 1)
    p.poly(ROSE, (505, 46), (488, 51), (505, 54))
    p.glow(505, 86, 59, "ffcb81", .76)
    p.oval(505, 86, 5, 5, WHITE)
    for x in range(436, 501, 13):
        p.line(x, 186, x, 192, NIGHT)
    for _ in range(780):
        x, y = rng.randrange(640), rng.randrange(192, 360)
        col = rng.choice(["304971", "548aa0", "39375e"])
        if abs(x-294)<(y-118)*.36:
            col = rng.choice(["e78c7a", "c97179", "ffbe80"])
        elif abs(x-505)<22:
            col = rng.choice(["ffb769", "de5d69"])
        p.rect(x, y, rng.randrange(2, 21), 1, col)
    for x, y in [(175, 103), (190, 98), (187, 112), (378, 139), (393, 134)]:
        p.line(x-5, y-2, x, y+1, NIGHT)
        p.line(x, y+1, x+5, y-3, NIGHT)
    return p


def tender():
    p = Sheet(100, 70)
    p.oval(50, 60, 45, 5, "1b2850")
    p.oval(57, 60, 42, 1, "71c4cd")
    p.poly(NIGHT, (6, 40), (61, 40), (95, 34), (81, 57), (17, 57))
    p.poly(ROSE, (11, 44), (64, 44), (89, 39), (79, 53), (20, 53))
    p.poly(WHITE, (6, 39), (63, 39), (95, 33), (94, 38), (64, 43), (6, 43))
    p.line(18, 53, 79, 53, "982c4b")
    p.rect(32, 21, 34, 18, NIGHT)
    p.rect(35, 21, 28, 18, "feb765")
    p.rect(28, 18, 42, 5, NIGHT)
    p.rect(24, 7, 9, 31, NIGHT)
    p.rect(25, 11, 7, 6, ROSE)
    p.line(54, 18, 54, 4, NIGHT, 1)
    p.poly(MINT, (53, 5), (39, 7), (53, 10))
    for x in (38, 47, 56):
        p.rect(x, 25, 6, 8, "293957")
        p.rect(x+1, 26, 4, 5, WHITE)
    for x in (32, 49, 66):
        p.oval(x, 47, 5, 5, NIGHT)
        p.oval(x, 47, 2, 2, "576782")
    p.rect(68, 22, 6, 4, WHITE)
    return p


def buoy(col):
    p = Sheet(46, 66)
    p.oval(23, 58, 22, 4, NIGHT)
    p.oval(23, 57, 20, 2, MINT)
    p.poly(NIGHT, (2, 41), (43, 41), (37, 57), (9, 57))
    p.poly(col, (5, 44), (40, 44), (36, 53), (10, 53))
    p.rect(10, 48, 26, 3, WHITE)
    for x in (11, 34):
        p.line(x, 41, 23, 15, NIGHT, 2)
    p.rect(21, 27, 5, 15, NIGHT)
    p.rect(12, 27, 23, 4, NIGHT)
    p.oval(23, 12, 8, 7, NIGHT)
    p.rect(14, 12, 18, 15, NIGHT)
    p.rect(16, 12, 14, 13, col)
    p.rect(19, 14, 7, 9, WHITE)
    p.rect(10, 25, 26, 3, col)
    return p


def build(folder, distance, fov):
    folder.mkdir()
    png(folder, "normal", [["8080ff"]*2]*2)
    png(folder, "matte", [["00ff00"]*2]*2)
    rows = []
    for i, name, sheet, x, y, z, pivot in [
       (2, "harbor", horizon(), 0, 0, -1.636, (320, 180)),
       (10, "tender", tender(), -4.2, -1.02, 0, (50, 58)),
       (11, "port", buoy(ROSE), -5.86, -1.34, .2, (23, 56)),
       (12, "starboard", buoy(MINT), 5.86, -1.34, .2, (23, 56))]:
        size = 2*(distance-z)*tan(radians(fov/2))/360
        sheet.write(folder, name, size, pivot, solid=i==2)
        recipe = folder/(name+".recipe")
        recipe.write_text(recipe.read_text().replace("Comet Cafe", "Fogline"))
        rows.extend([f"{i}.body static", f"{i}.shape box {sheet.w*size:.5f} {sheet.h*size:.5f} 0.02",
                     f"{i}.position {x} {y} {z}", f"{i}.model art/{name}.gltf"])
    return "\n".join(rows)+"\n"
