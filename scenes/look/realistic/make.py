"""Rebuild all geometry, recipes, colour, roughness and normal maps offline."""
from craft import camera
from timber import wood, bench
from chart import chart, sheet
from compass import dial, brass, pointer, instrument
from enamel import enamel, coffee, mug
from kit import duck, hide, lacquer, canvas_kit, pencil


def scene():
    bench()
    sheet()
    instrument()
    mug()
    canvas_kit()
    pencil()
    camera()


if __name__ == "__main__":
    wood()
    chart()
    dial()
    brass()
    pointer()
    enamel()
    coffee()
    duck()
    hide()
    lacquer()
    scene()
