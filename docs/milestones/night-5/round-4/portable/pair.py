"""Verify the two folders of one build against both native CI witnesses.

From the repo root supply matching eng and eng.exe in one folder, the
Linux binary path, a fresh destination below target, the Linux log and
the Windows log. The native logs can include GitHub timestamp prefixes.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import re
import sys

sys.path.insert(0,str(Path("crates/cli/tests").resolve()))
import portable


def read(path, platform):
    files = []
    states = []
    outcomes = []
    for line in path.read_text(encoding="utf-8").splitlines():
        # Raw CI logs have a timestamp as the first field.
        line = re.sub(r"^\d{4}-\d\d-\d\dT\S+ ", "", line).strip()
        if not line.startswith(platform+" "):
            continue
        _, *fields = line.split()
        if fields[0] == "file":
            _,name,h = fields
            files.append((name,h))
        elif fields[0] == "states":
            states.append(fields[1])
        elif len(fields) == 8 and fields[1] in ("won","lost"):
            outcomes.append(" ".join(fields))
    assert len(files)==3 and len(states)==1 and len(outcomes)==22, (path,len(files),len(states),len(outcomes))
    return sorted(files),states[0],outcomes


def check(eng, folder, witnesses):
    folder.relative_to(Path("target").resolve())
    assert portable.PLATFORM=="linux" and eng.with_name("eng.exe").is_file()
    folder.mkdir(parents=True)
    pair=folder/"one build"
    print(*portable.run([eng,"build",portable.WORLD,"--rules",portable.RULES,"--out",pair]),sep="\n")
    for os_name in ("linux","windows"):
        files=portable.receipt(pair/os_name)
        assert len(files)==3
        for name,h in files:
            print(os_name,"file",name,h,flush=True)
        if os_name in witnesses:
            assert files==witnesses[os_name][0], (os_name,"game bytes differ")
    empty=folder/"empty"
    empty.mkdir()
    stream=sha256()
    outcomes=[]
    wins=0
    for label,log in portable.cases():
        inputs,expected,result=portable.reference(eng,folder,label,log)
        output=folder/f"{label}.game"
        status=portable.run([pair/"linux/game","--verify",str(portable.TICKS),"--inputs",inputs,
                             "--hashes",output],cwd=empty,env=dict(PATH=str(empty),TMPDIR=str(empty),HOME=str(empty)))
        rows=portable.read_trace(output)
        assert rows==expected and portable.outcome(status)==result
        stream.update((label+"\n"+"\n".join(rows)+"\n").encode("ascii"))
        wins+=int(result.startswith("won "))
        outcomes.append(f"{label} {result} {len(rows)} hashes matched through {rows[-1].split()[1]}")
    assert len(outcomes)==22 and wins==12 and not list(empty.iterdir())
    print("pair states",stream.hexdigest())
    print("22 Linux runs in a new room, 12 wins, 10 losses, 8822 matching states")
    for platform,(_,digest,expected) in witnesses.items():
        assert outcomes==expected and digest==stream.hexdigest(), platform
        print(platform,"matched its native executable and data, all outcomes and 8822 states")
    if len(witnesses)!=2:
        print("Incomplete proof. Only native logs supplied were checked.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("eng",type=Path)
    cli.add_argument("out",type=Path)
    cli.add_argument("linux",type=Path)
    cli.add_argument("windows",type=Path)
    args=cli.parse_args()
    witnesses={p:read(getattr(args,p),p) for p in ("linux","windows")}
    check(args.eng.resolve(strict=True),args.out.resolve(),witnesses)
