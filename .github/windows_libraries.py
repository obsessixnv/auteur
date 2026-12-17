"""Partition debug tests without skipping new Cargo integration targets."""
import json
import subprocess
import sys


# These four targets used about 28 minutes on a slow Windows runner.
# Keep the rest of the renderer with the other libraries.
LIGHTING = {"lighting", "lamps", "render", "ripples"}


def commands(packages, lane):
    package, = [p for p in packages if p["name"] == "render"]
    targets = package["targets"]
    tests = {t["name"] for t in targets if t["kind"] == ["test"] and t["test"]}
    if not LIGHTING <= tests:
        raise ValueError(f"Update the renderer partition for {sorted(LIGHTING-tests)}")
    base = ["cargo", "test", "--locked"]
    render = [*base, "-p", "render"]
    log = ["--", "--nocapture"]
    if lane == "lighting":
        selected = LIGHTING
        options = []
    elif lane == "libraries":
        yield [*base, "--workspace", "--exclude", "cli", "--exclude", "render", *log]
        yield [*render, "--doc", *log]
        # A plain cargo test also builds examples to catch compilation errors.
        yield ["cargo", "build", "--locked", "-p", "render", "--examples"]
        selected = tests-LIGHTING
        options = ["--lib"]
        for target in targets:
            if target["test"] and target["kind"] in (["bin"], ["example"], ["bench"]):
                options.extend(["--"+target["kind"][0], target["name"]])
    else:
        raise ValueError("Choose lighting or libraries")
    for name in sorted(selected):
        options.extend(["--test", name])
    yield [*render, *options, *log]


if __name__ == "__main__":
    packages = json.loads(subprocess.check_output(
        ["cargo", "metadata", "--locked", "--format-version", "1", "--no-deps"]))["packages"]
    for command in commands(packages, sys.argv[1]):
        print(" ".join(command), flush=True)
        subprocess.run(command, check=True)
