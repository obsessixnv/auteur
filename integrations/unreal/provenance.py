"""Capture only explicit, game-owned test settings. Never restore arbitrary process variables."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from .observation import digest, require


def git(*args):
    if not shutil.which("git"):
        return None
    r = subprocess.run(["git", *args], capture_output=True, text=True, errors="replace", timeout=10)
    return r.stdout.rstrip() if r.returncode == 0 else None


def setup(name):
    config = Path("Auteur/plan.json")
    plan = json.loads(config.read_text(encoding="utf-8")) if config.exists() else {}
    cases = plan.get("scenarios", {})
    require(
        isinstance(cases, dict) and "normal" not in cases, "normal is reserved for ordinary play"
    )
    require(name == "normal" or name in cases, "Unknown scenario in Auteur/plan.json")
    settings = cases.get(name, {})
    require(isinstance(settings, dict), "Expected a dictionary of test settings")
    for k, v in settings.items():
        require(
            re.fullmatch(r"AUTEUR_GAME_[A-Z0-9_]+", k)
            and isinstance(v, str)
            and not re.search("TOKEN|PASSWORD|SECRET|API_KEY", k),
            "Use nonsecret AUTEUR_GAME_* string settings",
        )
    env = {k: v for k, v in os.environ.items() if not k.startswith("AUTEUR_GAME_")}
    env.update(settings)
    return dict(name=name, settings=settings), env


def build(host):
    status = git("status", "--short", "--untracked-files=normal", "--", ".")
    libs = Path("Binaries/Linux")
    files = [
        host,
        *sorted(libs.glob("libUnrealEditor-*.so")),
        *sorted(Path("Plugins/Auteur/Binaries/Linux").glob("*.so")),
    ]
    config = Path("Config/DefaultEngine.ini")
    if config.is_file():
        files.append(config)
    return dict(
        commit=git("rev-parse", "HEAD"),
        changes=status.splitlines() if status else [],
        binaries={f.name: digest(f) for f in files},
    )


def diagnostics(log):
    lines = log.read_text(errors="replace").splitlines()

    def first(pattern):
        for line in lines:
            m = re.search(pattern, line)
            if m:
                return m[1]

    return dict(
        map=first(r"AuteurMap (.+)"),
        scalability=dict(re.findall(r"AuteurSetting ([.\w]+)=([^\s]+)", "\n".join(lines))),
        material_warnings=sorted(
            {line.split("Material ", 1)[-1][:200] for line in lines if "missing usage flag" in line}
        ),
    )
