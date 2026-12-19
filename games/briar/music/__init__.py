"""Offline score and sound generation for The Sable Orchard."""

from pathlib import Path
import shutil
import subprocess
import tempfile


def bake(root: Path, *, draft: bool) -> str:
    """Install the performance, its rule helpers and return the world fragment."""
    source = Path(__file__).parent
    audio, rules = root / 'music', root / 'rules'
    audio.mkdir(parents=True, exist_ok=True)
    rules.mkdir(exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory(dir=root) as work:
        binary = Path(work) / 'perform'
        subprocess.run(['rustc', '--edition=2024', '-C', 'opt-level=3',
                        '-C', 'codegen-units=1', source / 'perform.rs', '-o', binary], check=True)
        subprocess.run([binary, work, 'draft' if draft else 'full'], check=True)
        for path in sorted(Path(work).glob('*.wav')):
            rows.append(f'sound.ilex_{path.stem} music/{path.name}\n')
            path.replace(audio / path.name)
    for field in ('score', 'air', 'strings', 'room', 'enter', 'zone'):
        rows.append(f'value.ilex_audio_{field} 0\n')
    for ts in sorted(source.glob('*.ts')):
        shutil.copy2(ts, rules / ts.name)
    return ''.join(rows)
