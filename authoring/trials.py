"""Small, bounded sets of independent replay trials."""
from concurrent.futures import ThreadPoolExecutor
from fnmatch import fnmatchcase
from pathlib import Path
import subprocess
import tempfile
import time

from . import evidence
from .project import ENGINE, Project, copy_source, destination, digest, inventory, require, save, version
from .trace import fingerprint


def experiment(game, dest):
    """Make an editable sibling with a verified base, no saves or local history."""
    require(not dest.resolve().is_relative_to(game.root), "Use a folder outside the game source")
    files = inventory(game.root)
    with destination(dest) as tmp:
        copy_source(game.root, tmp)
        require(inventory(tmp)==files, "Source changed while making an experiment. Retry.")
        save(Project(tmp), "base")
        require(inventory(game.root)==files, "Source changed while making an experiment. Retry.")
    return dict(project=str(dest.absolute()), baseline="base", source=fingerprint(files))


def select(game, cases, required=()):
    # A saved requirement must still match a wildcard after its case disappears.
    names = list(game.cases) + [k for k in required if k not in game.cases]
    selected = []
    for pattern in cases.split(","):
        matches = [k for k in names if fnmatchcase(k, pattern.strip())]
        for key in matches:
            require(key in game.cases, f"Required baseline case {key} is missing from the project")
        require(matches, f"No cases match {pattern!r}")
        selected.extend(k for k in matches if k not in selected)
    require(1<=len(selected)<=64, "Choose 1–64 cases")
    return selected


def batch(game, cases="*", jobs=2, baseline=None):
    return _batch(game,cases,jobs,baseline,evidence.pair)


def _batch(game, cases, jobs, baseline, pair):
    require(1<=jobs<=4, "Choose 1–4 jobs")
    started = time.monotonic()
    files, engine = inventory(game.root), digest(ENGINE)
    original = version(game.root,baseline) if baseline else None
    required = dict(game.required)
    if original:
        baseline_game = original[0]
        required.update(baseline_game.required)
        required.update((key, None) for key, spec in baseline_game.cases.items() if "physics" in spec)
    keys = select(game,cases,required)
    if original:
        for key in keys:
            evidence.shared_case(original[0],original[1],game,key,baseline)
    with tempfile.TemporaryDirectory() as temp:
        dest = Path(temp)/"candidate"
        copy_source(game.root,dest)
        require(inventory(dest)==files, "Project changed while copying")
        candidate = Project(dest)
        old = None
        if original:
            copy_source(original[0].root,Path(temp)/"previous")
            old = Project(Path(temp)/"previous")
            require(inventory(old.root)==original[1], "Saved source changed while copying")
        def trial(key):
            try:
                if old:
                    result = pair(old,candidate,key)
                    result["passed"] = result["after"]["passed"]
                else:
                    result = evidence.check(candidate,key)
                result["input_sha256"] = digest(candidate.local(candidate.cases[key]["inputs"]))
                return result
            except subprocess.CalledProcessError as e:
                return dict(case=key, passed=False, error=(e.stderr or str(e))[-1200:])
            except (OSError,ValueError,KeyError,subprocess.TimeoutExpired) as e:
                return dict(case=key, passed=False, error=str(e)[:1200])
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            reports = list(pool.map(trial,keys))
        require(inventory(game.root)==files and digest(ENGINE)==engine, "Project or engine changed during batch")
        if original:
            require(inventory(original[0].root)==original[1],"Saved baseline changed during batch")
    failed = [r["case"] for r in reports if not r["passed"]]
    return dict(passed=not failed, failed=failed, total=len(keys), jobs=jobs, engine=engine,
                seconds=round(time.monotonic()-started,2), source=fingerprint(files),
                baseline=baseline, previous=fingerprint(original[1]) if original else None,
                changed_files=evidence.differences(original[1],files) if original else [],
                untested=[key for key in required if key not in keys],reports=reports)


def qualify(game, candidate, cases):
    """Test a local executable on matching snapshots. Never replace the installed build."""
    keys = select(game,cases)
    candidate = candidate.resolve()
    require(candidate.is_file(), "Choose a trusted local engine executable")
    files = inventory(game.root)
    old_hash, new_hash = digest(game.engine),digest(candidate)
    require(old_hash!=new_hash, "The two binaries have identical bytes")
    reports = []
    with tempfile.TemporaryDirectory() as temp:
        def snapshot(folder, binary):
            dest = Path(temp)/folder
            copy_source(game.root,dest)
            require(inventory(dest)==files, "Source changed while making the experiment")
            return Project(dest,engine=binary)
        reference = snapshot("reference",game.engine)
        trial = snapshot("experiment",candidate)
        for key in keys:
            result = evidence.pair(reference,trial,key)
            result["input_sha256"] = digest(trial.local(trial.cases[key]["inputs"]))
            result["passed"] = (result["before"]["passed"] and result["after"]["passed"]
                                and not result["different_states"] and not result["first_presentation"]
                                and result["before"]["result"]==result["after"]["result"]
                                and result["before"]["score"]==result["after"]["score"])
            reports.append(result)
            require(inventory(trial.root)==inventory(reference.root)==files, "Engine modified game source")
    require(inventory(game.root)==files and digest(game.engine)==old_hash and digest(candidate)==new_hash,
            "Source or executable changed during qualification")
    return dict(passed=all(r["passed"] for r in reports),reference=old_hash,candidate=new_hash,
                source=fingerprint(files),reports=reports)
