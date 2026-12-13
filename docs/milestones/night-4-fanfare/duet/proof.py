"""Can a hand on one stick drive both the burner and the winch?"""
import math
from course import build
from geometry import fields


def proof(game):
    data = fields(game)
    rules = (game / "rules/parade.ts").read_text()
    def value(key):
        return float(data["value."+key][0])
    def box(i):
        kind,w,h,_ = data[f"{i}.shape"]
        assert kind=="box"
        return float(w)/2,float(h)/2
    def circle(i):
        kind,r = data[f"{i}.shape"]
        assert kind=="ball"
        return float(r)
    def xy(i):
        return tuple(map(float,data[f"{i}.position"][:2]))
    def limits(n):
        low,high,left,right=math.inf,-math.inf,math.inf,-math.inf
        for i in range(n,n+5):
            x,y = xy(i)
            w,h = box(i) if data[f"{i}.shape"][0]=="box" else [circle(i)]*2
            left,right = min(left,x-w),max(right,x+w)
            low,high = min(low,y-h),max(high,y+h)
        return left,right,low,high

    # Refuse to reuse the calculation for a changed control law. A separate
    # per-frame check also compares the numerical recurrence to the engine.
    for term in [
        'Number(pilot.held("heat")) - Number(pilot.held("vent"))',
        'Number(crew.held("haul")) - Number(crew.held("lower"))',
        'w.value("distance") + w.value("speed")',
        '.84 * w.value("climb") + .16 * .064 * heat',
        'limit(w.value("altitude") + v, w.value("min_height"), w.value("max_height"))',
        'if (y === w.value("min_height") || y === w.value("max_height")) v = 0',
        'limit(w.value("line") - .036 * reel, w.value("short_line"), w.value("long_line"))',
        '.086 * Math.sin(x * 2.45) * (rope - .94)',
        'const bx = x + swing, by = y - rope',
    ]:
        assert rules.count(term)==1, term

    dx,dy = box(40)
    left,right,_,low_top = limits(210)
    start,stop,high_bottom,_ = limits(220)
    centre,y = xy(103)
    width,depth = box(103)
    ceiling = y-depth-circle(10)
    bottom = value("min_height")
    band = ceiling-bottom
    assert 0<band<.07 and ceiling<value("max_height")
    # Include the horizontal reach of every piece and the maximum
    # basket sway. Move the entire contact interval by 50 ticks in
    # either direction. Include two previous ticks to bound speed.
    shift = dx + .086*max(abs(value(k)-.94) for k in ("short_line","long_line"))
    speed = value("speed")
    assert speed>0 and right+shift<start-shift
    earliest = left-shift-(50+2)*speed
    latest = stop+shift+50*speed
    assert centre-width<earliest<latest<centre+width
    print(f"Bridge [{centre-width:.3f}, {centre+width:.3f}] m, including both shifts and history [{earliest:.3f}, {latest:.3f}] m.")
    # Any contact at the low bell needs this much line. Contact at
    # the high bell is impossible with more than high_limit.
    low_limit = bottom-dy-low_top
    high_limit = ceiling+dy-high_bottom
    assert value("short_line")<high_limit<low_limit<value("long_line")

    # v_t = a v_(t-1) + (1-a) b u_t. In the corridor y changes
    # by at most 'band' in two ticks. For |v_t| > (1-a)b the
    # previous velocity must have the same sign. Neither of those
    # two changes could have clipped (clipping zeroes the velocity).
    a,b = .84,.064
    vmax = (a*band+(1-a)*b)/(1+a)
    assert vmax>(1-a)*b
    # P = y + a/(1-a) v. Then P_t >= P_(t-1) + b u_t. Resetting
    # on the bottom can only increase P. The upper stop is above
    # the bridge. This bounds the sum of heat minus vent over ANY
    # interval here. If the winch touches its maximum length again,
    # use the suffix after the last such tick. A minimum-length
    # clamp can only reduce the haul. Reserve 0.1 mm for rounding.
    possible = (band+2*a/(1-a)*vmax)/b*.036+.0001
    needed = low_limit-high_limit
    print(f"Height band {band:.5f} m. |v| <= {vmax:.7f} m/tick.")
    print(f"Line length must go from >= {low_limit:.4f} to <= {high_limit:.4f} m.")
    print(f"Required haul >= {needed:.5f} m. Copied controls at most {possible:.5f} m. Margin {needed-possible:.5f} m.")
    assert needed-possible>.06
    return (centre-width,centre+width), (low_limit,high_limit), (bottom,ceiling)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    proof(build())
