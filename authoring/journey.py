"""Verify a whole window recording with bounded memory and no spatial trace."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import re
import subprocess

from .delivery import event_difference, relocated_game
from .project import digest, name, require
from .recording import parse_recording, recording_file, window_status


LIMIT = 60 * 60 * 60


def states(stream, ticks, label):
    """Check all rows even if an earlier state has already diverged."""
    for tick in range(ticks+1):
        row = stream.readline(64)
        match = re.fullmatch(rb"([0-9]+) ([0-9a-f]{16})\r?\n?",row)
        require(match and match[1]==str(tick).encode(),f"Invalid {label} state at tick {tick}")
        yield match[2].decode()
    require(not stream.read(1),f"Extra {label} states after tick {ticks}")


def status(path, ticks):
    outcomes, last = [], ""
    with path.open(encoding="utf-8") as log:
        for line in log:
            if line.startswith("outcome "):
                outcomes.append(line)
                require(len(outcomes)==1,"Ambiguous journey outcome")
            if line.strip():
                last = line
    end = window_status("".join(outcomes)+last)
    require(end["ticks"]==ticks,"Incomplete journey")
    return end


def compare_states(first, other, ticks, reference):
    mismatch = None
    with first.open("rb") as left, other.open("rb") as right:
        tracks = [states(left,ticks,"source"),states(right,ticks,"package")]
        if reference is not None:
            tracks.append(states(BytesIO(reference),ticks,"recorded"))
        for tick,row in enumerate(zip(*tracks,strict=True)):
            if mismatch is None and len(set(row))!=1:
                mismatch = dict(tick=tick,source=row[0],package=row[1])
                if reference is not None:
                    mismatch["recorded"] = row[2]
    return mismatch,row[:2]


def events(log):
    for line in log:
        if line.startswith(("checkpoint ","exit ","won ","lost ","sound ","level ","outcome ")):
            yield line.rstrip("\r\n")


def verify_journey(game, runner, recording, expect, *, hashes=None, jobs=1):
    """Compare complete native histories from tick zero without touching a save."""
    name(expect)
    require(jobs in (1,2),"Use one or two jobs")
    raw = recording_file(recording)
    ticks, controls = parse_recording(raw,limit=LIMIT)
    recorded = recording_file(hashes) if hashes is not None else None
    if recorded is not None:
        # Reject a partial capture before spending minutes in the simulator.
        for _ in states(BytesIO(recorded),ticks,"recorded"):
            pass

    with relocated_game(game,runner) as (source,binary,work,proof):
        inputs = work/"journey.log"
        inputs.write_bytes(controls)
        def replay(kind):
            log,track = work/(kind+".out"),work/(kind+".states")
            opts = ["--inputs",inputs,"--hashes",track]
            with log.open("wb") as stream:
                settings = dict(stdout=stream,stderr=subprocess.PIPE,text=True,timeout=300+ticks/60)
                try:
                    if kind=="source":
                        source.run("run",["--ticks",str(ticks),*opts],**settings)
                    else:
                        subprocess.run([binary,"--verify",str(ticks),*opts],cwd=work,check=True,**settings)
                except (OSError,subprocess.CalledProcessError,subprocess.TimeoutExpired) as exc:
                    exc.verification_context = f"Journey replay, phase {kind}"
                    raise
            return track,log,status(log,ticks)

        with ThreadPoolExecutor(max_workers=jobs) as pool:
            (a,log_a,first),(b,log_b,other) = pool.map(replay,("source","package"))
        mismatch,last = compare_states(a,b,ticks,recorded)
        require(last==(first["hash"],other["hash"]),"Journey status disagrees with final states")
        with log_a.open(encoding="utf-8") as left,log_b.open(encoding="utf-8") as right:
            difference = event_difference(events(left),events(right),"journey")
        passed = mismatch is None and difference is None and first==other and first["result"]==expect
        report = dict(passed=passed,**proof,recording=sha256(raw).hexdigest(),
                      inputs=sha256(controls).hexdigest(),expect=expect,ticks=ticks,states=ticks+1,
                      states_sha256=digest(a),package_states_sha256=digest(b),
                      recorded_states_sha256=sha256(recorded).hexdigest() if recorded is not None else None,
                      source_end=first,package_end=other,first_mismatch=mismatch,event_difference=difference)
        require(inputs.read_bytes()==controls and recording_file(recording)==raw and
                (hashes is None or recording_file(hashes)==recorded),"Journey controls or state log changed")
    return report
