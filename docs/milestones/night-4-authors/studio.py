"""Local, single-brief author rooms with a timestamped stdio MCP transcript.

Run from the project root. `start` immediately precedes a fresh author's
invitation. The server role is a JSON-lines relay. It adds no instructions,
game templates, methods or answers to the MCP server.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import shlex
import tempfile
import subprocess as sp
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ROOMS = ROOT / "target/night4/authors"
ENG = ROOT / "target/debug" / ("eng.exe" if sys.platform == "win32" else "eng")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def brief_file(batch):
    if batch not in ("first", "repeat", "new", "strict"):
        raise ValueError(f"unknown group {batch}")
    return ("first" if batch == "repeat" else batch) + "-briefs.txt"


def engine_hash():
    with ENG.open("rb") as program:
        return hashlib.file_digest(program, "sha256").hexdigest()


def start(batch, index):
    name = f"{batch}/{int(index):02}"
    home = ROOMS / name
    assert 1 <= int(index) <= 10
    brief = (HERE / brief_file(batch)).read_text().splitlines()[int(index)-1]
    (home / "game").mkdir(parents=True, exist_ok=False)
    (home / "docs").mkdir()
    guide = ROOT / "docs/game-author.md"
    shutil.copyfile(guide, home / "docs/game-author.md")
    mode = "relay"
    build = {}
    if batch == "strict":
        mode = "record " + shlex.quote(name)
        build["engine_sha256"] = engine_hash()
    (home / "server").write_text(
        '#!/bin/sh\nexec python3 -B "' + str(Path(__file__).resolve()) + '" ' + mode + ' "$@"\n')
    (home / "server").chmod(0o755)
    meta = dict(room=name,brief=brief,guide_sha256=sha(guide.read_bytes()),
                revision=sp.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                started_ns=time.monotonic_ns(),utc=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()), **build)
    (home / ".run").write_text(json.dumps(meta))
    print(home, brief)


def version(game):
    files = {}
    for p in sorted(game.rglob("*")):
        if p.is_file() and p.suffix in {".world",".ts",".keys",".log",".wav",".gltf",".recipe",".bin"}:
            data = p.read_bytes()
            # A revision belongs to the game, independent of the platform
            # that packed it. The launch archive uses forward slashes.
            files[p.relative_to(game).as_posix()] = (
                {"base64":base64.b64encode(data).decode("ascii")}
                if p.suffix in (".wav",".bin") else data.decode("utf8")
            )
    return files


def revision(files):
    return sha(json.dumps({k:v for k,v in files.items() if not k.endswith(".log")},
                          sort_keys=True).encode())


def open_copy(batch,index):
    source = HERE/batch/f"{int(index):02}"
    home = Path(tempfile.mkdtemp(prefix="play-",dir=ROOT/"target"))
    shutil.copytree(source/"game",home/"game")
    for p in source.glob("*.py"):
        shutil.copyfile(p,home/p.name)
    shutil.copyfile(source/"NOTES.md",home/"NOTES.md")
    launcher = home/"server"
    command = shlex.quote(str(Path(os.environ.get("ENG", ENG)).resolve()))
    launcher.write_text('#!/bin/sh\nif [ "$#" -gt 0 ]; then set -- --inputs "$1"; fi\n'
                        + f'exec {command} mcp game.world --rules rules "$@"\n')
    launcher.chmod(0o755)
    print(home)


def record(name, args):
    """Count even a bad invocation that never reaches the MCP relay."""
    home = ROOMS / name
    meta = json.loads((home / ".run").read_text())
    assert meta["room"] == name
    game = Path.cwd() == home / "game"
    entry = dict(channel=os.getpid(), ns=time.monotonic_ns() - meta["started_ns"],
                 args=args, in_game=game)
    # Open in append mode before checking cwd, argv or game files.
    with (home / ".attempts").open("a") as out:
        out.write(json.dumps(entry) + "\n")
    if not game:
        raise SystemExit("launch from the game directory")
    relay(args)


def relay(args):
    game = Path.cwd()
    home = game.parent
    assert game.name == "game" and home.parent.parent == ROOMS
    meta = json.loads((home / ".run").read_text())
    tmp = home / "runtime"
    tmp.mkdir(exist_ok=True)
    env = dict(os.environ, TMPDIR=str(tmp), XDG_CACHE_HOME=str(tmp),
               CUDA_CACHE_PATH=str(tmp), __GL_SHADER_DISK_CACHE_PATH=str(tmp))
    server = [ENG, "mcp", "game.world", "--rules", "rules"]
    if args:
        if len(args)!=1 or Path(args[0]).name!=args[0] or not args[0].endswith(".log"):
            raise SystemExit("usage: ../server [recording.log]")
        server += ["--inputs",args[0]]
    channel = os.getpid()
    def tape(event, payload):
        dt = time.monotonic_ns() - meta["started_ns"]
        line = {"ns":dt,"channel":channel,event:payload}
        with (home / ".wire").open("a") as f:
            f.write(json.dumps(line,ensure_ascii=False)+"\n")
    files = version(game)
    tape("launch", {"input":args[0] if args else None, "revision":revision(files), "files":files})
    with (tmp / f"{channel}.err").open("w+") as error:
        child = sp.Popen(server, cwd=game,env=env, stdin=sp.PIPE,stdout=sp.PIPE,
                         stderr=error, text=True,bufsize=1)
        try:
            for line in sys.stdin:
                if not line.strip():
                    continue
                new = version(game)
                if new != files:
                    files = new
                    tape("edit",dict(revision=revision(files),files=files))
                tape("request",line.rstrip("\n"))
                child.stdin.write(line)
                child.stdin.flush()
                if "id" in json.loads(line):
                    response = child.stdout.readline()
                    if not response:
                        break
                    tape("reply",response.rstrip("\n"))
                    print(response,end="",flush=True)
        except BrokenPipeError:
            pass
        finally:
            try:
                child.stdin.close()
            except BrokenPipeError:
                pass
            try:
                child.wait(timeout=45)
            except sp.TimeoutExpired:
                child.kill()
                child.wait()
                tape("timeout",45)
            error.seek(0)
            message = error.read()
            if message:
                tape("stderr",message)
                print(message,file=sys.stderr,end="")
            tape("exit",child.returncode)
    sys.exit(child.returncode)


if __name__=="__main__":
    if sys.argv[1]=="start":
        start(*sys.argv[2:])
    elif sys.argv[1]=="open":
        open_copy(*sys.argv[2:])
    elif sys.argv[1]=="record":
        record(sys.argv[2],sys.argv[3:])
    elif sys.argv[1]=="relay":
        relay(sys.argv[2:])
    else:
        raise SystemExit("usage: studio.py start|open first|repeat|new|strict 1..10")
