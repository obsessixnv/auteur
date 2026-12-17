"""The Beadle's two great bells and the hammers outside their sound bows."""
from math import cos, sin, tau

from host_art import Host, bead, path, swing


def radial(a,r,y):
    x,z=swing(a)
    return r*x,y,r*z


def carillon():
    g=Host()
    # Follow the outer wall, the battered lip and the inner casting
    # in one turn. The lower arm passes through the hollow of the bell.
    levels=[
        (.351,.069),(.309,.121),(.276,.189),(.241,.225),
        (.193,.242),(.171,.266),(.147,.258),(.122,.244),
        (.049,.247),(-.071,.258),(-.139,.283),(-.177,.306),
        (-.205,.333),(-.216,.347),(-.242,.354),(-.266,.343),
        (-.294,.381),(-.318,.392),(-.333,.376),(-.331,.339),
        (-.301,.319),(-.262,.284),(-.212,.271),(-.133,.246),
        (.087,.214),(.229,.16),(.269,.081),(.351,.069),
    ]
    metal=["gold","brass","iron","brass","patina","edge","brass",
           "iron","iron","iron","brass","patina","brass","iron",
           "patina","brass","edge","gold","brass","iron","jet","iron",
           "night","brass","iron","patina","brass"]
    def lip(a):
        crack=abs((a/tau-.071+.5)%1-.5)
        return .005*sin(3*a+.3)+.003*cos(8*a)+max(0,1-crack*27)**2*.074
    def casting(u,v):
        j=round(v*(len(levels)-1))
        y,r=levels[j]
        a=tau*u
        d=.0021*sin(6*a+1.6*v)+.0023*cos(3*a+1.773*v)
        return radial(a,r+d,y+max(0,-y/.334)**5*lip(a))
    g.grid(casting,48,len(levels)-1,lambda i,j:metal[j],wrap=True,reverse=True)
    # A scalloped frieze of cusped arches. These catch a narrow band
    # of light as the keeper turns, even when the iron is in shadow.
    for j in range(10):
        a=tau*j/10
        g.thread([radial(a,r,y)for r,y in ((.208,.249),(.248,.183),
                  (.266,.148),(.259,.013),(.277,-.084),(.321,-.18))],
                 [.011,.014,.021,.017,.024,.027],"patina" if j%2 else "brass",6)
        g.gem(radial(a,.271,.126),.018,.052,"edge")
        g.gem(radial(a,.298,-.126),.028,.051,"patina")
        bead(g,radial(a,.324,-.166),.016,"gold")
        arch=a+tau/20
        for sign in (-1,1):
            g.thread([radial(arch+sign*tau*w,r,y)for w,r,y in
                      ((.047,.301,-.161),(.042,.276,-.076),(.037,.26,-.013),
                       (.023,.252,.045),(0,.249,.087))],
                     [.018,.011,.014,.013,.008],"gold" if j%2==0 else "brass",5)
        g.gem(radial(arch,.255,-.039),.026,.061,"brass")
        g.gem(radial(arch,.273,-.039),.012,.029,"lacquer" if j%3 else "patina")
        g.thread([radial(arch,.362,-.246),radial(arch,.343,-.219)],
                 [.005,.012],"edge",5)
        for k in range(3):
            z=a+(.11+.192*k)
            bead(g,radial(z,.358,-.235+.013*sin(6*z)),.009,"edge")
        g.thread([radial(a,.117,.31),radial(a,.201,.276),radial(a,.228,.241)],
                 [.009,.014,.008],"patina" if j%2 else "brass",6)
    for k in (3,6,12,14,16,19):
        pts=path(48,lambda t:casting(t,k/(len(levels)-1)))
        g.thread(pts,.007 if k!=16 else .012,"gold" if k in (3,14,16) else "brass",5)
    # One side has split up from the chipped edge. The cast staples
    # bridge the break at two heights, one twisted out of line.
    cut=[(.434,.381,-.287),(.387,.35,-.263),(.442,.362,-.24),
         (.401,.352,-.22),(.414,.304,-.153),(.376,.277,-.117)]
    g.thread([radial(a,r,y)for a,r,y in cut],[.012,.013,.009,.008,.005,.002],"jet",5)
    for a,r,y in (cut[2],cut[4]):
        g.thread([radial(a-.102,r-.017,y+.009),radial(a-.074,r+.009,y+.011),
                  radial(a+.067,r+.012,y-.006),radial(a+.107,r-.016,y-.004)],
                 .007,"iron",5)
    # Clevises for the outer hammer and the armature under the crown.
    g.cut([(.316,.119,.115,0),(.342,.131,.126,0),(.369,.089,.084,0),(.393,.05,.056,0)],
          ["brass","edge","iron"],16)
    for s in (-1,1):
        g.thread([(s*.038,.339,0),(s*.127,.382,0),(s*.213,.294,-.008),
                  (s*.243,.209,-.024)],[.028,.031,.023,.032],"brass",7)
        g.thread([(s*.243,.209,-.091),(s*.243,.209,.043)],.041,"iron",9)
        for z in (-.091,.043):
            bead(g,(s*.243,.209,z),.029,"gold")
    g.save("carillon","A dented shoulder bell with an open lip, cracked sound bow and a frieze of lancets")


def striker():
    g=Host()
    # Suspended from the outside of the bell. The head is a compact
    # lump of black iron, with a bright scar at the striking face.
    g.thread([(-.058,0,0),(.058,0,0)],.029,"gold",8)
    for s in (-1,1):
        g.thread([(s*.042,.014,-.002),(s*.047,-.044,-.062),
                  (s*.038,-.189,-.103),(s*.021,-.327,-.143),
                  (s*.017,-.406,-.163)],
                 [.021,.019,.011,.017,.026],"brass",7)
        bead(g,(s*.048,-.061,-.063),.022,"edge")
    g.thread([(0,-.071,-.069),(0,-.187,-.108),(0,-.382,-.154)],
             [.027,.023,.041],"iron",8)
    g.gem((0,-.222,-.139),.027,.073,"gold")
    g.gem((0,-.222,-.154),.019,.043,"lacquer")
    g.orb((0,-.411,-.166),(.071,.077,.068),"iron",10,6)
    g.thread([(0,-.411,-.232),(0,-.411,-.108)],.059,"brass",10)
    g.thread([(0,-.411,-.112),(0,-.411,-.097)],[.057,.042],"edge",9)
    g.circlet((0,-.411,-.231),.051,.012,"gold",n=12,sides=5)
    g.gem((0,-.411,-.247),.034,.058,"patina")
    g.save("hammer","Counterweighted hammer suspended at the outer edge of the bell")
