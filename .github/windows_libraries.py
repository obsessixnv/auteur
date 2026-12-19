"""Partition debug tests without skipping new Cargo integration targets."""
import json
import subprocess
import sys


# On slow software adapters opacity alone can still be running at the
# hour mark. Keep new targets with the other libraries automatically.
RENDER_LANES = {
    "lighting": {"lighting", "lamps", "ripples"},
    "camera": {"focus", "grade", "opacity", "palette", "panels", "render", "shelters"},
}


def commands(packages, lane):
    package, = [p for p in packages if p["name"] == "render"]
    targets = package["targets"]
    remaining = {t["name"] for t in targets if t["kind"] == ["test"] and t["test"]}
    for group, tests in RENDER_LANES.items():
        if not tests:
            raise ValueError(f"Empty {group} lane")
        if missing := tests - remaining:
            raise ValueError(f"Missing or repeated targets in {group} lane {sorted(missing)}")
        remaining -= tests
    base = ["cargo", "test", "--locked"]
    render = [*base, "-p", "render"]
    log = ["--", "--nocapture"]
    if lane in RENDER_LANES:
        selected = RENDER_LANES[lane]
        options = []
    elif lane == "libraries":
        yield [*base, "--workspace", "--exclude", "cli", "--exclude", "render", *log]
        yield [*render, "--doc", *log]
        # A plain cargo test also builds examples to catch compilation errors.
        yield ["cargo", "build", "--locked", "-p", "render", "--examples"]
        selected = remaining
        options = ["--lib"]
        for target in targets:
            if target["test"] and target["kind"] in (["bin"], ["example"], ["bench"]):
                options.extend(["--"+target["kind"][0], target["name"]])
    else:
        raise ValueError(f"Unknown Windows test lane {lane}")
    for name in sorted(selected):
        options.extend(["--test", name])
    yield [*render, "--no-fail-fast", *options, *log]


def run(command):
    print(" ".join(command), flush=True)
    if "--test" not in command:
        subprocess.run(command, check=True)
        return
    # Hardware is optional for local tests. A hosted graphics job must
    # actually draw, even when a missing adapter would let Cargo succeed.
    skipped = False
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as cargo:
        for line in cargo.stdout:
            sys.stdout.buffer.write(line)
            sys.stdout.buffer.flush()
            skipped |= b"SKIPPED:" in line
        if cargo.wait():
            raise subprocess.CalledProcessError(cargo.returncode, command)
    if skipped:
        raise RuntimeError("Missing rendering evidence on the Windows runner")


if __name__ == "__main__":
    packages = json.loads(subprocess.check_output(
        ["cargo", "metadata", "--locked", "--format-version", "1", "--no-deps"]))["packages"]
    for command in commands(packages, sys.argv[1]):
        run(command)
