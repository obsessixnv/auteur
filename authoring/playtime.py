"""Measure simulated time in a native recording, independent of picture request frequency."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from hashlib import sha256
from io import BytesIO
from itertools import pairwise
import os
from pathlib import Path
import re
import subprocess
import tempfile

from .journey import LIMIT, states
from .observations import validate
from .player import LIMIT as PLAYER_LIMIT
from .project import digest, inventory, read, require
from .recording import parse_recording, recording_file
from .trace import actions, fingerprint

HZ = 60
MAX_ROW = 4*1024*1024
UNKNOWN = "unclassified"


def definitions(phases):
    if phases is None:
        return None, {}
    field, _, pairs = phases.partition(":")
    require(re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", field) and 1 <= len(pairs.split(",")) <= 16,
            "Give one trace value and 1–16 codes, e.g. mode:0=menu,1=play")
    labels = {}
    for pair in pairs.split(","):
        code, _, label = pair.partition("=")
        require(re.fullmatch(r"0|[1-9][0-9]{0,4}", code) and int(code) <= 65535
                and int(code) not in labels and re.fullmatch(r"[a-z][a-z0-9_]{0,31}", label)
                and label != UNKNOWN, "Use distinct codes 0–65535 and short labels such as forced_wait")
        labels[int(code)] = label
    return field, labels


@contextmanager
def trace_rows(game, work, ticks, stage, fields, *, sounds=False, bodies=()):
    """Stream native observations, or spool the selected columns in a temporary directory."""
    args = ["--inputs", work/"take.log", "--ticks", str(ticks), "--hashes", work/"states"]
    if stage:
        args += ["--levels", game.local(stage+".levels")]

    def replay(path, **kwargs):
        opts = args+["--trace", path]
        def run(extra):
            game.run("run", opts+extra, stage, **kwargs,
                     stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=300+ticks/HZ)
        try:
            names = [*fields, *("body:"+key for key in bodies)]
            run(["--watch", ",".join(names) or "-"] + (["--details", "events"] if sounds else []))
        except subprocess.CalledProcessError as error:
            # Existing projects can be pinned to an earlier native engine.
            # Only retry this exact argument rejection, before a trace opens.
            unsupported = {"eng: unknown option --watch"}
            if sounds:
                unsupported.update(("eng: --watch cannot be combined with --details or --physics",
                                    "eng: unknown option --details"))
            message = (error.stderr or "").strip()
            if bodies and (message in unsupported or message.startswith("eng: --watch needs 1–24 distinct value names")):
                raise ValueError("This engine does not support body:ID in --watch") from error
            if bodies or message not in unsupported:
                raise
            run([])

    if os.name != "posix" or not Path("/dev/fd").is_dir():
        path = work/"values.tsv"
        replay(path)
        with path.open("rb") as stream:
            yield stream
        return

    def send(writer):
        with os.fdopen(writer, "wb"):
            replay(f"/dev/fd/{writer}", pass_fds=(writer,))

    with ThreadPoolExecutor(max_workers=1) as pool:
        reader, writer = os.pipe()
        job = pool.submit(send, writer)
        # Close our read end before joining the writer on early disagreement.
        with os.fdopen(reader, "rb") as stream:
            if not stream.peek(1):
                job.result()
            yield stream
        job.result()


def pictures(game, work, ticks, stage, reference, fields, *, sounds=False, bodies=()):
    """Validate all clocks and hashes, including unobserved visits and the last picture."""
    pattern = re.compile(rb"(?:^| )("+b"|".join(key.encode() for key in fields)+rb")=([^ ]+)") if fields else None
    original = states(BytesIO(reference), ticks, "recorded") if reference is not None else None
    history = sha256()
    previous = None
    count = 0
    with trace_rows(game, work, ticks, stage, fields, sounds=sounds, bodies=bodies) as stream:
        header = stream.readline(4096).rstrip(b"\r\n").split(b"\t")
        keys = (b"tick", b"hash", b"level", b"local", b"raw", b"values")
        require(all(header.count(key) == 1 for key in keys), "Expected a campaign trace")
        columns = [header.index(key) for key in keys]
        if sounds:
            require(header.count(b"sounds") == 1, "Expected sound cues in the campaign trace")
            sound_column = header.index(b"sounds")
        if bodies:
            require(header.count(b"poses") == 1, "Expected sampled poses in the campaign trace")
            pose_column = header.index(b"poses")
        while line := stream.readline(MAX_ROW+1):
            require(len(line) <= MAX_ROW and line.endswith(b"\n"), "Incomplete trace line or over 4 MiB")
            cells = line.rstrip(b"\r\n").split(b"\t")
            require(len(cells) == len(header), f"Invalid trace row at picture {count}")
            t, h, level, local, raw, values = (cells[i] for i in columns)
            level, local = level.decode(), int(local)
            require(count <= ticks and t == str(count).encode() and level in game.worlds and
                    (local == 0 or previous == (level,local-1)), f"Invalid trace sequence at picture {count}")
            if original is not None:
                require(h.decode() == next(original), f"Recording state mismatch at tick {count}")
            history.update(t+b" "+h+b"\n")
            selected = {k.decode():float(v) for k,v in pattern.findall(values)} if pattern else {}
            if bodies:
                yield count, level, local, selected, cells[pose_column].decode(), h.decode()
            elif sounds:
                yield count, level, local, selected, cells[sound_column].decode()
            else:
                yield count, level, local, selected, actions(raw.decode())
            previous = (level,local)
            count += 1
    require(count == ticks+1 and digest(work/"states") == history.hexdigest(),
            "Trace does not match the complete native state log")


def span(first, stop):
    return dict(start=first, stop=stop, ticks=stop-first)


def measure(rows, start, field, labels, limit):
    """One interval for each adjacent pair. The final picture has no duration of its own."""
    counts = Counter()
    levels, visits, phases = {}, [], {}
    raw = dict(neutral_ticks=0, nonzero_ticks=0, longest_neutral=None, longest_constant_nonzero=None)
    previous_input = previous_label = None
    missing = unmapped = 0
    for (tick, level, local, code, _), (stop, _, _, _, controls) in pairwise(rows):
        if local == 0:
            counts[level] += 1
        if tick < start:
            continue
        entry = tick == start or local == 0
        if entry:
            stage = levels.setdefault(level, dict(ticks=0, visits=0, phase_ticks=Counter()))
            stage["visits"] += 1
            visit = dict(level=level, visit=counts[level], start=tick, phase_ticks=Counter())
            if len(visits) < limit:
                visits.append(visit)
        label = labels.get(code, UNKNOWN)
        if field and label == UNKNOWN:
            missing += code is None
            unmapped += code is not None
        stage["ticks"] += 1
        stage["phase_ticks"][label] += 1
        visit["phase_ticks"][label] += 1
        visit["stop"] = stop
        if entry or previous_label != label:
            phase_start = tick
            phase = phases.setdefault(label, dict(ticks=0, neutral_ticks=0, nonzero_ticks=0, longest=None))
        phase["ticks"] += 1
        previous_label = label
        if not phase["longest"] or stop-phase_start > phase["longest"]["ticks"]:
            phase["longest"] = dict(level=level, **span(phase_start, stop))

        # Raw actions belong to the step INTO picture stop, even at a level exit.
        key = "nonzero_ticks" if controls else "neutral_ticks"
        phase[key] += 1
        raw[key] += 1
        if previous_input != controls:
            held_since = tick
        longest = "longest_constant_nonzero" if controls else "longest_neutral"
        if not raw[longest] or stop-held_since > raw[longest]["ticks"]:
            raw[longest] = span(held_since, stop)
        previous_input = controls

    require(levels, "No input intervals to measure")
    for item in [*phases.values(), *levels.values()]:
        item["seconds"] = round(item["ticks"]/HZ, 3)
    total = sum(v["visits"] for v in levels.values())
    definition = dict(value=field, labels=labels, missing_ticks=missing, unmapped_ticks=unmapped)
    return dict(hz=HZ, **span(start, stop), seconds=round((stop-start)/HZ, 3),
                timing="Simulated [start, stop). Picture N gives the level and phase before input N. "
                       "Picture N+1 gives that step's raw actions across all seats. "
                       "Neither neutral nor constant input establishes player idleness.",
                definition=definition if field else None, phases=phases, raw=raw, levels=levels,
                visits=visits, visits_omitted=total-len(visits))


def player_duration(report, stamp, raw, reference):
    """Ordinary player logs have no duration header. Check the published report before adding one."""
    require(report.is_file() and not report.is_symlink() and report.stat().st_size <= 16*1024*1024,
            "Expected a regular playtest report up to 16 MiB")
    stamp["report"] = digest(report)
    meta = read(report)
    require(isinstance(meta, dict) and meta["source"] == stamp["source"] and meta["engine"] == stamp["engine"],
            "Playtest project or engine differs")
    require(sha256(raw).hexdigest() == meta["inputs"] and sha256(reference).hexdigest() == meta["hashes"],
            "Playtest inputs or states changed")
    ticks = meta["ticks"]
    journey = meta.get("journey", False)
    instrumented = "instrumented" in meta
    require(type(journey) is bool and type(ticks) is int and 0 < ticks <= (LIMIT if journey else PLAYER_LIMIT)
            and meta["states"] == ticks+1 and not (journey and instrumented), "Invalid playtest duration")
    handoff = meta.get("handoff", {"picture":0})
    require(isinstance(handoff,dict) and type(handoff.get("picture")) is int
            and 0 <= handoff["picture"] < ticks, "Invalid handoff")
    if not instrumented:
        validate(meta)
    return dict(ticks=ticks, journey=journey, instrumented=instrumented, start=handoff["picture"])


def playtime(game, *, case=None, recording=None, hashes=None, playtest=None, phases=None, start=None, limit=12):
    require(1 <= limit <= 100, "Use a visit limit of 1–100")
    field, labels = definitions(phases)

    def analyze(rows, first):
        codes = ((t,level,local,values.get(field),buttons) for t,level,local,values,buttons in rows)
        return measure(codes, first, field, labels, limit)

    return replay_values(game, [field] if field else [], analyze, case=case, recording=recording,
                         hashes=hashes, playtest=playtest, start=start)


def replay_values(game, fields, analyze, *, case, recording, hashes, playtest, start, sounds=False, bodies=()):
    require(sum(v is not None for v in (case, recording, playtest)) == 1 and
            (recording is None) == (hashes is None),
            "Use --case, --playtest or both --recording and --hashes")
    stamp = dict(source=fingerprint(inventory(game.root)), engine=digest(game.engine))
    stage = reference = player = None
    if case is not None:
        spec = game.cases[case]
        stage, ticks = spec.get("stage"), spec["ticks"]
        recording = game.local(spec["inputs"])
        raw = inputs = recording_file(recording)
    else:
        if playtest is not None:
            recording, hashes = playtest/"take.log", playtest/"hashes"
        raw, reference = recording_file(recording), recording_file(hashes)
        header = b""
        if playtest is not None:
            player = player_duration(playtest/"report.json", stamp, raw, reference)
            if not player["journey"]:
                header = f'# played with Auteur: {player["ticks"]} ticks\n'.encode()
            if start is None:
                start = player["start"]
        ticks, inputs = parse_recording(header+raw, limit=LIMIT)
        require(not player or ticks == player["ticks"], "Playtest duration differs")
        for _ in states(BytesIO(reference), ticks, "recorded"):
            pass
        stamp["states"] = sha256(reference).hexdigest()
    start = 0 if start is None else start
    require(type(start) is int and 0 <= start < ticks, "Start at an input tick within the recording")
    stamp["recording"] = sha256(raw).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work/"take.log").write_bytes(inputs)
        with closing(pictures(game, work, ticks, stage, reference, fields, sounds=sounds, bodies=bodies)) as rows:
            data = analyze(rows, start)
            require(next(rows, None) is None, "Analysis stopped before the end of the replay")
        if bodies:
            stamp["observed_states"] = digest(work/"states")
        require((work/"take.log").read_bytes() == inputs and recording_file(recording) == raw
                and (reference is None or recording_file(hashes) == reference)
                and (playtest is None or digest(playtest/"report.json") == stamp["report"])
                and digest(game.engine) == stamp["engine"] and fingerprint(inventory(game.root)) == stamp["source"],
                "Recording, states, report, engine or project changed during replay")
    return dict(**data, stamp=stamp, case=case, player=player,
                matched_states=ticks+1 if reference is not None else 0)
