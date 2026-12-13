"""Prove delivery at the host and guest devices, independent of engine logs.

Linux, ALSA, Python 3 and a display. Run from the repository root.
Each player has a file device and a separate paced reader. No speakers.
"""
from array import array
from functools import lru_cache
import math
import os
from pathlib import Path
import random
import re
import select
import subprocess as sp
import sys
import tempfile
import threading
import time
import wave

ENG = Path('target/debug/eng')
RATE = 44100
DOT = getattr(math, 'sumprod', lambda a, b: sum(x*y for x, y in zip(a, b)))


class Window:
    def __init__(self, path, args, size):
        self.path = path
        path.mkdir()
        pipe = path / 'samples.fifo'
        os.mkfifo(pipe)
        config = path / 'alsa.conf'
        config.write_text(f'''pcm.silent {{ type null }}
pcm.!default {{
  type file
  slave.pcm "silent"
  file "{pipe}"
  format "raw"
}}
''')
        self.pcm = bytearray()
        self.fd = os.open(pipe, os.O_NONBLOCK | os.O_RDWR)
        env = dict(os.environ, ALSA_CONFIG_PATH=str(config))
        with (path / 'err').open('w') as err:
            self.program = sp.Popen([ENG, *args, '--pad', 'off', '--size', size],
                                    stdout=sp.PIPE, stderr=err, env=env, text=True)
        self.thread = threading.Thread(target=self.read)
        self.thread.start()

    def read(self):
        first = None
        try:
            while True:
                live = self.program.poll() is None
                if select.select([self.fd], [], [], 0.05 if live else 0)[0]:
                    b = os.read(self.fd, 4096)
                    if first is None:
                        first = time.monotonic()
                    self.pcm.extend(b)
                    if live:
                        # The ALSA null device has no clock. Pace both channels.
                        time.sleep(max(0, first + len(self.pcm)/(8*RATE) - time.monotonic()))
                elif not live:
                    break
        finally:
            os.close(self.fd)

    def close(self):
        if self.program.poll() is None:
            self.program.kill()
        self.program.wait()
        self.thread.join()
        (self.path/'device.f32').write_bytes(self.pcm)


def session(folder, game, ticks, seats=2, size='320x180', off=None):
    folder.mkdir(parents=True, exist_ok=True)
    windows = []
    hashes = []
    try:
        for i in range(seats):
            if i == 0:
                args = ['host', game/'game.world', '--rules', game/'rules',
                        '--port', '0', '--players', str(seats), '--for', str(ticks),
                        '--inputs', game/'host.log', '--record', folder/'duet.log']
            else:
                args = ['join', '--port', port]
                if i == 1:
                    args.extend(['--inputs', game/'guest.log'])
            if off == i:
                args.extend(['--audio', 'off'])
            w = Window(folder / f'p{i+1}', args, size)
            windows.append(w)
            if i == 0:
                assert select.select([w.program.stdout], [], [], 20)[0], 'host never opened'
                line = w.program.stdout.readline().strip()
                assert line.startswith('listening 127.0.0.1:'), (line, (w.path/'err').read_text())
                port = line.rsplit(':', 1)[1]
            elif i == 1 and seats > 2:
                # The host assigns seats in connection order.
                until = time.monotonic() + 10
                while 'local player 2' not in (w.path/'err').read_text():
                    assert time.monotonic() < until, (w.path/'err').read_text()
                    time.sleep(.025)
        for w in windows:
            out, _ = w.program.communicate(timeout=30 + ticks/20)
            (w.path/'out').write_text(out)
            assert w.program.returncode == 0, (w.path, out, (w.path/'err').read_text())
            match = re.search(fr'^ok tick {ticks} (?:from host )?hash ([0-9a-f]{{16}})$', out, re.M)
            assert match, (w.path, out)
            hashes.append(match.group(1))
    finally:
        for w in windows:
            w.close()
    assert len(set(hashes)) == 1, hashes
    replay = sp.check_output([ENG, 'run', game/'game.world', '--rules', game/'rules',
                              '--inputs', folder/'duet.log', '--ticks', str(ticks),
                              '--hashes', folder/'state.txt'], text=True)
    (folder/'cues.txt').write_text(replay)
    assert (folder/'state.txt').read_text().splitlines()[-1].endswith(hashes[0]), hashes
    return hashes[0], [array('f', w.pcm) for w in windows]


def make(game, seed):
    rng = random.Random(seed)
    (game/'rules').mkdir(parents=True)
    for name, hz, frames in [('score', 360, 2400), ('wind', 540, 2400),
                             ('low', 960, 3600), ('high', 1320, 3600)]:
        samples = array('h', (round(7200 * math.sin(math.tau * hz * i/24000))
                              for i in range(frames)))
        with wave.open(str(game / (name+'.wav')), 'wb') as out:
            out.setparams((1, 2, 24000, frames, 'NONE', 'PCM'))
            out.writeframes(samples.tobytes())
    (game/'game.world').write_text('''world.gravity 0 0 0
sound.score score.wav
sound.wind wind.wav
sound.low low.wav
sound.high high.wav
value.notes 0
1.body dynamic
1.shape ball 0.3
1.position 0 0 -3
2.view 50
2.position 0 0 0
2.target 0 0 -3
world.complete
''')
    a, b, c = [j+rng.randrange(11) for j in (14, 43, 69)]
    near, other, far = rng.randrange(20, 42)/10, rng.randrange(24, 50)/10, rng.randrange(18, 30)
    music, wind, level = [rng.randrange(40, 77)/100 for _ in range(3)]
    end = rng.randrange(97, 103)
    (game/'host.log').write_text(f'{a} 1 +ring\n{a+1} 1 -ring\n{c} 1 +far\n{c+2} 1 -far\n')
    (game/'guest.log').write_text(f'{b} 1 +reply\n{b+1} 1 -reply\n')
    (game/'rules'/'bells.ts').write_text(f'''rule("duet", w => {{
  if (w.tick === 0) {{
    w.music("score", {music});
    w.ambience("wind", {wind});
  }}
  if (w.player(1).pressed("ring")) {{
    w.soundAt("low", {{x:-{near}, y:0, z:-0.8}}, {level});
    w.set("notes", w.value("notes")+1);
  }}
  if (w.player(2).pressed("reply")) {{
    w.soundAt("high", {{x:{other}, y:0, z:-0.8}}, {level});
    w.set("notes", w.value("notes")+1);
  }}
  if (w.player(1).pressed("far")) {{
    w.soundAt("low", {{x:-{far}, y:0, z:-0.8}}, {level});
    w.set("notes", w.value("notes")+1);
  }}
  if (w.tick === {end}) w.music(null);
  if (w.tick === {end+10}) w.ambience(null);
  if (w.tick === 119) w.report(w.value("notes") === 3 ? "won" : "lost", w.value("notes"));
}});
''')
    return (a, b, c, end), (near, other, far), (music, wind, level)


def channels(samples):
    assert samples and len(samples) % 2 == 0, 'missing device samples'
    assert max(map(abs, samples)) <= 1.001, 'out of range audio'
    return samples[::2], samples[1::2]


def bins(n, hz):
    return [array('d', (f(math.tau*hz*i/RATE) for i in range(n)))
            for f in (math.cos, math.sin)]


def amplitude(window, basis):
    return 2*math.hypot(*(DOT(window, v) for v in basis))/len(window)


def listen(samples, spec):
    (a, b, c, end), distances, (music, wind, level) = spec
    pair = channels(samples)
    start = next(i for i, x in enumerate(pair[0]) if abs(x) > .005)
    tick = RATE//60
    # Window the independent device recording in exact 3-tick intervals.
    # All four basis tones have a whole number of periods per interval.
    width = 3*tick
    tones = [bins(width, hz) for hz in (360, 540, 960, 1320)]
    @lru_cache(maxsize=128)
    def at(t):
        j = start + t*tick
        assert j + width <= len(pair[0]), ('truncated', t, len(pair[0])-start)
        return [[amplitude(ch[j:j+width], wave) for ch in pair] for wave in tones]
    def near(observed, expected):
        assert abs(observed/expected-1) < .10, (observed, expected)
    # Silence inserted in the middle of continuous music must fail too.
    full = 7200/32768
    for t in range(1, end-3, 3):
        notes = at(t)
        for ch in (0, 1):
            near(notes[0][ch], music*full)
            near(notes[1][ch], wind*full)
    between = at(end+4)
    for ch in (0, 1):
        assert between[0][ch] < .003, between
        near(between[1][ch], wind*full)
    tail = start + (end+12)*tick
    assert len(pair[0]) >= tail + width, 'truncated final silence'
    assert all(max(map(abs, ch[tail:])) < .003 for ch in pair), 'audio after stop'
    side_ratios, peaks = [], []
    for t, d, which, channel in zip((a, b, c), distances, (2, 3, 2), (0, 1, 0)):
        left, right = at(t+3)[which]
        peak, spill = (left, right) if channel == 0 else (right, left)
        ratio = peak/max(.00001, spill)
        assert ratio >= 2., ('pan', t, peak, spill)
        # Compare absolute level with the source, also catches doubled cues.
        radius = math.hypot(d, .8)
        gain = math.sqrt((1+d/radius)/2) / math.sqrt(1+(radius/6)**2)
        near(peak, full*level*gain)
        side_ratios.append(ratio)
        peaks.append(peak)
    assert peaks[0] > peaks[2]*2, ('distance', peaks)
    # Find *all* ringing intervals, including any unexpected repetitions.
    for band, expected in [(2, [a, c]), (3, [b])]:
        # Scan through the ambience-only interval and the first complete
        # window of final silence. The raw tail check covers every later sample.
        active = [t for t in range(end+13) if max(at(t)[band]) > .012]
        assert all(t < end-3 for t in active), ('late strike', band, end, active[-1])
        ranges = []
        for t in active:
            if not ranges or t > ranges[-1][1]+1:
                ranges.append([t,t])
            else:
                ranges[-1][1] = t
        assert len(ranges) == len(expected), (ranges, expected)
        for (lo, hi), t in zip(ranges, expected):
            assert t-2 <= lo <= t and t+6 <= hi <= t+8, (ranges, expected)
    return min(side_ratios), peaks[0]/peaks[2]


def probe(root, seeds, seats=2):
    results = []
    for seed in seeds:
        folder = root / str(seed)
        spec = make(folder, seed)
        digest, devices = session(folder, folder, 120, seats=seats)
        assert all('outcome won 3' in (folder / f'p{i+1}' / 'out').read_text() for i in range(seats))
        readings = [listen(pcm, spec) for pcm in devices]
        results.extend(readings)
        print(seed, *spec[0], digest, *(f'{x:.2f} {y:.2f}' for x, y in readings))
    print(len(results)//seats, 'sessions held, seats', seats, 'devices', len(results),
          'least side ratio %.3f, least near/far %.3f' % tuple(map(min, zip(*results))))


def late_strike(samples, spec, seed):
    """Add a nine-tick bell to a real device capture without changing either loop."""
    (_, _, _, end), (near, other, _), (_, _, level) = spec
    x, hz = (-near, 960) if seed % 2 == 0 else (other, 1320)
    radius = math.hypot(x, .8)
    gains = [level * math.sqrt((1 + side*x/radius)/2) / math.hypot(1, radius/6)
             for side in (-1, 1)]
    onset = next(i for i, x in enumerate(samples[::2]) if abs(x) > .005)
    tick = RATE//60
    # Cover the former blind spot without touching the final silence check.
    start = onset + (end + seed % 4)*tick
    changed = samples[:]
    for i in range(9*tick):
        value = 7200/32768 * math.sin(math.tau*hz*i/RATE)
        for channel, gain in enumerate(gains):
            changed[2*(start+i)+channel] += value*gain
    try:
        listen(changed, spec)
    except AssertionError as error:
        if error.args and error.args[0][0] == 'late strike':
            return
        raise
    raise AssertionError(('accepted an extra strike', seed, hz, end))


def archive(root):
    """Recheck the original samples in place, without a display or audio device."""
    with tempfile.TemporaryDirectory() as tmp:
        for folder, first, seats in [('seeds', 44121, 2), ('four', 44161, 4)]:
            results = []
            for seed in range(first, first+20):
                case = root / folder / str(seed)
                reference = Path(tmp) / str(seed)
                spec = make(reference, seed)
                for src in reference.rglob('*'):
                    if src.is_file():
                        old = case / src.relative_to(reference)
                        assert src.read_bytes() == old.read_bytes(), ('changed fixture', old)
                states = (case/'state.txt').read_text().splitlines()
                assert len(states) == 121 and states[-1].startswith('120 '), case
                digest = states[-1].split()[1]
                for seat in range(1, seats+1):
                    path = case / f'p{seat}'
                    out = (path/'out').read_text()
                    assert 'outcome won 3' in out and out.strip().endswith('hash '+digest), path
                    samples = array('f', (path/'device.f32').read_bytes())
                    results.append(listen(samples, spec))
                    if seat == seed % seats + 1:
                        late_strike(samples, spec, seed)
                print(seed, digest, seats, 'outputs passed, late strike rejected', flush=True)
            assert len(results) == 20*seats
            print(folder, '20 sessions held, devices', len(results), 'late strikes rejected 20',
                  'least side ratio %.3f, least near/far %.3f' % tuple(map(min, zip(*results))))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    mode, dest = sys.argv[1:]
    root = Path(dest).resolve()
    if mode == 'archive':
        archive(root)
        sys.exit(0)
    root.mkdir(parents=True, exist_ok=True)
    if mode == 'pilot':
        probe(root, [44118])
    elif mode == 'seeds':
        probe(root, range(44121, 44141))
    elif mode == 'four':
        probe(root, range(44161, 44181), seats=4)
    elif mode == 'muted':
        for off in (0, 1):
            folder = root / str(off)
            spec = make(folder, 44150 + off)
            digest, devices = session(folder, folder, 120, off=off)
            assert not devices[off], 'unexpected device on muted window'
            print('muted', off, digest, listen(devices[1-off], spec))
    else:
        raise ValueError(mode)
