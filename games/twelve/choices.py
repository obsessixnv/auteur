"""Write two independent challenge proposals for a generated Line Twelve project."""
import argparse
import json
from pathlib import Path
import subprocess

CLI=Path(__file__).resolve().parents[2]/"auteur"


def anchor(project,key,file,prefix):
    data=json.loads(subprocess.check_output([CLI,"source",project,key,"--radius","0"],text=True,timeout=60))
    matches=[line["text"] for section in data["excerpts"] if section["file"]==file
             for line in section["lines"] if line["text"].startswith(prefix) and not line.get("shortened")]
    if len(matches)!=1:
        raise ValueError(f"Expected one {prefix!r} line in {file}. Use a fresh Line Twelve project.")
    return data["source"],dict(file=file,before=matches[0])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("out",type=Path,help="New directory outside the game")
    args=parser.parse_args()
    if args.out.exists() or args.out.is_symlink() or args.out.resolve().is_relative_to(args.project.resolve()):
        parser.error("Choose a new directory outside the game")
    try:
        source,words=anchor(args.project,"text:wire:answer","wire.strings","answer ")
        again,ending=anchor(args.project,"function:dispatch","extensions/dispatch/dispatch.ts","  if(steps) return ")
    except (ValueError,subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    if again!=source:
        parser.error("Project changed while preparing the proposals. Retry.")
    words["after"]="answer One low horn. The bell is still off for repairs."
    ending["after"]="""  if(steps && duet && w.value("checked_load")) {
    return {score:225, cue:"chorus", title:"YESTERDAY'S PIANO",
      line:"Tonight's choir sings with yesterday's pianist."};
  }
"""+ending["before"]
    args.out.mkdir(parents=True)
    for name,edit in (("words",words),("ending",ending)):
        (args.out/(name+".json")).write_text(json.dumps(dict(source=source,edits=[edit]),indent=2)+"\n")


if __name__=="__main__":
    main()
