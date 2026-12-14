"""Check two independent runs of ../dialogue/films.sh in new directories."""
from hashlib import sha256
from pathlib import Path
import sys


def compare(first, second):
    if first.samefile(second):
        raise ValueError("use two different takes")

    def matched(path):
        a = (first / path).read_bytes()
        b = (second / path).read_bytes()
        if not a or a != b:
            raise ValueError(f"{path} empty or different")
        return a

    for suffix in [".hashes", ".tsv"]:
        baseline = matched("headless" + suffix)
        for language in ["dispatch", "cs"]:
            if matched(language + suffix) != baseline:
                raise ValueError(f"{language}{suffix} disagrees with headless")
        print(suffix, "both takes, both languages and headless", sha256(baseline).hexdigest())
    for language in ["dispatch", "cs"]:
        for name in ["film.mp4", "timeline.wav"]:
            path = Path(language) / name
            print(path, sha256(matched(path)).hexdigest())
        picture = sha256()
        for tick in range(961):
            picture.update(matched(Path(language) / f"tick_{tick:06d}.png"))
        print(language, "961/961 matching PNGs", picture.hexdigest())


if __name__ == "__main__":
    compare(Path(sys.argv[1]), Path(sys.argv[2]))
