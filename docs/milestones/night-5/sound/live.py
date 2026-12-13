"""Check 20 live sessions and their encoded clips against the original PCM.

From the checkout run python3 -B docs/milestones/night-5/sound/live.py
target/live-sound [live|mcp]. Set ENG to select the binary. Requires a
graphics device and FFmpeg. Neither mode opens an audio device.
"""
from array import array
import json
import math
import os
from pathlib import Path
import random
import subprocess as sp
import sys
import threading
import wave

ENG = Path(os.environ.get('ENG', 'target/debug/eng')).resolve()
FIRST = 61301
BLOCK = 800
COUNT = 8


def fixture(path, seed):
    rng = random.Random(seed)
    (path/'rules').mkdir(parents=True)
    (path/'game.world').write_text('''world.gravity 0 0 0
sound.score score.wav
sound.wind wind.wav
sound.note note.wav
1.body dynamic
1.shape ball 0.3
1.position 0 0 -3
2.view 50
2.position 0 0 0
2.target 0 0 -3
world.complete
''')
    def tone(name, rate, count, cycles):
        data = array('h', (round(5000*math.sin(math.tau*k*i/count))
                           for i in range(count) for k in cycles))
        with wave.open(str(path/(name+'.wav')), 'wb') as out:
            out.setparams((len(cycles), 2, rate, count, 'NONE', 'PCM'))
            out.writeframes(data.tobytes())
        return rate, count, len(cycles), data

    score = tone('score', 44117, rng.randint(809, 1913), (6, 9))
    wind = tone('wind', 22050, rng.randint(503, 769), (4,))
    note = tone('note', 24000, rng.randint(5300, 7050), (213,))
    first = rng.randint(8, 77)
    second = first + COUNT + rng.randint(0, 2)
    gain = rng.randint(200, 700)
    side = rng.choice((-1, 1))
    (path/'rules'/'song.ts').write_text(f'''rule("song", w => {{
  if (w.tick === 0) w.music("score");
  if (w.tick === 1) w.ambience("wind", .4);
  if (w.tick === {first-2}) w.soundAt("note", {{x:{6*side}, y:0, z:0}});
  if (w.tick === {first+1}) w.music("score", {gain/1000});
  if (w.tick === {first+3}) w.sound("note");
  if (w.tick === {second}) w.view(2)!.look({{x:0,y:0,z:0}}, {{x:0,y:0,z:3}});
  if (w.tick === {second+4}) w.ambience(null);
}});
''')

    # Source indices are computed independently for every output frame.
    def sample(source, age, channel, loop):
        rate, n, channels, raw = source
        i, fraction = divmod(age*rate, 48000)
        def value(j):
            if not loop and not 0 <= j < n:
                return 0
            return raw[(j % n)*channels + channel % channels]
        a = value(i)
        return a + int((value(i+1)-a)*fraction/48000)

    def reference(start):
        pcm = array('h')
        for i in range(start*BLOCK, (start+COUNT)*BLOCK):
            tick = i//BLOCK
            g = 1000 if tick < first+1 else gain
            channel = int((side > 0) == (tick < second))
            hit = sample(note, i-(first-2)*BLOCK, 0, False)
            for c in (0, 1):
                v = int(g*sample(score, i, c, True)/1000)
                if tick < second+4:
                    v += int(400*sample(wind, i-BLOCK, c, True)/1000)
                if c == channel:
                    v += round(hit/math.sqrt(2))
                v += sample(note, i-(first+3)*BLOCK, c, False)
                pcm.append(v)
        return pcm
    return first, second, reference


def verify(lines, start, expected):
    pictures = [Path(s) for s in lines if s.endswith('.png')]
    assert [p.name for p in pictures] == [
        f'tick_{tick:06}.png' for tick in range(start+1, start+COUNT+1)], lines
    assert all(p.is_file() for p in pictures)
    wav, = [Path(s) for s in lines if Path(s).name == 'timeline.wav']
    movie, = [Path(s) for s in lines if Path(s).name == 'film.mp4']
    assert movie.parent == wav.parent == pictures[0].parent
    with wave.open(str(wav)) as clip:
        assert (clip.getnchannels(), clip.getframerate(), clip.getsampwidth(),
                clip.getnframes()) == (2, 48000, 2, COUNT*BLOCK)
        actual = array('h', clip.readframes(clip.getnframes()))
    assert len(actual) == len(expected)
    assert actual == expected, next((wav, i, x, y) for i, (x, y)
                                    in enumerate(zip(actual, expected)) if x != y)
    decoded = array('h', sp.check_output([
        'ffmpeg', '-v', 'error', '-nostdin', '-i', movie, '-map', '0:a:0',
        '-ac', '2', '-ar', '48000', '-f', 's16le', '-'], timeout=20))
    assert len(decoded) >= len(expected), (movie, len(decoded))
    if not any(expected):
        assert not any(decoded), movie
        return 1.
    def dot(a, b):
        return sum(x*y for x, y in zip(a, b))
    scores = []
    for c in (0, 1):
        a, b = decoded[c:len(expected):2], expected[c::2]
        scores.append(dot(a, b)/math.sqrt(dot(a, a)*dot(b, b)))
    assert min(scores) > .95, (movie, scores)
    return min(scores)


def trial(root, seed, mode):
    path = root / str(seed)
    first, second, reference = fixture(path, seed)
    args = [path/'game.world', '--rules', path/'rules']
    env = dict(os.environ, TMPDIR=str(path), TEMP=str(path), TMP=str(path))
    hashes = path/'states.txt'
    cues = sp.check_output([ENG, 'run', *args, '--ticks', str(second+COUNT),
                            '--hashes', hashes], env=env, text=True, timeout=30)
    states = hashes.read_text().splitlines()
    assert len(states) == second + COUNT + 1
    child = sp.Popen([ENG, mode, *args], env=env, stdin=sp.PIPE, stdout=sp.PIPE, text=True)
    timer = threading.Timer(90, child.kill)
    timer.start()
    received = []
    seq = 0

    def rpc(method, **params):
        nonlocal seq
        seq += 1
        print(json.dumps(dict(jsonrpc='2.0', id=seq, method=method, params=params)),
              file=child.stdin, flush=True)
        reply = json.loads(child.stdout.readline())
        assert reply['id'] == seq, reply
        return reply['result']

    def command(name, ticks=None, reject=False):
        if mode == 'live':
            print(name if ticks is None else f'{name} {ticks}', file=child.stdin, flush=True)
            lines = []
            while True:
                line = child.stdout.readline()
                assert line, (seed, name, 'engine closed')
                lines.append(line.rstrip('\n'))
                if line.startswith(('ok tick ', 'error ')):
                    break
        else:
            reply = rpc('tools/call', name=name, arguments={} if ticks is None else dict(ticks=ticks))
            assert reply['isError'] == reject, reply
            lines = reply['content'][0]['text'].splitlines()
        assert lines[-1].startswith('error ' if reject else 'ok tick '), lines
        received.extend(s for s in lines if s.startswith('sound '))
        return lines

    scores = []
    try:
        if mode == 'mcp':
            rpc('initialize', protocolVersion='2025-06-18', capabilities={},
                clientInfo=dict(name='live-sound', version='1'))
            print('{"jsonrpc":"2.0","method":"notifications/initialized"}',
                  file=child.stdin, flush=True)
        command('step', first-2)
        command('judge', 2)
        rule = path/'rules'/'song.ts'
        if seed == FIRST:
            old = rule.read_text()
            rule.write_text('rule(')
            command('sync', reject=True)
            rule.write_text(old)
        for start in [first, second]:
            if start == second and second > first+COUNT:
                command('step', second-first-COUNT)
            lines = command('film', COUNT)
            t = start+COUNT
            assert lines[-1] == f'ok tick {t} hash {states[t].split()[1]}', lines[-1]
            scores.append(verify(lines, start, reference(start)))
        assert received == cues.splitlines(), (received, cues)
        if seed < FIRST+3:
            # Failed sync above retained the old performance. A valid rule
            # change, replaced WAV or new timeline must not inherit it.
            if seed == FIRST:
                rule.write_text('rule("quiet", w => { if (w.tick === 0) w.music("score"); });')
            elif seed == FIRST+1:
                (path/'score.wav').write_bytes((path/'wind.wav').read_bytes())
            else:
                command('fork')
            lines = command('film', COUNT)
            verify(lines, second+COUNT, array('h', [0])*(COUNT*BLOCK*2))
        if mode == 'live':
            print('quit', file=child.stdin, flush=True)
        child.stdin.close()
        assert not child.stdout.read().strip()
        assert child.wait(timeout=10) == 0
    finally:
        timer.cancel()
        if child.poll() is None:
            child.kill()
        child.wait()
    print(mode, seed, 'first ticks', first+1, second+1, 'least AAC correlation',
          round(min(scores), 6), flush=True)
    return min(scores)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    root = Path(sys.argv[1]).resolve()
    mode = sys.argv[2] if len(sys.argv) > 2 else 'live'
    assert mode in ('live', 'mcp')
    scores = [trial(root, seed, mode) for seed in range(FIRST, FIRST+20)]
    print(mode, '20/20 sessions, 40 active clips and three silent resets,',
          43*COUNT*BLOCK, 'exact stereo frames, least AAC correlation', round(min(scores), 6))
