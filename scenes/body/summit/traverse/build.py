"""Join the two physical courses with one continuous landing and approach."""
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCENES = HERE.parent


def build(folder, offset=Decimal(".84")):
    gap = (SCENES/"gap/game.world").read_text()
    hill = (SCENES/"ascent/game.world").read_text()
    begin = Decimal(".5801")
    end = Decimal(".6")+offset
    deck = gap[:gap.index("2.body")]
    deck += (f"2.body static\n2.shape box 6 1 {end-begin}\n"
             f"2.position 0 -0.5 {(end+begin)/2}\n2.colour 0.79 0.49 0.22\n")
    for line in hill[hill.index("2.body"):hill.index("10.body")].splitlines():
        key,*data = line.split()
        i,name = key.split(".")
        if name=="position":
            data[-1] = str(Decimal(data[-1])+offset)
        deck += f"{int(i)+1}.{name} "+" ".join(data)+"\n"
    walker = gap[gap.index("10.body"):gap.index("value.")]
    camera = "90.view 42\n90.position -3.58 1.65 -1.02\n90.target 0 1.05 .41\n"
    values = "value.joined -1\n"
    for src,prefix in [(gap,"hop_"),(hill,"hill_")]:
        for row in src.splitlines():
            if row.startswith("value."):
                if prefix=="hill_" and row.startswith("value.side "):
                    row = "value.side 0.038"
                values += row.replace("value.","value."+prefix)+"\n"
    folder.mkdir(exist_ok=True,parents=True)
    (folder/"game.world").write_text(deck+walker+camera+values+"world.complete\n")
    locks = (SCENES/"ascent/game.director").read_text()
    (folder/"game.director").write_text(locks.replace(" 1 2 3 4 "," 1 2 3 4 5 "))
    (folder/"play.keys").write_text((SCENES/"gap/play.keys").read_text()+
                                    (SCENES/"ascent/play.keys").read_text())


if __name__=="__main__":
    build(HERE)
