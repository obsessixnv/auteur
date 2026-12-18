"""Physical finishes shared by the exterior stone, furnishings and water."""
from castle.stonework import Surface
from castle.pigments import CATALOG


def texture(name,*,tint=None,rough=None,scale=1,detail=()):
    return Surface(name,tuple(i*scale for i in CATALOG[name].metres),tint,rough,detail)


MATERIALS={
    "sail":texture("sail"),
    "linen":texture("linen"),
    "line":texture("oak",tint=(1,.92,.72),scale=.51),
    "bilge":texture("oak",tint=(.62,.75,.81),rough=.71),
    "jet":texture("basalt",tint=(.58,.65,.76),rough=.64),
    "kelp":Surface(tint=(.13,.14,.074),rough=.49),
    "wall":texture("ashlar",detail=("relief .0068",)),
    "ashlar":texture("ashlar"),
    "pave":texture("pave",detail=("relief .006",)),
    "damp":texture("pave",tint=(.68,.78,.85),rough=.7,detail=("relief .005",)),
    "stone":texture("cut"),
    "white":texture("cut",tint=(1,.99,.88)),
    "slate":texture("slate"),
    "cold":texture("cut",tint=(.48,.57,.65)),
    "oak":texture("oak"),
    "bronze":texture("bronze"),
    "iron":texture("iron"),
    "sand":texture("sand",detail=("relief .0037",)),
    "basalt":texture("basalt"),
    "sea":texture("sea",detail=("flow .031 -.063",)),
    "brine":texture("sea",detail=("flow -.016 .025",),scale=.51),
    "sluice":texture("sluice",detail=("flow 0 -.84",)),
    "gate_surge":texture("sluice",detail=("flow .13 -1.12","emission .56 1.15 1.44 mask")),
    "surf":texture("spume",detail=("emission .87 .96 1.04 mask","additive on","flow .048 .159",),scale=.69),
    "spume":texture("spume",detail=("flow .029 -.09",)),
    "black":texture("cut",tint=(.23,.26,.29),rough=.91),
    "wick":Surface(tint=(.82,.52,.33),detail=("emission 6.7 2.45 .55",)),
    "flame":Surface(tint=(1,.89,.73),detail=("emission 13.4 4.3 .71",)),
    "grip_cold":Surface(tint=(.53,.81,.94),detail=("emission .402 2.34 3.42",)),
    "grip_hot":Surface(tint=(.95,.36,.15),detail=("emission 3.192 .648 .138",)),
    "blue":Surface(tint=(.53,.81,.94),detail=("emission .67 3.9 5.7",)),
    "ember":Surface(tint=(.95,.36,.15),detail=("emission 5.32 1.08 .23",)),
    "wine":Surface(tint=(.34,.054,.045),rough=.91),
}
