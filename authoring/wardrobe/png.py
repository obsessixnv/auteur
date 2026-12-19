"""Read and write 8-bit PNG pictures with the standard library."""
import struct
import zlib


def read(path):
    """Return width, height, channels and a bytearray of rows without filters."""
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path} is not a PNG")
    at, chunks, head = 8, [], None
    while at < len(data):
        size, kind = struct.unpack(">I4s", data[at:at+8])
        body = data[at+8:at+8+size]
        if kind == b"IHDR":
            head = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            chunks.append(body)
        at += 12+size
    width, height, depth, colour, _, _, lace = head
    if depth != 8 or colour not in (2, 6) or lace:
        raise ValueError(f"{path} must be 8-bit RGB or RGBA without interlace")
    n = 3 if colour == 2 else 4
    raw, stride = zlib.decompress(b"".join(chunks)), width*n
    out, before = bytearray(stride*height), bytearray(stride)
    for y in range(height):
        kind = raw[y*(stride+1)]
        row = bytearray(raw[y*(stride+1)+1:(y+1)*(stride+1)])
        if kind == 1:
            for i in range(n, stride): row[i] = (row[i]+row[i-n]) & 255
        elif kind == 2:
            for i in range(stride): row[i] = (row[i]+before[i]) & 255
        elif kind == 3:
            for i in range(stride): row[i] = (row[i]+(((row[i-n] if i >= n else 0)+before[i]) >> 1)) & 255
        elif kind == 4:
            for i in range(stride):
                a, b, c = (row[i-n] if i >= n else 0), before[i], (before[i-n] if i >= n else 0)
                p = a+b-c
                pa, pb, pc = abs(p-a), abs(p-b), abs(p-c)
                row[i] = (row[i]+(a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out[y*stride:(y+1)*stride] = row
        before = row
    return width, height, n, out


def write(path, width, height, channels, pixels):
    def chunk(kind, body):
        return struct.pack(">I", len(body))+kind+body+struct.pack(">I", zlib.crc32(kind+body))
    stride = width*channels
    raw = b"".join(b"\x00"+bytes(pixels[y*stride:(y+1)*stride]) for y in range(height))
    head = struct.pack(">IIBBBBB", width, height, 8, 2 if channels == 3 else 6, 0, 0, 0)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR", head)+chunk(b"IDAT", zlib.compress(raw, 6))
                           +chunk(b"IEND", b""))


def split(left, right, out, rule=2):
    """The left half of one picture beside the right half of another, same lens."""
    w, h, n, a = read(left)
    w2, h2, n2, b = read(right)
    if (w, h) != (w2, h2):
        raise ValueError("Pictures differ in size")
    pixels, half = bytearray(w*h*3), w//2
    for y in range(h):
        for source, depth, x0, x1 in ((a, n, 0, half), (b, n2, half, w)):
            row = source[y*w*depth:(y+1)*w*depth]
            for c in range(3):
                pixels[(y*w+x0)*3+c:(y*w+x1)*3+c:3] = row[x0*depth+c:x1*depth+c:depth]
        for x in range(half-rule//2, half+rule-rule//2):
            pixels[(y*w+x)*3:(y*w+x)*3+3] = b"\xf0\xf0\xf0"
    write(out, w, h, 3, pixels)


def beside(left, right, out):
    """Two whole pictures side by side."""
    w, h, n, a = read(left)
    w2, h2, n2, b = read(right)
    if h != h2:
        raise ValueError("Pictures differ in height")
    pixels = bytearray((w+w2)*h*3)
    for y in range(h):
        for source, depth, width, x0 in ((a, n, w, 0), (b, n2, w2, w)):
            row = source[y*width*depth:(y+1)*width*depth]
            for c in range(3):
                pixels[(y*(w+w2)+x0)*3+c:(y*(w+w2)+x0+width)*3+c:3] = row[c::depth]
    write(out, w+w2, h, 3, pixels)
