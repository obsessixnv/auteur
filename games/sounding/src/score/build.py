"""Print the independent voices into 24 kHz PCM for Auteur. No runtime synthesis."""
from pathlib import Path
import argparse
import concurrent.futures
import os
import sys
import tempfile

# Leave BLAS parallelism to the outer pool, including on 16-core desktops.
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ.setdefault(key,'1')

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from acoustics import write
from chapel import SCORE, conduct
from weather import BEDS, bed
from foley import CUES, cue

SOUNDS=tuple(SCORE)+tuple(BEDS)+tuple(CUES)


def print_part(dest,part):
    render=conduct if part in SCORE else bed if part in BEDS else cue
    y=render(part)
    return write(dest/(part+'.wav'),y)


def print_all(target,jobs):
    if not 1<=jobs<=8:
        raise ValueError('choose one to eight render workers')
    assert len(SOUNDS)==len(set(SOUNDS))
    target.mkdir(exist_ok=True,parents=True)
    sounds=target/'sounds'
    sounds.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target,prefix='render-') as name:
        work=Path(name)
        if jobs==1:
            for part in SOUNDS:
                print(print_part(work,part),flush=True)
        else:
            with concurrent.futures.ProcessPoolExecutor(jobs) as pool:
                tasks=[pool.submit(print_part,work,part) for part in SOUNDS]
                for task in concurrent.futures.as_completed(tasks):
                    print(task.result(),flush=True)
        world=work/'audio.world'
        world.write_text(''.join(f'sound.{p} sounds/{p}.wav\n' for p in SOUNDS),encoding='utf-8')
        for part in SOUNDS:
            path=work/(part+'.wav')
            path.replace(sounds/path.name)
        world.replace(target/world.name)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('-j','--jobs',type=int,default=min(4,os.cpu_count() or 1))
    args=parser.parse_args()
    print_all(args.out,args.jobs)
