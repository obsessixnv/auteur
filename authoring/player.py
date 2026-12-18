"""One persistent player with optional sound and an independently verified take."""
from base64 import b64encode
from contextlib import ExitStack
import hashlib
from pathlib import Path
from queue import Empty, Queue
import json
import subprocess
import tempfile
from threading import Thread
import wave

from .project import Project, copy_source, destination, digest, inventory, require, write_json
from .observations import DEFAULT_MOVES, attach, validate, visual_budget
from .journey import LIMIT as JOURNEY_TICKS, states as journey_states
from .recording import parse_recording, recording_file
from .soundcheck import BLOCK, RATE
from .takeover import require_binding
from .trace import actions, fingerprint
from . import telemetry


WIDTH, HEIGHT = 960, 540
LIMIT = 36_000
MOVE_TIMEOUT = 120
REPLAY_TIMEOUT = 300


# Physical names only. A participant cannot inspect which keys have bindings.
KEYS = list("abcdefghijklmnopqrstuvwxyz0123456789") + [
    "up","down","left","right","space","enter","backspace","tab",
    "shift_left","shift_right","control_left","control_right","alt_left","alt_right"]
BUTTONS = ["left","right","middle"]
PAD_BUTTONS = ["pad_"+key for key in
               "left right up down south east west north start back l1 r1 ls rs".split()]
PAD_AXES = ("lx","ly","rx","ry","l2","r2")


def catalog(keyboard=False, handoff=False, player=None, audio=False, pause_at_exit=False, watch=None,
            mouse=False, pad=False):
    def integer(low,high):
        return dict(type="integer",minimum=low,maximum=high)
    def tool(name,description,**fields):
        if watch and name!="finish":
            description += f" Instrumented test. Returns text readings for {watch}. Missing fields are null."
        return dict(name=name,description=description,inputSchema=dict(type="object",properties=fields,
                    additionalProperties=False,required=list(fields)))
    picture = "" if watch else " Return the resulting 960×540 picture."
    screen = "logical 960×540 screen" if watch else "960×540 picture"
    tools = [
        tool("wait","Start here. Advance the game by ticks at 60 Hz. "
             "The game pauses between requests."+picture, ticks=integer(1,600)),
        tool("click",f"Click once at pixel (x,y) of the {screen}, measured from its top left. "
             "Advance ticks at 60 Hz including hover, press and release."+picture,
             x=integer(0,WIDTH-1),y=integer(0,HEIGHT-1),ticks=integer(3,600)),
        tool("finish","End this playthrough and verify the input recording. No further moves are possible.")]
    if keyboard or mouse:
        keys = dict(type="array",items=dict(type="string",enum=KEYS),minItems=1,maxItems=12,
                    uniqueItems=True)
        tools[2:2] = [
            tool("tap","Press and release keyboard keys once, then wait. Use for menus, turns or repeating "
                 "the same choice. Ticks include a release, a one-tick press, then release through the "
                 "resulting picture. 60 ticks per second.",keys=keys,ticks=integer(3,600)),
            tool("hold","Hold keyboard keys together for continuous movement at 60 ticks per second. "
                 "Consecutive holds of the same key are one long press. Each move replaces the entire set. "
                 "Wait or click releases all keys."+picture,keys=keys,ticks=integer(1,600))]
    if mouse:
        tools[1]["description"] += " This uses the absolute pointer. For game controls use mouse with buttons."
        counts = integer(-(2**31-1),2**31-1)
        buttons = dict(type="array",items=dict(type="string",enum=BUTTONS),minItems=0,
                       maxItems=len(BUTTONS),uniqueItems=True)
        tools.insert(-1,tool("mouse","Move the mouse by dx and dy total counts, spread evenly over the ticks. "
                  "Positive means right and down. Hold the listed keys and mouse buttons throughout. "
                  "Use empty lists to release them. This replaces any absolute cursor. "
                  "Try 120 horizontal counts in 12 ticks to turn the camera. "
                  "Use zero counts to hold a button without turning."+picture,
                  dx=counts,dy=counts,keys=dict(keys,minItems=0),buttons=buttons,ticks=integer(1,600)))
    if pad:
        stick,trigger = integer(-1000,1000),integer(0,1000)
        buttons = dict(type="array",items=dict(type="string",enum=PAD_BUTTONS),minItems=0,
                       maxItems=len(PAD_BUTTONS)-2,uniqueItems=True)
        tools.insert(-1,tool("pad","Hold a complete gamepad state for 1–600 ticks at 60 Hz. "
                  "lx and ly are the left stick, rx and ry the right. Right and down are positive. "
                  "Use -1000 to 1000 per axis and 0 to 1000 for l2 and r2 trigger pressure, "
                  "rounded to physical steps. Center with zero. Use [] for no buttons. "
                  "Choose one direction per D-pad axis. Each move replaces the prior controls."+picture,
                  lx=stick,ly=stick,rx=stick,ry=stick,l2=trigger,r2=trigger,
                  buttons=buttons,ticks=integer(1,600)))
    if handoff or watch:
        tools[0]["description"] = tools[0]["description"].removeprefix("Start here. ")
        action = "Read the initial measurements" if watch else "See the current picture"
        tools.insert(0,tool("observe",f"Start here. {action} once, without releasing "
                            "controls or advancing time. Your next move replaces all held keys."))
    if player is not None:
        if player!=1:
            tools = [t for t in tools if t["name"]!="click"]
        tools[0]["description"] += f" You control player {player} only. Other players follow the recording."
    if audio:
        for entry in tools:
            if entry["name"] not in ("observe","finish"):
                entry["description"] += " Includes the stereo sound during this move, ending with the returned picture."
    if pause_at_exit:
        for entry in tools:
            if entry["name"] not in ("observe","finish"):
                entry["description"] += (" Stops early at a level exit. Taps and clicks always finish their first"
                                         " three ticks. Check the returned picture number before continuing.")
    return tools


def verify_pauses(steps, events, start):
    """Match the actual number of ticks run to the first exit in each move."""
    exits = [int(line.split()[-3]) for line in events if line.startswith("exit ")]
    for step in steps:
        if step["action"]=="observe":
            continue
        minimum = 3 if step["action"] in ("tap","click") else 1
        end = start+step.get("requested",step["ticks"])
        first = next((tick for tick in exits if tick>start),end)
        require(step["picture"]==min(end,max(start+minimum,first)),
                "Player pause differs from replay")
        start = step["picture"]


def verify_audio(folder, steps, first, track, after=0):
    """Compare every sent WAV to the independent replay, excluding pre-handoff audio."""
    try:
        with wave.open(str(track),"rb") as full:
            length = (steps[-1]["picture"]+after+1)*BLOCK
            require(full.getparams()[:4]==(2,2,RATE,length),"Incomplete player soundtrack")
            full.setpos(first*BLOCK)
            for step in steps:
                if step["action"]=="observe":
                    continue
                end = step["picture"]
                count = (end-first+1)*BLOCK
                path = folder/f"tick_{end:06}.wav"
                require(path.is_file() and not path.is_symlink() and path.stat().st_size==44+count*4 and
                        digest(path)==step["wav"],f"Player audio ending at {end} changed or missing")
                with wave.open(str(path),"rb") as clip:
                    block = full.readframes(count)
                    require(clip.getparams()[:4]==(2,2,RATE,count) and len(block)==count*4 and
                            clip.readframes(count)==block,
                            f"Player audio differs from replay at pictures {first}–{end}")
                first=end+1
    except (wave.Error,EOFError) as exc:
        raise ValueError("Invalid player audio") from exc


def review_page(folder, report):
    template = Path(__file__).with_suffix(".html").read_text()
    payload = json.dumps(report,allow_nan=False,separators=(",",":")).replace("<","\\u003c")
    (folder/"index.html").write_text(template.replace("__DATA__",payload),encoding="utf-8",newline="\n")


def handoff_case(game,case,at,limit):
    require(isinstance(case,str) and case in game.cases and not game.cases[case].get("stage"),
            "Choose a campaign recording for a handoff")
    spec = game.cases[case]
    require(type(at) is int and 0<=at<=spec["ticks"] and at<limit,
            "Choose a recorded picture before the total tick limit")
    return spec


class Player:
    def __init__(self, path, out, ticks, keyboard=False, *, case=None, at=None, player=None, audio=False,
                 pause_at_exit=False, watch=None, mouse=False, pad=False, moves=None, journey=False, stream_audio=False):
        self.player = player
        self.keyboard = keyboard or mouse or player is not None
        self.pad = pad
        require(type(stream_audio) is bool and (not stream_audio or (journey and not audio)),
                "Use --stream-audio with --journey and omit --audio")
        self.stream_audio = stream_audio
        self.audio = audio or stream_audio
        self.pause_at_exit = pause_at_exit
        self.watch = watch
        self.keys = telemetry.selection(watch) if watch is not None else []
        self.tools = catalog(self.keyboard,case is not None,player,self.audio,pause_at_exit,watch,mouse,pad)
        self.game = Project(path)
        require(type(journey) is bool and (not journey or watch is None),
                "Use --journey with pictures, without --watch")
        self.journey = journey
        ceiling = JOURNEY_TICKS if journey else LIMIT
        require(type(ticks) is int and 1<=ticks<=ceiling,f"Use a budget between 1 and {ceiling} ticks")
        require(not out.exists() and not out.is_symlink() and not out.resolve().is_relative_to(self.game.root),
                "Choose a new directory outside the project")
        self.out, self.limit = out,ticks
        self.actions = []
        require((case is None)==(at is None),"Supply both --case and --at for a handoff")
        if player is not None:
            require(type(player) is int and 1<=player<=4 and case is not None,
                    "Use --player 1–4 with a campaign handoff")
            require_binding(self.game,player)
        if case is not None:
            parent = handoff_case(self.game,case,at,ticks)
            if player is not None:
                self.limit = min(ticks,parent["ticks"])
                require(at<self.limit,"Choose a picture with recorded partner input remaining")
        require(not audio or self.limit<LIMIT,
                "Audio supports up to 35,999 ticks plus picture zero. For longer visits use --journey --stream-audio")
        self.case, self.first = case, at or 0
        require(moves is None or watch is None,"Use --moves only for visual play without --watch")
        self.move_limit = self.limit-self.first+1 if watch else visual_budget(
            DEFAULT_MOVES if moves is None else moves,case is not None,journey)
        self.now = self.first
        self.closed = False
        self.session = ExitStack()
        self.process = None

    def close(self):
        if self.process is not None and self.process.poll() is None:
            self.process.kill()
        self.session.close()
        self.closed = True

    def start(self):
        self.files = inventory(self.game.root)
        self.engine = digest(self.game.engine)
        temp = Path(self.session.enter_context(tempfile.TemporaryDirectory()))
        self.work = temp/"evidence"
        self.work.mkdir()
        copy_source(self.game.root,temp/"source")
        self.copy = Project(temp/"source")
        require(inventory(self.copy.root)==self.files,"Source changed during copy")
        cmd = self.session.enter_context(self.copy.command("player"))
        cmd.extend(["--out",self.work,"--ticks",str(self.limit)])
        if self.watch:
            cmd.extend(["--render","state"])
        else:
            cmd.extend(["--size",f"{WIDTH}x{HEIGHT}","--render","pbr"])
        if self.case is not None:
            spec = self.copy.cases[self.case]
            require(spec==self.game.cases[self.case],"Handoff case changed before launch")
            self.original = self.copy.local(spec["inputs"])
            cmd.extend(["--inputs",self.original,"--handoff",str(self.first)])
        if self.player is not None:
            require_binding(self.copy,self.player)
            cmd.extend(["--takeover",str(self.player)])
        if self.pause_at_exit:
            cmd.extend(["--pause","exit"])
        if self.audio:
            cmd.extend(["--audio","stream" if self.stream_audio else "on"])
        if self.keyboard or self.pad:
            cmd.extend(["--keys",self.copy.local("play.keys")])
        self.process = self.session.enter_context(subprocess.Popen(
            cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,cwd=self.copy.root,
            env=self.copy.environment()))
        self.inbox = Queue()
        def listen():
            try:
                for line in self.process.stdout:
                    self.inbox.put(line.strip())
            finally:
                self.inbox.put(None)
        Thread(target=listen,daemon=True).start()
        require(self.read_reply(REPLAY_TIMEOUT if self.first else MOVE_TIMEOUT)==f"ready {self.first}",
                "Unexpected player response")
        if self.watch:
            self.samples = self.session.enter_context((self.work/"samples.tsv").open())
            telemetry.start(self.samples)

    def read_reply(self,timeout=MOVE_TIMEOUT):
        try:
            return self.inbox.get(timeout=timeout)
        except Empty:
            raise TimeoutError("Player timeout") from None

    def send(self, line):
        self.process.stdin.write(line+"\n")
        self.process.stdin.flush()
        return self.read_reply()

    def verify(self):
        require(self.send("finish")==f"done {self.now}","Unexpected player response")
        require(self.process.wait(timeout=30)==0, "Player did not close cleanly")
        take = self.work/"take.log"
        hashes = self.work/"hashes"
        if self.journey:
            # The native player writes raw changes. Give the copy that we
            # replay, digest and publish the window's recorded duration.
            header = f"# played with Auteur: {self.now} ticks\n".encode()
            _, controls = parse_recording(header+recording_file(take),limit=JOURNEY_TICKS)
            take.write_bytes(controls)
            recording_file(take)
            # Match the window verifier's exact per-tick format before
            # investing in a replay of up to an hour.
            with hashes.open("rb") as stream:
                for _ in journey_states(stream,self.now,"recorded"):
                    pass
        rows = hashes.read_text().splitlines()
        require(len(rows)==self.now+1 and all(line.split()[0]==str(i) for i,line in enumerate(rows)),
                "Incomplete player trace")
        check = self.work.parent/"replay"
        mix = self.work.parent/"mix"
        extra = ["--soundtrack" if self.stream_audio else "--mix",mix] if self.audio else []
        if self.watch:
            trace = self.work.parent/"trace"
            extra += ["--trace",trace,"--details","full"]
        timeout = REPLAY_TIMEOUT + self.now/60 if self.journey else REPLAY_TIMEOUT
        result = self.copy.run("run",["--inputs",take,"--ticks",str(self.now),"--hashes",check,*extra],
                               capture_output=True,text=True,timeout=timeout)
        require(check.read_text().splitlines()==rows,"Player and independent replay disagree")
        require(inventory(self.game.root)==self.files==inventory(self.copy.root) and
                self.engine==digest(self.game.engine),"Source or engine changed")
        report = dict(title=self.copy.data["title"],source=fingerprint(self.files),engine=self.engine,
                      ticks=self.now,states=len(rows),
                      inputs=digest(take),hashes=digest(hashes),actions=self.actions,
                      outcome=next((line for line in reversed(result.stdout.splitlines())
                                    if line.startswith("outcome ")),None))
        if self.pause_at_exit:
            from .evidence import events
            verify_pauses(self.actions,events(result.stdout),self.first)
            report["pause_at_exit"] = True
        if self.journey:
            report["journey"] = True
        if self.case is not None:
            report["handoff"] = dict(case=self.case,picture=self.first,inputs=digest(self.original))
            if self.player is not None:
                report["handoff"]["player"] = self.player
        with destination(self.out) as temp:
            copy_source(self.work,temp)
            if self.audio:
                report["audio"] = True
                verify_audio(temp,self.actions,self.first,mix/"timeline.wav")
            if self.watch:
                report["instrumented"] = dict(watch=self.watch,sha256=digest(temp/"samples.tsv"))
                telemetry.verify(temp,report,trace)
                telemetry.review_page(temp,report)
            else:
                if self.move_limit!=DEFAULT_MOVES:
                    report["move_limit"] = self.move_limit
                validate(report)
                for step in self.actions:
                    require(digest(temp/f"tick_{step['picture']:06}.png")==step["png"],"A player picture changed")
                review_page(temp,report)
            write_json(temp/"report.json",report)
        self.close()

    def call(self, name, args):
        require(not self.closed, "Playthrough ended")
        spec = next((s["inputSchema"] for s in self.tools if s["name"]==name),None)
        require(spec is not None and isinstance(args,dict) and set(args)==set(spec["required"]),
                "Choose a listed tool with exactly the required arguments")
        for key,bounds in spec["properties"].items():
            if key in ("keys","buttons"):
                held = args[key]
                require(isinstance(held,list) and bounds["minItems"]<=len(held)<=bounds["maxItems"]
                        and all(isinstance(k,str) and k in bounds["items"]["enum"] for k in held)
                        and len(set(held))==len(held),
                        f"Choose {bounds['minItems']}–{bounds['maxItems']} distinct {key} from the listed names")
                continue
            require(type(args[key]) is int and bounds["minimum"]<=args[key]<=bounds["maximum"],
                    f"Choose an integer {key} from {bounds['minimum']} to {bounds['maximum']}")
        if name=="pad":
            pressed = set(args["buttons"])
            require(not ({"pad_left","pad_right"}<=pressed or {"pad_up","pad_down"}<=pressed),
                    "Choose one direction per D-pad axis")
        if self.case is not None or self.watch:
            require((name=="observe")==(not self.actions),"Call observe once before your first move")
        if name=="finish":
            require(self.now>self.first,"Take at least one step before finishing")
        elif name!="observe":
            require(len(self.actions)<self.move_limit, "Action budget reached. Call finish.")
            require(self.now+args["ticks"]<=self.limit, f"{self.limit-self.now} ticks left. Shorten the move or finish.")
        try:
            if name=="finish":
                self.verify()
                return [dict(type="text",text="Recording verified. Playthrough ended.")]
            if self.process is None:
                self.start()
            elapsed = None
            if name!="observe":
                n = args["ticks"]
                if name=="click":
                    x,y = args["x"]*640//WIDTH,args["y"]*360//HEIGHT
                    command = f"click {x} {y} {n}"
                elif name=="mouse":
                    mask = sum(1<<BUTTONS.index(key) for key in args["buttons"])
                    command = " ".join([f"mouse {n} {args['dx']} {args['dy']} {mask}",*args["keys"]])
                elif name=="pad":
                    command = " ".join([f"pad {n}",*(str(args[k]) for k in PAD_AXES),*args["buttons"]])
                elif name in ("tap","hold"):
                    command = f"{name} {n} "+" ".join(args["keys"])
                else:
                    command = f"wait {n}"
                response = self.send(command)
                require(response and response.startswith("picture "),"Expected a picture")
                elapsed = int(response.removeprefix("picture "))-self.now
                minimum = spec["properties"]["ticks"]["minimum"]
                require(elapsed==n or (self.pause_at_exit and minimum<=elapsed<n),
                        "Unexpected player duration")
                self.now+=elapsed
            step = dict(action=name,**args,picture=self.now)
            notice = ""
            if elapsed is not None and elapsed!=args["ticks"]:
                step["requested"],step["ticks"] = args["ticks"],elapsed
                notice = f"Stopped after {elapsed} of {step['requested']} ticks at a level change. "
                if name=="mouse":
                    # The engine truncates the signed cumulative distance toward zero.
                    def travelled(d):
                        return (-1 if d<0 else 1)*(abs(d)*elapsed//step["requested"])
                    step["travel"] = [travelled(step[k]) for k in ("dx","dy")]
                    notice += f"Mouse moved {step['travel'][0]}, {step['travel'][1]} counts. "
            self.actions.append(step)
            if self.watch:
                sample = telemetry.decode(telemetry.fields(self.samples),self.keys,self.now)
                step["sample"] = sample
                reply = [dict(type="text", text=json.dumps(dict(**sample,remaining=self.limit-self.now,
                                                                advanced=elapsed,notice=notice.strip())))]
            else:
                png = (self.work/f"tick_{self.now:06}.png").read_bytes()
                require(png.startswith(b"\x89PNG\r\n\x1a\n") and len(png)<=4*1024*1024,"Invalid picture")
                step["png"] = hashlib.sha256(png).hexdigest()
                reply = [dict(type="text",text=f"Picture {self.now}. {notice}{self.limit-self.now} ticks and "
                              f"{self.move_limit-len(self.actions)} moves remaining. Call finish when done."),
                         dict(type="image",data=b64encode(png).decode("ascii"),mimeType="image/png")]
            if self.audio and name!="observe":
                wav = self.work/f"tick_{self.now:06}.wav"
                require(wav.stat().st_size<=44+601*BLOCK*4,"Player audio exceeds one move")
                payload = wav.read_bytes()
                step["wav"] = hashlib.sha256(payload).hexdigest()
                reply.append(dict(type="audio",data=b64encode(payload).decode("ascii"),mimeType="audio/wav"))
            return reply
        except Exception as exc:
            self.close()
            # Diagnostics belong to the launcher. Keep internal state and paths
            # out of the participant's view even if the native game fails.
            import sys
            print(f"player: {exc}",file=sys.stderr)
            raise ValueError("Playthrough stopped. The recording could not be verified.") from None


def check_partners(work,player,ticks):
    """Compare every other seat's raw controls, before gameplay filters."""
    from .evidence import frames
    def partners(row):
        return {key:v for key,v in actions(row["raw"]).items() if not key.startswith(f"{player}:")}
    with (work/"parent").open() as old, (work/"trace").open() as new:
        observed = frames(new,{})
        count = 0
        for row in frames(old,{}):
            require(partners(row)==partners(next(observed)),f"Recorded partner changed at picture {row['tick']}")
            count+=1
        require(count==ticks+1,"Incomplete partner replay")


def import_playtest(game, recording, out, case, expect, after=0):
    """Turn a verified participant run into a new case on an independent project."""
    from . import evidence
    from .index import lines
    from .project import name, read, save
    name(case)
    name(expect)
    require(case not in game.cases,"Choose a new case name")
    require(not out.resolve().is_relative_to(game.root) and not out.resolve().is_relative_to(recording.resolve()),
            "Export outside the project and recording")
    files = inventory(game.root)
    engine = digest(game.engine)
    metadata = read(recording/"report.json")
    require(metadata["source"]==fingerprint(files) and metadata["engine"]==engine,
            "Recording belongs to another project revision or engine")
    require("instrumented" not in metadata or not {"move_limit","journey"}.intersection(metadata),
            "Unexpected visual budget in an instrumented recording")
    ticks = metadata["ticks"]
    if metadata.get("journey") and type(ticks) is int and ticks>LIMIT:
        raise ValueError("This playthrough exceeds 36,000 ticks. Use verify-journey or journey-reel with take.log and hashes.")
    require(type(ticks) is int and ticks>0 and 0<=after<=600 and ticks+after<=LIMIT,
            "Use 0–600 additional ticks within a 36,000-tick recording")
    require(not metadata.get("audio") or ticks+after<LIMIT,"Audio replay exceeds 36,000 pictures")
    take = recording/"take.log"
    hashes = recording/"hashes"
    require(digest(take)==metadata["inputs"] and digest(hashes)==metadata["hashes"],
            "Recording inputs or hashes changed")
    with destination(out) as dest, tempfile.TemporaryDirectory() as work:
        copy_source(game.root,dest)
        require(inventory(dest)==files,"Source changed while copying")
        relative = f"takes/{case}.log"
        target = dest/relative
        target.parent.mkdir(exist_ok=True)
        with target.open("xb") as f:
            f.write(take.read_bytes())
        require(digest(target)==metadata["inputs"],"Recording changed while copying")
        # A matching prefix cannot verify actions scheduled after finish.
        require(all(0<=int(fields[0])<ticks for _,fields in lines(target)),
                "Recording contains inputs outside the observed ticks")
        data = read(dest/"auteur.json")
        player = None
        spec = dict(inputs=relative,ticks=ticks+after,expect=expect)
        if "handoff" in metadata:
            handoff = metadata["handoff"]
            require(isinstance(handoff,dict),"Invalid handoff")
            at = handoff.get("picture")
            source = Project(dest)
            parent = handoff_case(source,handoff.get("case"),at,ticks)
            inputs = source.local(parent["inputs"])
            require(handoff.get("inputs")==digest(inputs),"The original handoff inputs changed")
            prefix = Path(work)/"prefix"
            extra = []
            if "player" in handoff:
                player = handoff["player"]
                require(type(player) is int and 1<=player<=4 and ticks<=parent["ticks"],
                        "Invalid recorded partner interval or seat")
                require_binding(source,player)
                extra = ["--trace",Path(work)/"parent"]
            end = ticks if player is not None else at
            source.run("run",["--inputs",inputs,"--ticks",str(end),"--hashes",prefix,*extra],
                       capture_output=True,text=True,timeout=REPLAY_TIMEOUT)
            before = prefix.read_text().splitlines()
            require(len(before)==end+1 and hashes.read_text().splitlines()[:at+1]==before[:at+1],
                    "The imported take diverges before the handoff")
            # Preserve game-defined result names, without requiring the previous
            # player's score, events or destination.
            if "outcomes" in parent:
                spec["outcomes"] = parent["outcomes"]
        instrumented = "instrumented" in metadata
        if not instrumented:
            attach(dest,case,spec,recording,metadata)
        data["cases"][case] = spec
        write_json(dest/"auteur.json",data)
        candidate = Project(dest)
        mix = Path(work)/"mix" if metadata.get("audio") else None
        result,states,_ = evidence.replay(candidate,case,Path(work),mix=mix,details=instrumented)
        if instrumented:
            telemetry.verify(recording,metadata,Path(work)/"trace")
        if metadata.get("pause_at_exit"):
            verify_pauses(metadata["actions"],result["events"],metadata.get("handoff",{}).get("picture",0))
        if mix is not None:
            verify_audio(recording,metadata["actions"],metadata.get("handoff",{}).get("picture",0),
                         mix/"timeline.wav",after)
        if player is not None:
            check_partners(Path(work),player,ticks)
        original = hashes.read_text().splitlines()
        require(len(original)==ticks+1 and all(line==f"{i} {states[i]}" for i,line in enumerate(original)),
                "Recording failed to reproduce every observed state")
        require(inventory(game.root)==files and digest(game.engine)==engine and
                digest(hashes)==metadata["hashes"] and digest(take)==metadata["inputs"] and
                read(recording/"report.json")==metadata, "Recording, source or engine changed")
        save(candidate,"base")
        report = dict(case=case,source=metadata["source"],engine=engine,observed_states=len(original),
                      additional_ticks=after,inputs=metadata["inputs"],hashes=metadata["hashes"],
                      expect=expect,result=result,passed=result["passed"])
        if "handoff" in metadata:
            report["handoff"] = metadata["handoff"]
        if "journey" in metadata:
            report["journey"] = metadata["journey"]
        if instrumented:
            report["instrumented"] = metadata["instrumented"]
        elif "move_limit" in metadata:
            report["move_limit"] = metadata["move_limit"]
        write_json(dest/".auteur/playtest.json",report)
    return dict(report,project=str(out.absolute()))
