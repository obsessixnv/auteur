"""The last vesper. The walkable roof and the bell come from the campaign."""
import oculus_dial
import oculus_surface
import oculus_rim
import oculus_skyline
import oculus_mourners


def summit(s):
    oculus_surface.prepare(s.root/"models")
    oculus_dial.pave(s)
    oculus_rim.skirt(s)
    oculus_skyline.clock_houses(s)
    oculus_mourners.mourners(s)
