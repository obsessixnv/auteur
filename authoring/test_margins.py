"""Border measurements on synthetic RGBA8 frame rows, no graphics adapter."""
import struct
import unittest
import zlib

from .margins import margins, _scanlines


def png(data):
    def chunk(name,payload):
        return struct.pack(">I",len(payload))+name+payload+struct.pack(">I",zlib.crc32(name+payload))
    header = struct.pack(">IIBBBBB",960,540,8,6,0,0,0)
    body = zlib.compress(data,1)
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",header)+chunk(b"IDAT",body[:7])
            +chunk(b"IDAT",body[7:])+chunk(b"IEND",b""))


def line(left=0,right=0):
    sky = bytes([125,187,190,255])
    art = bytes([147,36,90,255])
    return b"\x00"+sky*left+art*(960-left-right)+sky*right


class Margins(unittest.TestCase):
    def test_partial_coverage_and_intentional_bars(self):
        image = png(line(10,8)*180+line(18,8)*90+line(0,8)*270)
        result = margins(image,"both")
        self.assertEqual(result["left"],dict(rows=270,aligned_rows=270,width_px=[10,18],
                        thirds=[180,90,0],candidate=True))
        # A deliberately drawn sidebar has the same signature as a missing backdrop.
        self.assertEqual(result["right"]["aligned_rows"],540)
        self.assertEqual(result["right"]["width_px"],[8,8])
        self.assertTrue(result["right"]["candidate"])
        self.assertEqual(result["left"],margins(image,"left")["left"])

    def test_clear_sky_gradient_hud_and_scattered_edges(self):
        gradient = b"".join(b"\0"+bytes([50,y//3,135,255])*960 for y in range(540))
        scattered = b"".join(line(2+y%45) for y in range(540))
        for frame in [gradient,line(18)*269+line()*271,scattered,line(49)*540,line(1)*540]:
            self.assertFalse(margins(png(frame),"left")["left"]["candidate"])

    def test_all_filters(self):
        # Independent PNG encoding on a four-pixel prefix with changing colours.
        data = bytearray()
        expected = []
        prev = bytes(16)
        for mode in range(5):
            row = bytes((i*71+mode*83)%256 for i in range(16))
            expected.append(row)
            data.append(mode)
            for i,value in enumerate(row):
                a,b,c = row[i-4] if i>=4 else 0,prev[i],prev[i-4] if i>=4 else 0
                paeth = min((a,b,c),key=lambda p:abs(p-(a+b-c)))
                data.append((value-[0,a,b,(a+b)//2,paeth][mode])%256)
            data.extend(bytes(3840-16))
            prev = row
        data.extend(line()*535)
        self.assertEqual(list(_scanlines(png(data),4))[:5],expected)

    def test_bad_evidence(self):
        good = png(line()*540)
        for bad in [b"",good[:-1],good[:-1]+bytes([good[-1]^1]),png(line()*539),
                    png(line()*541),png(b"\x05"+line()[1:]+line()*539)]:
            with self.assertRaises(ValueError):
                margins(bad,"left")
        with self.assertRaises(ValueError):
            margins(good,"top")
