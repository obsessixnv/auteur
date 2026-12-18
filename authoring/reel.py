"""Cut a local MP4 from recorded gameplay and retain the source of every frame."""
from contextlib import contextmanager, suppress
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import wave

from .project import Project, copy_source, destination, digest, inventory, require, write_json
from .review import cut
from .soundcheck import BLOCK, RATE
from .trace import fingerprint


# Bound the simultaneous PNGs independently of the duration of a reel.
CHUNK = 300
FPS = RATE//BLOCK


def batch_size(width, height, keep_frames):
    if not keep_frames:
        return CHUNK
    # Retained pictures already have reserved destinations. Bound each native
    # run by its pixel work and trace length, then rename each PNG in place.
    return min(9000, 9000*1280*720//(width*height))


def movie_size(size, *, still=False):
    require(isinstance(size,str) and re.fullmatch(r"[1-9][0-9]{0,3}x[1-9][0-9]{0,3}",size),
            "Use a size like 960x540")
    width,height = map(int,size.split("x"))
    require(width*height<=3840*2160 and (still or width%2==height%2==0),
            ("" if still else "H.264 needs even dimensions. ")+"Use at most 3840×2160 pixels")
    return width,height


def plan(game, shots, size, *, keep_frames=False):
    require(isinstance(shots,list) and 1<=len(shots)<=64, "Use a list of 1–64 shots")
    width,height = movie_size(size)
    sequence = []
    position = 0
    for shot in shots:
        require(isinstance(shot,dict) and shot.keys()=={"case","start","end"},
                "A shot needs exactly case, start and end")
        key,start,end = shot["case"],shot["start"],shot["end"]
        require(isinstance(key,str) and key in game.cases,"Choose a recorded case")
        spec = game.cases[key]
        require(type(start) is int and type(end) is int and 0<=start<=end<=spec["ticks"],
                f"Choose pictures in 0–{spec['ticks']} for {key}")
        count = end-start+1
        # A takeover needs the input tick following this picture, even on a recut.
        last = spec["ticks"]-1 if (game.root/"play.keys").is_file() else None
        sequence.append(dict(**shot,offset=position,pictures=count,last_playable=last,
                             inputs=digest(game.local(spec["inputs"]))))
        position+=count
    require(position<=36000,"One reel supports up to 36,000 pictures")
    batch=batch_size(width,height,keep_frames)
    return dict(width=width,height=height,fps=FPS,pictures=position,seconds=position/FPS,
                shots=sequence,chunks=sum((s["pictures"]+batch-1)//batch for s in sequence))


@contextmanager
def encoder(work,raw_size=None):
    # One continuous sequence, independent of directory iteration or MP4 time base.
    source = (["-f","rawvideo","-pixel_format","rgba","-video_size",raw_size] if raw_size else
              ["-f","image2pipe","-c:v","png"])
    args = ["ffmpeg","-v","error","-nostdin",*source,"-framerate",str(FPS),
            "-threads","2","-i","pipe:0","-an","-c:v","libx264",
            "-pix_fmt","yuv420p","-threads","3","-crf","18","silent.mp4"]
    with tempfile.TemporaryFile() as log, subprocess.Popen(
            args,cwd=work,stdin=subprocess.PIPE,stderr=log) as process:
        try:
            yield process.stdin
            process.stdin.close()
            process.wait(timeout=180)
        except BrokenPipeError:
            with suppress(BrokenPipeError):
                process.stdin.close()
            process.wait(timeout=30)
            if not process.returncode:
                raise ValueError("Video encoder closed before receiving every picture")
        except BaseException:
            process.kill()
            # A buffered write on close must not mask a failed frame check.
            with suppress(BrokenPipeError):
                process.stdin.close()
            raise
        if process.returncode:
            log.seek(0)
            raise ValueError("Video encoding failed. "+log.read(2000).decode(errors="replace"))


def mux(work, folder, report):
    movie = folder/"film.mp4"
    track = folder/"timeline.wav"
    subprocess.run(["ffmpeg","-v","error","-nostdin","-i",work/"silent.mp4","-i",track,
                    "-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k",
                    "-movflags","+faststart",movie],check=True,capture_output=True,text=True,timeout=300)
    verify_movie(movie, report)
    return {f.name:dict(bytes=f.stat().st_size,sha256=digest(f)) for f in (movie,track,folder/"frames.tsv")}


def verify_movie(movie, report):
    result = subprocess.run(["ffprobe","-v","error","-count_frames","-show_streams","-of","json",movie],
                            check=True,capture_output=True,text=True,timeout=300)
    video,audio = json.loads(result.stdout)["streams"]
    require(video["codec_name"]=="h264" and video["width"]==report["width"] and
            video["height"]==report["height"] and int(video["nb_read_frames"])==report["pictures"]
            and Fraction(video["avg_frame_rate"])==FPS, "Video length, dimensions or frame rate changed")
    require(audio["codec_name"]=="aac" and int(audio["sample_rate"])==RATE and audio["channels"]==2,
            "Expected stereo AAC")
    for stream in (video,audio):
        require(float(stream["start_time"])==0 and abs(float(stream["duration"])-report["seconds"])<=.001,
                "Encoded picture and sound durations disagree")


def render_part(game, case, start, end, size, work):
    """Check both the states and original PCM against a second process without a renderer."""
    spec = game.cases[case]
    stage = spec.get("stage")
    movie = work/"native"
    states,audio,_ = cut(game,case,movie,start,end,size,frames_only=True)
    reference = work/"reference"
    args = ["--inputs",game.local(spec["inputs"]),"--from",str(start),"--ticks",str(end-start),
            "--mix",reference,"--hashes",work/"hashes"]
    if stage:
        args += ["--levels", game.local(stage+".levels")]
    game.run("run",args,stage,capture_output=True,text=True,timeout=300)
    require((movie/"hashes").read_bytes()==(work/"hashes").read_bytes(),"Film diverged from replay")
    require(digest(movie/"timeline.wav")==digest(reference/"timeline.wav"),"Film mix diverged from replay")
    return states,audio,movie


def player_views(game, folder, report):
    """Match historic player observations to each appearance in the edit."""
    from .observations import context
    if not any("observations" in game.cases[s["case"]] for s in report["shots"]):
        return
    with (folder/"frames.tsv").open(encoding="utf-8",newline="") as stream:
        table=csv.DictReader(stream,delimiter="\t")
        for shot in report["shots"]:
            spec=game.cases[shot["case"]]
            samples=[]
            for picture in range(shot["start"],shot["end"]+1):
                row=next(table,None)
                require(row and row["case"]==shot["case"] and int(row["picture"])==picture and
                        int(row["frame"])==shot["offset"]+picture-shot["start"],
                        "Unexpected frame in observation map")
                if "observations" in spec:
                    samples.append(dict(picture=picture,sha256=row["png_sha256"]))
            if not samples:
                continue
            stamp=dict(inputs=shot["inputs"],engine=report["engine"])
            info=context(game,spec,stamp,samples)["playtest"]
            views=[]
            for sample in samples:
                obs=sample.get("observation",{})
                if obs.get("status")=="shown":
                    views.append(dict(picture=sample["picture"],action=obs["action"],
                                      ticks=obs["end"]-obs["start"],same_png=obs["same_png"]))
            shot["playtest"]=dict(same_engine=info["same_engine"],same_inputs=info["same_inputs"],
                                  views=views)
        require(next(table,None) is None,"Extra frames in observation map")


def page(folder, report):
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    receipt = folder/"report.json"
    template = template.replace("__RECEIPT__",digest(receipt) if receipt.is_file() else "")
    payload = json.dumps(report,allow_nan=False,separators=(",",":")).replace("<","\\u003c")
    (folder/"index.html").write_text(template.replace("__REPORT__",payload),encoding="utf-8",newline="\n")


def reel(project, shots, out, size="960x540", *, keep_frames=False, reuse=None, answer=None, controls=False):
    require(not out.resolve().is_relative_to(project.root),"Choose a folder outside the game")
    require(shutil.which("ffmpeg") and shutil.which("ffprobe"),"A reel requires ffmpeg and ffprobe")
    files = inventory(project.root)
    engine = digest(project.engine)
    report = plan(project,shots,size,keep_frames=keep_frames)
    batch=batch_size(report["width"],report["height"],keep_frames)
    report.update(title=project.data["title"],source=fingerprint(files),engine=engine,page="index.html")
    source=None
    if reuse is not None:
        from .footage import Footage
        require(not out.resolve().is_relative_to(reuse.resolve()),"Choose a new folder outside the source reel")
        source=Footage(reuse,project,report)
        report.update(reused_report=source.receipt,chunks=0)
    if answer is not None:
        note,details,states=answer
        require(source is not None and report["source"]==note["source"] and engine==note["engine"],
                "Game changed after reading the note")
        shot,=shots
        for picture in range(shot["start"],shot["end"]+1):
            require(source.table[shot["case"],picture][1]==states[picture],
                    f"Retained state differs from replay at picture {picture}")
        report["reply"]=details
    if keep_frames:
        report["kept_frames"]=True
    with destination(out) as folder, tempfile.TemporaryDirectory() as work:
        work = Path(work)
        game=project
        if source is None:
            copy_source(project.root,work/"source")
            game = Project(work/"source",engine=project.engine)
            require(inventory(game.root)==files,"Source changed while making a private copy")
        if keep_frames:
            (folder/"frames").mkdir()
        with encoder(work) as video, wave.open(str(folder/"timeline.wav"),"wb") as track, (
                folder/"frames.tsv").open("w",encoding="utf-8",newline="\n") as table:
            track.setparams((2,2,RATE,report["pictures"]*BLOCK,"NONE","not compressed"))
            table.write("frame\tshot\tcase\tpicture\tstate\tpng_sha256\n")
            for number,shot in enumerate(report["shots"],1):
                key = shot["case"]
                pcm = hashlib.sha256()
                def emit(picture,state,sound,data,original=None):
                    index = shot["offset"]+picture-shot["start"]
                    track.writeframesraw(sound)
                    pcm.update(sound)
                    video.write(data)
                    proof = hashlib.sha256(data).hexdigest()
                    table.write(f"{index}\t{number}\t{key}\t{picture}\t{state}\t{proof}\n")
                    if keep_frames:
                        target=folder/"frames"/f"{index:06}.png"
                        if original is None:
                            target.write_bytes(data)
                        else:
                            original.rename(target)
                if source is not None:
                    for tick in range(shot["start"],shot["end"]+1):
                        emit(tick,*source.get(key,tick))
                else:
                    for start in range(shot["start"],shot["end"]+1,batch):
                        end = min(start+batch-1,shot["end"])
                        with tempfile.TemporaryDirectory(dir=folder if keep_frames else work) as part:
                            states,sound,images = render_part(game,key,start,end,size,Path(part))
                            for picture,state in states.items():
                                pos=(picture-start)*BLOCK*4
                                image=images/f"tick_{picture:06}.png"
                                emit(picture,state,sound[pos:pos+BLOCK*4],image.read_bytes(),image)
                shot["pcm_sha256"] = pcm.hexdigest()
        report["files"] = mux(work,folder,report)
        player_views(game,folder,report)
        if controls:
            from .handoff import handoff
            report["handoff"]=handoff(game,report,folder/"frames.tsv")
            # Older pinned builds can still produce reels with keyboard hints.
            usage=subprocess.run([game.engine,"--help"],capture_output=True,timeout=10)
            if b"--live-ticks" in usage.stdout+usage.stderr:
                report["live_intervals"]=True
        if source is not None:
            source.verify()
        require(inventory(project.root)==files==inventory(game.root) and digest(project.engine)==engine,
                "Source or engine changed during export")
        write_json(folder/"shots.json",shots)
        write_json(folder/"report.json",report)
        page(folder,report)
    return report
