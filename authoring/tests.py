"""Run project and sample-game workflows together, without requiring a window by default."""
import argparse
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
# A display and native renderer are optional on the Linux release runner.
RENDERED = {
    "authoring.test_art_pictures",
    "authoring.test_layout_page",
    "authoring.test_media",
    "authoring.test_player",
    "authoring.test_player_audio",
    "authoring.test_screens",
}


def modules():
    for pattern in ("authoring/test_*.py", "authoring/*/test_*.py", "fixtures/*/test_*.py",
                    "starters/*/test_*.py", "games/*/test_*.py"):
        for path in sorted(ROOT.glob(pattern)):
            yield ".".join(path.relative_to(ROOT).with_suffix("").parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--all",action="store_true",help="Include native picture, movie and player tests")
    mode.add_argument("--rendered",action="store_true",help="Run just the display-dependent modules")
    args = parser.parse_args()
    names = [name for name in modules() if args.all or (name in RENDERED)==args.rendered]
    suite = unittest.defaultTestLoader.loadTestsFromNames(names)
    if not suite.countTestCases():
        parser.error("No workflow tests found")
    return not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()


if __name__=="__main__":
    raise SystemExit(main())
