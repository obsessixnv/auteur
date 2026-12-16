"""Vesper Keep. Static scenery assemblies. Yaw is in radians, front faces +Z."""
from math import pi
from pathlib import Path
import shutil

from workshop import art
import keep_portal
import keep_belfry
import keep_walls
import keep_vault


class Keep:
    def __init__(self, root:Path, lines:list[str]):
        self.models = root/'models'
        self.models.mkdir(exist_ok=True)
        art.MODELS = self.models
        self.lines = lines
        self.next = 1000
        self.built = set()
        for sheet in ('ashlar','tracery'):
            for ext in ('','_normal','_finish'):
                name = 'keep_'+sheet+ext+'.png'
                shutil.copyfile(Path(__file__).with_name(name), self.models/name)

    def _emit(self, group, offset, name, model, spin=0, glow=False, light=None):
        art.MODELS = self.models
        if name not in self.built:
            model().export(name,'Vesper Keep '+name.replace('_',' '))
            self.built.add(name)
        key = self.next
        assert key < 4000
        self.next += 1
        x,y,z,yaw = group
        position = art.add((x,y,z),art.yaw(yaw,offset))
        self.lines += [f'{key}.body static',f'{key}.shape box 1 1 1',
                       f'{key}.position '+art.numbers(position),f'{key}.collision off',
                       f'{key}.model models/keep_{name}.gltf']
        if yaw+spin:
            self.lines.append(f'{key}.rotation '+art.numbers(art.turn(yaw+spin)))
        if glow:
            emission = (4*glow,2.48*glow,2.1*glow)
            self.lines.append(f'{key}.emission '+art.numbers(emission)+' mask')
        if light:
            self.lines.append(f'{key}.light '+art.numbers(light))
        return key

    def gate(self,x,y,z,yaw=0):
        group = (x,y,z,yaw)
        self._emit(group,(0,0,0),'portal',keep_portal.mass)
        self._emit(group,(0,0,0),'archivolts',keep_portal.passage)
        self._emit(group,(0,0,0),'rose',keep_portal.gable,glow=True)
        def add(dx,dz,method,*args):
            method(*art.add((x,y,z),art.yaw(yaw,(dx,0,dz))),yaw,*args)

        for side in (-1,1):
            self._emit(group,(side*5.16,0,0),'buttress',keep_portal.pier,glow=True)
            self._emit(group,(side*5.16,2.911,2.802),'cresset',keep_portal.cresset,
                       glow=True,light=(1,.434,.148,36100,8))
            add(9.78*side,-1.87,self.tower,1 if side<0 else 2)
            add(16.944*side,-2.36,self.wall)
            add(19.142*side,-.96,self.turret)
            self._emit(group,(13.831*side,0,-1.029),'flyer',keep_walls.flyer,
                       0 if side>0 else pi)

    def tower(self,x,y,z,yaw=0,floors=1):
        """Centred octagon. Body radius 4.39 m. Each belfry storey adds 7.4 m."""
        group = (x,y,z,yaw)
        self._emit(group,(0,0,0),'tower',keep_belfry.shell)
        self._emit(group,(0,0,0),'apron',keep_belfry.apron,glow=.81)
        h = keep_belfry.HEIGHT
        for i in range(floors):
            self._emit(group,(0,h,0),'drum',keep_belfry.drum)
            self._emit(group,(0,h,0),'gallery',keep_belfry.gallery,i*pi/4,.85)
            h += keep_belfry.STOREY
        self._emit(group,(0,h,0),'spire',keep_belfry.crown,glow=True)

    def wall(self,x,y,z,yaw=0):
        """Crenellated curtain, 8 m wide, front face at z=0 and rear at z=-2.46."""
        group = (x,y,z,yaw)
        self._emit(group,(0,0,0),'curtain',keep_walls.curtain)
        self._emit(group,(0,0,0),'parapet',keep_walls.battlements,glow=True)

    def turret(self,x,y,z,yaw=0):
        """Slender watch turret. Radius 2 m, 24.3 m to the tip."""
        group = (x,y,z,yaw)
        self._emit(group,(0,0,0),'turret',keep_walls.watch)
        self._emit(group,(0,0,0),'cap',keep_walls.watch_cap,glow=True)

    def bay(self,x,y,z,yaw=0,blind=False,glass='red'):
        """Solid wall 6 × 12 m. Ashlar front at z=0. The carvings project 45 cm."""
        group = (x,y,z,yaw)
        self._emit(group,(0,0,0),'wall',keep_vault.wall)
        assert glass in ('red','amber','moon')
        name = 'blind' if blind else 'lights_'+glass
        self._emit(group,(0,0,0),name,lambda:keep_vault.bay(blind,glass),
                   glow=0 if blind else .71)

    def arcade(self,x,y,z,yaw=0):
        """Two-sided 6 × 12 m bay. 4.4 m opening with the crown 8.2 m up."""
        group = (x,y,z,yaw)
        self._emit(group,(0,0,0),'open',keep_vault.arcade)
        self._emit(group,(0,0,0),'impost',keep_vault.impost)

    def vault(self,x,y,z,yaw=0,width=6):
        """Ground-centred roof. Width along X, 6 m along Z, boss at 11.46 m."""
        assert width in (6,12,18,24)
        group = (x,y,z,yaw)
        self._emit(group,(0,0,0),f'web{width}',lambda:keep_vault.web(width))
        self._emit(group,(0,0,0),f'ribs{width}',lambda:keep_vault.ribs(width))

    def pier(self,x,y,z,yaw=0):
        """Freestanding 8.69 m support on a 1.38 m wide base."""
        self._emit((x,y,z,yaw),(0,0,0),'pier',keep_vault.pier)

    def chandelier(self,x,y,z,yaw=0):
        """Hang from the apex of a vault at the same floor coordinate."""
        self._emit((x,y,z,yaw),(0,6.024,0),'chandelier',keep_vault.chandelier,
                   glow=3,light=(1,.534,.223,185000,17))

    def sconce(self,x,y,z,yaw=0):
        """Lamp projecting from a wall. Supply the foot of the wall."""
        self._emit((x,y,z,yaw),(0,2.822,.806),'cresset',keep_portal.cresset,
                   glow=1.2,light=(1,.41,.162,52200,8.2))
