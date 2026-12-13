"""Independent geometry and timing check of the parade, including both bells."""
import math
import re
from routes import Flight, build, WIN
from bindings import terms
from build import SOURCE

GATES=(100,101,102,103,104)
BELLS=(200,210)


def fields(game):
    return {key:tokens for key,*tokens in terms(game/"game.world")}


def check_limits(data):
    def xy(i):
        return tuple(map(float,data[f"{i}.position"][:2]))
    def box(i):
        k,*axes=data[f"{i}.shape"]
        assert k=="box"
        return tuple(float(x)/2 for x in axes[:2])
    def sphere(i):
        k,r=data[f"{i}.shape"]
        assert k=="ball"
        return float(r)
    def value(key):
        return float(data["value."+key][0])
    low,high=value("min_height"),value("max_height")
    short,long=value("short_line"),value("long_line")
    bx,by=box(40)
    r=sphere(10)
    # The basket cannot pass below a roof or miss a whole building
    # between ticks. Include the maximum lateral swing on both sides.
    upper=[]
    lower=[]
    intervals=[]
    for i in GATES[::2]:
        (x,y),(w,h)=xy(i),box(i)
        assert low-long+by > y-h
        assert value("speed")+2*.086*(long-.94) < 2*w
        upper.append(high-by-(y+h))
        intervals.append((x-w,x+w))
    for j in BELLS:
        x,y=xy(j)
        lower.append(low-by-(y+sphere(j)))
        intervals.append((x-bx-sphere(j), x+bx+sphere(j)))
    intervals.sort()
    assert all(a[1]<b[0] for a,b in zip(intervals,intervals[1:]))
    gap=min(lower)-max(upper)
    assert gap > .13 and short<min(upper) and long>max(lower)
    print("Line length ceilings at roofs (m)", [round(x,3) for x in upper])
    print("Line length floors at bells (m)", [round(x,3) for x in lower])
    print("Smallest separation (m)",round(gap,3),flush=True)
    return xy,box,sphere


def check_view(game, data):
    # This course uses a fixed-height camera looking along -Z. The
    # winch instruction and the lower controls occupy different rows.
    src=(game/"rules/parade.ts").read_text()
    view=float(data["9000.view"][0])
    _,eye_y,eye_z=map(float,data["9000.position"])
    focal=180/math.tan(math.radians(view)/2)
    def bottom(i):
        _,y,z=map(float,data[f"{i}.position"])
        kind,*axes=data[f"{i}.shape"]
        half=float(axes[0]) if kind=="ball" else float(axes[1])/2
        return 180+focal*(eye_y-y+half)/(eye_z-z)
    def control(name):
        match=re.search(r'button\("'+name+r'",[^{}]+\{x: \d+, y: (\d+), width: \d+, height: (\d+)\}',src)
        assert match,name
        return int(match[1]),int(match[2])
    tip,h=control("tip")
    lower=min(control(k)[0] for k in ("pilot","winch","result"))
    gaps=(tip-max(bottom(i) for i in range(40,47)),lower-tip-h,
          lower-max(bottom(i+j) for i in BELLS for j in range(5)))
    print("Basket to hint, hint to controls, clapper to controls (px)",[round(x,3) for x in gaps])
    assert min(gaps)>=3, "the instructions or controls cover the basket or the bell"


def inspect(flight):
    data=fields(flight.game)
    earlier=fields(SOURCE/"game")
    altered={k for k in data.keys()|earlier.keys() if data.get(k)!=earlier.get(k)}
    assert altered == {f"{i+j}.position" for i in BELLS for j in range(5)}
    check_view(flight.game,data)
    xy,box,sphere=check_limits(data)
    bx,by=box(40)
    r=sphere(10)
    poses=flight.observe(flight.win,range(1,WIN+1),(10,40,*BELLS))
    margins=[math.inf]*5
    first_touch={}
    last_x=-1
    for tick,row in poses.items():
        x,y,_=row[10,"position"]
        a,b,_=row[40,"position"]
        assert abs(y-b-row["line"])<1e-5
        assert row["min_height"]-1e-6 <= y <= row["max_height"]+1e-6
        assert row["short_line"]-1e-6 <= y-b <= row["long_line"]+1e-6
        assert abs(x-a) <= .086*(row["long_line"]-.94)+1e-6
        assert x>=last_x and abs(x-max(0,tick-60)*row["speed"]) < 1e-5
        last_x=x
        for k,gate in enumerate(GATES):
            (cx,cy),(w,h)=xy(gate),box(gate)
            bridge=k%2==1
            edge=cy-h if bridge else cy+h
            dx=max(0,abs(x-cx)-w)
            if dx<r:
                gap=(edge-y if bridge else y-edge)-math.sqrt(r*r-dx*dx)
                margins[k]=min(margins[k],gap)
            if abs(a-cx)<=w+bx:
                gap=(edge-b if bridge else b-edge)-by
                margins[k]=min(margins[k],gap)
            # Even a thin line passing through a bridge would be a miss.
            if min(a,x)<=cx+w and max(a,x)>=cx-w:
                assert (max(y,b)<edge) if bridge else (min(y,b)>edge)
        for j in BELLS:
            cx,cy=xy(j)
            gap=math.hypot(max(0,abs(a-cx)-bx),max(0,abs(b-cy)-by))-sphere(j)
            if gap<=0 and j not in first_touch:
                first_touch[j]=tick
                print("Basket hit",j,"at tick",tick,"overlap",round(-gap,5),"m. Line",round(y-b,3),"m.")
            # At impact the bell moves out of view. Confirm where it
            # was for every tick until then and that it really leaves.
            position=row[j,"position"][:2]
            if j in first_touch:
                assert position[1] < -10
            else:
                assert math.dist(position,[cx,cy])<1e-5
        assert row["bells"]==len(first_touch)
        assert row["outcome"]==("playing" if tick<WIN else "won")
    assert len(first_touch)==2 and list(first_touch)==list(BELLS)
    assert all(math.isfinite(gap) and gap > 0 for gap in margins)
    assert poses[WIN]["score"]=="600" and last_x>=xy(150)[0]
    print(len(poses),"poses. Minimum clearance per obstacle (m)",[round(m,4) for m in margins])
    return first_touch


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    inspect(Flight(build()))
