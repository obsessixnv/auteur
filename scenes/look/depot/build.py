"""Compile the complete prop library and film set without contacting a service."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from issue import issue, HERE
from counter import stage


def build(dest,style,jobs,ticks):
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(f"choose a new output directory, {dest} exists")
    dest.parent.mkdir(parents=True,exist_ok=True)
    # A missing recipe or failed build must never look like a new collection.
    with TemporaryDirectory(prefix=".depot-",dir=dest.parent) as temp:
        work = Path(temp)
        rows = issue(work,style,jobs)
        triangles = sum(r[4] for r in rows if r[1]!="sample")
        for empty in (False,True):
            frames = stage(work,ticks,empty)
        work.rename(dest)
    print("issued",len(rows)-6,"props,",6,"samples,",triangles,"prop triangles")
    print("film ticks",frames-1,"in",dest)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,required=True,help="new output directory")
    cli.add_argument("--style",type=Path,default=HERE/"style.txt")
    cli.add_argument("--jobs",type=int,default=4,choices=range(1,17))
    cli.add_argument("--ticks",type=int,default=60,help="ticks per camera move")
    args = cli.parse_args()
    build(args.out,args.style,args.jobs,args.ticks)
