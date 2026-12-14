"""Check both saved atlases, then change one input at a time in a private depot."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from random import Random
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[5]
DEPOT = ROOT / "scenes/look/depot"
SCRATCH = ROOT / "target/night5-codex/r5/recipe-checks"
SEEDS = range(55101, 55121)


def copy_depot(work):
    # solids.py imports the neighbouring mesh writer, which creates a models folder.
    depot = work / "depot"
    depot.mkdir()
    for pattern in ("*.py", "*.mjs", "*.txt"):
        for path in DEPOT.glob(pattern):
            shutil.copyfile(path, depot / path.name)
    for folder in ("sources", "recipes"):
        shutil.copytree(DEPOT / folder, depot / folder)
    (work / "semi-realistic").mkdir()
    shutil.copyfile(DEPOT.parent / "semi-realistic/forms.py", work / "semi-realistic/forms.py")
    sys.path.insert(0, str(depot))
    import issue
    if issue.HERE != depot:
        raise RuntimeError("expected the private depot")
    return issue


def verify_selection(issue, folder, style, recipe):
    chosen = issue.prepare(folder, style)
    atlas = recipe.with_suffix(".png").read_bytes()
    if chosen != recipe.name or (folder / "station.png").read_bytes() != atlas:
        raise AssertionError(f"wrong atlas for {style!r}")


class ReachedCompiler(Exception):
    """The input made it past selection and source verification."""


def exercise(issue, work):
    sources = issue.HERE / "sources"
    choices = [sources / "01.recipe", sources / "02.recipe"]
    for path, name in zip(choices, ("style.txt", "alternative.txt")):
        style, = (issue.HERE / name).read_text().splitlines()
        verify_selection(issue, work / path.stem, style, path)
        digest = sha256(path.with_suffix(".png").read_bytes()).hexdigest()
        print(name, "compiled from", path.name, digest)

    original = {p: p.read_text() for p in choices}
    selector = work / "selection.txt"
    output = work / "trial"
    station = output / "models/station.png"
    refused = Counter()
    failures = []

    def attempt(text):
        # Stop just before the expensive map compiler. Check selection and the actual
        # bytes copied by issue(), even in the positive controls.
        station.unlink(missing_ok=True)
        selector.write_text(text)
        with patch.object(issue.sp, "run", side_effect=ReachedCompiler):
            try:
                issue.issue(output, selector, jobs=1)
            except ValueError:
                return "wrote rejected atlas" if station.exists() else "rejected"
            except ReachedCompiler:
                return "reached compiler"
            except (KeyError, FileNotFoundError) as ex:
                return type(ex).__name__
        return "unexpected success"

    def reject(case, text):
        result = attempt(text)
        if result == "rejected":
            refused[case] += 1
        else:
            failures.append((seed, case, result))

    # Damage a distinct digest digit on every trial, even for the same atlas.
    digits = Random(SEEDS.start).sample(range(len(sha256().hexdigest())), len(SEEDS))
    for seed, digit in zip(SEEDS, digits):
        rng = Random(seed)
        path, other = rng.sample(choices, 2)
        for p in choices:
            p.write_text(original[p])
        # Synthetic descriptions prevent a hard-coded pair of job names from passing.
        # Keep each selector, recipe and prompt in agreement for the positive control.
        base = issue.read_recipe(path)["style"]
        second = issue.read_recipe(other)["style"]
        style = base.replace(".", f" {seed}.", 1)
        record = original[path].replace(base, style)
        path.write_text(record)
        png = path.with_suffix(".png")
        data = png.read_bytes()
        result = attempt(style + rng.choice(("", "\n")))
        if result != "reached compiler" or station.read_bytes() != data:
            raise AssertionError(f"seed {seed} valid style failed ({result})")

        words = style.split()
        prefix = " ".join(words[:rng.randrange(2, len(words))])
        start = rng.randrange(1, len(words) - 3)
        fragment = " ".join(words[start:start + rng.randint(2, 4)])
        reject("unknown", style + "?")
        reject("prefix", prefix)
        reject("substring", fragment)
        reject("two styles", style + "\n" + second)
        reject("repeated line", style + "\n" + style)
        reject("extra blank line", style + "\n\n")
        reject("wrapped", " ".join(words[:start]) + "\n" + " ".join(words[start:]))
        # With one source, an empty substring would otherwise pick it by default.
        other.unlink()
        blank = "".join(rng.choice(" \t") for _ in range(seed - SEEDS.start))
        reject("blank", blank)
        other.write_text(original[other].replace(second, style))
        reject("two matching jobs", style)
        other.write_text(original[other])

        fields = issue.read_recipe(path)
        digest = fields["sha256"]
        wrong = digest[:digit] + format(int(digest[digit], 16) ^ 1, "x") + digest[digit + 1:]
        for key, value in {
            "provider": "depot", "request": "edit", "state": "requested",
            "source": other.with_suffix(".png").name, "job": str(int(other.stem)),
            "seed": str(-seed), "cost": "-1", "sha256": wrong,
            "prompt": fields["prompt"].replace(style, second),
        }.items():
            path.write_text(record.replace(f"{key} {fields[key]}\n", f"{key} {value}\n"))
            reject(key, style)

        path.write_text(record.replace(f"style {style}\n", f"style {prefix}\n"))
        reject("truncated claim", prefix)
        # Exercise every field twice as a missing and a duplicate entry.
        lines = record.splitlines()
        line = lines[(seed - SEEDS.start) % len(lines)]
        path.write_text(record + line + "\n")
        reject("repeated field", style)
        path.write_text(record.replace(line + "\n", ""))
        reject("missing field", style)
        path.write_text(record + f"checksum {wrong}\n")
        reject("extra field", style)
        path.write_text(record)

        offset = rng.randrange(len(data))
        png.write_bytes(data[:offset] + bytes([data[offset] ^ 1]) + data[offset + 1:])
        reject("image bit flip", style)
        png.unlink()
        reject("missing image", style)
        png.write_bytes(data)

    print(f"{len(SEEDS)} seeded selections matched the recipe and PNG, seeds {SEEDS.start}–{SEEDS.stop - 1}")
    for case, count in refused.items():
        print(case, f"{count}/{len(SEEDS)} rejected")
    if failures:
        for (case, reason), count in Counter((case, why) for _, case, why in failures).items():
            print(case, reason, count)
        raise AssertionError(f"{len(failures)} failures, first failure {failures[0]}")
    if not refused or any(count != len(SEEDS) for count in refused.values()):
        raise AssertionError("incomplete mutation coverage")
    print(sum(refused.values()), "invalid inputs rejected before map compilation")


if __name__ == "__main__":
    SCRATCH.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=SCRATCH) as temp:
        work = Path(temp)
        exercise(copy_depot(work), work)
