"""Render the same short interval on two revisions. Keep the uncompressed sound."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave

from .evidence import differences, shared_case
from .project import ENGINE, Project, copy_source, destination, digest, inventory, require, version, write_json


def cut(game, case, folder, start, end, size):
    spec = game.cases[case]
    stage = spec.get("stage")
    args = ["--inputs",game.local(spec["inputs"]), "--from",str(start), "--ticks",str(end-start),
            "--render","pbr", "--size",size, "--out",folder, "--hashes",folder/"hashes"]
    if stage:
        args += ["--levels", game.local(stage+".levels")]
    folder.mkdir()
    proc = game.run("film",args,stage,capture_output=True,text=True,timeout=600)
    (folder/"run.txt").write_text(proc.stdout+proc.stderr)
    states = {}
    for line in (folder/"hashes").read_text().splitlines():
        tick, state = line.split()
        states[int(tick)] = state
    require(list(states)==list(range(start,end+1)),"Incomplete film")
    with wave.open(str(folder/"timeline.wav")) as audio:
        require((audio.getframerate(),audio.getnchannels(),audio.getsampwidth())==(48000,2,2)
                and audio.getnframes()==800*len(states), "Audio length or format mismatch")
        pcm = audio.readframes(audio.getnframes())
        require(len(pcm)==3200*len(states),"Partial PCM")
    return states, pcm


def side_by_side(folder, start):
    # Keep both stereo mixes selectable. Comparing the compressed outputs
    # would include encoder artefacts, so measure the PNG and WAV files first.
    args = ["ffmpeg","-nostdin","-v","error"]
    for part in ("before","after"):
        args += ["-framerate","60","-start_number",str(start),"-i",f"{part}/tick_%06d.png",
                 "-i",f"{part}/timeline.wav"]
    args += ["-filter_complex","[0:v][2:v]hstack=inputs=2[v]","-map","[v]","-map","1:a","-map","3:a",
             "-metadata:s:a:0","handler_name=Before","-metadata:s:a:1","handler_name=After",
             "-disposition:a:0","0","-disposition:a:1","default","-c:a","aac","-b:a","192k",
             "-c:v","libx264","-pix_fmt","yuv420p","-threads","4","-crf","17",
             "-movflags","+faststart","comparison.mp4"]
    subprocess.run(args,cwd=folder,check=True,capture_output=True,text=True,timeout=300)


def review(game, baseline, case, out, at, radius, size):
    require(not out.resolve().is_relative_to(game.root),"Use an output directory outside the project")
    require(0<=radius<=300,"Use radius 0–300")
    previous, files = version(game.root,baseline)
    current, binary = inventory(game.root), digest(ENGINE)
    spec = shared_case(previous,files,game,case,baseline)
    require(0<=at<=spec["ticks"],"Anchor outside recording")
    start, end = max(0,at-radius), min(spec["ticks"],at+radius)
    with destination(out) as folder, tempfile.TemporaryDirectory() as temp:
        def render(part, source, expected):
            dest = Path(temp)/part
            copy_source(source.root,dest)
            require(inventory(dest)==expected, "Source changed while making the review")
            return cut(Project(dest),case,folder/part,start,end,size)
        left, a = render("before",previous,files)
        right, b = render("after",game,current)
        changed = [t for t in left if left[t]!=right[t]]
        images = []
        for t in left:
            name = f"tick_{t:06}.png"
            if digest(folder/"before"/name)!=digest(folder/"after"/name):
                images.append(t)
        first = next((i//4 for i,(l,r) in enumerate(zip(a,b,strict=True)) if l!=r),None)
        movie = None
        if shutil.which("ffmpeg"):
            side_by_side(folder,start)
            movie = "comparison.mp4"
        result = dict(case=case,baseline=baseline,engine=binary,changed_files=differences(files,current),
                      input_sha256=files[spec["inputs"]],start=start,end=end,pictures=len(left),
                      first_state=changed[0] if changed else None,different_states=len(changed),
                      first_image=images[0] if images else None,different_images=len(images),
                      first_pcm_frame=start*800+first if first is not None else None,
                      first_sound_picture=start+first//800 if first is not None else None,
                      movie=movie,left="before",right="after",audio_tracks=["before","after"])
        require(inventory(game.root)==current and inventory(previous.root)==files and digest(ENGINE)==binary,
                "Source or engine changed while rendering")
        write_json(folder/"review.json",result)
    return result
