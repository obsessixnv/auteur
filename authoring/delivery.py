"""Qualify a relocated native game against a fresh replay of its source."""
from contextlib import contextmanager
from pathlib import Path
import shutil
import subprocess
import tempfile

from . import evidence
from .project import Project, copy_source, digest, inventory, require
from .trace import actions, fingerprint
from .trials import select


def build(game, out, size, **kwargs):
    out = out.absolute()
    require(not out.exists() and not out.is_symlink() and not out.resolve().is_relative_to(game.root),
            "Use a new folder outside the game source")
    game.run("build",["--render","pbr","--size",size,"--out",out,
                      "--target","native","--keys","play.keys"],**kwargs)


def suffix(stream, tick):
    """Regenerate held inputs from the first resumed step, including held keys."""
    yield from evidence.input_changes(actions(row["raw"]) for row in evidence.frames(stream,{})
                                      if row["tick"]>tick)


def shipped(binary, work, ticks, inputs, label, slot=None):
    hashes = work/(label+".hashes")
    args = [binary,"--verify",str(ticks),"--inputs",inputs,"--hashes",hashes]
    if slot:
        args += ["--progress",slot]
    subprocess.run(args,cwd=work,capture_output=True,text=True,check=True,timeout=300)
    records = [row.split() for row in hashes.read_text().splitlines()]
    require(len(records)==ticks+1, "Incomplete package verification")
    return [(int(t),state) for t,state in records]


def divergence(expected, got):
    for (t,a),(picture,b) in zip(expected,got,strict=True):
        if (t,a)!=(picture,b):
            return dict(picture=t,expected=a,actual=b,actual_picture=picture)


def _last_picture(trace, levels, ticks):
    """Best effort only. A timeout can leave the final source row half written."""
    try:
        with trace.open("rb") as stream:
            header = stream.readline(4096)
            if not header.endswith(b"\n"):
                return ""
            first = stream.tell()
            limit = 1 << 20
            start = max(first,stream.seek(0,2)-limit)
            stream.seek(start)
            complete = stream.read(limit).rpartition(b"\n")[0]
        _, boundary, row = complete.rpartition(b"\n")
        if not boundary and start>first:
            return ""  # The bounded tail may begin inside this row.
        keys = header.rstrip(b"\r\n").split(b"\t")
        fields = dict(zip(keys,row.rstrip(b"\r").split(b"\t"),strict=True))
        tick, level, local = int(fields[b"tick"]), fields[b"level"].decode(), int(fields[b"local"])
        if len(keys)==len(fields) and level in levels and 0<=local<=tick<=ticks:
            return f", last observed source picture {tick} (stage {level}, local {local})"
    except (OSError,ValueError,KeyError):
        pass
    return ""


def test_case(game, binary, case, work, resume):
    work.mkdir()
    spec = game.cases[case]
    inputs, ticks = game.local(spec["inputs"]),spec["ticks"]

    @contextmanager
    def phase(label,anchor=None):
        try:
            yield
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired,OSError) as exc:
            context = f"Verification case {case}, phase {label}"
            if anchor is not None:
                context += f", resume anchor {anchor}"
            if label=="source":
                context += _last_picture(work/"trace",game.worlds,ticks)
            exc.verification_context = context
            raise

    with phase("source"):
        report, hashes, _ = evidence.replay(game,case,work)
    source = dict(case=case,input_sha256=digest(inputs),result=report["result"],score=report["score"],
                 states=len(hashes),states_sha256=digest(work/"states"),source_passed=report["passed"],
                 required=report.get("required",[]))
    if binary is None:
        return source
    expected = list(enumerate(hashes))
    with phase("full"):
        actual = shipped(binary,work,ticks,inputs,"full")
    first = divergence(expected,actual)
    save = None
    if resume:
        with (work/"trace").open() as stream:
            anchor = next((d["tick"] for d in evidence.frames(stream,{})
                           if d["event"].startswith(("checkpoint ","exit ")) and d["tick"]<ticks),None)
            require(anchor is not None, f"Case {case} never reached a resumable save point")
            rest = work/"rest.log"
            rest.write_text("".join(suffix(stream,anchor)))
        slot = work/"progress.save"
        with phase("prefix",anchor):
            prefix = shipped(binary,work,anchor,inputs,"prefix",slot)
        require(slot.is_file(),"Standalone game did not save")
        proof = digest(slot)
        with phase("resume",anchor):
            remaining = shipped(binary,work,ticks-anchor,rest,"resume",slot)
        save = dict(picture=anchor,sha256=proof,states=len(remaining),
                    first=divergence(expected[:anchor+1],prefix) or divergence(expected[anchor:],remaining))
    return dict(source,states=len(actual),passed=report["passed"] and first is None and (not save or save["first"] is None),
                first=first,resume=save)


def campaigns(game, cases):
    keys = select(game,cases) if cases is not None else [k for k,s in game.cases.items() if not s.get("stage")]
    require(keys and all(not game.cases[k].get("stage") for k in keys),
            "Only complete campaign recordings can verify a standalone game")
    return keys


def verify(game, runner, cases=None, resume=False):
    runner = runner.absolute()
    assets = runner.parent/"data"
    require(runner.is_file() and not runner.is_symlink() and assets.is_dir() and not assets.is_symlink(),
            "Choose a trusted native game executable beside its data folder")
    keys = campaigns(game,cases)
    source, bundle, program = inventory(game.root),inventory(assets),digest(runner)
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        copy_source(game.root,tmp/"source")
        require(inventory(tmp/"source")==source, "Project changed during copy")
        copy = Project(tmp/"source",engine=game.engine)
        relocated = tmp/"relocated"/runner.name
        shutil.copytree(assets,relocated.parent/"data",symlinks=True)
        shutil.copy2(runner,relocated)
        require(digest(relocated)==program and inventory(relocated.parent/"data")==bundle,
                "Package changed while relocating")
        results = [test_case(copy,relocated,key,tmp/("case-"+key),resume) for key in keys]
        require(inventory(copy.root)==source and inventory(game.root)==source and
                digest(runner)==program and inventory(assets)==bundle,"Source or package changed")
    return dict(passed=all(r["passed"] for r in results),source=fingerprint(source),
                binary=program,data=fingerprint(bundle),reports=results)
