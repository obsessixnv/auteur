"""A west arcade, the Graft Stair and the first passage into the court."""

from .mason import along, block, bond, group, opening, piece, turn

# World axes at the threshold. Metres measured from the lower walk.
MOTHER = dict(kind="mother", at=(12.64, 3.81, -23), yaw=0, seed=1637, scale=1.12)
RISERS = 16
STEP = .165
RUN = .425
FOOT = 10.0
HEAD = FOOT - RISERS*RUN
LANDING = STEP*RISERS
LEFT = -3.72
RIGHT = 4.1
SOUTH = 27.0
PASSAGE = 4.5
PORTAL_HEIGHT = 3.319
PORTAL_RISE = 3.001
COURT_FOOT = -10.156
COURT_STEPS = 7
COURT_HEAD = COURT_FOOT-COURT_STEPS*.425
COURT = LANDING + COURT_STEPS*.17

# The forecourt is the only approach. There is no hole in the navigation mesh
# between the stair and the door. Shells here contribute surfaces for sight.
def approach():
    x = (LEFT+RIGHT)*.5
    width = RIGHT-LEFT
    a = [bond("walk", (x, -.121, (FOOT+SOUTH)*.5), (width, SOUTH-FOOT, .24), 25, 9,
              .025, joint=.012, wear=.966, variation=.448, rotate=(-90, 0, 0), flush=True,
              irregular=True, recess=.0055, fracture=.53,
              traffic=[(-.9, -8.5, 0, 8.5, 1.74), (-3.82, -4, .14, -2, .86)]),
         bond("walk", (x, LANDING-.121, (HEAD+COURT_FOOT)*.5), (width, HEAD-COURT_FOOT, .24), 22, 8,
              .011, joint=.01, rotate=(-90, 0, 0), flush=True, recess=.004),
         block("basalt", (x, -2.54, (SOUTH+COURT_FOOT)/2), (width, 4.59, SOUTH-COURT_FOOT)),
         block("basalt", (x, (LANDING-.24)/2-.2, (HEAD+COURT_FOOT)/2), (width, LANDING+.162, HEAD-COURT_FOOT))]
    for i in range(RISERS):
        top = (i+1)*STEP
        z = FOOT - (i+.5)*RUN
        # Reused slabs laid across the old risers. Keep the top surface
        # on the same foot plane as the stone on either side of the stair.
        lip = (.054, .061, .048, .058, .056)[i%5]
        a += [bond("nosing", (x,top-(STEP+lip)/2,z), (width,STEP-lip,RUN+.002), 1, 6, .011,
                   joint=.008, wear=.955, variation=.421, flush=False, recess=.011),
              bond("walk", (x,top-lip/2,z+.006), (width,RUN+.031,lip), 1, 8+i%3, .017,
                   joint=.012, wear=.968, variation=.417, flush=False, recess=.002,
                   rotate=(-90,0,0), fracture=.371,
                   traffic=[(-.73,-.317,-.62,.317,1.63), (.871,-.32,.81,.32,.71)],
                   name=f"tread_{i}"),
              block("basalt", (x, (top-.4)/2, z), (width, top+.04, RUN-.042))]
    return a


# Ends of the remaining capstones, north to south. Snow, candles, the
# camera boom and the blade test all use the same ledges. The large
# break is where the gargoyle that drained the chapel tore free.
COPING = ((15.57, .827), (16.884, .667), (17.607, .636),
          (18.27, .557), (19.16, .498), (20.81, .461),
          (21.39, .538), (22.928, .711), (SOUTH, .827))


def ledges():
    north = FOOT
    for south, top in COPING:
        yield north, south, top
        north = south


def ledge_at(z):
    return next(top for north, south, top in ledges() if north <= z <= south)


def guard_wall():
    from . import crags
    a = crags.breastwork(RIGHT, ledges())
    for section, (near, far, level) in enumerate(
            [(FOOT-i*RUN, FOOT-(i+4)*RUN, STEP*(i+3)) for i in range(0, RISERS, 4)] +
            [(HEAD, -.63, LANDING)]):
        centre = (near+far)/2
        span = near-far
        a.append(group((RIGHT, level, centre), [
            bond("plinth", (0, .151, 0), (span, 1.07, .574), 4, round(span/.61),
                 bevel=.024, wear=.832),
            bond("courses", (0, .755, 0), (span, .144, .747), 1, round(span/.91),
                 .027, joint=.012, wear=.917),
            block("basalt", (0, .071, 0), (span, .173, .631), .017),
            block("basalt", (0, -4-level/2, 0), (span, 7.61+level, .64), .012)
        ], -90, name=f"ledge_{section+1}"))
    return a


def arcade():
    from . import vestry
    # Flat inner spandrels terminate against the old gallery.
    a = [vestry.upper_walk()]
    for i in range(4):
        z = 12.12 + i*4.324
        has_door = i == 1
        parts = opening(3.55, 3.771, 2.43, 4.324, .297, .795, "courses", 7)
        parts += [
            bond("courses", (0, 7.609, 0), (4.324, 2.267, .794), 6, 6),
            block("plinth", (0, 6.615, .14), (4.329, .232, .79), .028),
            block("calcite", (0, 6.773, .14), (4.334, .124, .96), .024),
            bond("basalt", (0, 5.124, -1.215), (4.322, 2.968, .339), 6, 5),
            (bond("nosing", (0, -.1345, -.59), (4.322, 1.824, .276), 3, 11,
                  .012, joint=.007, wear=.73, variation=.287, flush=True,
                  recess=.0025, rotate=(-90,0,0)) if has_door else
             block("plinth", (0, -.14, -.59), (4.329, .275, 1.824), .024)),
            piece("vault", "basalt", (0, 3.831, -.455), span=3.55, depth=2.06, rise=2.17,
                  shell=.28, ribs=dict(radius=.072, material="calcite")),
        ]
        if not has_door:
            parts.append(bond("basalt", (0,1.799,-1.215), (4.324,3.682,.344), 7,5))
        a.append(group((LEFT-.32, 0, z), parts, 90, name=f"west_{i}"))
    a.extend([bond("courses", (LEFT-.5, 4.332, 4.919), (10.02, 8.69, 1.02), 18, 12,
                   rotate=(0, 90, 0)),
              block("nosing", (LEFT-.3, 8.627, 4.919), (.941, .24, 10.123), .034),
              block("basalt", (LEFT-.232, 2.175, 26.83), (1.11, 4.35, 1.04), .037)])
    # Keep the weathering on the flutes at the stair joint visible.
    a.append(block("plinth", (LEFT-.7285, 3.053, 9.958), (2.133, 6.42, .394), .03))
    return a


def gate():
    from . import obit, vestry
    y = LANDING
    parts = opening(PASSAGE, PORTAL_HEIGHT, PORTAL_RISE, 8.3, .641, 1.676)
    parts += [
        bond("courses",(0,6.981,0),(8.291,.491,1.694),2,11),
        piece("arch_rail", "calcite", (0, PORTAL_HEIGHT, .847), span=PASSAGE, rise=PORTAL_RISE,
              offset=.18, radius=.093),
        piece("arch_rail", "nosing", (0, PORTAL_HEIGHT, .931), span=PASSAGE, rise=PORTAL_RISE,
              offset=.535, radius=.117),
        vestry.long_roof(),
    ]
    for s in (-1, 1):
        parts += [
            bond("courses", (s*3.377, 3.389, .783), (.848, 6.778, 1.336), 16, 1),
            block("calcite", (s*3.377, .249, .783), (1.24, .498, 1.648), .067),
            block("calcite", (s*3.377, 6.707, .783), (1.145, .247, 1.588), .036),
            bond("courses", (s*2.636, 3.514, -4.121), (.817, 7.05, 6.668), 15, 8),
            turn("calcite", (s*2.479, 0, .819),
                 [(.323, 0), (.312, .28), (.271, .417), (.282, .532), (.167, .65),
                  (.162, 3.098), (.194, 3.154), (.23, 3.322)], sides=12, smooth=False)]
    for k in range(2):
        parts.append(piece("vault", "nosing", (0, PORTAL_HEIGHT, -2.473-3.292*k), span=PASSAGE,
                           depth=3.283, rise=PORTAL_RISE, shell=.31, segments=14,
                           ribs=dict(material="calcite", radius=.138, sides=10)))
    parts.extend(obit.passage())
    return [group((0, y, 0), parts)]
