"""Vary the timing of each player's strikes independently, up to four ticks."""
from pathlib import Path
import math
import random
import subprocess
import sys

GAME = Path('scenes/echo')


def read(name, player=None):
    rows = (GAME/(name+'.log')).read_text().splitlines()
    result = []
    for row in rows:
        t, p, change = row.split()
        if player:
            assert p == '1'
        result.append((int(t), player or int(p), change))
    return result


def check(dest, name, events):
    log = dest/(name+'.log')
    log.write_text(''.join(f'{t} {p} {s}\n' for t,p,s in events))
    trace = dest/(name+'.hashes')
    run = subprocess.run(['target/debug/eng', 'run', GAME/'game.world', '--rules',
                          GAME/'rules', '--inputs', log, '--hashes', trace, '--ticks', '720'],
                         check=True, timeout=30, stdout=subprocess.PIPE, text=True)
    sounds = run.stdout.splitlines()
    assert sounds[:2] == ['sound 0 waltz music 840', 'sound 0 valley ambience 860']
    hits = [(t,p) for t,p,s in events if s == '+fire']
    assert len(sounds) == len(hits)+2, (name,hits,sounds)
    pans = []
    for (t,p), row in zip(hits,sounds[2:]):
        tag, when, pitch, at, x, y, z, gain = row.split()
        assert int(when) == t and tag == 'sound' and at == 'at'
        assert (p == 1) == (pitch in ('d', 'e', 'fs', 'g')) == (int(x) < 0)
        assert 0 < int(gain) <= 1000
        pan = abs(int(x))/math.hypot(int(x), int(y), int(z))
        pans.append(math.sqrt((1+pan)/(1-pan)))
    if pans:
        assert min(pans) > 1.35
    print(name, len(hits), trace.read_text().splitlines()[-1], round(min(pans or [0]), 3))
    return run.stdout, trace.read_bytes()


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=True, parents=True)
    duet = read('duet')
    for name,p in [('guest',2), ('host',1)]:
        assert read(name,p) == [r for r in duet if r[1] == p]
    a = check(root, 'studio', duet)
    assert a == check(root, 'repeat', duet)
    check(root, 'west_only', [r for r in duet if r[1] == 1])
    check(root, 'east_only', [r for r in duet if r[1] == 2])
    check(root, 'no_keys', [])
    for seed in range(50530,50550):
        rng = random.Random(seed)
        jitter = {}
        events = []
        for t,p,action in duet:
            if action == '+fire':
                jitter[p] = rng.randrange(-4,5)
            events.append((t+jitter[p],p,action))
        check(root, str(seed), sorted(events))
    print('All 20 independent onset variants passed, both seats and no players passed.')
