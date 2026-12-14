"""Compile the complete prop library and film set without contacting a service."""
from argparse import ArgumentParser
from pathlib import Path
from issue import issue, HERE
from counter import stage


def build(dest,style,jobs,ticks):
    dest.mkdir(parents=True,exist_ok=False)
    rows = issue(dest,style,jobs)
    triangles = sum(r[4] for r in rows if r[1]!="sample")
    print("issued",len(rows)-6,"props,",6,"samples,",triangles,"prop triangles")
    for empty in (False,True):
        frames = stage(dest,ticks,empty)
    print("film ticks",frames-1,"in",dest)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,required=True,help="new output directory")
    cli.add_argument("--style",type=Path,default=HERE/"style.txt")
    cli.add_argument("--jobs",type=int,default=4,choices=range(1,17))
    cli.add_argument("--ticks",type=int,default=60,help="ticks per camera move")
    args = cli.parse_args()
    build(args.out,args.style,args.jobs,args.ticks)
