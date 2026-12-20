"""The same project operations are available locally and over stdio."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from . import evidence, overlay, scene, toolkit, tuning
from .alignment import align
from .alternatives import alternatives
from .assets import audit
from .art_direction import art_direction
from .checkpoint import checkpoint
from .challenge import challenge, substitute
from .splice import splice
from .delivery import build, verify
from .release import release
from .emitters import emitters
from .index import Index
from .layout import inspect_layout, layout
from .gestures import annotate, calibrate, gestures
from .review import read_notes, review
from .retime import retime
from .probe import probe
from .collisions import collisions
from .raycast import raycast
from .framing import framing, journey_framing
from .reaction import react
from .replay_diff import replay_diff
from .rehearse import SCHEMA, rehearse
from .sweep import sweep
from .visits import visits
from .source import MAX_CONTEXT, MAX_SOURCE_LINES, MIN_CONTEXT, source
from .requests import requests
from .soundcheck import soundcheck
from .screens import screens
from .trace import trace
from .motion import motion
from .observations import DEFAULT_MOVES, JOURNEY_MOVES, MAX_MOVES
from .sightline import sightline
from .spatial import moment
from .story import branches
from .recording import window_files
from .takeover import record_args, takeover
from .trials import batch, experiment, qualify
from .project import (Project, copy_source, create, destination, name, read, require,
                      archive_engine, save, version, versions, write_json)
from .templates import TEMPLATES, extension


def error(e):
    if context := getattr(e,"verification_context",None):
        if isinstance(e,OSError):
            return f"{context}\n{e}"
        reason = (f"exit status {e.returncode}" if isinstance(e,subprocess.CalledProcessError)
                  else f"timed out after {e.timeout} seconds")
        # TimeoutExpired can carry raw bytes even with text=True.
        stderr = e.stderr.decode(errors="replace") if isinstance(e.stderr,bytes) else e.stderr
        return f"{context}, {reason}" + ("\n"+stderr if stderr else "")
    if isinstance(e, subprocess.CalledProcessError):
        return e.stderr or f"Engine exited with status {e.returncode}"
    if isinstance(e, KeyError):
        return f"Missing or unknown field, case or stage: {e}"
    return str(e)


# Required fields are positional unless listed as flags. Optional fields are
# always flags. The same names, types and validation apply to both transports.
TOOLS = {
    "doctor": ("Identify the selected engine, check it against the checkout and report rule tool issues.", (), ()),
    "inspect": ("List stages, extensions, files and replay cases. Use view=brief for a compact route list "
                "with zero-based start and limit, or case alone for one recording and its requirements.",
                (), ("view","start","limit","case")),
    "tools": ("List game-specific checks and map overlays with their replay costs.", (), ()),
    "overlay": ("Inspect an extension map from tools at a global picture. Compare the same inputs to a saved version.",
                ("key",), ("case","at","baseline")),
    "parameters": ("List game-defined balance panels, settings, cases and replay costs.", (), ()),
    "tune": ("Replay the game at each declared setting on independent copies.", ("key",), ("jobs",)),
    "timeline": ("Inspect cue and shot times declared by one stage.", (), ("stage",)),
    "alternatives": ("Rehearse combinations of replies with a common destination at comma-separated answer numbers.",
                     ("case","answers"),("jobs",)),
    "branches": ("Measure accepted dialogue replies across cases. Unseen choices first.",
                 (), ("cases","stage","limit","minimum")),
    "retime": ("Rehearse shifting a recording after a level exit that moved since a baseline.",
               ("baseline","case","at"), ()),
    "checkpoint": ("Test an earlier save against this revision and compare a fresh replay at a checkpoint or exit.",
                   ("baseline","case","at"), ()),
    "visits": ("Summarize each level visit and retry, with picture ranges, initial camera motion, comma-separated values and optional "
               "contact samples between body and contact IDs.", ("case",),
               ("baseline","stage","values","body","contact","limit")),
    "motion": ("Measure a recorded body's path, screen framing, axis excursions and optional contact samples.",
               ("case","body","start","end"), ("baseline","contact")),
    "emitters": ("Compare positional cue origins against a dynamic body on each rule decision tick.",
                 ("case","body","sounds"), ("tolerance_mm","stage","baseline","limit")),
    "layout": ("Find controls by ID or caption and inspect overlap and clipping. Use at or start/end pictures, "
               "x,y on a 960×540 screenshot or body ID to follow its projected center, issue clipped or overlap.",
               ("case",), ("at","start","end","x","y","body","query","issue","limit","baseline")),
    "sightline": ("Check the camera ray to a body center against recorded collider poses in a 16:9 shot.",
                  ("case","body","at"), ("radius",)),
    "moment": ("Inspect measured poses including moved static props, projected centers, contacts and camera. Use query for an exact body ID.",
               ("case","at"), ("query","limit")),
    "scene": ("Inspect explicit body and camera positions and director locks in a stage.",
              (), ("stage","query","limit")),
    "assets": ("List media and recipe metadata or diff referenced files against a saved version.",
               (), ("query","baseline","limit")),
    "find": ("Search symbols, assets, dialogue and TypeScript strings. Try a fixed phrase from a screen without counters. Literal sites indicate possible sources.", ("query",), ("limit",)),
    "screens": ("Render 1–6 native game pictures in one replay. Use distinct picture numbers like 0,326,645. "
                "Returns metadata and PNGs in increasing order, 960×540 unless size names another WIDTHxHEIGHT. "
                "Picture N follows input N−1. "
                "Check next_input_edits for commands after the picture. For text only use trace. "
                "Optional edge left, right or both measures narrow vertical strips for review. "
                "With baseline the saved revision is drawn instead of the working files. Read drawn in the reply.",
                ("case","pictures"), ("baseline","edge","size")),
    "soundcheck": ("Measure the film mix over 1–600 pictures inclusive. Name a sound to compare with it "
                   "muted. Optionally request a WAV audio block with track full or without (1–300 pictures).",
                   ("case","start","end"), ("sound","baseline","track")),
    "requests": ("Which rules actually issued commands leading to a picture? Filter by command or command:target "
                 "such as sound:gong, set:score or push:4. Checks every state through the selected picture.",
                 ("case","at"), ("query","limit","baseline")),
    "source": ("Read the actual definition and direct uses of an indexed game symbol such as sound:gong, "
               "value:tide or function:survey. Use find for names. Or use an enabled TypeScript path (rules/main.ts) "
               f"or a one-based line (rules/main.ts:12). Use radius {MIN_CONTEXT}–{MAX_CONTEXT} for context. "
               "For wider excerpts, omit the line and page the file with a zero-based start and a line limit.",
               ("key",), ("baseline","radius","start","limit")),
    "dependencies": ("Follow references to and from an exact key returned by find.",
                     ("key",), ("depth","limit")),
    "align": ("Compare values at successive events between two cases or against a baseline.",
              ("case","event","values"), ("other","baseline","limit")),
    "splice": ("Borrow controls from the other recording on the same ticks, then resume the original. "
               "Start and end are inclusive input ticks. Default to the entire shared interval. "
               "Use player 1–4 as a string to replace just one seat or all for everyone. "
               "Compare the complete synthetic run against the original. No timing adjustment.",
               ("case","other"), ("start","end","player")),
    "substitute": ("Compare a recording with one complete digital press changed to another action for the same player. "
                   "Use PLAYER:ACTION for control and replacement, and an input tick inside the press for at.",
                   ("case","control","replacement","at"), ()),
    "challenge": ("Try one isolated press substitution at a time on two revisions. Supply baseline or a rehearse proposal. "
                  "Provide 2–8 comma-separated PLAYER:ACTION alternatives for one player. "
                  "Use an inclusive input range and a budget of 1–32 substitutions.",
                  ("case","control"), ("baseline","proposal","start","end","budget","jobs")),
    "replay-diff": ("Find the first changed input in two recordings on the same game clock. "
                    "Verify common history, locate earlier sound cues and compare results. Optionally compare 1–8 comma-separated "
                    "values around that decision. Defaults to 120 ticks before and 330 after, up to 900 total.",
                    ("case","other"), ("values","before","after")),
    "react": ("Vary reaction time after a replay cue. Use panel:ID, control:NAME, sound:NAME, "
              "subtitle:TEXT or value:NAME=NUMBER. Hold the selected seats' last inputs for "
              "each delay from start (default 0) to end, then replace those seats with only "
              "the named PLAYER:ACTION controls for duration ticks. A zero value releases them. "
              "Check expect NAME=NUMBER at the end of each hold. Compare up to 32 delays "
              "with continuing to hold the pre-cue inputs. Original case checks stay separate.",
              ("case","control","cue","expect","duration","end"), ("start","step","value","occurrence","jobs")),
    "sweep": ("Try up to 32 settings for 1–8 comma-separated PLAYER:ACTION controls. "
              "Use end to vary the start tick. Or use through_duration to vary the hold length "
              "from duration (default 1) at a fixed start. Step and matches use the varied quantity. "
              "Both ranges are inclusive. Optionally add a second value and duration or require a minimum score. "
              "Use history with one value name to see its last eight changes per trial. "
              "Large MCP replies default to brief trial verdicts. Use view=full for measurements and digests.",
              ("case","control","start"), ("end","step","duration","through_duration","value","then_value","then_duration","goal","min_score","jobs","history","view")),
    "art": ("Measure up to six views in a project's art-direction.json or another brief. "
            "Check visible area, blockers, texture scale, repeated models, placement and contrast. "
            "Findings identify authored IDs and source lines. Use view=full for all evidence.",
            ("case",), ("brief","baseline","view")),
    "framing": ("Check the 16:9 camera against rigid and deforming meshes at every recorded tick. Target look "
                "or body:ID@x,y,z. Supply up to five more space-separated targets with also. Each must "
                "pass the limits independently. Select mesh IDs LOW:HIGH with only. Skip frames where "
                "a named value is nonzero with when_zero. Default reach 5000 mm and margin 240 mm. "
                "Fails on any blocked centre or out-of-frame target by default. Use min_clear_rays to require "
                "1–15 unblocked, on-screen samples per target in every view. Optionally limit camera "
                "travel per tick in mm, absolute pitch from horizontal or turn per tick in degrees. "
                "Supply lens_height in pixels to report the target's nominal blur radius, or "
                "max_blur_px to require a maximum radius (at 1080 pixels tall unless specified).",
                ("case",), ("target","also","only","when_zero","reach_mm","margin_mm","start","end","max_blocked",
                            "max_outside","min_clear_rays","max_step_mm","max_pitch_deg","max_turn_deg","lens_height","max_blur_px","baseline")),
    "raycast": ("Measure the first solid along a segment on a verified replay picture. Endpoints are "
                "camera, look, x,y,z in world metres, body:ID or body:ID@x,y,z for a local offset. "
                "Ignore a comma-separated list of IDs, including the origin body when needed.",
                ("case","at","origin","target"), ("ignore","baseline")),
    "collisions": ("Test the first physics limit breach by disabling nearby static colliders one at a time "
                   "on copies. Choose a configured metric or default to the earliest breach. Budget 1–8. "
                   "Proximity ranks hypotheses. Compare the first changed state and the full trial verdict.",
                   ("case",), ("baseline","metric","budget")),
    "probe": ("Find brief releases, then replay each held action separately on a copy.",
              ("case",), ("baseline","control","max_gap","budget","start","end")),
    "rehearse": ("Test 1–8 unique literal replacements in enabled TypeScript or dialogue .strings on a copy. "
                 "Use the current source digest from source. Cases are comma-separated patterns, checks are optional "
                 "extension check names like tides.warning,tides.shortcut. Use history with one value name to see "
                 "its changes on each route before and after the proposal. Presentation numbers are first changed "
                 "pictures. Check first_sound_change even if the state and outcome are stable. "
                 "Use view=brief to summarize identical passing requirements or full for every measurement. "
                 "Large MCP replies automatically use brief when it saves space.",
                 ("proposal",), ("cases","checks","jobs","history","view")),
    "batch": ("Run up to 64 recorded cases. Select comma-separated patterns, optionally compare a baseline.",
              (), ("cases","baseline","jobs")),
    "trace": ("Find pictures by event such as sound:NAME, value:NAME, input:ACTION or contact:ID:ID (contact starts and ends). "
              "Use event=sound and limit=0 alone with a picture range for a compact cue index. "
              "Use values to select game fields. A rule cue at picture N follows rule tick N-1. "
              "Use physics:spin, physics:speed or physics:anchor_error to find when a case limit is exceeded. "
              "Use event=input with start and end pictures for all raw changes. raw_state shows presses, "
              "releases, value changes and hold start ticks. On imported playtests observation locates each picture relative to the player’s requests. Use visits for duration. Trace omits static poses. Use moment for a static prop.",
              ("case",), ("baseline","event","at","radius","values","body","limit","start","end")),
    "check": ("Play one case headlessly and return its outcome, events and measurements. Optional case physics limits report the first failing tick and worst body or joint.", ("case",), ()),
    "compare": ("Replay a saved version and current sources on the same take.",
                ("baseline","case"), ()),
}
NUMBERS = {"before","after","through_duration","min_score","then_value","then_duration","x","y","tolerance_mm","contact","minimum","step","duration","value","depth","limit","at","radius","body","start","end","jobs","max_gap","budget","occurrence"}
NUMBERS.update(("reach_mm","margin_mm","max_blocked","max_outside","min_clear_rays","max_step_mm","max_pitch_deg","max_turn_deg"))
NUMBERS.update(("lens_height","max_blur_px"))
HELP = {
    ("screens","pictures"): "1–6 distinct picture numbers separated by commas, drawn in increasing order",
    ("screens","baseline"): "Draw the revision saved under this label instead of the working files. "
                            "The reply states which was drawn.",
    ("screens","edge"): "Measure narrow strips at the left, right or both edges of 960x540 pictures",
    ("screens","size"): "Picture size as WIDTHxHEIGHT, at most 3840x2160 pixels (default 960x540)",
}


def schema(action):
    desc, required, optional = TOOLS[action]
    props = {k:dict(type="integer" if k in NUMBERS else "string") for k in required+optional}
    if "proposal" in props:
        props["proposal"] = SCHEMA
    if action=="splice":
        props["player"].update(enum=["all","1","2","3","4"])
    if action in ("rehearse","sweep","art"):
        props["view"].update(enum=["brief","full"])
    for key in props:
        if (action,key) in HELP:
            props[key].update(description=HELP[action,key])
    if action=="source":
        props["key"].update(description="Indexed symbol, enabled TypeScript path or path:line (one-based).",
                            examples=["function:survey","rules/main.ts","rules/main.ts:12"])
        props["radius"].update(minimum=MIN_CONTEXT,maximum=MAX_CONTEXT,
                               description="Context lines on each side. Defaults to 0 for a path and 2 for a symbol.")
        props["start"].update(minimum=0,description="Zero-based result offset. Use next to continue.")
        props["limit"].update(minimum=1,maximum=MAX_SOURCE_LINES,description="Result lines per page.")
    return dict(name=action, description=desc, inputSchema=dict(type="object",
                properties=props, required=required, additionalProperties=False))


def operate(path, action, **args):
    require(action in TOOLS, f"Unknown tool {action}")
    _, required, optional = TOOLS[action]
    require(isinstance(args,dict) and set(required) <= args.keys() <= set(required+optional)
            and all(type(v) is (dict if k=="proposal" else int if k in NUMBERS else str) for k,v in args.items()),
            "Invalid arguments for "+action)
    if action == "doctor":
        from .doctor import doctor
        return doctor(Path(path))
    project = Project(path)
    if action == "inspect":
        return project.describe(**args)
    if action == "tools":
        return {"tools":toolkit.catalog(project),"overlays":overlay.catalog(project)}
    if action == "overlay":
        return overlay.overlay(project,**args)
    if action == "parameters":
        return {"parameters":tuning.parameters(project)}
    if action == "tune":
        return tuning.tune(project,**args)
    if action == "timeline":
        return scene.timeline(project,**args)
    if action == "alternatives":
        return alternatives(project,**args)
    if action == "branches":
        return branches(project,**args)
    if action == "layout":
        return layout(project,**args)
    if action == "sightline":
        return sightline(project,**args)
    if action == "moment":
        return moment(project,**args)
    if action == "scene":
        return scene.scene(project,**args)
    if action == "assets":
        return audit(project,**args)
    if action == "find":
        return Index(project).find(**args)
    if action == "requests":
        return requests(project,**args)
    if action == "source":
        return source(project,**args)
    if action == "dependencies":
        return Index(project).dependencies(**args)
    if action == "rehearse":
        return rehearse(project,**args)
    if action == "batch":
        return batch(project,**args)
    require(args["case"] in project.cases, f"Choose a case from {list(project.cases)}")
    if action == "splice":
        return splice(project,**args)
    if action == "substitute":
        return substitute(project,**args)
    if action == "challenge":
        return challenge(project,**args)
    if action == "screens":
        return screens(project,**args)
    if action == "soundcheck":
        return soundcheck(project,**args)
    if action == "retime":
        return retime(project,**args)
    if action == "checkpoint":
        return checkpoint(project,**args)
    if action == "emitters":
        return emitters(project,**args)
    if action == "visits":
        return visits(project,**args)
    if action == "motion":
        return motion(project,**args)
    if action == "align":
        return align(project,**args)
    if action == "react":
        return react(project,**args)
    if action == "replay-diff":
        return replay_diff(project,**args)
    if action == "sweep":
        return sweep(project,**args)
    if action == "collisions":
        return collisions(project,**args)
    if action == "raycast":
        return raycast(project,**args)
    if action == "framing":
        return framing(project,**args)
    if action == "art":
        return art_direction(project,**args)
    if action == "probe":
        return probe(project,**args)
    if action == "trace":
        return trace(project,**args)
    if action == "check":
        return evidence.check(project,args["case"])
    if action == "compare":
        return evidence.compare(project,args["baseline"],args["case"])
    raise ValueError(f"Unknown action {action}")


def project_call(path,action,args):
    if action.startswith("map."):
        require(isinstance(args,dict) and set(args)<={"case","at","baseline"},
                "Expected an optional case, picture and baseline")
        data = operate(path,"overlay",key=action[4:],**args)
    elif action.startswith("game."):
        require(isinstance(args,dict) and set(args)<={"case"} and
                all(isinstance(v,str) for v in args.values()),"Expected an optional case name")
        data = toolkit.run_tool(Project(path),action[5:],**args)
    else:
        data = operate(path,action,**args)
    audio = data.pop("audio",None) if action=="soundcheck" else None
    images = data.pop("images") if action=="screens" else []
    if action=="art":
        from .art_direction import summary
        from .rehearsal_view import mcp_text
        return [dict(type="text",text=mcp_text(data,args.get("view"),summary))]
    if action in ("rehearse","sweep"):
        from .rehearsal_view import brief_report, mcp_text
        from .sweep import brief_trials
        compact = brief_trials if action=="sweep" else brief_report
        return [dict(type="text",text=mcp_text(data,args.get("view"),compact))]
    return [dict(type="text",text=json.dumps(data))]+images+([audio] if audio else [])


def serve(path, participant=None, *, note=None):
    server = "auteur-player" if participant else "auteur-project"
    for line in sys.stdin:
        ident = None
        try:
            req = json.loads(line)
            if "id" not in req:
                continue
            ident, method = req["id"], req["method"]
            params = req.get("params",{})
            if method == "initialize":
                v = params.get("protocolVersion")
                result = {"protocolVersion": v if v in ("2024-11-05","2025-03-26","2025-06-18","2025-11-25") else "2025-06-18",
                          "capabilities":{"tools":{}}, "serverInfo":{"name":server,"version":"0.1.0"}}
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                if participant:
                    result = {"tools":participant.tools}
                else:
                    project = Project(path)
                    result = {"tools":[schema(action) for action in TOOLS]+
                              list(toolkit.exposed(project))+list(overlay.exposed(project))}
                    if note is not None:
                        from .director_note import TOOL
                        result["tools"].append(TOOL)
            elif method == "tools/call":
                try:
                    action, args = params["name"], params.get("arguments",{})
                    if participant:
                        content=participant.call(action,args)
                    elif action=="director_note" and note is not None:
                        content=note.call(path,args)
                    else:
                        content=project_call(path,action,args)
                    result = {"content":content}
                except Exception as e:
                    result = {"isError":True, "content":[{"type":"text","text":error(e)}]}
            else:
                print(json.dumps({"jsonrpc":"2.0","id":ident,"error":{"code":-32601,"message":"Unknown method"}}),flush=True)
                continue
            reply = {"result":result}
        except (ValueError, KeyError, TypeError, AttributeError, OSError) as e:
            reply = {"error":{"code":-32600,"message":str(e)}}
        print(json.dumps(dict(jsonrpc="2.0",id=ident,**reply)),flush=True)


def parser():
    cli = argparse.ArgumentParser(description="Auteur · create, play and revise a local game")
    commands = cli.add_subparsers(dest="action",required=True)
    def command(key, help):
        sub = commands.add_parser(key, help=help)
        sub.add_argument("project", type=Path)
        return sub
    command("new","Create a self-contained editable project").add_argument("--template",choices=TEMPLATES,default="bells")
    for action, (desc, required, optional) in TOOLS.items():
        if action == "doctor":
            commands.add_parser(action, help=desc).add_argument("project", type=Path, nargs="?", default=Path.cwd())
            continue
        sub = command(action,desc)
        for key in required+optional:
            required_flag = key in {"splice":("case","other"),"substitute":("at",), "requests":("at",), "alternatives":("answers",), "moment":("at",), "checkpoint":("at",),
                                    "retime":("at",), "sightline":("at","body"),
                                    "raycast":("at","origin","target"),
                                    "emitters":("body","sounds"), "soundcheck":("start","end"),
                                    "motion":("body","start","end"),
                                    "react":("cue","expect","duration","end"),
                                    "replay-diff":("case","other"),
                                    "sweep":("start",), "align":("event","values")}.get(action,())
            flag = key in optional or key == "case" or required_flag
            sub.add_argument("--"+key.replace("_","-") if flag else key,
                             type=int if key in NUMBERS else str,help=HELP.get((action,key)),
                             **({"required":True} if required_flag else {}))
        if action=="art":
            sub.add_argument("--out",type=Path,help="Export an offline camera inspection outside the project")
        if action=="framing":
            sub.add_argument("--recording",type=Path,help="Complete native campaign recording, up to 216000 ticks")
            sub.add_argument("--hashes",type=Path,help="Required with --recording for comparison at every tick")
        if action=="rehearse":
            sub.add_argument("--out",type=Path,help="Keep a separate editable project and its base snapshot")
        if action=="layout":
            sub.add_argument("--out",type=Path,help="Inspect one picture with linked controls and rules in a local page")
        if action=="screens":
            sub.add_argument("--out",type=Path,help="Export PNGs and a verified report instead of inline images")
        if action=="assets":
            sub.add_argument("--against",type=Path,help="Check global sound IDs against another local project")
        if action=="soundcheck":
            sub.add_argument("--out",type=Path,help="Export WAV, measurements and an offline listening page")
        if action=="overlay":
            sub.add_argument("--out",type=Path,help="Export a local interactive map outside the game")
        if action in ("substitute","splice"):
            sub.add_argument("--out",type=Path,help="Keep both cases in a new editable project")
        if action=="challenge":
            sub.add_argument("--keep",type=int,help="Keep a numbered trial in a paired editable game under --out")
        if action in ("react","sweep","alternatives","retime","challenge"):
            sub.add_argument("--out",type=Path,help="Keep logs and report in a new directory outside the game")
        if action=="react":
            sub.add_argument("--preview",action="store_true",help="Render the cue and each pair of checks in --out")
        if action=="replay-diff":
            sub.add_argument("--out",type=Path,help="Film the decision and export an offline side-by-side comparison")
    annotator = command("annotate","Mark joint positions on a local video for digital controls or an arm performance")
    annotator.add_argument("config",nargs="?",type=Path,help="Pose format 1 mappings for digital controls")
    annotator.add_argument("--case",help="Recording for digital controls")
    annotator.add_argument("--arm",action="store_true",help="Collect shoulder, elbow and wrist points without key bindings")
    annotator.add_argument("--for",dest="duration",type=int,help="Length of the arm performance in 60 Hz ticks")
    annotator.add_argument("--out",type=Path,required=True,help="New folder for an offline annotation page")
    arm = command("arm-clip","Fit side-view shoulder, elbow and wrist observations to two physical hinges")
    arm.add_argument("poses",type=Path)
    arm.add_argument("--stage",required=True)
    arm.add_argument("--joints",required=True,metavar="SHOULDER,ELBOW",help="Revolute joint IDs, in order")
    arm.add_argument("--size",required=True,help="Source video dimensions, e.g. 720x960")
    arm.add_argument("--facing",required=True,choices=["left","right"],help="Direction the actor faces in the image")
    arm.add_argument("--for",dest="duration",type=int,required=True,help="Length in 60 Hz ticks")
    arm.add_argument("--out",type=Path,help="Export the clip as a TypeScript motor helper and an angle table")
    calibration = command("calibrate","Rehearse mapped gestures and check for timeouts without replaying the game")
    calibration.add_argument("poses",type=Path)
    calibration.add_argument("--case",required=True)
    calibration.add_argument("--at",type=int,help="Start of the clip in input ticks, with --for (default 0)")
    calibration.add_argument("--for",dest="duration",type=int,
                             help="Rehearse this many input ticks. A hold may continue into a recorded suffix.")
    taps = command("taps","Use isolated sounds in a mono or stereo WAV as recorded button taps")
    taps.add_argument("audio",type=Path)
    taps.add_argument("control",help="PLAYER:ACTION per channel, left then right separated by a comma")
    taps.add_argument("--case",required=True)
    taps.add_argument("--at",type=int,default=0,help="First input tick of the clip")
    taps.add_argument("--threshold",type=int,default=40,help="Minimum peak amplitude in percent of full scale")
    taps.add_argument("--quiet",type=int,default=4,help="Ticks below half the threshold to rearm each channel")
    taps.add_argument("--preview",action="store_true",help="Check tap times without replaying the game")
    taps.add_argument("--out",type=Path,help="Keep a separate editable project with both takes")
    gesture = command("gestures","Replay a local JSON pose recording as digital controls")
    gesture.add_argument("poses",type=Path)
    gesture.add_argument("--case",required=True)
    gesture.add_argument("--player",type=int,choices=range(1,5),
                         help="Replace one seat and replay all other players' recorded inputs")
    gesture.add_argument("--at",type=int,help="Start replacing this player's input at this tick, with --for")
    gesture.add_argument("--for",dest="duration",type=int,help="Replace this many ticks, then resume the recording")
    gesture.add_argument("--out",type=Path,help="Export take, report and inspector in a new directory")
    panel = command("panel","Measure a game setting and export a local balance panel")
    panel.add_argument("key")
    panel.add_argument("out",type=Path)
    panel.add_argument("--jobs",type=int,default=2)
    dialogue = command("dialogue","Edit a local conversation with recorded reply coverage")
    dialogue.add_argument("out",type=Path)
    dialogue.add_argument("--stage")
    dialogue.add_argument("--cases",default="*")
    board = command("storyboard","Export a local timeline editor")
    board.add_argument("out",type=Path)
    board.add_argument("--stage")
    studio = command("studio","Export a local top-down or 3D editor for a level")
    studio.add_argument("out",type=Path)
    studio.add_argument("--stage")
    studio.add_argument("--view",choices=("top","3d","colliders"),help="Use colliders to omit models and textures")
    studio.add_argument("--case",help="Inspect a replay in 3D, without editing the world")
    studio.add_argument("--at",type=int,help="Initial replay picture")
    studio.add_argument("--radius",type=int,help="Up to 120 pictures each side within this level visit")
    for mode in ("apply","undo"):
        patch = command(mode,"Validate and publish a scene change" if mode=="apply" else "Reverse a scene change")
        if mode=="apply":
            patch.add_argument("file",type=Path)
        else:
            patch.add_argument("token")
        patch.add_argument("--dry-run",action="store_true")
    ship = command("release","Build, unzip and verify local native and editable archives in a new folder")
    ship.add_argument("out",type=Path)
    ship.add_argument("--size",default="1280x720")
    reopen = command("verify-source","Replay extracted source against a trusted release report with the local engine")
    reopen.add_argument("report",type=Path,help="Original report.json outside the extracted game")
    reopen.add_argument("--cases",help="Names or patterns, defaults to all cases in the report")
    for key,summary in [
        ("upgrade-save","Re-earn a real checkpoint and compare every picture with a previous version"),
        ("reearn-save","Earn a new checkpoint after edits, allowing different hashes but checking all previous values"),
    ]:
        migration = command(key,summary)
        if key=="reearn-save":
            migration.description = (summary+". Checkpoints and exits only. A successful replay can still "
                                     "differ in physics, effects or later play. Use upgrade-save for strict comparison.")
            migration.add_argument("--to-build",type=Path,help=(
                "Trusted revised game executable. Require exact replay against source and reopen its own save"))
        migration.add_argument("slot",type=Path,help="Existing progress.save to read without changing it")
        previous=migration.add_mutually_exclusive_group(required=True)
        previous.add_argument("--from-build",type=Path,help="Trusted original game executable beside its data folder")
        previous.add_argument("--baseline",help="Saved version of this editable project")
        migration.add_argument("--previous-engine",type=Path,help="Trusted old engine pinned by the baseline")
        migration.add_argument("--out",type=Path,help=(
            "Export an editable project with progress only on an exact match" if key=="upgrade-save" else
            "Create a new editable project, or with --to-build a new folder containing only the save and report"))
    package = command("verify-build","Relocate a trusted standalone game and check it against project recordings")
    package.add_argument("runner",type=Path)
    duration = command("playtime","Measure simulated time by level, visit, raw input and authored phase")
    response = command("input-check","Show what followed each raw press in a campaign replay")
    cues = command("cue-check","Find one-shot sounds triggered on successive campaign pictures")
    impact = command("impact-check","Measure moving capsule gaps on a value change or a chosen picture")
    for measurement in (duration,response,cues,impact):
        take = measurement.add_mutually_exclusive_group(required=True)
        take.add_argument("--case",help="Replay a project case")
        take.add_argument("--playtest",type=Path,help="Published player-mcp directory, including --journey")
        take.add_argument("--recording",type=Path,help="Full campaign recording, requires --hashes")
        measurement.add_argument("--hashes",type=Path,help="Original recording's state log including picture zero")
        measurement.add_argument("--start",type=int,help="First input tick to count, defaults to handoff or zero")
    response.add_argument("--button",required=True,help="Raw control name, e.g. heal")
    impact.add_argument("--body",required=True,help="Rigid body ID carrying the moving parts")
    impact.add_argument("--part",action="append",required=True,help="Named local capsule, name=x,y,z,x,y,z,r in metres. Repeat for more parts.")
    impact.add_argument("--target",required=True,help="Target frame, body:ID or three world coordinates such as x,0,z")
    impact.add_argument("--shape",default="0,0,0,0,0,0,0",help="Target capsule x,y,z,x,y,z,r, default a point at the origin")
    when = impact.add_mutually_exclusive_group(required=True)
    when.add_argument("--rise",help="A named value increasing, e.g. hits")
    when.add_argument("--fall",help="A named value decreasing, e.g. health")
    when.add_argument("--at",type=int,help="One picture to measure")
    impact.add_argument("--watch",help="Comma-separated values to include on the selected pictures")
    impact.add_argument("--radius",type=int,default=6,help="Look 0–60 pictures either side, default 6")
    impact.add_argument("--limit",type=int,default=6,help="Show 1–16 examples, default 6")
    response.add_argument("--player",type=int,default=1,help="Player number, default 1")
    response.add_argument("--expect",required=True,help="A value changing, or reaching NAME=NUMBER")
    response.add_argument("--within",type=int,required=True,help="Watch 1–3600 ticks per press, including its first picture")
    response.add_argument("--watch",help="Up to 23 additional comma-separated values for context")
    response.add_argument("--limit",type=int,default=6,help="Show 1–32 examples per group, default 6")
    cues.add_argument("--sound",help="Only count this sound name")
    cues.add_argument("--watch",help="Up to 24 comma-separated values at the first and last onset")
    cues.add_argument("--min-pictures",type=int,default=4,help="Report runs of at least 2–3600 pictures, default 4")
    cues.add_argument("--limit",type=int,default=8,help="Show 1–32 longest runs, default 8")
    duration.add_argument("--phases",help="Value and integer labels, e.g. mode:0=menu,1=play,2=forced_wait")
    duration.add_argument("--limit",type=int,default=12,help="Show the first 1–100 visits, default 12")
    journey = command("verify-journey","Replay one long recording in the project and a trusted standalone game")
    journey.add_argument("runner",type=Path,help="Trusted native executable beside its data folder")
    journey.add_argument("recording",type=Path,help="Full window recording, up to 216,000 ticks")
    journey.add_argument("--expect",required=True,help="Required result at the recorded duration")
    journey.add_argument("--hashes",type=Path,help="Also match the original window's states including tick zero")
    journey.add_argument("--jobs",type=int,choices=(1,2),default=1,help="Use 2 to run both replays together")
    edit = command("journey-reel","Film selected ranges of one campaign with its original sound")
    stills = command("journey-stills","Export selected campaign pictures as lossless PNGs in one replay")
    lights = command("relight","Compare lighting takes on the same poses in one campaign replay")
    lights.add_argument("--plan",required=True,type=Path,help="A level and up to 16 named lighting takes")
    lights.add_argument("--pictures",required=True,help="1–6 increasing ticks in this level")
    lights.add_argument("--out",required=True,type=Path,help="A new folder for the comparison page and PNGs")
    for target in (edit,stills,lights):
        take = target.add_mutually_exclusive_group(required=True)
        take.add_argument("--case",help="Campaign case in auteur.json, using its declared duration")
        take.add_argument("--recording",type=Path,help="Full window recording, up to 216,000 ticks")
        target.add_argument("--hashes",type=Path,help="Also match all original states, including unfilmed ticks")
        target.add_argument("--size",default="1280x720",help="Width x height, default 1280x720")
        modes = ("pbr","balanced","rays") if target is lights else ("pbr","balanced","judge")
        target.add_argument("--render",choices=modes,default="pbr",help="Default pbr")
    edit.add_argument("--cuts",required=True,help="Ascending inclusive picture ranges, for example 0:119,48000:48239")
    edit.add_argument("--out",required=True,type=Path,help="New directory for film, mix and replay evidence")
    stills.add_argument("--pictures",required=True,help="1–64 increasing global ticks, for example 0,207,208,48000")
    stills.add_argument("--out",required=True,type=Path,help="New directory outside the game for PNGs and report.json")
    ship.add_argument("--guide",type=Path,help="Bundle a UTF-8 Markdown player guide in the standalone ZIP")
    for target in (ship,package,reopen):
        target.add_argument("--jobs",type=int,default=1,help="Verify 1–4 campaigns concurrently, default 1")
    for target in (ship,package):
        target.add_argument("--cases",help="Campaign names or patterns, defaults to every full recording")
        saves = target.add_mutually_exclusive_group()
        target.add_argument("--resume-cases",action="append",metavar="NAMES",
                            help="With --resume or --resume-all, restart only these comma-separated campaign names")
        saves.add_argument("--resume",action="store_true",help="Continue after the first checkpoint or exit")
        saves.add_argument("--resume-all",dest="resume",action="store_const",const="all",
                           help="Restart in sequence at every checkpoint or exit before the last picture")
    native = command("qualify","Compare a trusted local engine build on copies of this game")
    native.add_argument("candidate",type=Path)
    native.add_argument("--cases",default="*")
    tool = command("tool","Run a game check from an enabled extension")
    tool.add_argument("key")
    tool.add_argument("--case")
    jump = command("jump","Verify a reel frame and optionally take control")
    jump.add_argument("reel",type=Path,help="Directory exported by reel")
    jump.add_argument("--frame",type=int,required=True,help="Zero-based frame in the player and frames.tsv")
    jump.add_argument("--context",action="store_true",help="Include controls, preceding inputs, issuing rules and sound onsets")
    jump.add_argument("--play",action="store_true",help="After verification, open the game and record new input")
    jump.add_argument("--record",type=Path,help="New recording file for --play")
    jump.add_argument("--player",choices=("1","2","3","4","all"),help="With --play, control one player or all (default)")
    jump.add_argument("--for",dest="duration",type=int,help="Limit live playback to this many ticks")
    jump.add_argument("--audio",choices=["off","on"])
    hand = command("takeover","Replay to a picture, then take control of one player or everyone")
    hand.add_argument("--case",required=True)
    hand.add_argument("--player",required=True,choices=("1","2","3","4","all"))
    hand.add_argument("--at",required=True,type=int)
    hand.add_argument("--record",type=Path)
    for window in (jump,hand):
        window.add_argument("--live-ticks",type=int,help="Return to the recorded controls after this many live ticks")
        window.add_argument("--wait-for",metavar="PLAYER:ACTION,...",
                            help="Hold the opening picture until these live actions are held together")
        window.add_argument("--hashes",type=Path,help="Also record every state from tick zero in a new file")
        window.add_argument("--capture",type=Path,help="Save logs and a verified editable project in a new folder")
    hand.add_argument("--size",default="1280x720")
    hand.add_argument("--for",dest="duration",type=int)
    hand.add_argument("--audio",choices=["off","on"])
    notes = command("notes","Verify exported review notes against recorded states")
    notes.add_argument("file",type=Path)
    notes.add_argument("--reel",type=Path,help="Verify a pinned frame against this local reel directory")
    notes.add_argument("--context",action="store_true",help="Show the preceding input, rules and controls for a reel note or up to six paired notes")
    for inspection in (jump,notes):
        inspection.add_argument("--history",metavar="VALUE",
                                help="Follow a value through the recording up to the selected picture, including omitted shots")
        inspection.add_argument("--request",metavar="OP[:TARGET]",
                                help="Include context and up to eight matching rule commands, e.g. motor:63 or set:lamps")
    notes.add_argument("--media",type=Path,help="Render a single image and audio comparison into a new folder with --against and --reel")
    notes.add_argument("--against",help="Verify a layout or reel note on a saved version and compare the current replay")
    takes = command("review-takes","Render a comparison of two recordings on the current game")
    takes.add_argument("case")
    takes.add_argument("other_case")
    takes.add_argument("out",type=Path)
    takes.add_argument("--at",required=True,type=int)
    takes.add_argument("--radius",type=int,default=60)
    takes.add_argument("--size",default="640x360")
    reply = command("reply","Cut a film of a value change from a retained recording")
    reply.add_argument("file",type=Path,help="A pinned reel note")
    reply.add_argument("out",type=Path,help="A new folder for the reply")
    reply.add_argument("--reel",type=Path,required=True,help="The film on which the question was pinned")
    reply.add_argument("--reuse",type=Path,required=True,help="Original footage with retained PNGs")
    reply.add_argument("--history",required=True,help="Name of the value to follow")
    reply.add_argument("--at",type=int,help="Source picture of a change, defaulting to the last change in the retained history")
    reply.add_argument("--radius",type=int,default=240,help="Pictures either side of the change, up to 600, ending by the pin")
    reply.add_argument("--against",help="Saved version used for both films")
    movie = command("reel","Edit a local gameplay film from a JSON list of recorded shots")
    movie.add_argument("shots",type=Path)
    movie.add_argument("out",type=Path)
    movie.add_argument("--size",default="960x540")
    movie.add_argument("--controls",action="store_true",help="Replay each case for live handoffs. Include players and suggested next keyboard actions in the film page and report.")
    movie.add_argument("--keep-frames",action="store_true",help="Retain original PNGs for future edits")
    movie.add_argument("--reuse",type=Path,help="Re-cut from a previous reel with retained PNGs")
    movie.add_argument("--dry-run",action="store_true",help="Check shot ranges and estimate duration without rendering")
    film = command("review","Render both versions around one picture, with separate soundtracks")
    film.add_argument("baseline")
    film.add_argument("out",type=Path)
    film.add_argument("--case",required=True)
    film.add_argument("--at",required=True,type=int)
    film.add_argument("--radius",type=int,default=60)
    film.add_argument("--size",default="640x360")
    command("experiment","Create an isolated project with a saved base").add_argument("out",type=Path)
    command("versions","Verify saved sources and list the engine required by each")
    command("archive-engine","Keep a verified copy of the active executable outside the project").add_argument("out",type=Path)
    command("save","Pin the source tree and engine digest").add_argument("label")
    copy = command("restore","Recover a saved version into a NEW project")
    copy.add_argument("label")
    copy.add_argument("out",type=Path)
    command("extend","Create and enable a TypeScript extension").add_argument("label")
    trial = command("import-trial","Verify one exported sweep trial as a case in a new editable project")
    trial.add_argument("recording",type=Path)
    trial.add_argument("out",type=Path)
    trial.add_argument("--case",required=True)
    trial.add_argument("--at",type=int,required=True,help="Tested start tick")
    trial.add_argument("--duration",type=int,help="Tested hold length for a duration sweep")
    trial.add_argument("--keep-checks",action="store_true",
                       help="Require a matching goal and preserve the parent case's events, tool checks and physics limits")
    window = command("import-recording","Replay a native --record log as a case in a new editable project")
    window.add_argument("recording",type=Path)
    window.add_argument("out",type=Path)
    window.add_argument("--case",required=True)
    window.add_argument("--stage",help="For a recording of one isolated level")
    window.add_argument("--expect",help="Defaults to the observed replay outcome")
    window.add_argument("--final-hash",help="Require the last state printed by the game")
    window.add_argument("--hashes",type=Path,help="Require every recorded state, starting at zero")
    take = command("import-playtest","Verify a player recording and add it as a case in a new project")
    take.add_argument("recording",type=Path)
    take.add_argument("out",type=Path)
    take.add_argument("--case",required=True)
    take.add_argument("--expect",required=True)
    take.add_argument("--after",type=int,default=0,help="Continue for 0–600 ticks with no further input changes")
    participant = command("player-mcp","Play through pictures and optional sound via MCP stdio")
    participant.add_argument("out",type=Path,help="New external folder for the verified take")
    sound = participant.add_mutually_exclusive_group()
    sound.add_argument("--audio",action="store_true",help="Include 48 kHz stereo WAV clips in movement replies")
    sound.add_argument("--stream-audio",action="store_true",
                       help="With --journey, hear moves and verify up to one hour of audio in a streaming replay")
    participant.add_argument("--pause-at-exit",action="store_true",help="Stop a move early when the game changes levels")
    participant.add_argument("--keyboard",action="store_true",help="Allow held keys using the shared play.keys table")
    participant.add_argument("--mouse",action="store_true",help="Allow relative mouse movement, buttons and keyboard chords via play.keys")
    participant.add_argument("--pad",action="store_true",help="Allow two sticks, trigger pressure and gamepad buttons via play.keys")
    participant.add_argument("--watch",help="Instrumented text test without images. List values or dynamic bodies, e.g. speed,body:2")
    participant.add_argument("--case",help="Campaign recording for a handoff, requires --at")
    participant.add_argument("--at",type=int,help="Show this picture before handing over all controls")
    participant.add_argument("--player",type=int,choices=range(1,5),
                             help="Take one keyboard seat and replay the other seats up to the case end")
    participant.add_argument("--ticks",type=int,default=3600,help="Maximum simulated ticks, normally up to 36000")
    participant.add_argument("--journey",action="store_true",
                             help=f"Record a visual campaign for verify-journey, up to 216000 ticks and {JOURNEY_MOVES} moves")
    participant.add_argument("--moves",type=int,
                             help=f"Visual replies including the handoff, normally 1–{MAX_MOVES} (default {DEFAULT_MOVES})")
    pilot = command("drive","Author a recording headlessly from a local Python policy that reads the game state")
    pilot.add_argument("--policy",type=Path,required=True,help="Python file defining policy(state), returning the controls to hold")
    pilot.add_argument("--ticks",type=int,required=True,help="Simulated ticks to record, up to 36000")
    pilot.add_argument("--out",type=Path,help="New input log, for example takes/route.log. Omit for a trial run")
    pilot.add_argument("--watch",help="Values or dynamic bodies the policy receives, e.g. speed,body:2 (default every value)")
    pilot.add_argument("--every",type=int,default=1,help="Ask the policy every 1–600 ticks (default 1)")
    pilot.add_argument("--timeout",type=float,default=5.0,help="Seconds allowed for each policy decision (default 5)")
    server=command("mcp","Expose project tools over MCP stdio")
    server.add_argument("--note",type=Path,help="Attach one exported director comment for this session")
    server.add_argument("--reel",type=Path,help="Original film directory for --note")
    server.add_argument("--against",help="Saved version used for the reel, for comparison with the current game")
    for kind in ("live","world-mcp"):
        command(kind,"Open a live engine session for one stage").add_argument("--stage")
    for key, desc in [("play","Play with a local checkpoint"),("demo","Watch a take without touching your save"),
                      ("build","Package a native standalone game"),("film","Render a take with audio")]:
        sub = command(key,desc)
        if key in ("play","demo","build","film"):
            sub.add_argument("--size",default="960x540" if key=="film" else "1280x720")
        if key in ("build","film"):
            sub.add_argument("out",type=Path)
        if key in ("play","demo"):
            sub.add_argument("--pacing",action="store_true",help="Report window update intervals when play ends")
            sub.add_argument("--render",choices=("pbr","balanced","judge"),default="pbr",
                             help="Choose full PBR, lower-cost balanced PBR or the inspection view")
            sub.add_argument("--audio",choices=("on","off"),help="Enable or mute the game window")
        if key=="play":
            sub.add_argument("--for",dest="duration",type=int,help="Close the window after this many ticks")
            sub.add_argument("--stage",help="Start with STAGE.levels and leave campaign progress alone")
            sub.add_argument("--fresh",action="store_true",help="Ignore saves for this session")
            sub.add_argument("--record",type=Path)
            sub.add_argument("--capture",type=Path,help="Save logs and a verified editable project in a new folder")
            sub.add_argument("--hashes",type=Path,help="With --record, save every state from tick zero")
        if key not in ("play","build"):
            sub.add_argument("--case")
    return cli


def execute(args):
    action, path = args.action, args.project.absolute()
    if action=="new":
        create(path,args.template)
        print(f"Created {path}\nRead {path}/PLAY.md")
        return
    if action=="versions":
        report = versions(path)
        print(json.dumps(report,indent=2))
        return 0 if report["passed"] else 1
    if action=="archive-engine":
        print(json.dumps(archive_engine(path,args.out),indent=2))
        return
    if action=="restore":
        source,_ = version(path,args.label)
        require(not args.out.resolve().is_relative_to(path.resolve()),"Choose a separate project directory")
        with destination(args.out) as tmp:
            copy_source(source.root,tmp)
        return
    if action=="player-mcp":
        from .player import Player
        participant = Player(path,args.out,args.ticks,args.keyboard,case=args.case,at=args.at,player=args.player,
                             audio=args.audio,pause_at_exit=args.pause_at_exit,watch=args.watch,
                             mouse=args.mouse,pad=args.pad,moves=args.moves,journey=args.journey,stream_audio=args.stream_audio)
        try:
            serve(path,participant)
        finally:
            participant.close()
        return
    if action=="drive":
        from .drive import drive
        print(json.dumps(drive(Project(path),args.policy,args.ticks,args.out,watch=args.watch,
                               every=args.every,timeout=args.timeout),indent=2))
        return
    if action=="mcp":
        note=None
        if any(v is not None for v in (args.note,args.reel,args.against)):
            from .director_note import DirectorNote
            note=DirectorNote(args.note,args.reel,args.against)
        serve(path,note=note)
        return
    if action in TOOLS:
        _, required, optional = TOOLS[action]
        params = {k:getattr(args,k) for k in required+optional if getattr(args,k) is not None}
        if action=="framing" and (args.recording is not None or args.hashes is not None):
            require(args.recording is not None and args.hashes is not None and "case" not in params,
                    "Use --recording and --hashes together, without --case")
            result = journey_framing(Project(path),args.recording,args.hashes,**params)
            print(json.dumps(result,indent=2))
            return 0 if result["passed"] else 1
        if "case" in required and "case" not in params:
            params["case"] = next(iter(Project(path).cases), "")
        if action=="challenge" and args.keep is not None:
            require(args.out is not None,"Use --keep with --out")
            params["keep"] = args.keep
        if action=="react" and args.preview:
            require(args.out is not None,"Use --preview with --out")
            params["preview"] = True
        if "proposal" in params:
            params["proposal"] = read(Path(params["proposal"]))
        exports = {"art":art_direction, "splice":splice, "substitute":substitute, "challenge":challenge, "layout":inspect_layout, "screens":screens, "soundcheck":soundcheck,
                   "rehearse":rehearse, "overlay":overlay.overlay, "sweep":sweep, "react":react,
                   "alternatives":alternatives, "retime":retime, "replay-diff":replay_diff}
        if action=="assets" and args.against is not None:
            from .assets import sound_pair
            require(not params,"Use --against without --query, --baseline or --limit")
            result = sound_pair(Project(path),Project(args.against))
        elif action in exports and args.out is not None:
            result = exports[action](Project(path),out=args.out,**params)
        else:
            result = operate(path,action,**params)
        print(json.dumps(result,indent=2))
        return 0 if result.get("passed",True) else 1
    game = Project(path)
    if action=="reply":
        from .reply import reply
        report=reply(game,args.file,args.out,trailer=args.reel,reuse=args.reuse,history=args.history,
                     at=args.at,radius=args.radius,against=args.against)
        print(json.dumps(report,indent=2))
        return
    if action=="reel":
        from .reel import plan, reel
        shots = read(args.shots)
        require(not (args.reuse and args.dry_run),"Use --dry-run for rendering estimates without --reuse")
        if args.controls:
            from .handoff import keyboard
            keyboard(game.local("play.keys"))
        report = plan(game,shots,args.size,keep_frames=args.keep_frames) if args.dry_run else reel(
            game,shots,args.out,args.size,keep_frames=args.keep_frames,reuse=args.reuse,controls=args.controls)
        print(json.dumps(report,indent=2))
        return
    if action=="import-trial":
        from .sweep import import_trial
        print(json.dumps(import_trial(game,args.recording,args.out,args.case,args.at,duration=args.duration,keep_checks=args.keep_checks),indent=2))
        return
    if action=="import-recording":
        from .recording import import_recording
        report = import_recording(game,args.recording,args.out,args.case,stage=args.stage,expect=args.expect,
                                  final_hash=args.final_hash,hashes=args.hashes)
        print(json.dumps(report,indent=2))
        return 0 if report["passed"] else 1
    if action=="import-playtest":
        from .player import import_playtest
        report = import_playtest(game,args.recording,args.out,args.case,args.expect,args.after)
        print(json.dumps(report,indent=2))
        return 0 if report["passed"] else 1
    if action=="annotate":
        if args.arm:
            require(args.case is None and args.config is None and args.duration is not None,
                    "Use annotate --arm --for TICKS --out FOLDER without a case or mappings")
            from .arm import annotate_arm
            print(annotate_arm(game,args.duration,args.out))
        else:
            require(args.case is not None and args.config is not None and args.duration is None,
                    "Supply mappings and --case for digital controls, or --arm with --for")
            print(annotate(game,args.case,args.config,args.out))
        return
    if action=="arm-clip":
        from .arm import clip
        print(json.dumps(clip(game,args.poses,args.stage,args.joints,args.size,args.facing,args.duration,args.out),indent=2))
        return
    if action=="calibrate":
        report = calibrate(game,args.case,args.poses,at=args.at,duration=args.duration)
        print(json.dumps(report,indent=2))
        return 0 if report["passed"] else 1
    if action=="taps":
        from .taps import taps
        report = taps(game,args.case,args.audio,args.control,args.at,args.threshold,args.quiet,args.out,args.preview)
        print(json.dumps(report,indent=2))
        return
    if action=="gestures":
        report = gestures(game,args.case,args.poses,args.out,player=args.player,
                          at=args.at,duration=args.duration)
        print(json.dumps(report,indent=2))
        return 0 if report["passed"] else 1
    if action=="dialogue":
        from .story import editor
        print(json.dumps(editor(game,args.out,args.stage,args.cases)))
        return
    if action=="panel":
        print(json.dumps(tuning.panel(game,args.key,args.out,args.jobs)))
        return
    if action in ("studio","storyboard"):
        options = dict(storyboard=True) if action=="storyboard" else dict(
            view=args.view,case=args.case,at=args.at,radius=args.radius)
        print(json.dumps(scene.studio(game,args.out,args.stage,**options)))
        return
    if action in ("apply","undo"):
        report = (scene.apply(game,read(args.file),args.dry_run) if action=="apply" else
                  scene.undo(game,args.token,args.dry_run))
        print(json.dumps(report,indent=2))
        return
    if action=="notes":
        print(json.dumps(read_notes(game,args.file,against=args.against,reel=args.reel,context=args.context,request=args.request,history=args.history,media=args.media),indent=2))
        return
    if action=="build":
        build(game,args.out,args.size)
        return
    if action in ("release","verify-build"):
        scope = ",".join(args.resume_cases) if args.resume_cases else None
        if action=="release":
            report = release(game,args.out,args.size,args.cases,args.resume,args.jobs,args.guide,resume_cases=scope)
        else:
            report = verify(game,args.runner,args.cases,args.resume,args.jobs,resume_cases=scope)
        print(json.dumps(report,indent=2))
        return 0 if report["passed"] else 1
    if action=="verify-source":
        from .release import verify_source
        report = verify_source(game,args.report,args.cases,args.jobs)
        print(json.dumps(report,indent=2))
        return 0 if report["passed"] else 1
    if action in ("upgrade-save","reearn-save"):
        options = {}
        if action=="upgrade-save":
            from .upgrade import upgrade as replay
        else:
            from .reearn import reearn as replay
            options["to_build"] = args.to_build
        report=replay(game,args.slot,runner=args.from_build,baseline=args.baseline,
                      previous_engine=args.previous_engine,out=args.out,**options)
        print(json.dumps(report,indent=2))
        return 0 if report["passed"] else 1
    if action=="relight":
        from .relight import relight
        report = relight(game,args.plan,args.pictures,args.out,case=args.case,recording=args.recording,
                         hashes=args.hashes,size=args.size,render=args.render)
        print(json.dumps(report,indent=2))
        return 0
    if action in ("journey-reel","journey-stills"):
        from .journey_reel import journey_reel, journey_stills
        export,selection = (journey_reel,args.cuts) if action=="journey-reel" else (journey_stills,args.pictures)
        report = export(game,args.recording,selection,args.out,case=args.case,hashes=args.hashes,
                        size=args.size,render=args.render)
        print(json.dumps(report,indent=2))
        return 0
    if action=="impact-check":
        from .impact_check import impact_check
        report = impact_check(game,case=args.case,playtest=args.playtest,recording=args.recording,
                              hashes=args.hashes,body=args.body,parts=args.part,target=args.target,
                              shape=args.shape,rise=args.rise,fall=args.fall,at=args.at,watch=args.watch,
                              radius=args.radius,start=args.start,limit=args.limit)
        print(json.dumps(report,indent=2,allow_nan=False))
        return 0
    if action=="cue-check":
        from .cue_check import cue_check
        report = cue_check(game,case=args.case,playtest=args.playtest,recording=args.recording,
                           hashes=args.hashes,sound=args.sound,watch=args.watch,
                           min_pictures=args.min_pictures,start=args.start,limit=args.limit)
        print(json.dumps(report,indent=2))
        return 0
    if action=="input-check":
        from .input_check import input_check
        report = input_check(game,case=args.case,playtest=args.playtest,recording=args.recording,
                             hashes=args.hashes,button=args.button,player=args.player,expect=args.expect,
                             watch=args.watch,within=args.within,start=args.start,limit=args.limit)
        print(json.dumps(report,indent=2))
        return 0
    if action=="playtime":
        from .playtime import playtime
        report = playtime(game,case=args.case,playtest=args.playtest,recording=args.recording,
                          hashes=args.hashes,phases=args.phases,start=args.start,limit=args.limit)
        print(json.dumps(report,indent=2))
        return 0
    if action=="verify-journey":
        from .journey import verify_journey
        report = verify_journey(game,args.runner,args.recording,args.expect,hashes=args.hashes,jobs=args.jobs)
        print(json.dumps(report,indent=2))
        return 0 if report["passed"] else 1
    if action=="qualify":
        report = qualify(game,args.candidate,args.cases)
        print(json.dumps(report,indent=2))
        return 0 if report["passed"] else 1
    if action=="tool":
        report = toolkit.run_tool(game,args.key,args.case)
        print(json.dumps(report,indent=2))
        return 0 if report["passed"] else 1
    if action=="jump":
        from .jump import resolve
        require(args.play==(args.record is not None or args.capture is not None) and
                (args.play or args.player is args.duration is args.audio is args.hashes is args.wait_for is args.live_ticks is None),
                "Use --play with --capture DIR or --record FILE and optional --hashes FILE")
        require(not ((args.context or args.request is not None or args.history is not None) and args.play),"--context, --request and --history are read-only. Omit --play.")
        result = resolve(game,args.reel,args.frame,context=args.context,request=args.request,history=args.history)
        if args.play:
            require(result["takeover_tick"] is not None,result.get("reason"))
            seat = "all" if args.player in (None,"all") else int(args.player)
            with window_files(game,args,result["case"]) as (log,hashes,output):
                takeover(game,result["case"],seat,result["takeover_tick"],log,result["size"],
                         args.duration,args.audio,hashes=hashes,stdout=output,wait_for=args.wait_for,live_ticks=args.live_ticks)
        else:
            print(json.dumps(result,indent=2))
    elif action=="takeover":
        seat = "all" if args.player=="all" else int(args.player)
        require(args.record or args.capture,"Choose --capture DIR or --record FILE")
        with window_files(game,args,args.case) as (log,hashes,output):
            takeover(game,args.case,seat,args.at,log,args.size,args.duration,args.audio,hashes=hashes,stdout=output,wait_for=args.wait_for,live_ticks=args.live_ticks)
    elif action=="review-takes":
        print(json.dumps(review(game,None,args.case,args.out.absolute(),args.at,args.radius,args.size,
                                other_case=args.other_case),indent=2))
    elif action=="review":
        print(json.dumps(review(game,args.baseline,args.case,args.out.absolute(),
                                args.at,args.radius,args.size),indent=2))
    elif action=="experiment":
        print(json.dumps(experiment(game,args.out)))
    elif action=="save":
        print(json.dumps(save(game,args.label)))
    elif action=="extend":
        key = name(args.label)
        require(key not in game.data["extensions"],"Already enabled")
        before = (path/"auteur.json").read_bytes()
        require(json.loads(before)==game.data,"Manifest changed. Retry.")
        extension(path,key,"New game capability",f'// {key} · API 2. Store persistent state in the world.\nrule("{key.replace("-","_")}", w => {{\n}});\n')
        game.data["extensions"][key] = 1
        config = path/"auteur.json"
        if config.read_bytes()!=before:
            raise ValueError(f"Manifest changed. {key} created but not enabled.")
        temp = path/"extensions"/key/"enable.tmp"
        write_json(temp,game.data)
        temp.replace(config)
        print(path/"extensions"/key)
    elif action in ("live","world-mcp"):
        game.run("live" if action=="live" else "mcp",["--render","pbr"],args.stage or game.first)
    else:
        renderer = args.render if action in ("play","demo") else "pbr"
        common = ["--render",renderer,"--size",args.size]
        if action in ("play","demo") and args.pacing:
            common += ["--pacing","summary"]
        if action in ("play","demo") and args.audio is not None:
            common += ["--audio",args.audio]
        if action=="film":
            out = args.out.absolute()
            require(not out.exists() and not out.resolve().is_relative_to(game.root),"Use a new folder outside the game source")
            common += ["--out",out]
        if action=="play":
            if args.duration is not None:
                require(args.duration>0,"--for needs a positive tick count")
                common += ["--for",str(args.duration)]
            if args.stage is not None:
                require(args.stage in game.worlds,"Unknown stage")
                common += ["--levels",game.local(args.stage+".levels")]
            elif not args.fresh:
                common += ["--progress",path/".auteur/progress.save"]
            with window_files(game,args) as (log,hashes,output):
                game.run("play",common+record_args(log,hashes)+["--keys","play.keys"],args.stage,stdout=output)
        else:
            spec = game.cases[args.case or next(iter(game.cases))]
            stage = spec.get("stage")
            if stage:
                common += ["--levels",game.local(stage+".levels")]
            common += ["--inputs",game.local(spec["inputs"])]
            if action=="demo":
                game.run("play",common+["--for",str(spec["ticks"])],stage)
            else:
                game.run("film",common+["--ticks",str(spec["ticks"])],stage)


def main():
    args = parser().parse_args()
    try:
        return execute(args)
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print(f"auteur: {error(e)}",file=sys.stderr)
        return 2
