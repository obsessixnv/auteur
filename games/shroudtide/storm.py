"""Light, horizon and near-ground haze shared by gameplay and inspection cameras."""
from pathlib import Path
import shutil


def art(models):
    shutil.copyfile(Path(__file__).with_name("stormbreak.png"), models/"stormbreak.png")


def light(site):
    inside=site.level=="dock"
    base=4.4 if site.level=="crown" else site.layout["floors"][0]["y1"]-1.6
    # The low sun leaves a tarred suit unreadable under the sail. Two dim,
    # non-shadowing bounce sources follow the portrait and the chase lens.
    site.body(10,None,light=(.872,.937,1,35400,4.31),shape="ball .001")
    site.body(11,None,light=(1,.811,.58,20700,3.38),shape="ball .001")
    site.lines.extend([
        "world.horizon models/stormbreak.png 360 .811 43 blend 9",
        "world.sun -.341 .166 -.925 1 .81 .624 "+("6600" if inside else "9040"),
        "world.ambient .694 .801 .839 "+("251" if inside else "598"),
        "world.skylight "+(".64" if inside else "1.095"),
        "world.fog .33 .419 .462 "+(".013" if inside else ".0035"),
        f"world.mist .442 .558 .602 .018 {base:.3f} 2.9 1.28 .095",
        "world.focus focus iris",
        "world.particles soft"])
    if not inside:
        site.lines.extend(["world.weather rain .38 4.27 .49","world.reflections on",
                           "world.ripples 1.13 .254"])
