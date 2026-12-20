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

from .templates import CAMPAIGNS, ROOT, generate, write_json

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


def inventory(folder, *, skip=SKIP):
    # os.walk otherwise skips unreadable directories, silently losing source.
    def failed(error):
        raise error
    result = {}
    for parent, dirs, files in os.walk(folder,onerror=failed):
        if Path(parent) == folder:
            dirs[:] = [d for d in dirs if d not in skip]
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


def require_engine(engine):
    require(engine.is_file(), f"Missing engine at {engine}. Follow Quick start in {ROOT/'BUILD.md'} "
            "or set AUTEUR_ENGINE to the absolute path of a release eng binary.")


def create(path, template):
    with destination(path) as tmp:
        if template in CAMPAIGNS:
            # Intermediate experiments save a baseline with the engine digest.
            require_engine(ENGINE)
        generate(tmp, template)
        Project(tmp)


class Project:
    def __init__(self, path, *, engine=ENGINE):
        self.engine = engine
        self.root = path.resolve()
        self.data = read(self.root/"auteur.json")
        require(self.data["format"] == 1, "Expected Auteur project format 1")
        self.cover = None
        if "cover" in self.data:
            file = self.data["cover"]
            require(isinstance(file,str) and file.endswith(".png") and not Path(file).is_absolute(),
                    "Expected a project-relative .png path for cover")
            title = self.data.get("title")
            require(isinstance(title,str) and title.strip() and
                    not any(ord(ch)<32 or 127<=ord(ch)<=159 for ch in title),
                    "A loading cover needs a title on one line")
            self.cover = self.local(file)
        self.worlds = {}
        for line in (self.root/"game.levels").read_text().splitlines():
            if line.split()[:1] == ["level"]:
                _, key, world = line.split()
                self.worlds[name(key)] = self.local(world)
        require(self.worlds, "No levels declared")
        self.cases = self.data["cases"]
        for key, spec in self.cases.items():
            name(key)
            if "physics" in spec:
                from .physics import validate
                validate(spec["physics"], key)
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

        # Resolve explicit case requirements up front. A disabled extension
        # must never silently turn a failed recording green.
        self.required = {}
        if any("checks" in case for case in self.cases.values()):
            from .toolkit import catalog
            tools = catalog(self)
            for key,case in self.cases.items():
                checks = case.get("checks",{})
                require(isinstance(checks,dict) and len(checks)<=8,
                        f"Use up to eight tool names with reasons in {key}")
                for tool,reason in checks.items():
                    require(tool in tools,f"Unknown required tool {tool} in {key}")
                    require(isinstance(reason,str) and reason.strip() and len(reason)<=320,
                            f"Give {tool} a reason in {key} (1–320 characters)")
                if checks:
                    # The catalog estimates ticks from the default case. This binding
                    # follows its own recording even if the default changes length.
                    self.required[key] = {tool:dict(tools[tool],ticks=case["ticks"]) for tool in checks}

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

    def _stage_start(self, key, world):
        # Discovery only. The native loader checks the graph, worlds and rules.
        path = self.root / (key+".levels")
        try:
            if world.parent!=self.root or path.is_symlink() or not path.is_file() or path.stat().st_size>1024*1024:
                return False
            text = path.read_text(encoding="utf-8").rstrip().splitlines()
            if not text or text[-1].strip()!="levels.complete":
                return False
            rows = [line.split() for line in text[:-1] if line.strip() and not line.lstrip().startswith("#")]
            if len(rows)<2 or rows[0]!=["levels","1"] or rows[1][:1]!=["level"]:
                return False
            sizes = dict(level=3,carry=2,checkpoint=3,exit=4,view=3,timeline=3,dialogue=3)
            declared = set()
            configured = False
            for fields in rows[1:]:
                kind = fields[0]
                if sizes.get(kind)!=len(fields):
                    return False
                target = fields[1]
                if kind in ("level","timeline","dialogue"):
                    file = fields[2]
                    ref = Path(file)
                    suffix = ".world" if kind=="level" else "."+kind
                    if (ref.is_absolute() or ".." in ref.parts or ":" in file or "\\" in file or
                            not file.endswith(suffix) or ref.suffix!=suffix or not file.isprintable() or
                            self.local(ref)!=self.root/ref or (not declared and self.root/ref!=world)):
                        return False
                if kind=="level":
                    if configured or target in declared or not re.fullmatch(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*",target):
                        return False
                    declared.add(target)
                else:
                    configured = True
                    if (kind!="carry" and target not in declared) or (kind=="exit" and fields[3] not in declared):
                        return False
            return True
        except (OSError,ValueError,RuntimeError):
            # One broken optional start must not hide the rest of the project.
            return False

    def _imported_case(self):
        # A local receipt can identify a take outside the current page. It
        # cannot certify the current engine, rules or outcome after edits.
        path = self.root/".auteur/recording.json"
        try:
            if path.parent.is_symlink() or path.is_symlink() or not path.is_file() or path.stat().st_size>4*1024*1024:
                return None
            receipt = read(path)
            case = receipt["case"]
            result = receipt["result"]
            expected = dict(inputs=f"takes/{case}.log",ticks=result["ticks"],expect=receipt["expect"])
            if receipt["stage"] is not None:
                expected["stage"] = receipt["stage"]
            if (case==result["case"] and self.cases.get(case)==expected and
                    digest(self.local(expected["inputs"]))==receipt["inputs"]):
                return case
        except (OSError,ValueError,TypeError,KeyError,RecursionError):
            # A missing or unreadable local receipt must not block inspection.
            pass
        return None

    def describe(self, view=None, start=None, limit=None, case=None):
        sources = [str(p.relative_to(self.root)) for p in self.sources]
        if view is None:
            require(start is None and limit is None, "Use start and limit with --view brief")
            if case is None:
                return {**self.data, "extensions":self.components, "levels":list(self.worlds),
                        "sources":sources}
            require(case in self.cases, f"Unknown case {case}. List cases with inspect --view brief")
            return dict(case=case, recording=self.cases[case])
        require(view=="brief" and case is None, "Choose --view brief or --case NAME separately")
        start = 0 if start is None else start
        limit = 12 if limit is None else limit
        names = list(self.cases)
        require(0<=start<max(1,len(names)) and 1<=limit<=64,
                "Choose a zero-based case offset and a limit of 1–64")
        routes = {}
        for key in names[start:start+limit]:
            spec = self.cases[key]
            routes[key] = dict(ticks=spec["ticks"], stage=spec.get("stage"), expect=spec["expect"],
                               events=len(spec.get("require",[])), checks=list(spec.get("checks",{})))
            if "physics" in spec:
                routes[key]["physics"] = spec["physics"]
        brief = dict(title=self.data["title"], levels={k:str(p.relative_to(self.root)) for k,p in self.worlds.items()},
                     stage_starts={k:k+".levels" for k,p in self.worlds.items() if self._stage_start(k,p)},
                     sources=sources, extensions=self.data["extensions"], default=next(iter(names),None),
                     total=len(names), campaigns=sum("stage" not in v for v in self.cases.values()),
                     ticks=sum(v["ticks"] for v in self.cases.values()), cases=routes,
                     next=start+limit if start+limit<len(names) else None)
        if self.cover:
            brief["cover"] = self.data["cover"]
        if imported := self._imported_case():
            brief["imported_case"] = imported
        return brief

    @contextmanager
    def command(self, action, stage=None):
        require_engine(self.engine)
        folder = self.root/".auteur"
        folder.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            bundle = Path(temp)/"_bundle.ts"
            bundle.write_text("".join(f'/// <reference path="{os.path.relpath(f,temp)}" />\n' for f in self.sources))
            cmd = [self.engine, action, self.worlds[stage or self.first], "--rules", temp]
            if stage is None:
                cmd.extend(["--levels", self.root/"game.levels"])
            if self.cover and action in ("play","build"):
                cmd.extend(["--cover",self.cover,"--title",self.data["title"]])
            yield cmd

    @staticmethod
    def environment():
        env = os.environ.copy()
        name = "tsc.exe" if os.name == "nt" else "tsc"
        compiler = next((p for p in sorted((ROOT/"node_modules/@typescript").glob(f"*/lib/{name}"))
                         if p.is_file()), None)
        if compiler:
            env.setdefault("ENG_TSC",str(compiler))
        return env

    def run(self, action, args, stage=None, **kwargs):
        with self.command(action, stage) as cmd:
            return subprocess.run(cmd+args, cwd=self.root, check=True, env=self.environment(), **kwargs)


def copy_source(source, dest):
    shutil.copytree(source, dest, dirs_exist_ok=True,
        ignore=lambda path, contents: SKIP.intersection(contents) if Path(path)==source else set())


def save(project, key):
    dest = project.root/".auteur/versions"/name(key)
    require_engine(project.engine)
    files = inventory(project.root)
    with destination(dest) as tmp:
        copy_source(project.root, tmp/"game")
        require(inventory(tmp/"game") == files, "Source changed while saving. Retry.")
        write_json(tmp/"lock.json", dict(engine=digest(project.engine), files=files))
    return {"version": key, "files":len(files)}


def version(root, key, *, engine=ENGINE):
    """The caller selects the trusted binary. A lock records its digest only."""
    folder = root/".auteur/versions"/name(key)
    lock = read(folder/"lock.json")
    require(engine.is_file() and lock["engine"] == digest(engine),
            f"Engine mismatch. Set AUTEUR_ENGINE to a trusted build with SHA-256 {lock['engine']}")
    require(inventory(folder/"game") == lock["files"], "Saved files changed or missing")
    return Project(folder/"game",engine=engine), lock["files"]


def versions(root):
    """Check each saved source independently, even after an engine rebuild."""
    require(root.is_dir(), "Choose a project directory")
    folder = root.resolve()/".auteur"/"versions"
    require(folder.resolve()==folder, "Version directory cannot cross links")
    active = digest(ENGINE) if ENGINE.is_file() else None
    rows = []
    if folder.exists():
        for path in sorted(folder.iterdir()):
            row = {"version":path.name}
            try:
                name(path.name)
                require(not path.is_symlink() and path.is_dir() and
                        not (path/"lock.json").is_symlink() and (path/"lock.json").is_file() and
                        not (path/"game").is_symlink() and (path/"game").is_dir(),
                        "Incomplete or linked snapshot")
                lock = read(path/"lock.json")
                expected = lock["engine"]
                require(isinstance(expected,str) and re.fullmatch("[0-9a-f]{64}",expected),
                        "Invalid engine digest")
                row.update(engine=expected,engine_matches=expected==active)
                require(inventory(path/"game")==lock["files"], "Saved files changed or missing")
                row.update(files=len(lock["files"]),intact=True)
            except (ValueError,TypeError,KeyError,OSError) as exc:
                row.update(intact=False,error=str(exc))
            rows.append(row)
    return dict(active_engine=active,versions=rows,passed=all(r["intact"] for r in rows))


def archive_engine(root, out):
    """Archive only the explicitly selected local engine, never a project path."""
    require(root.is_dir() and not out.resolve().is_relative_to(root.resolve()),
            "Choose an archive outside the project")
    expected = digest(ENGINE)
    folder = out.resolve()/expected
    target = folder/"eng"
    if folder.exists():
        require(not folder.is_symlink() and not target.is_symlink() and target.is_file() and
                digest(target)==expected,"Existing engine archive is linked or damaged")
    else:
        with destination(folder) as tmp:
            shutil.copy2(ENGINE,tmp/"eng")
            require(digest(tmp/"eng")==expected and digest(ENGINE)==expected,
                    "Engine changed during archival")
    return dict(engine=expected,path=str(target))
