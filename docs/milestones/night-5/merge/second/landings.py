"""Run the original 680 depot landings, then 680 with the second seed range."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "round-4/critique"))
import drops


def main(root):
    root.resolve().relative_to(Path("target").resolve())
    original = drops.SEEDS
    assert original == range(99911, 99931)
    first = drops.main(root / "original")
    try:
        drops.SEEDS = range(238001, 238021)
        second = drops.main(root / "additional")
    finally:
        drops.SEEDS = original
    print("original exit", first, "additional exit", second)
    return first or second


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    sys.exit(main(Path(sys.argv[1])))
