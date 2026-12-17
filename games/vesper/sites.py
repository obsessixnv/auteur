"""Hand-authored encounters and floor plans in metres. Advance toward negative Z."""
from math import pi
from stone import Plan


class District(Plan):
    def enemy(self,x,z,kind="votary",*,watch=0,seal=0,facing=pi,range_=15,roam=0):
        self.enemies.append(dict(x=x,z=z,y=self.elevation(x,z),kind=kind,watch=watch,
                                 seal=seal,yaw=facing,range=range_,roam=roam))

    def lamp(self,x,z):
        self.lamps.append([x,self.elevation(x,z),z])
        self.exclude(x,z,1.14,1.14,.72)

    def memory(self,x,z,name,*,kind="fragment",watch=0,seal=0,requires=0):
        self.memories.append(dict(x=x,z=z,y=self.elevation(x,z),name=name,kind=kind,
                                  watch=watch,seal=seal,requires=requires))
        width=1.64 if kind=="bell" else .77
        self.exclude(x,z,width,width,.74)

    def door(self,x,z,width,need,*,depth=.55,side=False):
        self.doors.append(dict(x=x,z=z,y=self.elevation(x,z),width=width,depth=depth,
                               side=side,need=need))

    def portal(self,x,z):
        self.exit=(x,z-2.)
        for sign in (-1,1):
            self.exclude(x+sign*12.25,z-.65,19.5,6.6,20,y=self.elevation(x,z))
            self.exclude(x+sign*9.55,z+1.3,9.3,6.7,30,y=self.elevation(x,z))


def road(root):
    """The ceremonial road crosses an ossuary before its last bridge."""
    s=District(root,"The funeral road",0,(0,-5,166,0))
    s.floor(-10,147,10,174,-5)
    s.floor(-5.4,116,5.4,147,-2,-5)
    s.floor(-16,96,16,116,-2)
    s.props["crossing"]=len(s.ground)
    s.floor(-30,84,30,96,-2)
    s.floor(-42,78,-30,105,-2)
    s.floor(30,78,42,105,-2)
    s.floor(-13,70,13,84,-2)
    s.floor(-6.3,48,6.3,70,0,-2)
    s.floor(-6.3,24,6.3,48)
    s.floor(-20,-4,20,24)
    s.lamp(3,158)
    s.lamp(-3.1,74)
    s.portal(0,0)
    s.door(0,.35,5.14,3)
    s.memory(3.2,150,"remnant")
    s.memory(-36,82,"west",kind="bell",watch=1,seal=1)
    s.memory(36,82,"east",kind="bell",watch=2,seal=2)
    s.memory(-11,111,"letter",kind="flask",seal=4)
    s.enemy(-1.35,135,roam=1.5)
    s.enemy(2.4,114,"hound",range_=13)
    s.enemy(-5.8,107,roam=3)
    s.enemy(-24,92,"hound",facing=-pi/2,range_=15,watch=1)
    s.enemy(-35,87,watch=1,facing=-pi*.63)
    s.enemy(21,88,watch=2,facing=pi/2)
    s.enemy(34,90,"singer",watch=2,facing=pi/2,range_=18)
    s.enemy(2,56,"hound",range_=15)
    s.enemy(-2,52,"hound",range_=16)
    s.enemy(-1,15,"beadle",watch=3,range_=22,roam=3)
    s.memory(14,8,"firstvow",kind="flask",seal=8)
    for x,z,w,d in [(-6,159,1.3,3.8),(7.5,151,1.25,4.2),
                    (-4,121,1.45,3.1),(8,106,2.1,4.4),(-9,100,2.6,2.4),
                    (-17,86,1.7,2),(17,94,1.7,2),(-37,97,2.5,2.5),(37,97,2.5,2.5),
                    (-8,78,2,2),(8,78,2,2),(-4.9,37,1.45,3.5),(-12,18,2,2),(12,18,2,2)]:
        s.exclude(x,z,w,d,2)
    return s


def ward(root):
    """Two linked streets wrap a collapsed bell foundry. Pass either watch."""
    s=District(root,"The widow's ward",1,(0,0,124,0))
    s.floor(-17,106,17,134)
    s.floor(-30,96,30,106)
    for arm in (-30,18):
        s.floor(arm,64,arm+12,76,3)
        s.floor(arm,76,arm+12,96,3,0)
    s.floor(-55,64,-30,76,3)
    s.floor(30,64,55,76,3)
    s.floor(-55,34,-43,64,3)
    s.floor(43,34,55,64,3)
    s.floor(-55,16,-31,34,3)
    s.floor(31,16,55,34,3)
    s.floor(-43,41,43,53,3)
    s.floor(-31,20,31,32,3)
    s.floor(-16,32,16,41,3)
    s.floor(-5,53,5,72,3)
    s.floor(-10,-5,10,20,3)
    s.lamp(-5,122)
    s.lamp(0,63)
    s.portal(0,0)
    s.door(0,1.2,5.14,3)
    s.memory(-50,21,"chain",kind="bell",watch=1,seal=1)
    s.memory(50,21,"anvil",kind="bell",watch=2,seal=2)
    s.memory(4,70,"ingot",kind="boon",seal=4)
    s.memory(12,115,"pledge")
    s.enemy(-1,107,"votary")
    s.enemy(10,99,"hound",range_=12)
    s.enemy(-24,88,"singer",range_=17,roam=2)
    s.enemy(25,82,"beadle",roam=2)
    for sign,group in ((-1,1),(1,2)):
        s.enemy(sign*40,70,"hound",facing=sign*pi/2)
        s.enemy(sign*50,51,"votary",roam=2)
        s.enemy(sign*48,28,"beadle" if sign<0 else "singer",watch=group)
        s.enemy(sign*38,22,"hound",facing=-sign*pi/2,watch=group)
        s.enemy(sign*19,46,"hound",range_=12,roam=3)
        s.enemy(sign*12,24,"singer" if sign<0 else "votary",range_=15)
    s.enemy(0,10,"beadle")
    return s


def nave(root):
    s=District(root,"Reliquary of names",2,(0,0,110,0),inside=True)
    s.floor(-12,90,12,120)
    s.floor(-9,30,9,90)
    for sign in (-1,1):
        a,b=sorted([sign*9,sign*21])
        s.floor(a,30,b,90)
        a,b=sorted([sign*21,sign*45])
        s.floor(a,54,b,66)
        a,b=sorted([sign*33,sign*45])
        s.floor(a,66,b,84)
        s.exclude(14*sign,38,2.2,2.2,9)
        for z in range(36,90,6):
            s.exclude(sign*9,z,1.22,1.22,10)
    s.floor(-18,6,18,30)
    s.floor(-6,-6,6,6)
    s.portal(0,0)
    s.lamp(4,106)
    s.lamp(-9,26)
    s.memory(-4,94,"glass")
    for x,z,group,name in ((-39,78,1,"child"),(39,78,2,"mother"),(0,14,3,"silence")):
        s.memory(x,z,name,kind="bell",seal=1<<(group-1),watch=group,requires=3 if group==3 else 0)
    s.door(0,.8,5.14,7)
    s.memory(-17,33,"prayer",kind="flask",seal=8)
    s.enemy(0,89,"singer",range_=17)
    s.enemy(2,78,"votary")
    s.enemy(-3,74,"votary")
    for sign,group in ((-1,1),(1,2)):
        s.enemy(sign*19,62,"hound",facing=sign*pi/2)
        s.enemy(sign*34,60,"votary",facing=sign*pi/2,watch=group)
        s.enemy(sign*40,74,"beadle" if sign>0 else "singer",watch=group,facing=0,range_=14)
        s.enemy(sign*5,43,"votary")
    s.enemy(-4,19,"beadle",watch=3)
    s.enemy(6,16,"singer",watch=3)
    return s


def flood(root):
    s=District(root,"The drowned court",3,(0,1,118,0))
    s.floor(-12,98,12,128,1)
    s.floor(-5,76,5,98,-2,1)
    s.floor(-32,50,32,76,-2)
    s.floor(-46,17,-32,67,-2)
    s.floor(32,17,46,67,-2)
    s.floor(-32,17,32,34,-2)
    s.floor(-6,34,6,50,-2)
    s.floor(-6,4,6,17,1,-2)
    s.floor(-6,-5,6,4,1)
    s.portal(0,0)
    s.lamp(-3,111)
    s.lamp(-2,46)
    s.memory(10,122,"mirror")
    s.memory(0,63,"boat",kind="boon",seal=4)
    s.door(0,0,5.14,3)
    s.door(0,36,12,3)
    for sign,group in ((-1,1),(1,2)):
        s.memory(sign*40,25,"sisters" if sign<0 else "tide",kind="bell",watch=group,seal=group)
        s.enemy(sign*16,60,"hound",roam=2,facing=sign*pi/2)
        s.enemy(sign*26,56,"singer",facing=sign*pi/2)
        s.enemy(sign*40,53,"hound",watch=group,range_=12)
        s.enemy(sign*38,29,"beadle",watch=group,range_=19)
        s.enemy(sign*30,22,"votary",watch=group,range_=19)
    s.enemy(-1,93,"votary")
    s.enemy(0,20,"beadle",range_=12)
    return s


def stair(root):
    s=District(root,"Ascent of the condemned",4,(-6,-9,109,0))
    s.floor(-12,97,12,118,-9)
    # The long western arm rises in two steep flights.
    s.floor(-12,80,0,97,-4,-9,treads=35)
    s.floor(-45,68,0,80,-4)
    s.floor(-45,80,-33,92,-4)
    s.floor(-45,42,-33,68,1,-4,treads=42)
    s.floor(-45,30,45,42,1)
    s.floor(10,42,22,65,1)
    s.floor(33,18,45,30,6,1,treads=33)
    s.floor(15,6,45,18,6)
    s.floor(-15,-8,15,18,6)
    s.portal(0,0)
    s.door(0,1,5.14,1)
    s.lamp(-3.76,103)
    s.lamp(13,50)
    s.memory(-39,86,"ash",kind="boon",seal=2)
    s.memory(17,62,"covenant",kind="flask",seal=4)
    s.memory(0,33,"hand",kind="bell",seal=1,watch=1)
    s.enemy(-6,83,"votary")
    s.enemy(-26,73,"beadle",facing=-pi/2)
    s.enemy(-40,58,"hound")
    s.enemy(-38,37,"singer")
    s.enemy(-14,38,"hound",facing=-pi/2,watch=1)
    s.enemy(4,36,"beadle",facing=pi/2,watch=1)
    s.enemy(34,34,"votary",facing=pi/2)
    s.enemy(39,18,"singer")
    s.enemy(15,12,"hound",facing=pi/2)
    s.enemy(3,13,"beadle",facing=pi/2)
    return s


def summit(root):
    s=District(root,"The last vesper",5,(0,0,16,0))
    s.floor(-21,-21,21,21)
    s.exit=(0,-16)
    s.exclude(0,-16,1.64,1.64,.74)
    s.enemy(0,-6,"cantor",range_=55)
    return s


CHAPTERS = (road,ward,nave,flood,stair,summit)
NAMES = ("road","ward","nave","flood","stair","summit")
