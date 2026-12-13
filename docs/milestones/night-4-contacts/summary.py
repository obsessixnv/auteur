"""Report extrema over the original sweep or the full half-mm grid."""
from collections import defaultdict
from pathlib import Path
import re
import sys

sys.path.insert(0, "scenes/body")
import rack

HERE = Path(__file__).parent
TRIAL = HERE / "trial.txt"
FIELDS = {
    "lift m": r"\brise (\S+) m, min rise in transit",
    "clearance m": r"min rise in transit (\S+) m",
    "distance m": r"advance (\S+) m",
    "momentum residual N s": r"residual (\S+) N",
    "anchor gap m": r"anchor gap (\S+) m",
    "landing speed m/s": r"table impulse \d+ at (\S+) m/s",
    "arm clearance m": r"final clearance (\S+) m",
    "final Z": r"^2910 box \S+ \S+ (\S+)$",
    "final X": r"^2910 box (\S+) \S+ \S+$",
}
CARRIER = {
    "walk m": r"pelvis (\S+) m,",
    "support N": r"load (\S+) N",
    "half second low N": r"rolling 30 ticks ([0-9.]+)\.\.",
    "alternations": r"(\d+) alternations,",
    "airborne ticks": r"(\d+) ticks airborne",
    "retreat m": r"stepped back (\S+) m",
}
FOOT = {
    "steps": r"(\d+) steps, carried",
    "lifted m": r"carried through air (\S+) m",
    "slip m": r"contact skid (\S+) m",
}


def summarize(path, grid):
    trials = rack.read_trials(path, grid=grid)
    text = path.read_text()
    labels = list(rack.LABEL.finditer(text))
    print(path.name, len(trials), "deliveries,", len(set(trials.values())), "unique trajectories")
    extra = {"low corner m": r"lowest shoe corner (\S+) m",
             "shoe impact N s": r"peak shoe collision (\S+) N s"} if grid else {}
    for name in rack.NAMES:
        people = 1 if name == "parcel" else 2
        data = defaultdict(list)
        for i, match in enumerate(labels):
            if match[1] != name:
                continue
            end = labels[i+1].start() if i+1 < len(labels) else len(text)
            part = text[match.end():end]
            for fields, count in ((FIELDS | extra, 1), (CARRIER, people), (FOOT, 2*people)):
                for key, pattern in fields.items():
                    values = list(map(float, re.findall(pattern, part, re.M)))
                    if len(values) != count:
                        raise ValueError(f"{match[0]} expected {count} readings for {key}")
                    data[key].extend(values)
        print(name)
        for key, values in data.items():
            print(f"  {key:<22} {len(values):>4}   {min(values):.7f} .. {max(values):.7f}")


if __name__ == "__main__":
    summarize(HERE.parent/"night-4-rack"/"trial.txt", False)
    summarize(TRIAL, True)
