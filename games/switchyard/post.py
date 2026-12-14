"""One fitted signal post with a painted chevron and brass end caps."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scenes"))
from look.stylised import build as art


def paint(folder):
    folder.mkdir()
    art.MODELS=folder
    art.SEED=8181
    red="c73726"
    metal="233546"
    gold="ffae27"
    colors=[(0,metal),(.12,gold),(.16,metal),(.28,red),(.58,"fff0a5"),
            (.74,red),(.95,"fff0a5"),(1.11,red),(1.32,"fff0a5"),(1.47,red),
            (1.51,metal),(1.54,gold),(1.72,metal),(1.77,gold),(1.8,metal)]
    m=art.Mesh()
    prev=None
    for i,(y,color) in enumerate(colors):
        tilt=.102 if .5<y<1.44 else 0
        ring=[(x,y-.9+(tilt if x>0 else 0),z) for x,z in [(-.12,-.14),(-.12,.14),(.12,.14),(.12,-.14)]]
        if prev is None:
            m.face(ring[::-1],metal)
        else:
            for j in range(4):
                m.face([prev[j-1],prev[j],ring[j],ring[j-1]],colors[i-1][1])
        prev=ring
    m.face(prev,gold)
    m.export("marker","Striped railway clearance marker with brass cage")
    art.palette()
