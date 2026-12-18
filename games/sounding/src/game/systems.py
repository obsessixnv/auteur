"""The numeric fields in the saved game and the encounter roster.

State lives in Auteur world values. Generated TypeScript declarations let the
rules, checks and replay driver refer to these fields by name.
"""
from math import pi

# Physical attacks have a single timeline. Only those that move a weapon
# through a player use the active portion. The matching authored poses supply
# the grip and tip in world space at each point on the timeline.
# name            ticks  from   to   damage  posture  energy
ACTIONS = [
    ('idle',          0,    0,    0,    0,     0,      0),
    ('move',          0,    0,    0,    0,     0,      0),
    ('light1',       34,  .34,  .62,   18,    14,     14),
    ('light2',       32,  .34,  .62,   19,    16,     15),
    ('light3',       47,  .34,  .62,   29,    29,     19),
    ('heavy',        69,  .51,  .72,   43,    50,     33),
    ('chain',        56,    0,    0,    0,     0,     20),
    ('dodge',        35,    0,    0,    0,     0,     21),
    ('heal',         87,    0,    0,    0,     0,      0),
    ('use',          64,    0,    0,    0,     0,      0),
    ('cut',          68,  .34,  .61,   19,     0,      0),
    ('lunge',        78,  .34,  .61,   24,     0,      0),
    ('strike',      103,  .51,  .72,   39,     0,      0),
    ('bash',         73,  .34,  .61,   17,     0,      0),
    ('torn',        133,    0,    0,    0,     0,      0),
    ('thrust',       92,  .34,  .61,   30,     0,      0),
    ('sweep',       100,  .34,  .61,   23,     0,      0),
    ('call',        150,    0,    0,   42,     0,      0),
    ('hurt',         20,    0,    0,    0,     0,      0),
    ('broken',       87,    0,    0,    0,     0,      0),
    ('dead',         88,    0,    0,    0,     0,      0),
    ('rise',        150,    0,    0,    0,     0,      0),
    ('rage',        150,    0,    0,    0,     0,      0),
    ('kneel',       105,    0,    0,    0,     0,      0),
]

# Actor type, maximum vitality, posture, body radius, height, pursuit speed.
TYPES = [
    ('diver',  150,   0, .37, 1.80, 3.65),
    ('thrall',  98,  66, .35, 1.76, 2.82),
    ('warden', 196, 128, .49, 2.04, 1.68),
    ('pike',   134,  84, .40, 2.02, 2.04),
    ('ora',   1200, 174, .64, 2.70, 2.47),
    ('smith',  318, 156, .43, 1.75, 1.98),
    ('cantor', 248, 107, .399, 2.18, 1.79),
]

# Type, X, Y, Z, heading (degrees clockwise from north), band, sight, vitality.
# Bands 3 and 5 are the sworn bell guards. Band 9 protects the tower threshold.
SPAWNS = [
    (0,   0,  2, 104,   0,  0, 0, 1.00),   # diver
    (1, 1.2,  0,  73, 164,  1, 11, .77),   # strand
    (3, -25,  1,  69,  90,  2, 10, .94),   # optional chapel
    (2, 1.5,  4,  39, 186,  1, 10, .80),   # yard
    (1, -18,  4,  38,  90,  2,  9, 1.00),  # smithy
    (2, -43, 9, 36.4, 102,  3, 9, .92),    # foundry shield pair
    (2, -43, 9, 39.6,  78,  3, 9, .92),
    (5, -52,11.1, 38,  90,  3, 8, 1.00),   # bellfounder
    (3, 2.2,  4,  19, 186,  4, 10, .90),   # gatehouse
    (1,  23,  4,  21, 264,  4, 11, 1.00),   # covered passage
    (1,  43,  4,  16, 252,  4, 11, .96),   # cistern
    (3,  49,  4,  22, 283,  4, 11, 1.00),
    (1, 41, 10, -11.2, 139, 5, 11, 1.12),  # cloister flanks
    (1, 51, 10, -11.2, 221, 5, 11, 1.12),
    (6, 46, 10, -22.3, 180, 5, 14, 1.00),  # cantor
    (1,  24, 10,  -8, 262,  6, 11, 1.18),   # landing
    (3,  29, 10,   3, 325,  6, 10, 1.09),
    (2,  31, 10,  33, 347,  7, 11, 1.17),   # winch
    (1,  28, 10,  50,  25,  8, 10, 1.22),
    (3,  -1, 20,  49,  96,  8, 10, 1.20),   # lookout
    (2,  -4, 21,  22, 133,  9, 11, 1.17),   # high choir
    (3,   1, 21,  15, 195,  9, 10, 1.21),
    (4,   0, 23, -55, 180, 10, 32, 1.00),   # keeper
]

# Public counters are intentionally separate from UI visibility, so checks
# can distinguish progress, orders of vows and the two final decisions.
STATE = {
    'mode':0, 'scene':1, 'age':0, 'scene_time':0, 'played':0,
    'save':0, 'rest':0, 'visits':0, 'deaths':0, 'returns':0, 'kills':0,
    'relic':0, 'bells':0, 'boon':0, 'shortcut':0, 'passages':0, 'crossings':0,
    'seen':0, 'phase':0, 'attempts':0, 'choice':0,
    'light_hits':0, 'heavy_hits':0, 'blocks':0, 'dodges':0, 'escapes':0,
    'breaks':0, 'ripostes':0, 'heals':0, 'whiffs':0, 'struck':0,
    'casts':0, 'hauls':0, 'yanks':0, 'interrupts':0, 'waves':0,
    'zone':1, 'last_zone':0, 'area_time':0, 'notice':0, 'notice_time':0,
    'tutorial':0, 'teach':0, 'teach_time':0,
    'aim':0, 'target':0, 'lost':0, 'last_foe':0, 'focus_time':0,
    'stamina':100, 'regen':0, 'breath':0, 'bottles':3, 'run':0,
    'cool':0, 'buffer':0, 'queue':0, 'combo':0, 'chain_time':0,
    'roll_yaw':0, 'clean':0, 'counter':0, 'guard':0, 'grace':0,
    'freeze':0, 'shake':0, 'pain':0, 'flash':0,
    'order':0, 'interact':0, 'gate':0, 'draw':0,
    'entrance':0, 'sluice':0, 'flood':0,
    'hook':0, 'hook_x':0, 'hook_y':0, 'hook_z':0, 'attach':0,
    'ox':0, 'oy':0, 'oz':0, 'links':0,
    'wave':0, 'wx':0, 'wy':0, 'wz':0, 'wave_hit':0, 'wave_source':0, 'ring':0,
    'chants':0, 'silenced':0, 'braces':0,
    'yaw':0, 'pitch':.13, 'cam':3.7, 'camera_y':3.25, 'orbit':0,
    'side':.46, 'dof':0,'iris':0,'music':0,'volume':0,'room':0,'air':0,
    'blade':0,
    'trail':0, 'danger':0,  'target_lock':0,
}

ACTOR = {
    'hp':0, 'poise':0, 'quiet':0, 'alert':0, 'tactic':0, 'cd':0,
    'x':0, 'y':0, 'z':0, 'yaw':0, 'vx':0, 'vz':0, 'gait':0, 'lean':0,
    'act':0, 't':0, 'total':0, 'mask':0, 'slide':0, 'slide_yaw':0,
    'ga':0, 'gb':0, 'gc':0, 'ta':0, 'tb':0, 'tc':0,
}

HUD = ('zone hint quest caption alert end title play hp stamina boss bosshp lock '
       'bottles pause shade enemyhp posture hurt enemy boon danger harpoon cinema').split()

AUDIO = ('shore keep forge ora deluge elegy sea hall storm step wetstep roll clean '
         'slash heavy thrust hit crush guard stagger hurt die tell warning chant chain '
         'latch haul hiss potion shrine gate chime bell rise wave win step2 wetstep2 '
         'slash2 miss riposte blocked lever breath drip click lamps drowned').split()

def manifest():
    actor = []
    for i, (archetype, x,y,z,yaw,band,sight,health) in enumerate(SPAWNS):
        kind,hp,posture,radius,height,pace = TYPES[archetype]
        role={'smith':1,'cantor':3}.get(kind,archetype)
        actor.append(dict(id=1000+200*i,role=role,kind=kind,
                          x=x,y=y,z=z,yaw=yaw*pi/180,band=band,sight=sight,
                          maxhp=round(hp*health),posture=posture,radius=radius,
                          height=height,pace=pace))
    return actor
