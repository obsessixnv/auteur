"""Measure narrow margins in native 960×540 screenshots. A match needs review."""
import struct
import zlib
from collections import Counter

WIDTH, HEIGHT = 960, 540
MIN_WIDTH, BAND, FLAT, STEP = 2, 48, 12, 48
DRIFT, MIN_ROWS = 8, HEIGHT//2


def _scanlines(png, columns):
    """Native RGBA8 only. Left-to-right predictors only need a row prefix."""
    if len(png)>4*1024*1024:
        raise ValueError("Expected a native 960×540 RGBA8 screenshot")
    yield from scanlines(png, WIDTH, HEIGHT, columns)


def inflated(png, width, height, channels=4):
    """Bound and inflate an RGB8 or RGBA8 PNG, keeping each row's filter byte."""
    if not (channels in (3,4) and 1 <= width <= 8192 and 1 <= height <= 8192 and width*height <= 8388608):
        raise ValueError("Invalid screenshot dimensions")
    header = b"\x89PNG\r\n\x1a\n"+struct.pack(">I4sIIBBBBB",13,b"IHDR",width,height,8,6 if channels==4 else 2,0,0,0)
    if len(png)>40*1024*1024 or not png.startswith(header):
        if channels==3:
            raise ValueError(f"Expected a {width}×{height} RGB8 PNG")
        raise ValueError(f"Expected a native {width}×{height} RGBA8 screenshot")
    at = 8
    compressed = bytearray()
    while at+12<=len(png):
        size = int.from_bytes(png[at:at+4],"big")
        end = at+8+size
        kind = png[at+4:at+8]
        if end+4>len(png) or zlib.crc32(png[at+4:end])!=int.from_bytes(png[end:end+4],"big"):
            raise ValueError("Damaged screenshot")
        if kind==b"IDAT":
            compressed.extend(png[at+8:end])
        if kind==b"IEND" and end+4==len(png) and size==0:
            break
        at = end+4
    else:
        raise ValueError("Incomplete screenshot")
    stride = channels*width+1
    stream = zlib.decompressobj()
    try:
        data = stream.decompress(compressed,stride*height+1)
    except zlib.error as exc:
        raise ValueError("Unreadable screenshot") from exc
    if not stream.eof or stream.unused_data or len(data)!=stride*height:
        raise ValueError("Invalid screenshot size")
    if max(data[::stride])>4:
        raise ValueError("Unknown PNG filter")
    return data


def scanlines(png, width, height, columns):
    """Read exactly the requested prefix of every native RGBA8 row."""
    if not 1 <= columns <= width:
        raise ValueError("Invalid screenshot dimensions")
    data = inflated(png, width, height)
    stride = 4*width+1
    # Four leading zero bytes represent the left neighbour of pixel zero.
    above = bytearray(4+4*columns)
    for start in range(0,len(data),stride):
        mode = data[start]
        row = bytearray(4)
        row.extend(data[start+1:start+1+4*columns])
        if mode:
            for i in range(4,len(row)):
                left,up = row[i-4],above[i]
                if mode==1:
                    delta = left
                elif mode==2:
                    delta = up
                elif mode==3:
                    delta = (left+up)//2
                else:
                    corner = above[i-4]
                    a,b,c = abs(up-corner),abs(left-corner),abs(left+up-2*corner)
                    delta = left if a<=b and a<=c else up if b<=c else corner
                row[i] = (row[i]+delta)&255
        yield row[4:]
        above = row


def _margin(row, start, step):
    r,g,b = row[start:start+3]
    for width in range(1,BAND+1):
        i = start+step*width
        diff = max(abs(row[i]-r),abs(row[i+1]-g),abs(row[i+2]-b))
        if diff>FLAT:
            return width if diff>=STEP and width>=MIN_WIDTH else None


def thresholds(edge):
    if edge not in ("left","right","both"):
        raise ValueError("Choose left, right or both")
    return dict(edge=edge, width_px=[MIN_WIDTH,BAND], max_channel_drift=FLAT,
                min_channel_change=STEP, max_width_change_px=DRIFT, min_rows=MIN_ROWS)


def margins(png, edge):
    """Count smooth edge runs ending in a large RGB step, separately by height."""
    thresholds(edge)
    sides = ["left","right"] if edge=="both" else [edge]
    rows = {side:[] for side in sides}
    for y,row in enumerate(_scanlines(png,BAND+1 if edge=="left" else WIDTH)):
        for side in sides:
            width = _margin(row,0,4) if side=="left" else _margin(row,len(row)-4,-4)
            if width:
                rows[side].append((y,width))
    result = {}
    for side,points in rows.items():
        widths = Counter(w for y,w in points)
        # Allow a small slope or step. A flat border of an intentional panel can also match.
        lo = max(range(MIN_WIDTH,BAND+1),key=lambda i: sum(widths[w] for w in range(i,i+DRIFT+1)))
        hits = [(y,w) for y,w in points if lo<=w<=lo+DRIFT]
        band = [w for y,w in hits]
        result[side] = dict(rows=len(points),aligned_rows=len(hits),
                            thirds=[sum(y//(HEIGHT//3)==i for y,w in hits) for i in range(3)],
                            width_px=[min(band),max(band)] if band else None,
                            candidate=len(hits)>=MIN_ROWS)
    return result
