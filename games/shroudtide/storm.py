"""Light, horizon and near-ground haze shared by gameplay and inspection cameras."""
from pathlib import Path
import shutil


def art(models):
    shutil.copyfile(Path(__file__).with_name("stormbreak.png"), models/"stormbreak.png")


def light(site):
    inside=site.level=="dock"
    foot=site.layout["floors"][0]["y1"]
    site.lines.extend([
        "world.horizon models/stormbreak.png 360 .811 43 blend 9",
        "world.sun -.341 .166 -.925 1 .81 .624 "+("7200" if inside else "12800"),
        "world.ambient .611 .76 .823 "+("161" if inside else "315"),
        "world.skylight "+(".435" if inside else ".813"),
        "world.fog .33 .419 .462 "+(".013" if inside else ".0042"),
        f"world.mist .442 .558 .602 .018 {foot-1.6:.3f} 2.9 1.28 .095",
        "world.halos .71",
        "world.focus focus iris",
        "world.particles soft"])
    if not inside:
        site.lines.extend(["world.weather rain .38 4.27 .49","world.reflections on",
                           "world.ripples 1.13 .254"])
