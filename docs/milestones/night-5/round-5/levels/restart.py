"""Cross all six save points per route in separate processes, then lose and recover."""
import argparse
import concurrent.futures
import csv
import hashlib
import os
from pathlib import Path
import subprocess as sp
import shutil

from game import GAME, continuation, sequence

ENG = Path(os.environ.get("ENG", "target/release/eng")).resolve()
DURATION = 1799


def invoke(root, name, inputs, ticks, slot=None, mode='run', extra=(), game=GAME):
    trace = root / (name+'.tsv')
    hashes = root / (name+'.hash')
    args = [ENG, mode, game/'pines.world', '--levels', game/'game.levels', '--rules',
            game/'rules', '--trace', trace]
    if inputs is not None:
        text = root / (name+'.log')
        text.write_text(inputs)
        args += ['--inputs', text]
    if slot is not None:
        args += ['--progress', slot]
    if mode == 'play':
        args += ['--for', str(ticks), '--size', '640x360', '--pad', 'off', '--audio', 'off',
                 '--record', root/(name+'.record')]
    else:
        args += ['--ticks', str(ticks), '--hashes', hashes]
    out = sp.run([*args,*extra], text=True, capture_output=True, timeout=120)
    assert out.returncode == 0, (root, name, out.stdout[-500:], out.stderr[-500:])
    rows = list(csv.DictReader(trace.read_text().splitlines(), delimiter='\t', quoting=csv.QUOTE_NONE))
    assert len(rows) == ticks + 1 and len(rows[0]) == 15
    if mode != 'play':
        assert hashes.read_text().splitlines() == [r['tick']+' '+r['hash'] for r in rows]
    assert out.stdout.rstrip().endswith('ok tick '+rows[-1]['tick']+' hash '+rows[-1]['hash'])
    return rows, out.stdout


def values(row):
    return {k:float(v) for k,v in (s.split('=') for s in row['values'].split())}


def saved(slot):
    fields = dict(line.split(' ',1) for line in slot.read_text().splitlines()[1:8])
    assert slot.read_bytes().endswith(b'progress.complete\n')
    return fields


def route(root, seed):
    root.mkdir()
    controls = sequence(seed)
    rows, result = invoke(root, 'full', controls, DURATION, root/'finish')
    events = [i for i,row in enumerate(rows) if row['event']]
    assert [(rows[t]['level'], rows[t]['event']) for t in events] == [
        ('pines', 'checkpoint stamped'), ('gorge', 'exit pines delivered gorge'),
        ('gorge', 'checkpoint stamped'), ('summit', 'exit gorge delivered summit'),
        ('summit', 'checkpoint stamped'), ('summit', 'won')], (seed, events, result)
    score = 300 + 25*int(values(rows[-1])['bells'])
    assert f'outcome won {score}\n' in result and values(rows[-1])['mail'] == 3
    for i, t in enumerate(events[1:4:2], 1):
        a,b = values(rows[t-1]),values(rows[t])
        assert rows[t]['local'] == '0' and int(rows[t-1]['local']) > 360
        assert b['mail'] == a['mail'] + 1 == i and b['bells'] == a['bells']
        assert a['stamped'] == 1 and b['stamped'] == 0 and b['rung12'] == b['rung13'] == 0
        assert a['stage']+1 == b['stage']
    # Stop later than the stamp, never ask the engine to save a particular tick.
    slot = root / 'progress'
    count, previous = 0, 0
    for index,t in enumerate(events):
        cut = t + 3 + seed % 16
        actual, message = invoke(root, str(index), continuation(controls,previous), cut-previous, slot)
        assert actual == rows[previous:cut+1], (seed, previous, t)
        if previous:
            assert f'resumed {rows[previous]["level"]} tick {previous} ' in message
        stamp = saved(slot)
        assert int(stamp['tick']) == t and stamp['state'] == rows[t]['hash']
        assert all(rows[t][k]==stamp[k] for k in ('event','level','local'))
        shutil.copyfile(slot, root / f'step{index}')
        previous = t
        count += len(actual)
    assert slot.read_bytes() == (root/'finish').read_bytes()
    after, message = invoke(root, 'complete', continuation(controls,previous), DURATION-previous, slot)
    assert after == rows[previous:] and 'outcome won' in message
    count += len(after)
    # First get the player into trouble and keep steering. Relaunch later
    # with a different future, from the last stamp earned before the fall.
    slot = root / 'recovery'
    fail, loss = invoke(root, 'drop', sequence(seed,miss=True), 1200, slot)
    assert 'outcome lost ' in loss and fail[-1]['level'] == 'gorge'
    assert min(float(r['bodies'].split()[2]) for r in fail) < -1.8
    back = events[2]
    assert fail[:back+1] == rows[:back+1] and slot.read_bytes() == (root/'step2').read_bytes()
    correct, win = invoke(root, 'retry', continuation(controls, back), DURATION-back, slot)
    assert 'outcome won ' in win and correct==rows[back:]
    assert slot.read_bytes() == (root/'finish').read_bytes()
    count += len(correct)
    # This start is specifically chosen to be moving. A still player after
    # restoring just the score and level index would miss the first row.
    pos=lambda t: float(rows[t]['bodies'].split()[3])
    assert abs(pos(back)-pos(back-1)) > .05
    print(seed, *events, score, count, rows[-1]['hash'], flush=True)
    return score, count, hashlib.sha256(controls.encode()).digest()


def window(root, seed):
    rows = list(csv.DictReader((root/'full.tsv').read_text().splitlines(),
                               delimiter='\t', quoting=csv.QUOTE_NONE))
    event = [i for i,r in enumerate(rows) if r['event']][2]
    slot = root/'window.save'
    shutil.copyfile(root/'step2', slot)
    t = 35+seed
    recorded, message = invoke(root,'live',continuation(sequence(seed),event), t, slot,'play')
    assert recorded == rows[event:event+t+1] and f'resumed gorge tick {event} ' in message
    assert (root/'step2').read_bytes() == slot.read_bytes()
    replay,_=invoke(root,'from-window',(root/'live.record').read_text(),event+t)
    assert replay==rows[:event+t+1]
    print(seed, event, len(recorded), len(replay), replay[-1]['hash'],flush=True)
    return len(recorded),len(replay)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--windows',action='store_true')
    parser.add_argument('--jobs',type=int,default=5)
    opts=parser.parse_args()
    roots=[opts.out/f'{seed:02}' for seed in range(20)]
    if opts.windows:
        print('seed restart window_rows recorded_rows hash')
        totals=[window(root, i) for i,root in enumerate(roots)]
        print('20/20 live windows, matching resumed and re-recorded rows', *map(sum,zip(*totals)))
        return
    opts.out.mkdir(parents=True,exist_ok=False)
    print('seed stamp1 enter2 stamp2 enter3 stamp3 won score matched final')
    with concurrent.futures.ThreadPoolExecutor(max_workers=opts.jobs) as pool:
        results=list(pool.map(route,roots,range(len(roots))))
    scores, counts, logs = zip(*results)
    assert len(set(logs))==20 and len(set(scores))>1
    print('20/20 wins, 20/20 losses, 20/20 recoveries, 120/120 checkpoint restarts')
    print('matched rows', sum(counts), 'scores', *sorted(set(scores)))


if __name__ == '__main__':
    main()
