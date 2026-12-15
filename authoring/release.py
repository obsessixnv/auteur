"""Make a local pair of ZIPs and qualify the exact bytes that leave the project."""
import json
from pathlib import Path
import shutil
import stat
import tempfile
import zipfile

from . import delivery
from .project import ROOT, Project, copy_source, destination, digest, inventory, read, require, write_json
from .trace import fingerprint


def pack(root, files, archive, unpacked):
    """Write from an inventory, then reopen our own ZIP in a separate folder."""
    for name in files:
        require(not any(p.startswith(".") for p in Path(name).parts) or name==".gitignore",
                f"Review hidden file before exporting source: {name}")
        require(not any(c in name for c in "\\:\n\r"),f"Unsafe ZIP path: {name}")
    with zipfile.ZipFile(archive,"x") as z:
        for name in sorted(files):
            # A checkout's timestamps, umask and ownership are not release inputs.
            path = root/name
            mode = path.stat().st_mode
            require(stat.S_ISREG(mode) and not path.is_symlink(),"Source changed while packing")
            entry = zipfile.ZipInfo(f"{unpacked.name}/{name}")
            entry.create_system = 3
            executable = bool(mode & 0o111)
            if unpacked.name=="source" and name=="game" and not executable:
                # Some extractors drop the execute bits. Restore only our own launcher.
                require(files[name]==digest(ROOT/"authoring/game"),
                        "Inspect your custom game launcher and grant execute permission before release")
                executable = True
            entry.external_attr = (stat.S_IFREG | (0o755 if executable else 0o644)) << 16
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.file_size = path.stat().st_size
            with path.open("rb") as src, z.open(entry,"w") as dest:
                shutil.copyfileobj(src,dest,1024*1024)
    proof = digest(archive)
    with zipfile.ZipFile(archive) as z:
        require(z.namelist()==[f"{unpacked.name}/{name}" for name in sorted(files)],
                "ZIP inventory changed")
        for entry in z.infolist():
            # Read to EOF to verify the CRC. ZipFile.extract loses the Unix mode.
            path = Path(z.extract(entry,unpacked.parent))
            if (entry.external_attr >> 16) & 0o111:
                path.chmod(0o755)
    require(inventory(unpacked)==files, f"Files changed during export of {archive.name}")
    return dict(sha256=proof,bytes=archive.stat().st_size,files=len(files),fingerprint=fingerprint(files))


def verify_source(game, path, cases=None):
    """Match the editable source to a trusted receipt. Never run the package or its launcher."""
    require(not path.resolve().is_relative_to(game.root),"Use the original release report outside this game")
    require(not game.engine.resolve().is_relative_to(game.root),"Choose a trusted AUTEUR_ENGINE outside this game")
    receipt=digest(path)
    report=read(path)
    files=inventory(game.root)
    source,engine=fingerprint(files),digest(game.engine)
    require(report["passed"] is True,"Expected a successful release report")
    archive=report["archives"]["source.zip"]
    require(report["source"]==source==archive["fingerprint"] and archive["files"]==len(files),
            "Editable files differ from the release")
    require(report["engine"]==engine,f"Engine mismatch. Select a trusted AUTEUR_ENGINE with SHA-256 {report['engine']}")
    recorded={}
    for row in report["reports"]:
        key=row["case"]
        require(key in game.cases and key not in recorded and not game.cases[key].get("stage"),
                "Invalid or duplicate campaign in release report")
        spec=game.cases[key]
        require(row["passed"] is True and row["source_passed"] is True and row["first"] is None
                and row["input_sha256"]==files[spec["inputs"]] and row["states"]==spec["ticks"]+1,
                f"Invalid release evidence for {key}")
        recorded[key]=row
    require(recorded and report["untested"]==[key for key in game.cases if key not in recorded],
            "Incomplete release case coverage")
    keys=list(recorded) if cases is None else delivery.campaigns(game,cases)
    require(all(key in recorded for key in keys),"Choose only cases verified in this release")
    rows=[]
    missing=[]
    with tempfile.TemporaryDirectory() as temp:
        tmp=Path(temp)
        copy_source(game.root,tmp/"source")
        require(inventory(tmp/"source")==files,"Source changed while copying")
        candidate=Project(tmp/"source",engine=game.engine)
        for key in keys:
            old=recorded[key]
            actual=delivery.test_case(candidate,None,key,tmp/("case-"+key),False)
            if "states_sha256" not in old:
                missing.append(key)
            # JSON type matters. A substituted true must not compare equal to score 1.
            changed=[k for k,v in actual.items() if k not in old or
                     json.dumps(old[k],sort_keys=True)!=json.dumps(v,sort_keys=True)]
            rows.append(dict(actual,passed=not changed,differences=changed))
        require(inventory(candidate.root)==files==inventory(game.root) and digest(game.engine)==engine
                and digest(path)==receipt,"Source, engine or report changed during verification")
    return dict(passed=all(r["passed"] for r in rows),source=source,engine=engine,receipt=receipt,
                reports=rows,untested=[key for key in game.cases if key not in keys],missing_hashes=missing)


def instructions(folder, runner):
    command = "./"+runner.name
    lines = ["# Play locally", "", "Extract the whole ZIP to a writable folder.",
             "Keep the executable and data together. Open a terminal in this folder.",""]
    if folder.name=="linux":
        lines.append(f"If needed, run `chmod +x {command}` once.\n")
    lines += [f"* Run `{command}` to play and resume progress.",
              f"* Run `{command} --from 0` for a fresh session that leaves your save alone.",
              f"* Try `{command} --size 640x360 --audio off` for a smaller, silent window.",
              "* See `data/play.keys` for key bindings. Press Esc to quit."]
    (folder/"README.md").write_text("\n".join(lines)+"\n")


def release(game, out, size="1280x720", cases=None, resume=False):
    out = out.absolute()
    require(not out.exists() and not out.is_symlink() and not out.resolve().is_relative_to(game.root),
            "Use a new folder outside the game source")
    source = inventory(game.root)
    engine = digest(game.engine)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        work = Path(temp)
        unpacked = work/"unpacked"
        editable = unpacked/"source"
        archives = {"source.zip":pack(game.root,source,work/"source.zip",editable)}
        project = Project(editable,engine=game.engine)
        keys = delivery.campaigns(project,cases)
        build = work/"build"
        delivery.build(project,build,size,capture_output=True,text=True,timeout=300)
        targets = [build/"linux/game",build/"windows/game.exe"]
        runners = [p for p in targets if p.is_file() and not p.is_symlink()]
        require(len(runners)==1,"Expected one native game")
        runner = runners[0]
        platform = runner.parent.name
        instructions(runner.parent,runner)
        archive = work/(platform+".zip")
        native = unpacked/platform
        archives[archive.name] = pack(runner.parent,inventory(runner.parent),archive,native)
        report = delivery.verify(project,native/runner.name,cases,resume)
        require(report["source"]==fingerprint(source) and inventory(game.root)==source and
                digest(game.engine)==engine,"Project or engine changed during release")
        report.update(engine=engine,platform=platform,size=size,archives=archives,
                      untested=[key for key in project.cases if key not in keys])
        if report["passed"]:
            with destination(out) as export:
                for name, info in archives.items():
                    require(digest(work/name)==info["sha256"],"ZIP changed during verification")
                    (work/name).rename(export/name)
                write_json(export/"report.json",report)
                (export/"SHA256SUMS").write_text("".join(
                    f"{digest(export/name)}  {name}\n" for name in [*archives,"report.json"]))
        return report
