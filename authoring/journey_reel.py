"""Two full passes over one take. Draw and mix the selected absolute ticks only."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading
import wave

from .journey import LIMIT, states, status
from .project import Project, copy_source, destination, digest, inventory, require, write_json
from .recording import parse_recording, recording_file
from .reel import FPS, encoder, movie_size, mux
from .soundcheck import BLOCK, RATE
from .trace import fingerprint


def selection(cuts, ticks):
    chosen, shots = [], []
    for pair in cuts.split(","):
        require(re.fullmatch("[0-9]+:[0-9]+",pair),"Use inclusive decimal START:END pairs")
        start,end = map(int,pair.split(":"))
        require(len(shots)<64 and start<=end<=ticks and (not chosen or start>chosen[-1]),
                f"Use 1–64 ascending, disjoint ranges within 0–{ticks}")
        require(len(chosen)+end-start+1<=36_000,"One reel supports up to 36,000 pictures")
        shots.append(dict(start=start,end=end,offset=len(chosen)))
        chosen.extend(range(start,end+1))
    return chosen,shots


def frames(source, video, log, chosen, size):
    """Strip only the framed binary records. Keep ordinary cue and status lines verbatim."""
    hashes = []
    while line := source.readline(65537):
        require(len(line)<=65536 and line.endswith(b"\n"),"Incomplete or oversized renderer record")
        if not line.startswith(b"rgba "):
            log.write(line)
            continue
        index = len(hashes)
        require(index<len(chosen),"Too many pictures")
        tick = chosen[index]
        require(line.rstrip(b"\r\n")==f"rgba {tick} {size}".encode(),
                f"Wrong frame size or order at tick {tick}")
        picture = source.read(size)
        require(len(picture)==size,f"Incomplete picture at tick {tick}")
        hashes.append(sha256(picture).hexdigest())
        video.write(picture)
    require(len(hashes)==len(chosen),"Missing pictures from renderer")
    return hashes


def render_pass(game, work, options, report, size, chosen):
    with game.command("run") as cmd, (work/"film.log").open("wb") as log, \
            tempfile.TemporaryFile() as err, encoder(work,raw_size=size) as video:
        args = cmd+options+["--mix",work/"film","--hashes",work/"film.states",
                            "--stream","rgba","--size",size,"--render",report["render"]]
        with subprocess.Popen(args,cwd=game.root,env=game.environment(),
                              stdout=subprocess.PIPE,stderr=err) as process:
            limit = 300 + report["ticks"]/60 + len(chosen)
            timer = threading.Timer(limit,process.kill)
            timer.start()
            try:
                try:
                    pixels = frames(process.stdout,video,log,chosen,4*report["width"]*report["height"])
                    code = process.wait()
                except ValueError as exc:
                    process.kill()
                    process.wait()
                    err.seek(0)
                    raise ValueError(f"{exc}. "+err.read(2000).decode(errors="replace")) from exc
                if code:
                    err.seek(0)
                    raise ValueError(f"Renderer exited with {code}. "+err.read(2000).decode(errors="replace"))
            finally:
                timer.cancel()
                if process.poll() is None:
                    process.kill()
    return pixels


def read_states(path,ticks,end,recorded):
    with path.open("rb") as stream:
        hashes = list(states(stream,ticks,"campaign"))
    require(hashes[-1]==end["hash"],"Journey status disagrees with final state")
    if recorded is not None:
        for tick,(actual,expected) in enumerate(zip(hashes,recorded,strict=True)):
            require(actual==expected,f"Recorded state differs at tick {tick}")
    return hashes


def ledger(folder, metadata, chosen, hashes, pixels):
    header = "picture\ttick\tlevel\tlocal\thash\tview"
    with metadata.open(encoding="utf-8") as source, wave.open(str(folder/"timeline.wav"),"rb") as audio, \
            (folder/"frames.tsv").open("w",encoding="utf-8",newline="\n") as table:
        require(audio.getparams()[:4]==(2,2,RATE,len(chosen)*BLOCK),"Invalid reel mix")
        require(source.readline().rstrip("\n")==header,"Invalid timeline header")
        table.write(header+"\trgba_sha256\tpcm_sha256\n")
        for index,(tick,pixel) in enumerate(zip(chosen,pixels,strict=True)):
            row = source.readline().rstrip("\n")
            fields = row.split("\t")
            require(len(fields)==6 and fields[:2]==[str(index),str(tick)] and
                    fields[2] and fields[3].isdigit() and fields[4]==hashes[tick] and
                    len(fields[5].split())==8,f"Wrong timeline entry at tick {tick}")
            block = audio.readframes(BLOCK)
            require(len(block)==BLOCK*4,f"Incomplete audio at tick {tick}")
            table.write(f"{row}\t{pixel}\t{sha256(block).hexdigest()}\n")
        require(not source.read(1),"Unexpected entries after the last picture")


def input_source(project, recording, case):
    """The manifest owns the whole case, including quiet time after the last input."""
    require((case is None) != (recording is None),"Choose exactly one case or recording")
    if case is None:
        raw = recording_file(recording)
        ticks,controls = parse_recording(raw,limit=LIMIT)
        return recording,ticks,raw,controls
    require(case in project.cases,f"Unknown case {case}")
    spec = project.cases[case]
    require("stage" not in spec,"Choose a campaign case. Use reel for an isolated stage.")
    path = project.local(spec["inputs"])
    data = recording_file(path)
    return path,spec["ticks"],data,data


def journey_reel(project,recording,cuts,out,*,case=None,hashes=None,size="1280x720",render="pbr"):
    require(not out.resolve().is_relative_to(project.root),"Choose a folder outside the game")
    require(shutil.which("ffmpeg") and shutil.which("ffprobe"),"A reel requires ffmpeg and ffprobe")
    require(render in {"pbr","balanced","judge"},"Unknown renderer")
    width,height = movie_size(size)
    recording,ticks,raw,controls = input_source(project,recording,case)
    chosen,shots = selection(cuts,ticks)
    saved = recording_file(hashes) if hashes is not None else None
    recorded = list(states(BytesIO(saved),ticks,"recorded")) if saved is not None else None
    files = inventory(project.root)
    engine = digest(project.engine)
    report = dict(title=project.data["title"],source=fingerprint(files),engine=engine,render=render,
                  recording=sha256(raw).hexdigest(),inputs=sha256(controls).hexdigest(),
                  recorded_states_sha256=sha256(saved).hexdigest() if saved is not None else None,
                  ticks=ticks,states=ticks+1,pictures=len(chosen),shots=shots,width=width,height=height,
                  fps=FPS,seconds=len(chosen)/FPS)
    with destination(out) as folder, tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        copy_source(project.root,work/"source")
        game = Project(work/"source",engine=project.engine)
        require(inventory(game.root)==files,"Game changed while preparing the reel")
        if case is not None:
            require(game.cases.get(case)==project.cases[case] and
                    recording_file(game.local(game.cases[case]["inputs"]))==controls,
                    "Case changed while preparing the reel")
            report.update(case=case,expected=game.cases[case]["expect"])
        take = work/"take.log"
        take.write_bytes(controls)
        options = ["--inputs",take,"--ticks",str(ticks),"--cuts",cuts]
        with (work/"check.log").open("wb") as log:
            game.run("run",options+["--mix",work/"check","--hashes",work/"check.states"],
                     stdout=log,stderr=subprocess.PIPE,text=True,timeout=300+ticks/60)
        end = status(work/"check.log",ticks)
        track = read_states(work/"check.states",ticks,end,recorded)
        report.update(end=end,states_sha256=digest(work/"check.states"),events_sha256=digest(work/"check.log"))
        pixels = render_pass(game,work,options,report,size,chosen)
        read_states(work/"film.states",ticks,status(work/"film.log",ticks),track)
        for suffix in [".log",".states","/timeline.tsv","/timeline.wav"]:
            require(digest(work/("check"+suffix))==digest(work/("film"+suffix)),
                    f"Replay changed during filming ({suffix})")
        shutil.copyfile(work/"film/timeline.wav",folder/"timeline.wav")
        ledger(folder,work/"film/timeline.tsv",chosen,track,pixels)
        report["files"] = mux(work,folder,report)
        require(inventory(project.root)==files==inventory(game.root) and digest(project.engine)==engine,
                "The game or engine changed during filming")
        require(take.read_bytes()==controls and recording_file(recording)==raw and
                (hashes is None or recording_file(hashes)==saved),"Recording changed during filming")
        write_json(folder/"journey-reel.json",report)
    return report
