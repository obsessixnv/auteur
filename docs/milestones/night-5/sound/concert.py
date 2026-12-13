"""Check four real windows against a separately computed 48 kHz performance."""
from array import array
import math
import re
from pathlib import Path
import subprocess as sp
import sys
import wave

from speakers import DOT, ENG, RATE, channels, session

GAME = Path('scenes/echo')


def wav(path, rate=24000):
    with wave.open(str(path)) as clip:
        assert clip.getframerate() == rate and clip.getsampwidth() == 2, path
        return clip.getnchannels(), array('h', clip.readframes(clip.getnframes()))


def reference(folder):
    # Independently interpolate the authored 24 kHz samples at twice
    # their rate. Each odd sample uses the midpoint towards the next.
    result = array('i', [0]) * (721 * 1600)
    names = {line.split('.')[1].split()[0]: path for line in (GAME/'game.world').read_text().splitlines()
             if line.startswith('sound.') for path in [line.split()[1]]}
    strikes = [[], []]
    ratios = []
    beds = []
    for line in (folder/'cues.txt').read_text().splitlines():
        _, tick, name, kind, *params = line.split()
        tick = int(tick)
        start = (tick+1)*1600
        count, data = wav(GAME/names[name])
        if kind in ('music', 'ambience'):
            beds.append((tick, kind, name))
            assert count == 2
            g = int(params[0])
            for i in range(start, len(result), 4):
                j = ((i-start)//2) % len(data)
                for c in (0, 1):
                    a, b = data[j+c], data[(j+c+2) % len(data)]
                    result[i+c] += int(a*g/1000)
                    result[i+c+2] += int((a + int((b-a)/2))*g/1000)
        else:
            assert kind == 'at' and count == 1
            x, y, z, lev = map(int, params)
            strikes[int(x > 0)].append(tick)
            d = math.sqrt(x*x+y*y+z*z)
            factor = lev/1000 * 6000/math.hypot(d, 6000)
            weights = [factor*math.sqrt(.5*(1+side*x/d)) for side in (-1, 1)]
            ratios.append(max(weights)/min(weights))
            for j, a in enumerate(data):
                idx = start + j*4
                if idx >= len(result):
                    break
                b = data[j+1] if j+1 < len(data) else 0
                for c, gain in enumerate(weights):
                    result[idx+c] += round(a*gain)
                    result[idx+c+2] += round((a + int((b-a)/2))*gain)
    assert beds == [(0, 'music', 'waltz'), (0, 'ambience', 'valley')]
    for path, observed, count in zip(['host.log','guest.log'], strikes, [17, 18]):
        expected = [int(s.split()[0]) for s in (GAME/path).read_text().splitlines() if '+fire' in s]
        assert expected == observed and len(observed) == count, (path, observed)
    print('17 low, 18 high, music and ambience. Per-bell stereo ratios %.4f..%.4f'
          % (min(ratios), max(ratios)))
    return result


def decode(path):
    return array('f', sp.check_output(['ffmpeg', '-v', 'error', '-i', path,
        '-vn', '-ac', '2', '-ar', str(RATE), '-f', 'f32le', '-']))


def correlation(a, b):
    return DOT(a,b) / math.sqrt(DOT(a,a)*DOT(b,b))


def compare(label, pcm, truth, minimum):
    # The only alignment freedom is an integral startup delay, the same
    # for the entire track and both channels. Check every tenth of a second.
    pair = channels(pcm)
    start = lambda w: next(i for i,v in enumerate(w) if abs(v) > .04)
    offset = start(pair[0]) - start(truth[0])
    width = RATE//10
    def score(i):
        if i < 0:
            return -1
        return correlation(pair[0][i:i+width], truth[0][:width])
    at = max(range(offset-200, offset+201), key=score)
    assert len(pair[0]) >= at+12*RATE, (len(pair[0]), at)
    values = []
    for ch in [0,1]:
        a, b = pair[ch], truth[ch]
        for j in range(0,12*RATE,width):
            left, right = a[j+at:j+at+width], b[j:j+width]
            values.append(correlation(left,right))
            ratio = math.sqrt(DOT(left,left)/DOT(right,right))
            assert abs(ratio-1) < .15, (label, ch, j, ratio)
    print(label, 'startup frames', at, 'stereo windows', len(values), 'least correlation %.6f' % min(values))
    assert min(values) > minimum, (label, min(values), values.index(min(values)))


def film(folder):
    out = folder/'film'
    sp.run([ENG, 'film', GAME/'game.world', '--rules', GAME/'rules', '--inputs', folder/'duet.log',
            '--size', '1280x720', '--ticks', '720', '--hashes', folder/'film.hashes',
            '--out', out], stdout=(folder/'film.txt').open('w'), check=True)
    assert (folder/'film.hashes').read_bytes() == (folder/'state.txt').read_bytes()
    print('all 721 film states agree with the undrawn session')


def highlight(folder):
    selected, full = folder/'cut', folder/'film'
    sp.run([ENG, 'highlight', GAME/'game.world', '--rules', GAME/'rules',
            '--inputs', folder/'duet.log', '--size', '1280x720', '--out', selected],
           stdout=(folder/'highlight.txt').open('w'), check=True)
    description = (selected/'highlight.txt').read_text()
    first, last = map(int, re.search(r'highlight ticks (\d+) to (\d+)', description).groups())
    assert last - first == 299 and first > 1, description
    track = wav(full/'timeline.wav', 48000)[1]
    audio = wav(selected/'soundtrack.wav', 48000)[1]
    assert audio == track[first*1600:(last+1)*1600]
    for tick in range(first,last+1):
        name = f'tick_{tick:06}.png'
        assert (selected/name).read_bytes() == (full/name).read_bytes(), tick
    print('highlight', first, 'to', last, '300 exact pictures and 240000 stereo frames')


def verify(folder):
    out = folder/'film'
    actual = wav(out/'timeline.wav', 48000)[1]
    expected = reference(folder)
    assert len(actual) == len(expected) == 721*1600
    assert actual == expected, next((i,x,y) for i,(x,y) in enumerate(zip(actual,expected)) if x!=y)
    print('all', len(expected)//2, 'stereo film samples exact, peak', max(map(abs, actual)))
    # The first picture precedes simulation. Both host and guests start
    # their device output at the first commit, without this silent tick.
    anchor = decode(out/'timeline.wav')
    truth = channels(anchor[(RATE//60)*2:])
    for guest in range(1,5):
        compare('device ' + str(guest), array('f',(folder/f'p{guest}'/'device.f32').read_bytes()),truth,.98)
    compressed = decode(out/'film.mp4')
    compare('MP4',compressed,truth,.95)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    root = Path(sys.argv[1]).resolve()
    for part in sys.argv[2:] or ['record', 'film', 'check']:
        if part == 'record':
            digest, _ = session(root,GAME,720,seats=4,size='640x360')
            print('four windows and replay, tick 720 hash',digest)
        elif part == 'film':
            film(root)
        elif part == 'cut':
            highlight(root)
        elif part == 'check':
            verify(root)
        else:
            raise ValueError(part)
