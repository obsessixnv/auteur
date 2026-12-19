"""Compose three maritime lancets and two roses on the weathered district."""

import argparse
from copy import deepcopy
from math import cos, hypot, pi, sin, tau
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from authoring.architecture import Cartoon, build, read
from scenes.architecture.pave import weathered


INK = "111224"
DARK = "21173c"
RUBY = "a9152d"
SCARLET = "e6372c"
GARNET = "6a102a"
SAFFRON = "ffae25"
GOLD = "d7791e"
HONEY = "ffd660"
CREAM = "fff4c9"
PEARL = "ecf5f2"
SHADOW = "89b5ce"
COBALT = "193daf"
SEA = "0e749e"
JADE = "139aa1"
FOAM = "82e4d7"
INDIGO = "182466"
WINE = "66256b"
LANCET = [(150, 0), (267, 128), (300, 271), (300, 1024),
          (0, 1024), (0, 271), (33, 128)]


def box(x, y, w, h):
    return [v/2048 for v in (x, y, w, h)]


def ellipse(x, y, r, h=None, n=20, turn=0):
    return [(x+r*cos(turn+tau*i/n), y+(h or r)*sin(turn+tau*i/n)) for i in range(n)]


def q(start, *curves, steps=6):
    """Quadratic arcs through successive control/end pairs."""
    points = [start]
    for a, b, x, y in curves:
        u, v = points[-1]
        for j in range(1, steps+1):
            t = j/steps
            points.append((u*(1-t)**2+2*a*(1-t)*t+x*t*t, v*(1-t)**2+2*b*(1-t)*t+y*t*t))
    return points


def path(points):
    clean = [points[0]]
    for p in points[1:]:
        if hypot(p[0]-clean[-1][0], p[1]-clean[-1][1]) > .001:
            clean.append(p)
    return clean


def fill(c, hue, points, rim=0, raised=False, line=INK):
    points = path(points)
    c.fill(hue, points)
    if rim:
        c.stroke(line, rim, path(points+[points[0]]), raised=raised)


def line(c, points, width=4, hue=INK, raised=False):
    c.stroke(hue, width, path(points), raised=raised)


def jewel(c, x, y, r, hue, edge=3, facets=8):
    octagon = ellipse(x, y, r, n=facets)
    fill(c, hue, octagon, edge)
    fill(c, CREAM, [(x-r*.66, y), (x, y-r*.68), (x+r*.23, y-r*.44),
                    (x-r*.22, y-r*.31)])
    line(c, [(x+r*.57, y-r*.05), (x+r*.28, y+r*.39), (x-r*.18, y+r*.62)],
         edge*.65, DARK)


def star(c, x, y, r, hue=HONEY, count=4, angle=0, rim=1.6):
    points = []
    for i in range(2*count):
        a = i*pi/count+angle
        length = r*(.24 if i%2 else 1.)
        points.append((x+cos(a)*length, y+sin(a)*length))
    fill(c, hue, points, rim)


def halo(c, x, y, size, outer=RUBY):
    fill(c, GOLD, ellipse(x, y, size, n=32), 6, True)
    fill(c, HONEY, ellipse(x, y, size*.937, n=32), 2)
    fill(c, outer, ellipse(x, y, size*.844, n=32), 4, True)
    for i in range(24):
        a = tau*i/24
        u, v = cos(a), sin(a)
        r = size*.89
        line(c, [(x+u*(r-5), y+v*(r-5)), (x+u*(r+6), y+v*(r+6))], 2.8)
        if i%2:
            fill(c, "ffd679", ellipse(x-u*r, y-v*r, 2.8, n=6))


def sky(c, seed, focus, tones):
    rng = Random(seed)
    x, y = focus
    for i in range(22):
        def tip(j):
            t = tau*j/22-.11
            return (x+850*cos(t), y+850*sin(t))
        fill(c, tones[(i+seed)%len(tones)], [(x, y), tip(i), tip(i+1)])
        line(c, [(x, y), tip(i)], 3.8)
    for i in range(31):
        a, b = rng.uniform(27, 269), rng.uniform(96, 508)
        star(c, a, b, rng.uniform(3.2, 8.5), CREAM, rim=.6)


def keep(c, x, y, scale, hue):
    """A narrow roof, crenellation and a pair of tall lights."""
    def p(*points):
        return [(x+u*scale, y+v*scale) for u, v in points]

    fill(c, hue, p((-20, 50), (-17, -47), (15, -47), (17, 50)), 4.5)
    fill(c, "5b2554", p((3, -45), (15, -47), (17, 50), (3, 50)))
    fill(c, GARNET, p((-23, -43), (-6, -64), (0, -89), (6, -64), (22, -43)), 3.2)
    fill(c, SCARLET, p((-18, -46), (-6, -62), (0, -82), (0, -46)))
    line(c, p((0, -89), (0, -97)), 2.5)
    fill(c, HONEY, p((-27, -35), (-27, -43), (-17, -43), (-17, -38), (-6, -38),
                     (-6, -43), (4, -43), (4, -38), (11, -38), (11, -43), (22, -43),
                     (22, -35), (17, -28), (-19, -28)), 2.8)
    for u in (-11, -2):
        fill(c, DARK, p((u-3, 1), (u-3, -15), (u, -20), (u+3, -15), (u+3, 1)))
        line(c, p((u, -10), (u, -1)), 1.6, CREAM)


def tide(c, seed):
    rng = Random(seed)
    for row in range(10):
        y = 655+row*40
        offset = rng.uniform(-20, 20)
        surf = []
        for j in range(9):
            x = -115+offset+61*j
            surf.extend(q((x, y), (x+29, y+31, x+61, y)))
        fill(c, [SEA, INDIGO, JADE, COBALT][(row+seed)%4],
             surf+[(412, 1082), (-120, 1082)])
        line(c, surf, rng.uniform(3, 5))
        for j in range(6):
            x = -54+offset+61*j
            if (j+row)%3 != 1:
                line(c, q((x+6, y+13), (x+25, y+35, x+58, y+10)), 4.3,
                     FOAM if row%3 else CREAM)
            line(c, q((x+18, y+30), (x+31, y+40, x+53, y+25)), 2.1, INK)
        if row in (2, 4, 6, 8):
            line(c, surf, 4.9, INK, raised=True)


def crossing(c):
    """A lateen-rigged dispatch boat on an adverse tide."""
    sky(c, 71, (120, 335), [INDIGO, "2a54c3", SEA, "1e3491", WINE, COBALT])
    halo(c, 123, 332, 95, SCARLET)
    fill(c, SAFFRON, ellipse(123, 332, 57, n=18), 4.5)
    star(c, 123, 332, 54, CREAM, count=8)
    for x, y, size, hue in [(53, 620, 1.22, GOLD), (242, 600, 1.24, "efa74a"),
                             (207, 605, 1.62, "df8154"), (261, 621, .9, SAFFRON)]:
        keep(c, x, y, size, hue)
    tide(c, 0)
    # Mast hoops, braces and a forked pennant.
    line(c, [(120, 681), (136, 239)], 13, INK, raised=True)
    line(c, [(118, 681), (134, 241)], 5.2, GOLD)
    fill(c, RUBY, q((138, 243), (166, 225, 196, 249), (219, 262, 251, 246))+
         [(225, 270), (241, 289)]+q((241, 289), (212, 301, 190, 279),
                                      (163, 257, 135, 279)), 5, True)
    line(c, q((141, 252), (163, 238, 193, 259), (219, 274, 230, 263)), 3.8, SCARLET)
    jewel(c, 136, 233, 9.5, SAFFRON)
    line(c, [(40, 626), (127, 328), (243, 577)], 3.6)
    line(c, [(31, 468), (224, 301)], 11, INK, True)
    line(c, [(34, 466), (224, 301)], 4.2, HONEY)
    # Three strakes in the large pearl sail. The foremost edge bellies out.
    sail = q((123, 400), (184, 344, 215, 317), (256, 388, 245, 467),
             (240, 557, 184, 599), (177, 569, 119, 581), (149, 512, 123, 400))
    fill(c, PEARL, sail, 7, True)
    fill(c, "87b8d5", q((125, 403), (167, 437, 162, 497), (160, 562, 127, 576),
                         (146, 507, 125, 403)))
    fill(c, "e3af5b", q((215, 319), (198, 332, 174, 357), (245, 466, 184, 596),
                         (251, 547, 243, 439), (239, 370, 215, 319)))
    line(c, q((172, 356), (225, 446, 186, 562)), 3.8)
    line(c, q((145, 384), (188, 440, 158, 571)), 3.3, "515682")
    line(c, q((126, 400), (186, 380, 222, 345)), 3)
    line(c, q((130, 563), (153, 537, 215, 558)), 4.1)
    # Red embroidered compass on the mainsail.
    fill(c, RUBY, [(185, 394), (194, 451), (215, 462), (194, 476),
                   (187, 537), (171, 478), (146, 458), (171, 452)], 3.5)
    jewel(c, 184, 464, 12, HONEY)
    jib = q((41, 472), (91, 433, 116, 414), (76, 528, 111, 592),
            (98, 575, 40, 603), (62, 547, 41, 472))
    fill(c, CREAM, jib, 6, True)
    fill(c, SHADOW, q((50, 479), (66, 535, 46, 597), (56, 586, 79, 577),
                      (69, 519, 84, 450)))
    line(c, q((85, 443), (63, 512, 85, 579)), 3.4)
    line(c, q((44, 503), (65, 500, 94, 477)), 3.2)
    # Swept gunwales and a carved eye on the prow.
    hull = q((30, 594), (107, 651, 234, 594), (257, 585, 266, 555),
             (264, 667, 204, 709), (126, 743, 69, 702), (42, 675, 30, 594))
    fill(c, GARNET, hull, 8, True)
    fill(c, RUBY, q((62, 634), (191, 677, 254, 597), (233, 658, 183, 688),
                    (94, 730, 62, 634)))
    for i in range(3):
        line(c, q((42+11*i, 618+26*i), (157, 669+43*i, 253-17*i, 593+46*i)),
             5.5 if i == 0 else 3.2, HONEY if i == 0 else GOLD)
    line(c, q((30, 591), (100, 643, 234, 592), (254, 582, 264, 550)), 5.5, HONEY)
    for x, y in ((81, 652), (115, 657), (148, 656), (180, 650), (212, 633)):
        jewel(c, x, y, 7, SAFFRON)
    jewel(c, 242, 608, 10.5, PEARL)
    fill(c, INK, ellipse(239, 608, 3.2))
    spray(c, 12, 700, False)
    spray(c, 282, 743, True)


def spray(c, x, y, flip):
    sign = -1 if flip else 1

    def turn(points):
        return [(x+sign*u, y+v) for u, v in points]

    crest = q((0, -32), (61, 58, 95, -14), (122, -63, 164, -24),
              (187, -1, 150, 8), (161, -17, 143, -13),
              (130, -11, 117, 18), (73, 84, 0, 27))
    fill(c, JADE, turn(crest), 4.8, True)
    foam = q((0, -30), (64, 59, 97, -15), (122, -60, 163, -23),
             (183, -3, 153, 4), (173, -25, 137, -29),
             (114, -30, 106, -3), (68, 64, 0, -14))
    fill(c, PEARL, turn(foam), 2)
    line(c, turn(q((25, 24), (63, 60, 108, 7))), 4.5, FOAM)
    for u, v, r in [(94, -33, 5), (74, -22, 3), (113, -52, 4.5)]:
        fill(c, CREAM, ellipse(x+sign*u, y+v, r, n=7), 1.6)


def toll(c):
    """A flared bronze bell above the drowned roofs."""
    sky(c, 11, (150, 422), [GARNET, RUBY, "ba2923", WINE, "821934"])
    halo(c, 150, 398, 119, COBALT)
    for i in range(14):
        a = i*tau/14
        star(c, 150+88*cos(a), 398+88*sin(a), 8, CREAM, rim=1)
    for x, y, k in [(54, 636, 1.39), (252, 636, 1.2), (191, 694, 1.17),
                    (95, 663, .91), (150, 712, .82)]:
        keep(c, x, y, k, SHADOW)
    tide(c, 3)
    for i in range(4):
        fill(c, GOLD, ellipse(150, 212+28*i, 17, 28, n=12), 4)
        fill(c, GARNET, ellipse(150, 212+28*i, 8, 16, n=12), 3)
    fill(c, SAFFRON, [(100, 317), (103, 289), (124, 277), (141, 284),
                       (150, 268), (162, 286), (176, 274), (198, 286), (204, 314)], 6, True)
    line(c, [(114, 306), (120, 285), (139, 308), (151, 280), (171, 307), (183, 286)], 4)
    # Keep one broad white highlight down the breast and one dark rim.
    bell = q((45, 561), (82, 513, 85, 418), (83, 311, 150, 309),
             (217, 313, 215, 418), (220, 511, 256, 562),
             (151, 528, 45, 561))
    fill(c, GOLD, bell, 7.3, True)
    fill(c, SAFFRON, q((62, 552), (91, 480, 92, 406), (98, 312, 154, 315),
                       (207, 329, 188, 425), (180, 499, 216, 542)))
    fill(c, HONEY, q((76, 534), (100, 488, 107, 411), (109, 342, 137, 331),
                     (104, 484, 144, 523)))
    fill(c, CREAM, q((101, 522), (127, 432, 125, 358), (128, 512, 113, 520)))
    fill(c, "9e401f", q((186, 334), (210, 351, 210, 431), (220, 511, 249, 550),
                          (184, 515, 186, 334)))
    for y, spread in ((336, 46), (361, 58), (482, 74), (518, 83)):
        line(c, q((150-spread, y), (150, y-27, 150+spread, y)), 6.8, INK)
        line(c, q((151-spread, y-6), (150, y-33, 149+spread, y-6)), 3.2, CREAM)
    fill(c, GARNET, ellipse(150, 421, 35, 44), 4.6)
    star(c, 150, 421, 33, CREAM, count=6)
    jewel(c, 150, 421, 11, JADE)
    for x in (100, 200):
        jewel(c, x, 414, 8.6, RUBY)
    fill(c, HONEY, ellipse(150, 569, 113, 36, n=24), 7.5, True)
    fill(c, INK, ellipse(150, 576, 97, 21, n=24), 2.2)
    line(c, q((67, 571), (137, 540, 233, 565)), 4, GOLD)
    line(c, [(152, 574), (159, 615)], 18)
    line(c, [(149, 574), (156, 615)], 7, SAFFRON)
    jewel(c, 158, 615, 24, GOLD, 5)
    line(c, q((159, 634), (137, 694, 168, 699), (213, 723, 165, 742)), 13)
    line(c, q((158, 636), (139, 694, 168, 699), (207, 723, 164, 740)), 6, HONEY)
    spray(c, 10, 741, False)
    spray(c, 285, 777, True)


def homeward(c):
    """The white bird returns against a low red sun."""
    sky(c, 31, (145, 348), ["302981", COBALT, "16679f", INDIGO, WINE])
    halo(c, 143, 342, 115)
    fill(c, SCARLET, ellipse(143, 342, 77, n=24), 3.8)
    for i in range(12):
        a = i*tau/12
        star(c, 143+86*cos(a), 342+86*sin(a), 7, CREAM, rim=.6)
    tide(c, 1)
    # Reeds bow to the left in the same wind as the pennant.
    for i in range(4):
        x = 26+15*i
        line(c, q((x+21, 692), (x-23, 561, x+12, 453+23*i)), 9)
        line(c, q((x+21, 692), (x-23, 561, x+12, 453+23*i)), 4.2, GOLD)
        fill(c, HONEY, ellipse(x+13, 455+23*i, 6, 25, n=10), 3.3)
    # Pointed beak and dark lower mandible.
    fill(c, SAFFRON, [(27, 375), (109, 309), (126, 337), (105, 350)], 6, True)
    line(c, [(36, 370), (108, 331), (127, 333)], 3.2)
    line(c, [(55, 353), (103, 318)], 2.8, CREAM)
    # The long neck doubles back over the breast.
    bird = q((99, 314), (111, 287, 146, 288), (195, 287, 221, 370),
             (249, 456, 161, 509), (116, 539, 132, 567),
             (204, 577, 252, 547), (246, 637, 206, 667),
             (105, 700, 72, 636), (34, 557, 127, 481),
             (245, 389, 149, 352), (108, 351, 99, 337))
    fill(c, PEARL, bird, 7.3, True)
    fill(c, SHADOW, q((111, 314), (144, 310, 168, 324),
                      (238, 381, 188, 450), (231, 366, 149, 347), (114, 349, 111, 314)))
    fill(c, "76a0bd", q((204, 369), (242, 441, 157, 492),
                         (110, 520, 98, 566), (95, 616, 171, 657),
                         (104, 623, 129, 532), (237, 458, 204, 369)))
    line(c, q((207, 380), (234, 434, 162, 483), (103, 520, 95, 575)), 3.5, "374972")
    line(c, q((149, 492), (78, 550, 93, 605)), 3.6, "537f9a")
    line(c, q((107, 512), (59, 570, 82, 610)), 3, CREAM)
    line(c, q((100, 316), (153, 324, 196, 363)), 4)
    line(c, q((114, 341), (141, 328, 166, 344)), 3.7)
    line(c, q((108, 308), (135, 280, 173, 302)), 8, GOLD)
    for i in range(3):
        trace = q((142, 300+5*i), (183, 270+16*i, 251, 288+25*i))
        line(c, trace, 6.7)
        line(c, trace, 3.4, HONEY if i == 0 else CREAM)
    jewel(c, 127, 316, 12, HONEY, 3.2)
    fill(c, INK, ellipse(124, 315, 5))
    fill(c, CREAM, ellipse(123, 313, 2))
    # A raised wing, alternating broad feathers and narrow shaded barbs.
    wing = q((96, 586), (117, 536, 183, 515), (244, 494, 262, 436),
             (263, 493, 240, 545), (256, 545, 267, 517),
             (239, 645, 157, 645), (109, 645, 96, 586))
    fill(c, SHADOW, wing, 6, True)
    for x, y, i in ((256, 464, 0), (249, 519, 1), (255, 554, 2), (237, 594, 3)):
        u, v = 111+9*i, 570+15*i
        vane = q((u, v), (u+15, v-41, x-45, y+37-8*i), (x-6, y+15, x, y),
                 (x-13, y+62, u+51, v+6), (u+24, v+20, u, v))
        fill(c, PEARL if i%2 else CREAM, vane, 3.9)
        line(c, q((u+20, v), (x-41, y+51, x-11, y+18)), 2.2, SHADOW)
    jewel(c, 121, 584, 15, RUBY)
    for i in range(6):
        a = i*pi/3
        fill(c, HONEY, ellipse(121+21*cos(a), 584+21*sin(a), 4, n=6), 1.5)
    line(c, q((85, 635), (119, 672, 217, 647)), 4)
    spray(c, 283, 693, True)
    spray(c, 13, 746, False)


def border(c, colour, offset):
    # Seven cold border stones and a thin golden file against the wall.
    ring = [(150, 8), (263, 132), (295, 270), (295, 1019),
            (5, 1019), (5, 270), (37, 132), (150, 8)]
    line(c, ring, 24, GARNET)
    line(c, ring, 12, colour, True)
    inner = [(150, 31), (248, 140), (278, 273), (278, 994),
             (22, 994), (22, 273), (52, 140), (150, 31)]
    line(c, inner, 13, INK, True)
    line(c, inner, 6, SAFFRON)
    for j in range(16):
        for x in (11, 289):
            y = 273+46*j
            if (j+offset)%3 == 0:
                jewel(c, x, y, 7.6, PEARL, 2, 6)
            else:
                fill(c, HONEY, [(x, y-15), (x+6, y), (x, y+15), (x-6, y)], 2)
    for x in (41, 259):
        for k in range(3):
            jewel(c, x+(1 if x > 150 else -1)*k*9, 146+k*35, 7.7, CREAM, 2.5)
    # A matching golden star in the head of each lancet.
    fill(c, INDIGO, [(150, 34), (248, 143), (251, 163), (150, 218),
                     (49, 163), (52, 143)], 5, True)
    for i, x in enumerate((58, 84, 121, 179, 216, 242)):
        line(c, [(x, 150-abs(150-x)*.47), (150, 147)], 3)
    fill(c, colour, ellipse(150, 143, 53, n=16), 5, True)
    fill(c, DARK, ellipse(150, 143, 41, n=16), 2)
    star(c, 150, 143, 48, HONEY, count=8)
    star(c, 150, 143, 36, CREAM, count=4)
    jewel(c, 150, 143, 9.4, colour)
    star(c, 150, 70, 13.4, CREAM)
    for x in (74, 226):
        star(c, x, 145, 14, HONEY)
    for x in (22, 278):
        c.score((x, 0), (x, 1024), 3.4)
    # A few long scores define independent angled pieces. Shorter cuts
    # inside the border do not continue through the coloured rim.
    for a, b in [((0, 269), (300, 240)), ((0, 781), (300, 797)),
                 ((0, 861), (300, 874)), ((0, 952), (300, 941))]:
        c.score(a, b, 5)
    c.score((0, 174), (300, 154), 3.5)
    c.score((0, 361), (300, 400), 3.7)
    c.score((0, 629), (300, 613), 3.9)
    for j in range(5):
        c.score((0, 292+95*j), (22, 328+95*j), 3.1)
        c.score((278, 327+95*j), (300, 295+95*j), 3.1)


def lancet(index):
    c = Cartoon((300, 1024), box(8+512*index, 8, 496, 1693), LANCET, INDIGO)
    [crossing, toll, homeward][index](c)
    border(c, [RUBY, JADE, RUBY][index], index)
    return c.data


def polar(radius, angle):
    return 250+radius*cos(angle), 250+radius*sin(angle)


def rose(exterior):
    # The outer twelve lights pick up the cast spikes of the large wheel.
    # The five lights indoors follow the smaller copper cinquefoil.
    count = 12 if exterior else 5
    stock = box(1544, 8 if exterior else 520, 496, 496)
    c = Cartoon((500, 500), stock, ellipse(250, 250, 245, n=60), INDIGO)
    fill(c, WINE, ellipse(250, 250, 242, n=48), 9, True)
    fill(c, GARNET if exterior else COBALT, ellipse(250, 250, 230, n=48), 5, True)
    for i in range(count):
        a = i*tau/count-pi/2+(pi/12 if exterior else 0)
        hue = ([RUBY, COBALT, GARNET, JADE] if exterior else
               [RUBY, WINE, GARNET, GARNET, WINE])[i%(4 if exterior else 5)]
        for sign in (-1, 1):
            fill(c, GOLD if (i+sign)%3 else HONEY, [polar(140, a), polar(225, a),
                 polar(221, a+sign*pi/count), polar(127, a+sign*pi/count)], 4)
        dr = 29 if exterior else 53
        point = polar(227 if exterior else 205, a)
        x, y = polar(170 if exterior else 140, a)
        dx, dy = -dr*sin(a), dr*cos(a)
        leaf = q(polar(83, a), (x+dx*2, y+dy*2, *point),
                 (x-dx*2, y-dy*2, *polar(83, a)), steps=10)
        fill(c, hue, leaf, 7, True)
        if exterior:
            fill(c, SCARLET if i%2 == 0 else SEA,
                 [point, polar(173, a+.166), polar(127, a), polar(173, a-.166)], 3.2)
            line(c, [polar(93, a), polar(157, a)], 5, INK, True)
            # A quill with paired barbs. The pearl is in the eye of each
            # feather and the long points align with the radial ironwork.
            for sign in (-1, 1):
                for j in range(3):
                    r = 109+15*j
                    line(c, [polar(r, a), polar(r+14, a+sign*(.103-.013*j))], 2.4,
                         GOLD if i%2 == 0 else FOAM)
            x, y = polar(169, a)
            fill(c, INDIGO, ellipse(x, y, 18, n=10), 3)
            star(c, x, y, 25, CREAM, count=4, angle=a, rim=2.1)
            jewel(c, x, y, 8, HONEY, 1.8)
            for sign in (-1, 1):
                line(c, [polar(178, a+sign*.118), polar(215, a)], 3,
                     SAFFRON if i%2 == 0 else FOAM)
        else:
            jewel(c, *polar(176, a), 14, HONEY, 4)
            for sign in (-1, 1):
                line(c, [polar(132, a+sign*.12), polar(164, a+sign*.16),
                         polar(191, a+sign*.08)], 4, SAFFRON)
        jewel(c, *polar(211, a+pi/count), 9 if exterior else 13,
              COBALT if exterior else RUBY, 3.3)
    if exterior:
        fill(c, COBALT, ellipse(250, 250, 100, n=32), 6, True)
        star(c, 250, 250, 93, CREAM, count=12)
        for k in range(6):
            a = k*pi/6
            c.score(polar(247, a), polar(-247, a), 5)
    else:
        halo(c, 250, 250, 120, INDIGO)
        # Pearl crescent and the star used on the vessel's sail.
        moon = q((286, 172), (214, 219, 243, 279), (261, 319, 324, 302),
                 (268, 367, 202, 321), (150, 282, 176, 217),
                 (207, 151, 286, 172), steps=9)
        fill(c, CREAM, moon, 6, True)
        line(c, q((200, 201), (146, 275, 233, 327)), 5, SHADOW)
        star(c, 288, 245, 58, HONEY, count=6, rim=5)
        jewel(c, 288, 245, 13, RUBY)
        for a in (.06, 1.33, 2.45):
            c.score(polar(247, a), polar(-247, a), 3.5)
    return c.data


def cusps():
    # Six cooler lights set behind the crescent. Put a bud in each cusp
    # and keep the brightness lower than the central moon and star.
    c = Cartoon((180, 180), box(1850, 1050, 184, 184),
                ellipse(90, 90, 88, n=24), INDIGO)
    fill(c, "122c5f", ellipse(90, 90, 84, n=24), 6, True)
    fill(c, "145e8d", ellipse(90, 90, 70, n=24), 4, True)
    for sign in (-1, 1):
        x = 90+48*sign
        fill(c, COBALT, q((90, 135), (x, 118, x, 47), (90, 72, 90, 135)), 4)
        line(c, q((90, 126), (x, 87, x, 43)), 3.5, "53afad")
        line(c, q((90, 150), (x+29*sign, 79, x, 41)), 4)
    fill(c, WINE, q((90, 109), (53, 56, 90, 22), (122, 59, 90, 109)), 4)
    star(c, 90, 41, 12, HONEY, rim=2)
    c.score((9, 6), (176, 176), 4)
    c.score((171, 6), (4, 176), 4)
    return c.data


def amber():
    c = Cartoon((300, 1024), box(1550, 1040, 286, 976), LANCET, "8c2b21")
    rng = Random(1471)
    for y in range(0, 1150, 92):
        for x in range(-130, 411, 100):
            x += 50*((y//92)%2)
            fill(c, rng.choice(["a94220", "9f3324", "bb5a2c", "bf6e31", "722b31"]),
                 [(x-54, y), (x, y-98), (x+54, y), (x, y+98)], 5)
    for k in range(5):
        c.score((-10, 98+184*k), (310, 80+184*k), 7)
    return c.data


def glass():
    panes = {name: lancet(i) for i, name in enumerate(("crossing", "toll", "homeward"))}
    panes.update(rose=rose(True), moon=rose(False), amber=amber(), cusps=cusps())
    return dict(slot=19, kind="stained", panes=panes, span=2.28, roughness=.23,
                depth=.0034, base="964527", resolution=2048, wear=.81, wet=.14,
                emission=[1.29, 1.12, 1.24])


def light(name):
    return dict(name="glass", op="glazing", pane=name, at=[0, 1.072, .084],
                width=.566, height=1.934, depth=.026, came=.0056)


def illuminated(source):
    drawing = weathered(source)
    drawing["materials"]["stained"] = glass()
    definitions = drawing["definitions"]
    wings = deepcopy(definitions["shutter"])
    wings[:] = [light("amber") if item["name"] == "glass" else item for item in wings]
    definitions["warm_lights"] = wings
    for part in definitions["wharf"]:
        if part["name"] == "windows":
            part["use"] = "warm_lights"
    assemblies = {a["name"]: a for a in drawing["assemblies"]}
    passage = assemblies["passage"]
    passage["finishes"] = dict(glass="stained")
    chapel = next(part for part in passage["items"] if part["name"] == "chapel")
    # Keep the original repeat paths for all the stone and ironwork. Their
    # variation seeds depend on those paths, even for an unchanged transform.
    definitions["surround"] = [part for part in deepcopy(definitions["shutter"])
                               if part["name"] not in ("bars", "mullion", "glass")]
    chapel["use"] = "surround"
    origin, step = chapel["at"], chapel["repeat"]["step"]
    lights = []
    for i, name in enumerate(("crossing", "toll", "homeward")):
        lights.append(dict(name=name, at=[v+i*s for v, s in zip(origin, step)],
                           items=[light(name)]))
    lights.append(dict(name="moon", op="glazing", pane="moon",
                       at=[0, 6.169, -13.251], width=1.238, height=1.238,
                       depth=.024, came=.009, when="finish"))
    lights.append(dict(name="petals", at=[0, 6.113, -13.297], when="finish", items=[
        dict(name="bud", op="glazing", pane="cusps", at=[0, .478, 0],
             width=.564, height=.564, depth=.02, came=.007,
             repeat=dict(count=6, turn=[0, 0, 60]))
    ]))
    passage["items"].append(dict(name="lights", material="glass", items=lights))
    # The centre ray used to stop on the iron mullion. Keep its exact eye
    # and end point and require it to hit the bell in the middle light.
    sight = next(s for s in drawing["navigation"]["sights"] if s["name"] == "chapel")
    sight["source"] = "passage/lights/toll/glass"
    assemblies["fronton"]["finishes"] = dict(glass="stained")
    wheel = next(item for item in definitions["rose"] if item["name"] == "lights")
    wheel.clear()
    wheel.update(name="lights", op="glazing", pane="rose", material="glass",
                 width=2.518, height=2.518, at=[0, 0, .1035], depth=.023, came=.012)
    return drawing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawing", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--resolution", type=int)
    args = parser.parse_args()
    report = build(illuminated(read(args.drawing)), args.out, root=args.drawing.parent,
                   jobs=args.jobs, resolution=args.resolution)
    print(f"{report['triangles']:,} triangles in {len(report['models'])} batches")


if __name__ == "__main__":
    main()
