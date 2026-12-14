"""Write 22 separate input streams for the camera and motor on Cima Alta."""
import argparse
from pathlib import Path
from random import Random

SEEDS = range(70201, 70223)


def inputs(seed):
    rng = Random(seed)
    # Three camera offsets in millimetres and a change of cable speed
    # in parts per thousand. The zero value means no held action.
    actions = [("dolly", 1000), ("crane", 640), ("pullback", 730), ("drive", 88)]
    hold = [f"+{key}={n}" for key,limit in actions if (n:=rng.randint(-limit,limit))]
    return "0 1 "+" ".join(hold)+"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    folder = parser.parse_args().out
    folder.mkdir(parents=True,exist_ok=True)
    records = {seed:inputs(seed) for seed in SEEDS}
    assert len(set(records.values())) == len(SEEDS)
    drives={s.partition("+drive=")[2] for s in records.values()}
    assert len(drives-{""}) >= 20
    for seed, content in records.items():
        (folder/f"{seed}.log").write_text(content)
        print(seed, content.strip())


if __name__=="__main__":
    main()
