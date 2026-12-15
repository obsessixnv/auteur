"""Render the same short interval on two revisions. Keep the uncompressed sound."""
from pathlib import Path
import json
import shutil
import subprocess
import tempfile
import wave

from .evidence import differences, frames, shared_case, timeline_cues
from .trace import fingerprint
from .project import Project, copy_source, destination, digest, inventory, require, version, write_json


def cut(game, case, folder, start, end, size, *, frames_only=False):
    spec = game.cases[case]
    stage = spec.get("stage")
    args = ["--inputs",game.local(spec["inputs"]), "--from",str(start), "--ticks",str(end-start),
            "--render","pbr", "--size",size, "--out",folder, "--hashes",folder/"hashes","--trace",folder/"trace.tsv"]
    if stage:
        args += ["--levels", game.local(stage+".levels")]
    if frames_only:
        args += ["--movie","off"]
    folder.mkdir()
    def render(options):
        return game.run("film",options,stage,capture_output=True,text=True,timeout=600)
    try:
        proc = render(args)
    except subprocess.CalledProcessError as exc:
        # Keep older archived engines usable. They encode an extra movie in scratch.
        if not frames_only or exc.stderr.strip()!="eng: unknown option --movie":
            raise
        proc = render(args[:-2])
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
    with (folder/"trace.tsv").open() as stream:
        samples = list(frames(stream,timeline_cues(game,spec),start=start))
    require([d["hash"] for d in samples]==list(states.values()),"Film trace does not match hashes")
    return states, pcm, samples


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


def check_pin(pin, folder, report, left, right, samples):
    """Bind the rendered pair to the exact film, even when its PNGs were discarded."""
    from .project import read
    from .soundcheck import BLOCK, RATE
    reel,note=pin
    t=note["picture"]
    revision=note["revision"]
    require(report["previous"]==note["source"] and report["source"]==revision["source"]
            and report["engine"]==note["engine"],"Source or engine changed after reading the note")
    require(left=={t:note["state"]} and right=={t:revision["state"]},"Rendered states differ from the note comparison")
    require(digest(folder/"before"/f"tick_{t:06}.png")==note["png_sha256"],
            "Original PNG differs from the selected reel frame")
    receipt=reel/"report.json"
    original=read(receipt)
    track=reel/"timeline.wav"
    require(digest(receipt)==note["receipt"] and digest(track)==original["files"]["timeline.wav"]["sha256"],
            "Reel changed during rendering")
    with wave.open(str(track),"rb") as wav:
        require((wav.getframerate(),wav.getnchannels(),wav.getsampwidth(),wav.getnframes())==
                (RATE,2,2,original["pictures"]*BLOCK),"Invalid reel audio")
        wav.setpos(note["frame"]*BLOCK)
        require(samples==wav.readframes(BLOCK),"Original audio differs from the selected reel frame")
    report["reel_pin"]=dict(receipt=note["receipt"],frame=note["frame"],png_sha256=note["png_sha256"])


def review(game, baseline, case, out, at, radius, size, *, other_case=None, pin=None):
    require(not out.resolve().is_relative_to(game.root),"Use an output directory outside the project")
    require(0<=radius<=300,"Use radius 0–300")
    current, binary = inventory(game.root), digest(game.engine)
    if other_case is not None:
        require(baseline is None and other_case!=case, "Choose two distinct recordings of the current game")
        previous, files = game, current
        spec = game.cases[case]
        other = game.cases[other_case]
        require(spec.get("stage")==other.get("stage"),"Both takes must start in the same stage")
        require(files[spec["inputs"]]!=files[other["inputs"]],"These recordings have identical bytes")
        length = min(spec["ticks"],other["ticks"])
    else:
        previous, files = version(game.root,baseline,engine=game.engine)
        spec = shared_case(previous,files,game,case,baseline)
        length = spec["ticks"]
    require(0<=at<=length,"Anchor outside recording")
    start, end = max(0,at-radius), min(length,at+radius)
    with destination(out) as folder, tempfile.TemporaryDirectory() as temp:
        def render(part, source, expected, take):
            dest = Path(temp)/part
            copy_source(source.root,dest)
            require(inventory(dest)==expected, "Source changed while making the review")
            return cut(Project(dest,engine=game.engine),take,folder/part,start,end,size,frames_only=pin is not None)
        left, a, earlier = render("before",previous,files,case)
        right, b, later = render("after",game,current,other_case or case)
        changed = [t for t in left if left[t]!=right[t]]
        images = []
        for t in left:
            name = f"tick_{t:06}.png"
            if digest(folder/"before"/name)!=digest(folder/"after"/name):
                images.append(t)
        first = next((i//4 for i,(l,r) in enumerate(zip(a,b,strict=True)) if l!=r),None)
        movie = None
        if pin is None and shutil.which("ffmpeg"):
            side_by_side(folder,start)
            movie = "comparison.mp4"
        result = dict(case=case,baseline=baseline,engine=binary,changed_files=differences(files,current),
                      input_sha256=files[spec["inputs"]],start=start,end=end,pictures=len(left),
                      first_state=changed[0] if changed else None,different_states=len(changed),
                      first_image=images[0] if images else None,different_images=len(images),
                      first_pcm_frame=start*800+first if first is not None else None,
                      first_sound_picture=start+first//800 if first is not None else None,
                      movie=movie,left="before",right="after",audio_tracks=["before","after"])
        require(inventory(game.root)==current and inventory(previous.root)==files and digest(game.engine)==binary,
                "Source or engine changed while rendering")
        if other_case is not None:
            actions = [l["tick"]-1 for l,r in zip(earlier,later,strict=True) if l["raw"]!=r["raw"]]
            result.update(other_case=other_case,other_input_sha256=current[other["inputs"]],
                          first_input=actions[0] if actions else None,different_inputs=len(actions))
        result.update(page="index.html", source=fingerprint(current), previous=fingerprint(files))
        if pin is not None:
            check_pin(pin,folder,result,left,right,a)
        write_json(folder/"review.json",result)
        page(folder,game.data["title"],result,earlier,later,set(images),a,b)
    return result

def page(folder, title, result, earlier, later, images, a, b):
    # The browser can open the report via file:// offline. Do not fetch
    # project files or allow source text to escape the JSON script element.
    samples = []
    for i,(l,r) in enumerate(zip(earlier,later,strict=True)):
        start = i*3200
        fields = differences(l["values"],r["values"])
        def side(row):
            return dict(level=row["level"], local=row["local"], event=row["event"],
                        outcome=row.get("outcome"), hash=row["hash"], raw=row["raw"],
                        sounds=[c["name"] for c in row["sounds"]])
        samples.append(dict(tick=l["tick"], before=side(l), after=side(r),
                            state=l["hash"]!=r["hash"], image=l["tick"] in images,
                            audio=a[start:start+3200]!=b[start:start+3200],
                            differences=len(fields),
                            values=[[k,l["values"].get(k),r["values"].get(k)] for k in fields[:16]]))
    template = Path(__file__).with_name("review.html").read_text()
    payload = json.dumps(dict(title=title,review=result,samples=samples),separators=(",",":"))
    (folder/"index.html").write_text(template.replace("__REVIEW_DATA__",payload.replace("<","\\u003c")))


def reel_note(game, data, folder, *, context=False, request=None, history=None, against=None, media=None, cache=None, collect=None):
    """Treat a comment as feedback. Verify its frame against the original local reel."""
    from .jump import file_stamp, locate_picture, observe_reel, observe_revision
    require(folder is not None, "Use --reel with the original reel directory")
    text=data.get("text")
    require(type(data.get("format")) is int and data["format"]==1 and
            isinstance(text,str) and text.strip() and len(text)<=2000 and
            all(type(data.get(k)) is int for k in ("frame","shot","picture")),
            "Invalid reel note")
    require(data.get("receipt")==digest(folder/"report.json"),"Note belongs to a different reel")
    original=game
    prior_states=collect
    if against is not None:
        try:
            original,files=version(game.root,against,engine=game.engine)
        except FileNotFoundError as e:
            raise ValueError("Choose an existing saved version for --against") from e
        prior_states=[]
        def reel_stamp():
            return (folder.resolve(),*[file_stamp(folder/f) for f in
                                      ("report.json","shots.json","film.mp4","timeline.wav","frames.tsv")])
        original_reel=reel_stamp()
    result,before,shots=observe_reel(original,folder,data["frame"],context=context,request=request,
                               history=history,states=prior_states,cache=cache)
    require(all(result[key]==data.get(key) for key in
                ("receipt","engine","source","frame","shot","case","picture")),
            "Note does not match the recorded frame")
    if against is not None:
        key,at=result["case"],result["picture"]
        current=inventory(game.root)
        game=Project(game.root,engine=game.engine)
        require(key in game.cases,"Restore the original case in the current project")
        spec=shared_case(original,files,game,key,against)
        states=[]
        detail,after=observe_revision(game,key,at,request=request,history=history,states=states,cache=cache)
        changed_states=[i for i,(a,b) in enumerate(zip(prior_states,states,strict=True)) if a!=b]
        require(current==inventory(game.root) and files==inventory(original.root)
                and digest(game.engine)==result["engine"] and original_reel==reel_stamp(),
                "Source, engine or reel changed during reel comparison")
        # Compare whole trace fields before the compact reply clips long lists.
        # Visual assets and recorded samples can change without altering a hash.
        delta=differences(before["values"],after["values"])
        changed=differences(files,current)
        # A note belongs to the filmed version even when the tool is running
        # inside an edited checkout. Name both sides before showing details.
        def summary(row):
            return dict(outcome=row.get("outcome"),level=row["level"],local=row["local"],
                        values={k:row["values"].get(k) for k in delta[:16]})
        first=locate_picture(shots,key,changed_states[0]) if changed_states else None
        from .source import rule_edits
        comparison=dict(picture=at,original_film=dict(summary(before),saved_version=against,frame=result["frame"]),
                        edited_game=summary(after),first_state_difference=first,
                        first_rule_edits=rule_edits(original,game,files,current,changed))
        result=dict(comparison=comparison,**result)
        result["revision"]=dict(
            baseline=against,source=fingerprint(current),input_sha256=files[spec["inputs"]],
            state=after["hash"],context=detail,fields=differences(before,after),
            states_compared=len(states),states_different=len(changed_states),
            first_state_change=changed_states[0] if changed_states else None,
            changed_files=changed[:32],file_count=len(changed),
            values={k:[before["values"].get(k),after["values"].get(k)] for k in delta[:16]},
            value_count=len(delta),pixels_checked=False,audio_checked=False,
            scope="Same recording and picture. Fields compare trace rows. No new images or audio were rendered.")
        if media is not None:
            pair=review(game,against,key,media,at,0,result["size"],pin=(folder,result))
            result["revision"].update(pixels_checked=True,audio_checked=True,
                scope="Compared lossless PNG and one 60 Hz block of stereo audio at the selected picture.",
                media=dict(picture=at,page=pair["page"],image_changed=bool(pair["different_images"]),
                           sound_changed=pair["first_pcm_frame"] is not None,first_pcm_frame=pair["first_pcm_frame"]))
    from .note_location import orientation
    from .related_cases import related_cases
    guide=dict(kind="reel",text=text.strip(),where_to_look=orientation(result,shots))
    if alternatives:=related_cases(game,result["case"]):
        guide["related_cases"]=alternatives
    return dict(guide,states_verified=True,**result)


def pinned_controls(pin, left, right):
    """Match the controls under the pin by ID, even when the edited control moved."""
    from .layout import contains, controls
    xy = (pin["x"]*640,pin["y"]*360)
    boxes = dict(before=controls(left),after=controls(right))
    names = [k for k,v in boxes[pin["side"]].items() if contains(v,xy)]
    def describe(item):
        if item is not None:
            return dict(bounds=item["bounds"],kind=item["kind"],player=item["player"],
                        caption=item["caption"],contains_pin=contains(item,xy))
    return dict(matches=[dict(control=k,before=describe(boxes["before"].get(k)),
                              after=describe(boxes["after"].get(k))) for k in names[:8]],
                truncated=len(names)>8)


def read_notes(game, path, *, against=None, reel=None, context=False, request=None, history=None, media=None):
    """Match exported comments to source revisions and both recorded states."""
    from .project import read
    from .trace import recorded
    data = read(path)
    if media is not None:
        require(isinstance(data,dict) and data.get("kind")=="reel" and reel is not None and against is not None,
                "Use --media with a reel note, --reel and --against")
        require(not media.resolve().is_relative_to(reel.resolve()),"Choose an output outside the original reel")
        require(not media.resolve().is_relative_to(game.root),"Use an output directory outside the project")
        require(not media.exists() and not media.is_symlink(),"Choose a new folder for the media comparison")
    context=context or request is not None or history is not None
    if isinstance(data,dict) and data.get("kind")=="reel":
        return reel_note(game,data,reel,context=context,request=request,history=history,against=against,media=media)
    require(not context or isinstance(data,dict) and data.get("kind")!="layout",
            "--context requires paired review notes or a reel note")
    require(reel is None,"--reel requires a reel note")
    if against is not None:
        require(isinstance(data,dict) and data.get("kind")=="layout","--against requires a layout or reel note")
        from .note_revision import compare_note
        return compare_note(game,data,against)
    if isinstance(data,dict) and data.get("kind")=="layout":
        from .layout import read_note
        return read_note(game,data)
    require(data["format"]==1 and isinstance(data["notes"],list) and data["notes"],
            "Expected exported Auteur notes")
    case, baseline = data["case"],data["baseline"]
    other_case = data.get("other_case")
    require(case in game.cases, "Unknown review case")
    require(digest(game.engine)==data["engine"] and fingerprint(inventory(game.root))==data["source"],
            "Review does not match the current engine or working files")
    if other_case is None:
        require(isinstance(baseline,str) and baseline, "Missing baseline")
        previous, files = version(game.root,baseline,engine=game.engine)
        spec = shared_case(previous,files,game,case,baseline)
        length = spec["ticks"]
    else:
        require(baseline is None and other_case in game.cases and case!=other_case,"Invalid recording pair")
        files = inventory(game.root)
        spec, other = game.cases[case],game.cases[other_case]
        require(spec.get("stage")==other.get("stage") and
                data["other_input_sha256"]==files[other["inputs"]]!=files[spec["inputs"]],
                "Review does not match second recording")
        length = min(spec["ticks"],other["ticks"])
    require(data["previous"]==fingerprint(files) and data["input_sha256"]==files[spec["inputs"]],
            "Review does not match the saved version or take")
    ticks = set()
    for note in data["notes"]:
        tick = note["picture"]
        require(type(tick) is int and 0<=tick<=length and isinstance(note["text"],str)
                and 0<len(note["text"].strip())<=2000, "Invalid note or picture")
        pin = note.get("point")
        if pin is not None:
            require(pin["side"] in ("before","after") and pin["tick"]==tick
                    and all(type(pin[k]) in (float,int) and 0<=pin[k]<=1 for k in ("x","y")),
                    "Invalid image coordinates")
        ticks.add(tick)
    def samples(key,label):
        with recorded(game,key,label) as (source,stream,info):
            stamp = info["stamp"]
            require(stamp["source"]==data["previous" if label else "source"] and
                    stamp["engine"]==data["engine"],"Review revision changed")
            return {r["tick"]:r for r in frames(stream,timeline_cues(source,source.cases[key])) if r["tick"] in ticks}
    if context:
        from .jump import replay_picture
        require(len(data["notes"])<=6,"Use at most six notes with --context")
        before,after,details = {},{},{}
        for note in data["notes"]:
            t = note["picture"]
            if t not in details:
                a,before[t] = replay_picture(previous if baseline else game,case,t,note["before"],request=request,history=history)
                b,after[t] = replay_picture(game,other_case or case,t,note["after"],request=request,history=history)
                details[t] = dict(before=a,after=b)
        require(fingerprint(inventory(game.root))==data["source"] and
                (not baseline or inventory(previous.root)==files) and digest(game.engine)==data["engine"],
                "Review revision changed during inspection")
    else:
        before, after = samples(case,baseline),samples(other_case or case,None)
    notes = []
    for note in data["notes"]:
        t = note["picture"]
        left,right = before[t],after[t]
        require(left["hash"]==note["before"] and right["hash"]==note["after"],
                f"Recorded state differs at picture {t}")
        a,b = left["values"],right["values"]
        diff = differences(a,b)
        notes.append(dict(picture=t,text=note["text"],point=note.get("point"),
                          input_tick=t-1 if t else None,raw=right["raw"],before_raw=left["raw"],
                          levels=[left["level"],right["level"]],
                          sounds=[left["sounds"],right["sounds"]],
                          values={k:[a.get(k),b.get(k)] for k in diff[:16]},differences=len(diff)))
        if context:
            notes[-1]["context"]=details[t]
            if note.get("point") is not None:
                notes[-1]["pinned_controls"]=pinned_controls(note["point"],left,right)
    return dict(case=case,baseline=baseline,other_case=other_case,states_verified=True,notes=notes)
