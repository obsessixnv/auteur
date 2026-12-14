"""Use the carriage strings with the local painter. No checkout assets are replaced."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import random
import sys
import tempfile

SET = Path("scenes/look/crossing").resolve()
sys.path.insert(0,str(SET))
import coats


def sample(job):
    folder,seed=job
    root=folder/str(seed)
    root.mkdir()
    coats.paint.MODELS=root
    p=SET/"carriage.strings"
    if seed:
        # Twenty names, two-digit carriage numbers and years differing in
        # several places, to catch a name that changes only in the recipe.
        rng=random.Random(seed)
        town="".join(rng.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ",k=8))
        p=root/"variant.strings"
        p.write_text(f"railway {town}\ncar {seed%100:02d}\nyear {1900+seed%100}\n")
    for name in ("seven","lettering","sunrise"):
        coats.panel(name,p)
    maps=sorted(root.glob("*.png"))
    assert len(maps)==9
    for result in maps:
        original=(SET/"models"/result.name).read_bytes()
        assert (result.read_bytes()==original) == (seed==0),(result,seed)
    summary=[sha256(f.read_bytes()).hexdigest() for f in maps]
    print(seed,"9 maps","distinct" if seed else "identical to originals",summary[0],flush=True)
    return summary


if __name__=="__main__":
    with tempfile.TemporaryDirectory(dir="target") as path, ProcessPoolExecutor(5) as pool:
        cases=[0,*range(77031,77051)]
        results=list(pool.map(sample,[(Path(path),seed) for seed in cases]))
        for maps in zip(*results):
            assert len(set(maps))==len(cases)
        print("20/20 new names, car numbers and years. All 9 original maps match. 180 unique variants.")
