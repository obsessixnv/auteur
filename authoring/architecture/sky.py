"""An optional seamless equirectangular strip for light and reflected colour."""

from array import array
from math import cos, exp, pi, sin, tau
from random import Random

from .materials import _byte, _clamp, _colour, _noise, png
from .space import count, fields, scalar, seed_for, unit


def sky(folder, settings, sun, seed):
    fields(settings, ("zenith", "horizon", "ground", "cloud"), ("cover", "width"))
    zenith, horizon, ground, cloud = (_colour(settings[k]) for k in
                                      ("zenith", "horizon", "ground", "cloud"))
    cover = scalar(settings.get("cover", .5), 0, 1)
    n = count(settings.get("width", 1024), 128, 2048)
    if n%4:
        raise ValueError("sky width must be a multiple of four")
    rng = Random(seed_for(seed, "horizon"))
    sx, sy, sz = unit(sun[:3])
    light = sun[3:6]
    lon = [tau*((i+.5)/n-.5) for i in range(n)]
    azimuth = [sx*sin(a)-sz*cos(a) for a in lon]
    # The same optical thickness controls both the illuminated fringes and
    # the shadows. Compress layers toward the horizon as they recede.
    thickness = array("f", [0.])*(n*n//4)
    for i, amplitude in enumerate((.5, .31, .19, .126, .065, .038, .017)):
        noise = _noise(n, rng, 7*2**i, 14*2**i, n//4)
        for k, value in enumerate(noise):
            thickness[k] += amplitude*value
    pixels = bytearray()
    for j in range(n//4):
        pitch = pi/2 - tau*(j+.5)/n
        h, radius = sin(pitch), cos(pitch)
        y = int((n//4-1)*(1-h**.68))
        fade = _clamp(h*7)*_clamp((1-h)*6)
        gradient = 1-exp(-h*2.7)
        air = [a+(b-a)*gradient for a, b in zip(horizon, zenith)]
        for i, lx in enumerate(azimuth):
            angle = max(0., 1 - (sy*h + radius*lx))
            sunlight = exp(-angle*3)
            glow = 112*exp(-angle*55) + 205*exp(-angle*10600)
            density = thickness[n*y+i] + cover*1.25 - .57
            opacity = _clamp(.36+2.55*density)*fade
            bright = 27*(1-gradient) + 49*(1-density) + 28*sunlight
            for k in range(3):
                sky_light = air[k]+light[k]*(sunlight*77 + glow)
                cloud_light = cloud[k] + bright*light[k] + glow*.42
                pixels.append(_byte(sky_light+opacity*(cloud_light-sky_light)))
    for j in range(n//4):
        blend = exp(-19*(j+.5)/n)
        pixels.extend(bytes(_byte(g+(h-g)*blend) for h, g in zip(horizon, ground))*n)
    (folder/"sky.png").write_bytes(png(n, n//2, pixels))
