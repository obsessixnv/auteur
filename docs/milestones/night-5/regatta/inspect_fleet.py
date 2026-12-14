"""Identify the balloons in real pictures and quantify the distant mesh error."""
from argparse import ArgumentParser
from pathlib import Path
from subprocess import check_output

import numpy as np


def read(folder, tick):
    name = folder / f"tick_{tick:06d}.png"
    data = check_output(["ffmpeg", "-v", "error", "-threads", "1", "-i", str(name),
                         "-threads", "1", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
    return np.frombuffer(data, np.uint8).reshape((1080, 1920, 3)).astype(np.int16)


def spots(path):
    out = {}
    for line in path.read_text().splitlines():
        if line.startswith("spot "):
            tick, body, u, v = map(int, line.split()[1:])
            frame = out.setdefault(tick, {})
            assert body not in frame
            frame[body] = (u, v)
    assert sorted(out) == list(range(15, 600, 30))
    for frame in out.values():
        assert sorted(frame) == list(range(1, 157))
    return out


def inspect(root, samples):
    # Reject a crop, an unreliable second shot and missing frames.
    expected = [f"tick_{i:06d}.png" for i in range(601)]
    for take in ["take", "again", "sky", "full"]:
        assert sorted(p.name for p in (root / take).glob("tick_*.png")) == expected
    for name in expected:
        assert (root / "take" / name).read_bytes() == (root / "again" / name).read_bytes(), name
    print("601/601 PNGs identical in independent judge films")
    worst = (0., 0)
    witnesses = []
    for tick, frame in samples.items():
        sky, fleet, full = [read(root / take, tick) for take in ["sky", "take", "full"]]
        visible = np.abs(fleet - sky).max(axis=2) >= 8
        delta = np.abs(fleet - full)
        mae = delta.mean(axis=(0, 1))
        assert np.all(mae > 0) and np.all(mae < 3), (tick, mae)
        worst = max(worst, (float(max(mae)), tick))
        # Sample a 9x9 square centred in each envelope. Count only differences
        # of at least eight levels in at least one channel against the exact
        # same moving camera over the same valley without balloons.
        counts = []
        for body, (x, y) in frame.items():
            assert 4 <= x < 1916 and 4 <= y < 1076
            count = int(visible[y-4:y+5, x-4:x+5].sum())
            assert count >= 41, (tick, body, x, y, count)
            counts.append(count)
        witnesses.extend(counts)
        print(f"tick {tick:3}   {len(counts)} visible   weakest {min(counts):2}/81   "
              f"RGB MAE {mae[0]:.5f} {mae[1]:.5f} {mae[2]:.5f}   "
              f"{np.any(delta != 0, axis=2).sum():6} pixels differ from full")
    print(f"{len(samples)}/20 views   {len(witnesses)}/3120 crowns   minimum {min(witnesses)}/81"
          f"   worst channel {worst[0]:.5f} at tick {worst[1]}")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    cli.add_argument("clock", type=Path)
    args = cli.parse_args()
    inspect(args.out, spots(args.clock))
