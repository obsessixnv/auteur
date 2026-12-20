"""Draw selected absolute ticks from a complete campaign. Keep a film or lossless stills."""
from contextlib import nullcontext
from hashlib import sha256
from io import BytesIO
from math import isfinite
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import threading
import wave
import zlib

from .evidence import case_outcome
from .journey import LIMIT, states, status
from .project import Project, copy_source, destination, digest, inventory, require, write_json
from .recording import parse_recording, recording_file
from .reel import FPS, encoder, movie_size, mux
from .soundcheck import BLOCK, RATE
from .trace import fingerprint


HEADER = "picture\ttick\tlevel\tlocal\thash\tview"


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


def render_pass(game, work, options, report, size, chosen, video):
    with game.command("run") as cmd, (work/"film.log").open("wb") as log, \
            tempfile.TemporaryFile() as err:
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


def timeline(metadata, chosen, hashes):
    with metadata.open(encoding="utf-8") as source:
        require(source.readline(65537).rstrip("\n")==HEADER,"Invalid timeline header")
        for index,tick in enumerate(chosen):
            line = source.readline(65537)
            fields = line.rstrip("\n").split("\t")
            require(len(line)<=65536 and len(fields)==6 and fields[:2]==[str(index),str(tick)] and
                    fields[2] and fields[3].isdigit() and fields[4]==hashes[tick] and
                    len(fields[5].split())==8,f"Wrong timeline entry at tick {tick}")
            yield fields
        require(not source.read(1),"Unexpected entries after the last picture")


def ledger(folder, metadata, chosen, hashes, pixels):
    with wave.open(str(folder/"timeline.wav"),"rb") as audio, \
            (folder/"frames.tsv").open("w",encoding="utf-8",newline="\n") as table:
        require(audio.getparams()[:4]==(2,2,RATE,len(chosen)*BLOCK),"Invalid reel mix")
        table.write(HEADER+"\trgba_sha256\tpcm_sha256\n")
        for fields,pixel in zip(timeline(metadata,chosen,hashes),pixels,strict=True):
            row = "\t".join(fields)
            block = audio.readframes(BLOCK)
            require(len(block)==BLOCK*4,f"Incomplete audio at tick {fields[1]}")
            table.write(f"{row}\t{pixel}\t{sha256(block).hexdigest()}\n")


class Stills:
    """A stream sink like the movie encoder. Each write is one checked RGBA8 frame."""
    def __init__(self, folder, chosen, width, height):
        self.paths = [folder/f"tick_{tick:06}.png" for tick in chosen]
        self.pending = iter(self.paths)
        self.header = struct.pack(">IIBBBBB",width,height,8,6,0,0,0)
        self.stride = 4*width

    def write(self, picture):
        # PNG filter zero keeps all four channels verbatim. Compress one row at a time.
        with next(self.pending).open("xb") as file:
            def chunk(kind,data):
                file.write(struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)))
            file.write(b"\x89PNG\r\n\x1a\n")
            chunk(b"IHDR",self.header)
            stream = zlib.compressobj(1)
            for start in range(0,len(picture),self.stride):
                if data := stream.compress(b"\0"+picture[start:start+self.stride]):
                    chunk(b"IDAT",data)
            chunk(b"IDAT",stream.flush())
            chunk(b"IEND",b"")

    def evidence(self, game, metadata, chosen, hashes, pixels):
        rows = []
        for fields,path,pixel in zip(timeline(metadata,chosen,hashes),self.paths,pixels,strict=True):
            _,tick,level,local,state,view = fields
            camera,*lens = view.split()
            require(level in game.worlds and int(local)<=int(tick) and camera.isdecimal() and
                    all(isfinite(float(value)) for value in lens),f"Invalid level or view at tick {tick}")
            rows.append(dict(tick=int(tick),level=level,local=int(local),hash=state,view=view,
                             file=path.name,rgba_sha256=pixel,png_sha256=digest(path)))
        return rows


def final_values(path, end):
    """Names with value one on the final tick, even when it follows the last cut."""
    if not path.exists():
        return None  # Older engines only print explicit outcomes.
    with path.open("rb") as file:
        header = re.fullmatch(rb"([0-9]+)\t([0-9a-f]{16})\t([0-9]+)\n", file.readline(80))
        require(header and header[1] == str(end["ticks"]).encode() and
                header[2] == end["hash"].encode(), "Final values disagree with the replay")
        names = set()
        last = ""
        for line in file:
            require(re.fullmatch(rb"[a-z_][a-z0-9_]*\n", line), "Invalid final value")
            name = line[:-1].decode()
            require(name > last, "Expected unique, sorted final values")
            names.add(name)
            last = name
        require(str(len(names)).encode() == header[3], "Incomplete or extra final values")
    return names


def filmed_outcome(work, spec, end, *, stills):
    active = final_values(work/"film/final.tsv", end)
    if not stills:
        require(active == final_values(work/"check/final.tsv", end),
                "Replay changed during filming (final values)")
    terminal = end["result"] if end["score"] is not None else None
    result, source = case_outcome(spec, terminal, active)
    return dict(case_result=result, outcome_source=source)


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
    return _export(project,recording,cuts,out,case,hashes,size,render,stills=False)


def journey_stills(project,recording,pictures,out,*,case=None,hashes=None,size="1280x720",render="pbr"):
    require(isinstance(pictures,str) and re.fullmatch(r"[0-9]{1,6}(?:,[0-9]{1,6}){0,63}",pictures),
            "Choose 1–64 increasing comma-separated picture numbers, e.g. 0,207,208")
    cuts = ",".join(f"{tick}:{tick}" for tick in pictures.split(","))
    return _export(project,recording,cuts,out,case,hashes,size,render,stills=True)


def _export(project,recording,cuts,out,case,hashes,size,render,*,stills):
    require(not out.resolve().is_relative_to(project.root),"Choose a folder outside the game")
    if not stills:
        require(shutil.which("ffmpeg") and shutil.which("ffprobe"),"A reel requires ffmpeg and ffprobe")
    require(render in {"pbr","balanced","judge"},"Unknown renderer")
    width,height = movie_size(size,still=stills)
    recording,ticks,raw,controls = input_source(project,recording,case)
    chosen,shots = selection(cuts,ticks)
    saved = recording_file(hashes) if hashes is not None else None
    recorded = list(states(BytesIO(saved),ticks,"recorded")) if saved is not None else None
    files = inventory(project.root)
    engine = digest(project.engine)
    report = dict(title=project.data["title"],source=fingerprint(files),engine=engine,render=render,
                  recording=sha256(raw).hexdigest(),inputs=sha256(controls).hexdigest(),
                  recorded_states_sha256=sha256(saved).hexdigest() if saved is not None else None,
                  ticks=ticks,states=ticks+1,pictures=len(chosen))
    if stills:
        report.update(width=width,height=height,fps=FPS)
    else:
        report.update(shots=shots,width=width,height=height,fps=FPS,seconds=len(chosen)/FPS)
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
        if not stills:
            with (work/"check.log").open("wb") as log:
                game.run("run",options+["--mix",work/"check","--hashes",work/"check.states"],
                         stdout=log,stderr=subprocess.PIPE,text=True,timeout=300+ticks/60)
            recorded = read_states(work/"check.states",ticks,status(work/"check.log",ticks),recorded)
        sink = nullcontext(Stills(folder,chosen,width,height)) if stills else encoder(work,raw_size=size)
        with sink as video:
            pixels = render_pass(game,work,options,report,size,chosen,video)
        end = status(work/"film.log",ticks)
        track = read_states(work/"film.states",ticks,end,recorded)
        report.update(end=end,states_sha256=digest(work/"film.states"),events_sha256=digest(work/"film.log"))
        if case is not None:
            report.update(filmed_outcome(work, game.cases[case], end, stills=stills))
        if stills:
            report["matched_states"] = len(track) if recorded is not None else 0
            report["stills"] = video.evidence(game,work/"film/timeline.tsv",chosen,track,pixels)
        else:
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
        write_json(folder/("report.json" if stills else "journey-reel.json"),report)
    return report
