"""Light a new copy of the gate study. Keep the source and its controls intact."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from authoring.project import ENGINE


def dusk(scene, *, lamps=True):
    """Replace the seven environment fields. The architecture owns the bulbs."""
    light = (HERE / 'dusk.fragment').read_text().splitlines()
    fields = {line.split()[0] for line in light if line.startswith("world.")}
    body = scene.splitlines()
    present = {line.partition(' ')[0] for line in body}
    if not (fields - {"world.reflections"}) <= present or 'world.irradiance' in present:
        raise ValueError("Expected the unbaked gate environment")
    if lamps and any(line.split()[0] in present for line in light if line[0].isdigit()):
        raise ValueError("The lamp IDs are already in use")
    kept = [line for line in body if line.partition(' ')[0] not in fields]
    return '\n'.join([line for line in light if lamps or line.startswith("world.")] + kept) + '\n'


def bake(folder, *, jobs=6, samples=128, bounds=("-18,-0.5,-32", "18,17,14"), grid="39,19,52"):
    """Bake only stationary gate geometry and lights, excluding the moving suits."""
    path = folder / 'scene.world'
    scene = path.read_text()
    subprocess.run([ENGINE, 'bounce', path.name, '--include', '10000:19999',
                    '--min', bounds[0], '--max', bounds[1], '--grid', grid,
                    '--samples', str(samples), '--jobs', str(jobs), '--out', 'court.irr'],
                   cwd=folder, check=True)
    path.write_text('world.irradiance court.irr 1.1\n' + scene)
    subprocess.run([ENGINE, 'bounce', path.name], cwd=folder, check=True)


def light(source, out, *, lamps=True):
    scene = dusk((source / 'scene.world').read_text(), lamps=lamps)
    out.mkdir(parents=True)
    for part in ('combat', 'gate', 'impacts', 'rules'):
        shutil.copytree(source / part, out / part)
    for part in ('play.keys', 'drill.log', 'game.levels'):
        shutil.copyfile(source / part, out / part)
    (out / 'scene.world').write_text(scene)
    bake(out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--no-spots', action='store_false', dest='lamps')
    light(**vars(parser.parse_args()))
