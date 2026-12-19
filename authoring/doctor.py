"""Identify the selected local runtime without changing a project or a pin."""
import os
from pathlib import Path
import re
import shutil
import subprocess

from .project import ENGINE, ROOT, Project, digest, read


def _probe(*args):
    try:
        proc = subprocess.run(args, text=True, capture_output=True, timeout=15, check=False)
    except (OSError, UnicodeError, subprocess.TimeoutExpired) as error:
        return None, str(error)
    if proc.returncode:
        reason = proc.stderr.strip().splitlines()
        return None, reason[0][:240] if reason else f"exit {proc.returncode}"
    return proc.stdout.strip(), None


def identify(engine, checkout):
    pin = "AUTEUR_ENGINE" in os.environ
    info = dict(path=str(engine), selected_by="AUTEUR_ENGINE" if pin else "checkout",
                status="missing", sha256=None)
    if not engine.is_file():
        return info
    info["sha256"] = digest(engine)
    out, error = _probe(engine, "--version", "--source", checkout)
    match = re.fullmatch(r"eng (\S+) ([0-9a-f]{16}) (\S+) (\S+)\ncheckout ([0-9a-f]{16})", out or "")
    if not match:
        info.update(status="unidentified", detail=error or "Unrecognised engine version report")
        return info
    version, native, target, profile, source = match.groups()
    info.update(version=version, native=native, checkout=source, target=target, profile=profile,
                status="current" if native == source else "different")
    return info


def doctor(project=None, *, engine=ENGINE, checkout=ROOT):
    """Report source agreement, tool versions and an optional game declaration comparison."""
    runtime = identify(engine, checkout)
    issues = []
    if runtime["status"] != "current":
        issues.append("The selected engine could not be matched to this checkout. "
                      "Keep a deliberate pin for its recordings. For current authoring run "
                      "cargo build --release --locked --workspace --bin eng in the checkout "
                      "and point AUTEUR_ENGINE to the resulting binary.")
    compiler = Project.environment().get("ENG_TSC")
    want = read(checkout/"package.json")["devDependencies"]["typescript"]
    tsc = dict(path=compiler, expected=want)
    if compiler:
        path = Path(compiler).resolve()
        value, error = _probe(path, "--version")
        tsc.update(reported=value or error, definitions=(path.parent/"lib.es2023.d.ts").is_file())
    if tsc.get("reported") != "Version "+want or not tsc.get("definitions"):
        issues.append("Run npm ci in the checkout. ENG_TSC should name the native compiler "
                      "beside lib.es2023.d.ts in node_modules/@typescript.")
    node = shutil.which("node")
    if not node:
        issues.append("Install Node.js for TypeScript rules.")
    declarations = None
    if project is not None:
        local = project/"engine.d.ts"
        if local.is_file():
            declarations = local.read_text() == (checkout/"crates/script/api/engine.d.ts").read_text()
            if not declarations:
                issues.append("The project's engine.d.ts differs from this checkout. "
                              "Review the API changes before using new rule calls.")
    return dict(passed=not issues, engine=runtime, typescript=tsc, node=node,
                declarations_match=declarations, issues=issues)
