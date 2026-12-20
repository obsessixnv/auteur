"""The living cord, rising behind the idol in the Crown Garden."""

from pathlib import Path

from authoring.architecture.space import add, sub
from grove.carve import Yard, numbers

from . import crown, ground, heart, hollow, roots, shedding, varnish
from .shared import EAST, HEART, LAMP, WEST, garden


def install(t, at):
    """Share the idol's foot on the paving, facing +Z.

    Two limbs turn about +Z in radians. The heart and light travel
    vertically, in metres. Call briarCord alongside briarKnot.
    """
    hollow.install(t,at)
    t.rows.append('value.cord_song .54\nvalue.cord_active 0\n')
    for name,p in [('west',WEST),('east',EAST),('heart',HEART),('lamp',LAMP)]:
        position=add(at,garden(p.axis))
        t.rows.append(f'{p.body}.body static\n{p.body}.position {numbers(position)}\n'
                      f'{p.body}.shape ball .01\n{p.body}.collision off\n'
                      f'{p.body}.opacity unseen\n')
        data=dict(body=p.body,cut=p.cut,crown=p.crown)
        if p in (WEST,EAST):
            data['leaves']=shedding.install(t,at,p)
        t.mark('cord_'+name,position,**data)


class Graft(Yard):
    start = 34100
    limit = 35500

    def point(self, p):
        return sub(self.layout(p),self.origin)

    def draw(self, anchor, sculpt, *args, metric=False):
        begin=len(self.files)
        self.layout=(lambda p:p) if metric else garden
        pivot=self.layout(anchor.axis) if anchor else (0,0,0)
        self.place(pivot,(0,0,0),0,1)
        sculpt(self,*args)
        self.finish()
        for item in self.files[begin:]:
            item['anchor']=anchor

    def bind(self, at):
        rows=[]
        for item in self.files:
            who,mat,anchor=item['id'],item['surface'],item['anchor']
            rows.extend([f'{who}.mount {anchor.body if anchor else 9000}',
                         f'{who}.position {numbers((0,0,0) if anchor else at)}',
                         f"{who}.model {item['model']}"])
            if mat.tint != (1,1,1):
                rows.append(f'{who}.colour {numbers(mat.tint)}')
            if mat.relief:
                rows.append(f'{who}.relief {mat.relief}')
            if mat.emission:
                rows.extend([f'{who}.emission {numbers(mat.emission)}',
                             f'{who}.fade cord_song'])
            if anchor==LAMP:
                rows.extend([f'{who}.light 1 .621 .317 10990 4.86',
                             f'{who}.show cord_song'])
        return ''.join(line+'\n' for line in rows)


def bake(dest:Path, at, *, draft:bool) -> str:
    """The origin and ID range match install. Each mounted limb owns its pivot."""
    folder=dest/'cord'
    folder.mkdir(parents=True,exist_ok=True)
    yard=Graft(folder,draft)
    yard.draw(None,roots.foundation)
    yard.draw(None,ground.litter)
    yard.draw(None,hollow.cambium,metric=True)
    yard.draw(None,ground.windrow,metric=True)
    yard.draw(WEST,crown.bough,-1)
    yard.draw(EAST,crown.bough,1)
    yard.draw(HEART,heart.amber)
    yard.draw(LAMP,heart.spark)
    shedding.bake(yard)
    varnish.paint(yard)
    return yard.bind(at)
