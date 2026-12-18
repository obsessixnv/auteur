"""Foundry section and mechanical dimensions in metres from the axle."""
from math import cos, dist, pi, sin, sqrt


# Follow the mould from the inside crown down the bore, around the
# hammered sound bow, then back up the waist to the shoulder and cap.
BORE = (
    (0., -.464), (.177, -.464), (.242, -.477), (.279, -.511), (.309, -.555),
    (.326, -.623), (.339, -.736), (.352, -.902), (.371, -1.032),
    (.394, -1.126), (.427, -1.209), (.471, -1.287), (.518, -1.354),
    (.564, -1.405), (.597, -1.45), (.614, -1.491), (.645, -1.536),
    (.693, -1.581), (.721, -1.602),
)
SECTION = BORE + (
    (.733, -1.614), (.771, -1.619), (.797, -1.613), (.816, -1.601),
    (.821, -1.591), (.82, -1.574), (.812, -1.563), (.806, -1.551),
    (.799, -1.542), (.802, -1.533), (.8, -1.527), (.789, -1.524),
    (.779, -1.508), (.76, -1.49), (.715, -1.463), (.686, -1.44),
    (.647, -1.403), (.64, -1.385), (.643, -1.376), (.64, -1.366),
    (.632, -1.362), (.619, -1.363), (.593, -1.334), (.558, -1.294),
    (.532, -1.252), (.53, -1.242), (.534, -1.231), (.531, -1.224),
    (.518, -1.218), (.499, -1.177), (.474, -1.101), (.46, -1.038),
    (.448, -.96), (.44, -.874), (.433, -.771), (.431, -.713), (.434, -.702),
    (.444, -.697), (.448, -.687), (.445, -.681), (.434, -.676),
    (.432, -.668), (.43, -.61), (.428, -.584), (.438, -.576),
    (.44, -.567), (.435, -.558), (.425, -.556), (.42, -.52), (.412, -.492),
    (.39, -.464), (.36, -.443), (.317, -.421), (.26, -.409), (.241, -.404),
    (.233, -.394), (.227, -.382), (.187, -.376), (.13, -.374), (0., -.374),
)
SIDES = 96
PIN = .51
LENGTH = 1.034
BALL = .123
SHAFT = .026
WHEEL_X = 1.65
WHEEL = .557
DROP = 3.59
PULL = (WHEEL_X, -DROP, WHEEL)


def clearance(delta):
    """Minimum distance from the iron ball to all bore segments in the swing plane."""
    r, y = LENGTH*sin(delta), -PIN-LENGTH*cos(delta)
    candidates = []
    for (x0, y0), (x1, y1) in zip(BORE, BORE[1:]):
        x, h = x1-x0, y1-y0
        t = min(1., max(0., ((r-x0)*x+(y-y0)*h)/(x*x+h*h)))
        p = x0+t*x, y0+t*h
        candidates.append((dist((r,y), p)-BALL, p))
    return min(candidates)


def contact():
    # The clapper swings on X. A multiple of four sectors puts true bore
    # vertices in the fore and aft contact planes.
    lo, hi = 0., .57
    if SIDES % 4 or clearance(lo)[0] <= 0 or clearance(hi)[0] >= 0:
        raise ValueError("The swinging ball has to reach the inner strike band")
    for _ in range(48):
        mid = .5*(lo+hi)
        if clearance(mid)[0] > 0:
            lo = mid
        else:
            hi = mid
    return lo, clearance(lo)[1]


def mechanism():
    """Integrate signed frusta to obtain first and second moments about the axle."""
    # The section includes the hollow. Three Gauss points integrate each
    # polynomial through degree five exactly, including the r^4 term.
    first, inertia = 0., 0.
    m = sqrt(.6)
    for (r, y), (q, h) in zip(SECTION, SECTION[1:]):
        for t, weight in ((-m, 5/9), (0., 8/9), (m, 5/9)):
            radius, altitude = r+(q-r)*(t+1)/2, y+(h-y)*(t+1)/2
            dm = pi*radius*radius*(h-y)*.5*weight*8740
            first -= dm*altitude
            inertia += dm*(altitude*altitude+radius*radius*.25)
    steel = 7760
    ball = (4/3)*pi*BALL**3*steel
    stem = pi*SHAFT**2*(LENGTH-BALL)*steel
    cm = ball*LENGTH + stem*(LENGTH-BALL)*.5
    ci = (ball*(LENGTH**2+.4*BALL**2) + stem*((LENGTH-BALL)**2/3+.25*SHAFT**2))
    stop, (r,y) = contact()
    return dict(axle=inertia + (ball+stem)*PIN**2, moment=first+(ball+stem)*PIN,
                hammer=ci, arm=cm, coupling=cm*PIN, pin=PIN, wheel=WHEEL,
                stop=stop, contactRadius=r, contactY=y)
