"""Profile a recorded Auteur case in the same project environment used to play it."""
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from authoring.project import Project


if __name__=='__main__':
    project=Project(Path(sys.argv[1]).absolute())
    for size in sys.argv[2:] or ['1920x1080','2560x1440']:
        with project.command('profile','scene') as command:
            print(size,flush=True)
            subprocess.run(command+['--inputs','takes/clean.log','--ticks','750','--frames','240',
                                    '--size',size,'--render','pbr'],
                           cwd=project.root,env=project.environment(),check=True,timeout=240)
