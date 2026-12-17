"""Inspect a fresh model or an entire static district through Auteur, with the game's lighting."""
import argparse
from pathlib import Path

from shoal import chapters
from sitecraft import Site, data
import storm


def gallery(root, chapter, eye, aim):
    root.mkdir(exist_ok=True, parents=True)
    layout=chapters()[chapter]
    site=Site(root,layout,chapter)
    models=root/"models"
    models.mkdir(exist_ok=True)
    storm.art(models)
    storm.light(site)
    site.lines[1:3]=["1.position "+data(*eye),"1.target "+data(*aim)]
    return site


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--chapter",type=int,choices=range(4),default=0)
    parser.add_argument("--eye",type=float,nargs=3,default=[0,6.35,6.2])
    parser.add_argument("--aim",type=float,nargs=3,default=[0,5.67,-4])
    parser.add_argument("--fortress",action="store_true")
    parser.add_argument("--rebuild",action="store_true")
    args=parser.parse_args()
    site=gallery(args.out,args.chapter,args.eye,args.aim)
    if args.fortress:
        import seawall
        if args.rebuild:
            seawall.art(args.out/"models")
        seawall.place(site,site.layout)
    site.write(args.out/"study.world")
