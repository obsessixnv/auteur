"""Re-earn a real save in a new project only after comparing every state."""
from contextlib import contextmanager
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from . import evidence
from .delivery import divergence, package_files
from .project import Project, copy_source, destination, digest, inventory, require, version, write_json
from .trace import fingerprint


def read_slot(path):
    # These bytes are an untrusted request for a bounded replay. The old
    # program must reproduce the complete file, checksum and all.
    require(path.is_file() and not path.is_symlink(), "Choose a regular save file")
    limit=16*1024*1024
    with path.open("rb") as stream:
        raw=stream.read(limit+1)
    require(len(raw)<=limit, "Choose a save of at most 16 MiB")
    header, marker, tail=raw.partition(b"\ninputs\n")
    lines=header.split(b"\n")
    require(marker and len(lines)==8 and lines[0]==b"auteur-progress 1" and
            re.fullmatch(rb"tick [1-9][0-9]{0,4}",lines[2]) and
            re.search(rb"checksum [a-f0-9]{16}\nprogress\.complete\n\Z",tail),
            "Expected complete Auteur progress format 1")
    tick=int(lines[2][5:])
    require(tick<=36000, "Choose progress up to picture 36,000")
    inputs=tail.rsplit(b"checksum ",1)[0]
    return raw,tick,inputs


@contextmanager
def old_game(game, tmp, runner, baseline, previous_engine):
    """Run only a trusted program chosen by the caller, always on copies."""
    if runner is not None:
        require(previous_engine is None and baseline is None, "Use --previous-engine only with --baseline")
        runner=runner.absolute()
        binary,assets=package_files(runner)
        local=tmp/"native"/runner.name
        shutil.copytree(runner.parent/"data",local.parent/"data",symlinks=True)
        shutil.copy2(runner,local)
        require(package_files(local)==(binary,assets),"Previous build changed during copy")
        yield local,dict(binary=binary,data=fingerprint(assets))
        require(package_files(runner)==package_files(local)==(binary,assets),"Previous build changed")
    else:
        require(baseline is not None, "Choose the previous build or a saved version")
        engine=previous_engine.resolve() if previous_engine is not None else game.engine
        saved,files=version(game.root,baseline,engine=engine)
        binary=digest(engine)
        copy_source(saved.root,tmp/"prior")
        local=Project(tmp/"prior",engine=engine)
        require(inventory(local.root)==files,"Previous source changed during copy")
        yield local,dict(baseline=baseline,engine=binary,source=fingerprint(files))
        require(version(game.root,baseline,engine=engine)[1]==files==inventory(local.root)
                and digest(engine)==binary,"Previous source or engine changed")


def play(player, work, ticks, inputs, slot, label):
    path=work/(label+".hashes")
    args=["--inputs",inputs,"--progress",slot,"--hashes",path]
    options=dict(capture_output=True,text=True,timeout=300)
    if isinstance(player,Project):
        proc=player.run("run",["--ticks",str(ticks),*args],**options)
    else:
        proc=subprocess.run([player,"--verify",str(ticks),*args],cwd=work,check=True,**options)
    states=[(int(t),h) for t,h in (row.split() for row in path.read_text().splitlines())]
    require(len(states)==ticks+1 and all(re.fullmatch("[0-9a-f]{16}",h) for _,h in states),
            f"Incomplete progress replay in {label}")
    return states,evidence.events(proc.stdout)


def verify_load(player, work, inputs, slot, expected, label):
    data=slot.read_bytes()
    states,_=play(player,work,0,inputs,slot,label)
    require(states==[expected] and slot.read_bytes()==data, f"Could not reopen the {label} checkpoint")


def first_event(before,after):
    for i in range(max(len(before),len(after))):
        a,b=(events[i] if i<len(events) else None for events in (before,after))
        if a!=b:
            return dict(index=i,expected=a,actual=b)


def upgrade(game, slot, *, runner=None, baseline=None, previous_engine=None, out=None):
    raw,tick,inputs=read_slot(slot)
    if out is not None:
        require(not out.exists() and not out.is_symlink() and not out.resolve().is_relative_to(game.root)
                and (runner is None or not out.resolve().is_relative_to(runner.resolve().parent)),
                "Choose a new directory outside the project and previous build")
    files,engine=inventory(game.root),digest(game.engine)
    with tempfile.TemporaryDirectory() as work:
        tmp=Path(work)
        take=tmp/"earned.log"
        take.write_bytes(inputs)
        before,after=tmp/"prior.save",tmp/"current.save"
        with old_game(game,tmp,runner,baseline,previous_engine) as (player,origin):
            a,prior=play(player,tmp,tick,take,before,"original")
            require(before.is_file() and before.read_bytes()==raw,
                    "Previous game did not earn this exact save. Check the build and file integrity.")
            verify_load(player,tmp,take,before,a[-1],"original-load")
            copy_source(game.root,tmp/"source")
            current=Project(tmp/"source",engine=game.engine)
            require(inventory(current.root)==files,"Project changed during copy")
            b,events=play(current,tmp,tick,take,after,"current")
            require(all(i==t==s for i,((t,_),(s,_)) in enumerate(zip(a,b,strict=True))),
                    "Incomplete picture sequence in progress replay")
            first=divergence(a,b)
            change=first_event(prior,events)
            # Ignore only the game's identity and the resulting checksum.
            # In particular, keep the exact local time, controls and earned
            # checkpoint, even if an event did not change the state hash.
            def evidence_bytes(data):
                return data.split(b"\n",2)[-1].rsplit(b"checksum ",1)[0]
            earned=after.is_file() and evidence_bytes(after.read_bytes())==evidence_bytes(raw)
            passed=earned and first is None and change is None
            if passed:
                verify_load(current,tmp,take,after,b[-1],"current-load")
            report=dict(format=1,passed=passed,picture=tick,states=len(a),
                        original=origin,source=fingerprint(files),engine=engine,
                        inputs=hashlib.sha256(inputs).hexdigest(),
                        previous_save=hashlib.sha256(raw).hexdigest(),events=prior,
                        first=first,event_difference=change,same_checkpoint=earned,
                        save=digest(after) if passed else None)
        def unchanged():
            require(read_slot(slot)[0]==raw and take.read_bytes()==inputs and
                    inventory(game.root)==inventory(current.root)==files and digest(game.engine)==engine,
                    "Source, engine or original save changed during upgrade")
        unchanged()
        if passed and out is not None:
            with destination(out) as staged:
                copy_source(current.root,staged)
                (staged/".auteur").mkdir()
                target=staged/".auteur/progress.save"
                shutil.copyfile(after,target)
                write_json(staged/".auteur/upgrade.json",report)
                require(inventory(staged)==files and digest(target)==report["save"],"Copy changed during export")
                unchanged()
        return report
