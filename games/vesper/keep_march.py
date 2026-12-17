"""Castle outworks and the steep city on either side of the funeral road."""
from math import pi,sin

from workshop import art
import keep_portal
import keep_walls
import keep_march_porch as porch
from keep_castle import Keep
from keep_march_stone import Ashlar,install
from keep_march_quarry import Quarry
import keep_march_eaves as eaves
from keep_march_patina import Patina
import keep_march_ranges as ranges
import keep_march_citadel as citadel


class RoadKeep(Keep):
    def __init__(self,root,lines):
        super().__init__(root,lines)
        for sheet in ('stone','patina','course'):
            install(self.models,sheet)

    def gate(self,x,y,z,yaw=0):
        group=(x,y,z,yaw)
        self._emit(group,(0,0,0),'march_narthex',porch.narthex)
        self._emit(group,(0,0,0),'march_archivolts',porch.archivolts)
        self._emit(group,(0,0,0),'march_screen',porch.screen,glow=True)

        def add(dx,dz,method,*args):
            method(*art.add((x,y,z),art.yaw(yaw,(dx,0,dz))),yaw,*args)

        for side in (-1,1):
            self._emit(group,(side*5.16,0,0),'march_reliquary',porch.reliquary,glow=True)
            self._emit(group,(side*5.16,2.911,2.802),'cresset',keep_portal.cresset,
                       glow=True,light=(1,.434,.148,36100,8))
            add(9.78*side,-1.87,self.tower,1 if side<0 else 2)
            add(16.944*side,-2.36,self.wall)
            add(19.142*side,-.96,self.turret)
            self._emit(group,(13.831*side,0,-1.029),'flyer',keep_walls.flyer,
                       0 if side>0 else pi)

    def tower(self,x,y,z,yaw=0,floors=1):
        sign=-1 if x<0 else 1
        if z==-1.87 and abs(x)==9.78:
            import keep_march_clock as clock
            return clock.build(self,(x,y,z,yaw),floors)
        if z==56 and abs(x)==24:
            import keep_march_crossing as crossing
            return crossing.transept(self,(x,y,z,yaw))
        if z==62 and abs(x)==20:
            import keep_march_crossing as crossing
            return crossing.sanctuary(self,(x,y,z,yaw))
        if z in (111,85) and abs(x)==49:
            import keep_march_foundry as foundry
            return foundry.wing(self,(x,y,z,yaw))
        if z<0:
            return citadel.palace(self,(x,y,z,yaw),floors)
        if z>185:
            if abs(x)<10:
                return citadel.city_gate(self,(x,y,z,yaw))
            variant=2 if floors else 1
            turn=0
        elif z>126:
            if abs(x)<20:
                variant=(0 if z>147 else 1) if sign<0 else (3 if z>147 else 2)
                turn=pi if sign*sin(yaw)>0 else 0
            else:
                variant=(round((z-128)/8.6)+sign)%4
                turn=-sign*pi/2
                if variant==2 and floors==1:variant=3
        elif 49<z<61 and abs(x)>29:
            variant=1 if abs(x)>48 else 2
            turn=0
        else:
            return super().tower(x,y,z,yaw,floors)
        group=(x,y,z,yaw)
        setback=-1.42 if z>126 and abs(x)<20 else 0
        def part(label,h,wall,fn,*args,spin=0,glow=0):
            def model():
                close=wall and h==0 and bool(setback)
                m=Quarry(244+variant) if close else Ashlar() if wall else Patina()
                with m.at(0,0,0,turn-spin):
                    with m.at(0,0,setback):
                        fn(m,*args)
                        if close:
                            eaves.frontage(m,variant)
                return m
            phase=round((turn-spin)*4/pi)%8
            self._emit(group,(0,h,0),f'march_{label}_{phase}'+('_outer' if setback else ''),model,spin,glow)
        kind=0 if variant in (0,3) else 1
        part('court'+str(kind),0,True,ranges.masonry,kind,True)
        part('balcony'+str(variant),0,False,ranges.market,variant,True,bool(setback),glow=.62)
        h=19.8
        for i in range(floors):
            part('clerestory',h,True,ranges.masonry,1)
            part('row',h,False,ranges.market,1,spin=i*pi/4,glow=.52)
            h+=7.4
        part('roof'+str(variant),h,False,ranges.peak,variant,glow=.46)

    def turret(self,x,y,z,yaw=0):
        if z==7 and abs(x)==16:
            import keep_march_parvis as porch
            side=1 if x>0 else -1
            name='march_parvis_east' if x>0 else 'march_parvis_west'
            group=(x,y,z,yaw)
            self._emit(group,(0,0,0),name,lambda:porch.pier(side))
            self._emit(group,(0,0,0),name+'_roof',lambda:porch.lantern(side),glow=.68)
            return
        if 39<z<47:
            group=(x,y,z,yaw)
            index=round((abs(x)-27)/14)
            label=f'march_estate_{index}'
            self._emit(group,(0,0,0),label,lambda:citadel.thalweg(index))
            self._emit(group,(0,0,0),label+'_roof',lambda:citadel.rafters(index),glow=.391)
            return
        if z<0:
            import keep_march_parvis as porch
            side=1 if x>0 else -1
            name='march_beacon_east' if side>0 else 'march_beacon_west'
            group=(x,y,z,yaw)
            self._emit(group,(0,0,0),'march_sentinel',porch.sentinel)
            self._emit(group,(0,0,0),name,lambda:porch.beacon(side),glow=.636)
            return
        if z<120:
            return super().turret(x,y,z,yaw)
        group=(x,y,z,yaw)
        self._emit(group,(0,0,0),'march_bearing',ranges.abutment)
        self._emit(group,(0,0,0),'march_shoring',ranges.roots)

    def wall(self,x,y,z,yaw=0):
        import keep_march_parvis as porch
        high=abs(x)<21
        name='march_high' if high else 'march_low'
        group=(x,y,z,yaw)
        self._emit(group,(0,0,0),name,lambda:porch.ward_wall(high))
        self._emit(group,(0,0,0),name+'_roof',lambda:porch.gallery(high),glow=.67)
