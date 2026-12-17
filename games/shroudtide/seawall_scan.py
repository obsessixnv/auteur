"""Offline material preparation for Shroudtide. Only the baked sheets ship."""
from array import array
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
from sys import byteorder
import zlib


SEA_MATERIALS = ('dark_rock', 'mossy_sandstone', 'old_planks_02')
SEA_LAYERS = ('diff', 'nor_gl', 'disp', 'arm')
SEA_EDGE = 1024


def sea_source_files():
    table = Path(__file__).with_name('seawall_scans.sha256')
    return {name: key for key, name in (line.split() for line in table.read_text().splitlines())}


def sea_input(folder, name):
    """Return one verified file. The originals stay outside the build tree."""
    expected = sea_source_files()[name]
    raw = (folder / name).read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f'Unexpected file content in {name}')
    return raw


def sea_rows(raw):
    """Decode the checked noninterlaced 1K inputs, preserving channel order."""
    width, height, bits, colour, method, fil, interlace = unpack_from('>2I5B', raw, 16)
    if (width, height, method, fil, interlace) != (SEA_EDGE, SEA_EDGE, 0, 0, 0):
        raise ValueError('Expected a noninterlaced 1024 square scan')
    length = {0: 1, 2: 3, 4: 2, 6: 4}[colour]
    step = length * (bits // 8)
    pitch = width * step
    compressed = []
    pos = 8
    while pos < len(raw):
        size, kind = unpack_from('>I4s', raw, pos)
        if kind == b'IDAT':
            compressed.append(raw[pos + 8:pos + 8 + size])
        pos += 12 + size
    pixels = zlib.decompress(b''.join(compressed))
    if len(pixels) != height * (pitch + 1):
        raise ValueError('Unexpected scan length')
    last = bytearray(pitch + step)
    for begin in range(0, len(pixels), pitch + 1):
        row = bytearray(step)
        row.extend(pixels[begin + 1:begin + 1 + pitch])
        mode = pixels[begin]
        if mode == 4:
            for j in range(step, len(row)):
                west, north, nw = row[j-step], last[j], last[j-step]
                est = west + north - nw
                dw = abs(est-west)
                dn = abs(est-north)
                if dw <= dn:
                    offset = west if dw <= abs(est-nw) else nw
                else:
                    offset = north if dn <= abs(est-nw) else nw
                row[j] = (row[j] + offset) % 256
        elif mode == 3:
            for j in range(step, len(row)):
                row[j] = (row[j] + ((last[j] + row[j-step]) >> 1)) % 256
        elif mode == 2:
            for j in range(step, len(row)):
                row[j] = (row[j] + last[j]) % 256
        elif mode == 1:
            for j in range(step, len(row)):
                row[j] = (row[j] + row[j-step]) % 256
        elif mode:
            raise ValueError('Invalid scan predictor')
        last = row
        # The bake preserves 16-bit source precision through the grading step.
        used = 1 if colour in (0, 4) else 3
        if bits == 16:
            words = array('H', row[step:])
            if byteorder == 'little':
                words.byteswap()
            yield tuple(array('f', (v / 257 for v in words[c::length])) for c in range(used))
        else:
            yield tuple(array('f', list(row[step + c::step])) for c in range(used))


def sea_scan(folder, src):
    """Expose the colour, OpenGL normal, displacement, AO and roughness."""
    result = []
    for layer in SEA_LAYERS:
        file = f'{src}_{layer}_1k.png'
        image = sea_rows(sea_input(folder, file))
        planes = [array('f') for _ in range(1 if layer == 'disp' else 2 if layer == 'arm' else 3)]
        for row in image:
            for i, channel in enumerate(planes):
                channel.extend(row[i])
        result.extend(planes)
    return result
