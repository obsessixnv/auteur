"""Write an isolated alternating route from the standard Firefly Junction starter."""
import argparse
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from authoring.project import Project, copy_source, destination, inventory, require, save, write_json


def alternate(project, out):
    game=Project(project)
    require(not out.resolve().is_relative_to(game.root),"Choose a folder outside the game")
    files=inventory(game.root)
    old="const stops=[-1,1,1,-1,1,-1];"
    new="const stops=[-1,1,-1,1,-1,1];"
    rule=game.local("rules/main.ts").read_text()
    require(rule.count(old)==1,"Start from the original Firefly Junction route")
    # Mirror the final four choices. Mirror both the visitor's detour and its correction.
    starts={"light":953,"retry":1378,"reverse":1575,"overshoot":1113,"visitor":1196}
    flips={"+right":"+left","-right":"-left","+left":"+right","-left":"-right"}
    with destination(out) as folder:
        copy_source(game.root,folder)
        require(inventory(folder)==files,"Incomplete project copy")
        target=Project(folder)
        target.local("rules/main.ts").write_text(rule.replace(old,new))
        for key,first in starts.items():
            spec=target.cases[key]
            body=[]
            changes=0
            for line in target.local(spec["inputs"]).read_text().splitlines():
                tick,seat,action=line.split(" ",2)
                if int(tick)>=first and seat=="1" and action in flips:
                    line=f"{tick} {seat} {flips[action]}"
                    changes+=1
                body.append(line)
            require(changes==(10 if key=="visitor" else 8),f"Unexpected {key} recording")
            relative=f"takes/alternating-{key}.log"
            with (folder/relative).open("x") as stream:
                stream.write("\n".join(body)+"\n")
            spec["inputs"]=relative
        write_json(folder/"auteur.json",target.data)
        save(Project(folder),"alternating")
        require(inventory(game.root)==files,"Original project changed during generation")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    try:
        alternate(args.project,args.out)
    except (OSError,ValueError,KeyError) as error:
        parser.error(str(error))
