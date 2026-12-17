"""Repaint the coastal stone and wreck timber from licensed material inputs.

    python3 -B seawall_bake.py SCAN_DIRECTORY OUTPUT_DIRECTORY

The offline bake can be rerun without an internet connection. Normal project
generation copies its results. See seawall_sources.md for the source list.
"""
from math import floor, hypot
from pathlib import Path
from random import Random
import sys

from relief import png
from seawall_scan import SEA_EDGE, SEA_MATERIALS, sea_scan


def sea_grade(x):
    return min(255, max(0, round(x)))


def sea_gate(t):
    if t >= 1:
        return 1.
    if t <= 0:
        return 0.
    return t*t*(3.-2.*t)


def sea_turbulence(n, nx, ny, dice):
    """Periodic scalar field. A longer correlation along Y gives runoff."""
    def ramp(freq):
        for i in range(n):
            t = i*freq/n
            k = floor(t)
            yield k, (k+1)%freq, sea_gate(t-k)
    u = list(ramp(nx))
    lattice = [[dice.uniform(-1,1) for _ in range(nx)] for _ in range(ny)]
    for i, j, t in ramp(ny):
        line = [a*(1-t)+b*t for a,b in zip(lattice[i], lattice[j])]
        for k, m, f in u:
            yield line[k] + f*(line[m]-line[k])


def sea_age(n, key):
    """Broad water stains, wind streaks, salt crystals and finer pits."""
    toss = Random(key)
    layers = [(5,7), (15,9), (57,7), (73,67), (239,217)]
    signals = [sea_turbulence(n, w, h, Random(toss.getrandbits(31))) for w,h in layers]
    for a,b,c,d,e in zip(*signals):
        yield .62*a+.38*b+.17*d, .73*c+.28*b, .52*d+.47*e, toss.uniform(-1,1)


def sea_norm(slope_x, slope_y):
    gain = 127.5/hypot(slope_x, slope_y, 1)
    return (sea_grade(127.5+gain*slope_x), sea_grade(127.5+gain*slope_y),
            sea_grade(127.5+gain))


def sea_patinate(data, source):
    """Ageing follows the scanned height, grain direction and ambient occlusion."""
    dark, stone, timber = (source == entry for entry in SEA_MATERIALS)
    n = SEA_EDGE
    salt_colour = (197,201,187) if stone else (158,170,151)
    pigment, normal, mask = bytearray(), bytearray(), bytearray()
    field = sea_age(n, 842791+1473*SEA_MATERIALS.index(source))
    lean_x = sum(data[3])/len(data[3])
    lean_y = sum(data[4])/len(data[4])
    for values,noise in zip(zip(*data), field, strict=True):
        red,green,blue,x,y,z,height,occlusion,roughness = values
        wash,trail,powder,grain = noise
        gouge = sea_gate((187-height)/88)
        base = .46 + .54*occlusion/255
        stain = .47*wash+.39*trail+.28*powder+.187*grain
        if dark:
            # Quartz veins in the cleaved shale carry a greenish bloom.
            light = .51*green+.49*red
            r = 28+1.57*light
            g = 36+1.46*green+.24*light
            b = 42+1.34*blue+.33*light
            fissure = sea_gate((red-41)/29)
            crystal = sea_gate((stain+.29*fissure+.16*gouge-.582)*3.9)
            wet = sea_gate((wash+.154*trail+.24*gouge+.18)*1.44)
            contrast = .85+.25*gouge
            rough = 174+.68*(roughness-203)-87*wet
            depth = (243-height)*.933
        elif stone:
            # Lime leaches out along the lower lip of a bed joint. Dry
            # grains collect beside a wash instead of whitening every edge.
            r = 1.03*red+.119*green
            g = .882*green+.242*red
            b = .658*blue+.392*green+.164*red
            low = sea_gate((146-height)/42)
            crystal = sea_gate((stain+.51*low-.526)*3.675)
            wet = sea_gate((.72*wash+.48*trail+.25*low+.114)*1.72)
            contrast = .82
            rough = 195+.83*(roughness-205)-89*wet
            depth = (205-height)*1.34
        else:
            # Fibres turn silver where torn. Tar survives in the saw cuts.
            # The planks were pitched in service. Streaks of tar remain
            # longest in the grain, silvered fibres standing out between.
            fibre=sea_gate((height-153+19*powder+9*grain)/64)
            pitch=sea_gate(1.46*(.62-fibre*.48+.455*trail+.52*wash+.3*gouge))
            stain_depth=.971-.534*pitch+.062*powder
            r=(.89*red+.086*green)*stain_depth
            g=(.866*green+.127*red)*stain_depth+2*pitch
            b=(.762*blue+.158*red+.127*green)*stain_depth+6*pitch
            lifted=sea_gate((height-187)/33)
            crystal=sea_gate((stain+.16*lifted+.25*gouge-.544)*3.3)
            wet=sea_gate((wash+.41*trail+.35*gouge+.168)*1.38)
            contrast=1.48
            rough=202+1.1*(roughness-172)-77*wet+16*pitch
            depth=(236-height)*1.31
        # The same water changes value, specular width and apparent relief.
        film = wet*gouge
        grade = base*(1.042+.13*wash+.096*powder+.038*grain-.196*wet)
        frost = (.714-.384*wet)*crystal
        for v, chalk in zip((r,g,b), salt_colour):
            pigment.append(sea_grade(v*grade*(1-frost)+frost*chalk))
        h = max(11,z-127.5)
        strength = contrast*(1.-.517*film-.168*crystal)/h
        normal.extend(sea_norm((x-lean_x)*strength, (y-lean_y)*strength))
        finish = rough+26*powder+9*grain+23*crystal-23*film
        mask.extend((sea_grade(depth*(1-.28*film)-11*crystal), sea_grade(finish), 0))
    return pigment, normal, mask


def sea_publish(dst, stem, channels, panel=None):
    n = SEA_EDGE
    w = n if panel is None else n+n//2
    for i, ext in enumerate(('', '_n', '_f')):
        def rows():
            for j in range(n):
                base = channels[i][3*j*n:3*(j+1)*n]
                if panel is not None:
                    base.extend(panel[i][3*j*n//2:3*(j+1)*n//2])
                yield base
        png(dst, 'sea_'+stem+ext, w, n, rows())


def sea_bake(src, dst):
    from seawall_fittings import sea_panel
    for raw, name in zip(SEA_MATERIALS, ('shale', 'lime', 'wreck')):
        print('Preparing', raw, flush=True)
        surface = sea_patinate(sea_scan(src, raw), raw)
        sea_publish(dst, name, surface, sea_panel() if name == 'wreck' else None)


if __name__ == '__main__':
    sea_bake(Path(sys.argv[1]), Path(sys.argv[2]))
