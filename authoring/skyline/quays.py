"""Views across the cut. Metre-scale parallax on roads, warehouses and high landmarks."""
from math import cos, pi, sin


def _window(rng):
    return rng.choice(("shadow", "shadow", "shadow", "ashes", "glass", "frost"))


def house(p, rng, width, eave, rise, length, hip):
    """Party walls run back from the quay. Long chimneys break the common eaves."""
    stone = rng.choice(("brick", "frame", "limestone"))
    p.block(stone, (0,eave*.5-.414,-length*.5), (width,eave+.828,length), False, False)
    p.block("ridge", (0,eave,-length*.5), (width+.28,.29,length+.38), False, False)
    a, b = .5*width+.182, eave+.071
    c, h, k = -length-.26, b+rise, .063*width
    drop = length*.294 if hip else 0
    p.face("slate", [(-a,b,.21),(a,b,.21),(k,h,.21-drop),(-k,h,.21-drop)])
    p.face("slate", [(a,b,c),(-a,b,c),(-k,h,c+drop),(k,h,c+drop)])
    p.face("iron", [(a,b,.21),(a,b,c),(k,h,c+drop),(k,h,.21-drop)])
    p.face("iron", [(-a,b,c),(-a,b,.21),(-k,h,.21-drop),(-k,h,c+drop)])
    p.face("ridge", [(-k,h,.21-drop),(k,h,.21-drop),(k,h,c+drop),(-k,h,c+drop)])
    if not hip:
        p.pane(_window(rng), 0,b+.179,.254,.671,rise*.539,.379)
    for x in (-width*.266, 0, width*.266):
        for floor in range(1, min(5,1+int(eave/2.551))):
            y = eave - 2.45*floor
            p.pane(_window(rng), x,y,.024,.529,1.553,.44)
    if rng.random() < .76:
        stack = p.place((width*.233*rng.choice((-1,1)),eave,-length*rng.uniform(.31,.75)))
        height = rng.uniform(.72,1.337)*rise
        stack.block("frame", (0,height*.5,0), (.568,height,.581),False)
        stack.block("limestone", (0,height,0), (.727,.218,.732),False)


def _windows(p, rng, height, radius, sides=8):
    for i in range(-sides//4, sides//4+1):
        f = p.place(yaw=360*i/sides)
        z = radius*cos(pi/sides)+.035
        w = radius*sin(pi/sides)
        glass = "glass" if i == 0 else _window(rng)
        f.pane("shadow", 0,.266,z,w*1.374,height-.589,.96)
        f.pane(glass, 0,.457,z+.037,w*.886,height-1.047,.756)
        if radius > 2.3:
            f.beam("limestone", (0,.418,z+.092), (0,height-.566,z+.092), .096)


def tower(p, rng, height, radius, cap, ornate=False):
    """Support, belfry and crown. Height is measured to the last solid floor."""
    stone = "limestone" if ornate else "brick"
    top, neck = height, min(5.292, height*.312)
    r = radius
    p.profile(stone, [(r*1.185,-1.),(r,top-neck),(r,top)],8,pi/8)
    p.profile("ridge", [(r,top-neck-.411),(r*1.178,top-neck),(r*1.078,top-neck+.224)],8,pi/8)
    if neck > 1.912:
        _windows(p.place((0,top-neck,0)), rng, neck, r)
    p.profile("limestone", [(r,top-.458),(r*1.238,top-.117),(r*1.178,top+.276)],8,pi/8)
    if ornate:
        for i in range(8):
            rib = p.place(yaw=i*45+22.5)
            rib.beam("ridge", (0,top-neck-.943,r*1.08), (0,top+.26,r*1.101), .254)
            rib.place((0,top+.21,r*1.101)).profile("iron", [(.211,0),(.173,.732),(0.,2.93)],4)
        for i in range(-1,2):
            f = p.place(yaw=i*45)
            f.pane(_window(rng), 0,top-neck-4.547,r*1.044,.469,2.911,.47)
    if cap == "spire":
        s = r*rng.uniform(3.117,4.637)
        p.profile("slate", [(1.224*r,top+.204),(.741*r,top+s*.209),(.171*r,top+s*.753),
                            (0.,top+s)],8,pi/8)
        if ornate:
            p.profile("gilding", [(.235*r,top+s*.691),(.246*r,top+s*.771),(0.,top+s+.73)],6)
            p.beam("ridge", (-.629,top+s-.071,0), (.629,top+s-.071,0), .112)
    elif cap == "copper":
        p.profile("ridge", [(r*1.147,top+.207),(r,top+r*.519),(r*.84,top+r*.727),
                            (r*.191,top+r*1.069),(0.,top+r*1.471)],8,pi/8)
    else:
        p.profile("shadow", [(r*1.131,top+.226),(0.,top+.258)],8,pi/8)
        for i in range(8):
            rib = p.place(yaw=i*45+22.5)
            rib.block("brick", (0,top+.625,r), (.231*r+.28,.782,.407), False)


def drum(p, rng):
    """Ribbed copper water dome. Tangent pinnacles, arcaded lantern and finial."""
    r, y = 5.157, 17.26
    p.profile("limestone", [(r*1.117,-1),(r,8.56),(r,16.9)],12,pi/12)
    p.profile("frame", [(r,8.23),(r*1.112,8.85),(r,9.17)],12,pi/12)
    p.profile("limestone", [(r,16.27),(r*1.147,16.68),(r*1.17,17.33)],12,pi/12)
    _windows(p.place((0,9.16,0)),rng,7.,r,sides=12)
    dome = [(r*1.178,y),(r*1.053,y+.529),(r*.98,y+2.17),(r*.739,y+4.32),
            (r*.537,y+5.357),(r*.251,y+6.114)]
    p.profile("ridge", dome,12)
    for i in range(12):
        rib = p.place(yaw=i*30)
        for (z,a),(w,b) in zip(dome,dome[1:]):
            rib.beam("gilding" if i % 2 else "iron", (0,a,z), (0,b,w), .158)
        rib.beam("limestone", (0,8.619,5.294), (0,17.071,5.46), .584)
        rib.place((0,17.055,5.526)).profile("slate", [(.373,0),(.317,1.02),(0.,2.888)],5)
    tower(p.place((0,y+5.541,0)), rng, 5.12,1.274,"spire")
    for s in (-1,1):
        # Inclined braces connect to the satellite stair towers.
        p.beam("limestone", (3.687*s,13.314,1.682), (7.117*s,7.134,1.682), .474)
        tower(p.place((7.133*s,0,1.622)), rng, 11.57 if s>0 else 13.95, 1.51,"spire")


def arcade(p, rng, spans, width, height):
    """Clear void through each span, including the shadowed intrados."""
    length = width*spans
    p.block("brick", (0,height-.69,0), (length,1.38,2.61), False)
    p.block("limestone", (0,height+.083,0), (length,.324,3.073))
    for j in range(spans+1):
        centre = width*j-length*.5
        pier = p.place((centre,0,0))
        pier.block("frame", (0,(height-23.202)*.5,0), (1.378,height+20.849,2.501),False,False)
        pier.block("limestone", (0,height+.626,0), (1.492,.798,2.841),False)
        pier.block("ridge", (0,height-3.712,0), (2.022,.412,2.914))
        if j == spans:
            continue
        x = centre+width*.5
        r = (width-1.326)*.5
        y = height-1.312
        rise = min(5.,r)
        arch = [(x+r*cos(i*pi/10),y-.341-rise*(1.-sin(i*pi/10))) for i in range(11)]
        for (a,b),(c,d) in zip(arch, arch[1:]):
            front = [(c,d,1.287),(a,b,1.287),(a,y,1.287),(c,y,1.287)]
            p.face("limestone",front)
            p.face("shadow",[(qx,qy,-qz) for qx,qy,qz in front][::-1])
            p.face("shadow",[(c,d,-1.287),(a,b,-1.287),(a,b,1.287),(c,d,1.287)])
        for k in range(3):
            p.pane(_window(rng), x+(k-1)*width*.28,height-1.132,1.337,.44,.67,.193)


def cable(p, start, end, sag, width=.071):
    previous = start
    for j in range(1,11):
        t = j/10
        x,y,z = [a*(1-t)+b*t for a,b in zip(start,end)]
        point = (x,y-4*sag*t*(1-t),z)
        p.beam("iron", previous,point,width)
        previous = point


def crane(p):
    p.block("brick", (0,2.681,0), (2.645,5.937,2.723), False)
    p.profile("limestone", [(1.937,5.572),(1.862,6.21),(1.161,6.51)],8)
    p.beam("frame", (0,5.891,0), (0,15.791,0), .434)
    p.beam("frame", (-3.579,9.797,0), (8.886,13.194,0), .427)
    p.beam("ridge", (0,7.331,0), (6.779,12.681,0), .287)
    p.beam("ridge", (0,15.641,0), (-3.331,9.907,0), .226)
    p.block("brick", (-3.283,9.302,0), (1.122,1.336,1.252))
    cable(p,(0,15.699,0),(8.64,13.163,0),.467)
    p.beam("iron", (8.627,13.134,0), (8.627,5.031,0), .089)
    p.block("iron", (8.627,5.187,0), (.389,.491,.479))


def ships(p, rng):
    """Bare masts where the tide has left the boats out of sight."""
    for x in (-8.19,1.03,8.22):
        mast = p.place((x,0,rng.uniform(-1.222,2.326)),rng.uniform(-21,32))
        h = rng.uniform(21.,28.)
        mast.profile("frame", [(.339,-4),(.213,h-6),(.094,h)],5)
        for i in range(3):
            y = h*(.567+.173*i)
            w = h*(.245-.066*i)
            mast.beam("frame",(-w,y,0),(w,y,.018),.191)
            mast.beam("iron",(-w,y,0),(0,y+2.147,0),.053)
            mast.beam("iron",(w,y,0),(0,y+2.147,0),.053)
        cable(mast,(0,h*.868,0),(7.096,1.08,0),1.122)
        cable(mast,(0,h*.774,0),(-6.893,1.071,0),.971)
