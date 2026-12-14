"""One project format and dependency resolver for every authoring command."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from .templates import ROOT, generate, write_json

ENGINE = Path(os.environ.get("AUTEUR_ENGINE", ROOT / "target/release/eng")).resolve()
SKIP = {".git", ".auteur", "review", "node_modules"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def name(s):
    require(isinstance(s, str) and re.fullmatch(r"[a-z][a-z0-9_-]{0,62}", s), f"Invalid name {s!r}")
    return s


def read(path):
    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), f"Duplicate field in {path}")
        return dict(pairs)
    return json.loads(path.read_text(), object_pairs_hook=unique)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inventory(folder):
    result = {}
    for parent, dirs, files in os.walk(folder):
        if Path(parent) == folder:
            dirs[:] = [d for d in dirs if d not in SKIP]
        for item in dirs + files:
            path = Path(parent)/item
            require(not path.is_symlink(), f"Project cannot include symlinks: {path}")
        for item in files:
            path = Path(parent)/item
            require(path.is_file(), f"Expected a regular file: {path}")
            result[path.relative_to(folder).as_posix()] = digest(path)
    return result


@contextmanager
def destination(path):
    require(not path.exists() and not path.is_symlink(), f"Choose a new folder. Already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        folder = Path(tmp)/"source"
        folder.mkdir()
        yield folder
        require(not path.exists(), f"Folder appeared during creation: {path}")
        folder.rename(path)


def create(path, template):
    with destination(path) as tmp:
        generate(tmp, template)
        Project(tmp)


class Project:
    def __init__(self, path, *, engine=ENGINE):
        self.engine = engine
        self.root = path.resolve()
        self.data = read(self.root/"auteur.json")
        require(self.data["format"] == 1, "Expected Auteur project format 1")
        self.worlds = {}
        for line in (self.root/"game.levels").read_text().splitlines():
            if line.split()[:1] == ["level"]:
                _, key, world = line.split()
                self.worlds[name(key)] = self.local(world)
        require(self.worlds, "No levels declared")
        self.cases = self.data["cases"]
        for key, spec in self.cases.items():
            name(key)
            self.local(spec["inputs"])
            require(spec.get("stage", self.first) in self.worlds, f"Unknown stage in {key}")
            require(type(spec["ticks"]) is int and 0 < spec["ticks"] <= 36000, f"Bad tick count in {key}")
        self.components = {}
        self.sources = []
        self.resolve(self.data["extensions"], ())
        self.sources.extend(sorted((self.root/"rules").glob("*.ts")))
        names = {"_bundle.ts", "engine.d.ts"}
        for path in self.sources:
            require(path.name not in names and re.fullmatch(r"[a-zA-Z0-9_-]+\.ts", path.name),
                    f"Duplicate or invalid TypeScript filename {path.name}")
            names.add(path.name)
            require(path.resolve().is_relative_to(self.root) and "<reference path=" not in path.read_text(),
                    f"Declare dependencies in extension.json instead of external references in {path}")

    @property
    def first(self):
        return next(iter(self.worlds))

    def local(self, relative):
        path = (self.root / relative).resolve()
        require(path.is_relative_to(self.root) and path.is_file(), f"Missing or nonlocal file: {relative}")
        return path

    def resolve(self, pins, stack):
        for key, pin in pins.items():
            require(name(key) not in stack, f"Dependency cycle: {' -> '.join((*stack, key))}")
            sub = f"extensions/{key}"
            meta = read(self.local(f"{sub}/extension.json"))
            require(meta["name"] == key and meta["api"] == 2, f"{key} must target API 2 and match its folder")
            require(type(pin) is int and pin > 0 and meta["version"] == pin, f"Expected {key} version {pin}")
            if key not in self.components:
                self.resolve(meta["requires"], (*stack, key))
                self.components[key] = meta
                self.sources.append(self.local(f"{sub}/{key}.ts"))

    def describe(self):
        return {**self.data, "extensions":self.components, "levels":list(self.worlds),
                "sources":[str(p.relative_to(self.root)) for p in self.sources]}

    @contextmanager
    def command(self, action, stage=None):
        require(self.engine.is_file(), "Build the release eng binary first (see README.md)")
        folder = self.root/".auteur"
        folder.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            bundle = Path(temp)/"_bundle.ts"
            bundle.write_text("".join(f'/// <reference path="{os.path.relpath(f,temp)}" />\n' for f in self.sources))
            cmd = [self.engine, action, self.worlds[stage or self.first], "--rules", temp]
            if stage is None:
                cmd.extend(["--levels", self.root/"game.levels"])
            yield cmd

    def run(self, action, args, stage=None, **kwargs):
        with self.command(action, stage) as cmd:
            env = os.environ.copy()
            compiler = next((ROOT/"node_modules/@typescript").glob("*/lib/tsc"),None)
            if compiler:
                env.setdefault("ENG_TSC",str(compiler))
            return subprocess.run(cmd+args, cwd=self.root, check=True, env=env, **kwargs)


def copy_source(source, dest):
    shutil.copytree(source, dest, dirs_exist_ok=True,
        ignore=lambda path, contents: SKIP.intersection(contents) if Path(path)==source else set())


def save(project, key):
    dest = project.root/".auteur/versions"/name(key)
    files = inventory(project.root)
    with destination(dest) as tmp:
        copy_source(project.root, tmp/"game")
        require(inventory(tmp/"game") == files, "Source changed while saving. Retry.")
        write_json(tmp/"lock.json", dict(engine=digest(project.engine), files=files))
    return {"version": key, "files":len(files)}


def version(root, key):
    folder = root/".auteur/versions"/name(key)
    lock = read(folder/"lock.json")
    require(lock["engine"] == digest(ENGINE), "Engine binary changed since this version was saved")
    require(inventory(folder/"game") == lock["files"], "Saved files changed or missing")
    return Project(folder/"game"), lock["files"]
