"""Visible articulated bodies for the campaign's shared combat poses."""
import pilgrim
import cantor
import host
import rites
import illuminations
import music


def cast(site):
    pilgrim.build(site.root,site.lines,initial=site.spawn[:3],yaw=site.spawn[3])
    if site.index==5:
        import coda
        cantor.build(site.root,site.lines)
        coda.build(site)
    else:
        host.build(site.root,site.lines,site.enemies)
    if site.index==0:
        import overture
        overture.build(site)
    rites.build(site)
    illuminations.build(site)
    music.build(site)
    site.lines.extend(["value.bus 0","value.heel 0","value.footfall 0"])


def scripts():
    return ["pilgrim","cantor","host","rites","panel","sound","coda_cast","present"]
