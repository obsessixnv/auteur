"""Check both turn directions and every possible release phase with the same controller."""
from pathlib import Path
import os
import subprocess as sp
import streams

ROOT = Path(os.environ.get("STOP_RUN","target/helm-stops"))
PROBE = Path(os.environ.get("PROBE","target/debug/examples/steering"))


def event(i):
    seed = 53600+i
    path,_ = streams.files(seed,800)
    length = (1,3,7,10,16,19,23,26,29,32,34,41)[i%12]
    end = 646+i
    if i < 34:
        log = f"0 1 +forward\n{end-length} 1 -forward +back\n{end} 1 -back\n"
    else:
        log = f"0 1 +back +left\n{end-length} 1 -back +forward -left +right\n{end} 1 -forward -right\n"
    (path/"play.log").write_text(log)
    return path,end+184


def main():
    streams.ROOT = ROOT
    cases = [event(i) for i in range(68)]
    result = sp.run([PROBE], text=True, capture_output=True, check=True,
                    input="".join(f"{p} {n}\n" for p,n in cases))
    (ROOT/"stops.txt").write_text(result.stdout)
    rows = result.stdout.splitlines()
    if len(rows) != len(cases):
        raise ValueError(f"{len(rows)} results")
    errors, speeds, delays = [], [], []
    for i, (line, (p,n)) in enumerate(zip(rows, cases)):
        row = line.split()
        if int(row[0]) != i or int(row[1]) != n:
            raise ValueError(f"incomplete {p}")
        speed, delay = float(row[15]), int(row[14])
        delays.append(delay)
        speeds.append(speed)
        if any(int(row[j]) for j in (2,3,6,8)) or delay >= 120 or speed >= .15:
            errors.append((p.name, line))
    print("release probes", len(cases)-len(errors), "of", len(cases),
          "latest tick moving at 0.15 m/s or more", max(delays), "maximum settled speed", max(speeds))
    if errors:
        raise ValueError(errors)


if __name__ == "__main__":
    main()
