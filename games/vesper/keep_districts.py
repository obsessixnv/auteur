"""Static scenery for the Reliquary and Ward. Plans supply all walkable ground."""
from math import pi


def boundary(s):
    """Merge exposed edges of adjacent floor rectangles, retaining the inside facing."""
    spans = {}
    for axis in (0,1):
        across=1-axis
        cuts=sorted({floor[i] for floor in s.ground for i in (axis,axis+2)})
        for a,b in zip(cuts,cuts[1:]):
            middle=(a+b)*.5
            edge={}
            for rect in s.ground:
                if rect[axis]<middle<rect[axis+2]:
                    for i,side in ((across,1),(across+2,-1)):
                        edge[rect[i]]=edge.get(rect[i],0)+side
            for line,side in edge.items():
                if side:
                    chain=spans.setdefault((axis,line,side),[])
                    if chain and chain[-1][1]==a:
                        chain[-1][1]=b
                    else:
                        chain.append([a,b])
    for (axis,line,side),runs in sorted(spans.items()):
        for a,b in runs:
            yield axis,line,side,a,b


def fixture(s, name, model, x, y, z, turn=0, glow=False, light=None):
    return s.keep._emit((x,y,z,turn),(0,0,0),name,model,glow=glow,light=light)


def candles(s, x, z, turn=0, *, variant=0):
    """Place a rack on the supplied floor, sharing a pool of warm light."""
    from keep_lancet import votives
    y=s.elevation(x,z)
    fixture(s,'votives'+str(variant),lambda:votives(variant),
            x,y+.989,z,turn,3.8,(1,.474,.153,41900,6.6))
    w,d=(.966,2.254) if abs(turn)==pi/2 else (2.254,.966)
    s.exclude(x,z,w,d,1.83)


def nave(s):
    """The Reliquary of Names. Its two transepts overlook the twin chapels."""
    import keep_portal as portal
    import keep_lancet as lancet
    import keep_reliquary as shrine
    import keep_sanctuary as sanctuary
    import keep_vault as vault
    k=s.keep
    lancet.prepare(k)
    # Give the long central axis depth while preserving the dark side aisles.
    for i,line in enumerate(s.lines):
        if line.startswith("world.fog "):
            s.lines[i]="world.fog .22 .174 .226 .0205"

    # Drop a return on every outside edge, also along the short shoulders
    # at the two ends of the ambulatory. Leave all the internal joins open.
    for axis,line,side,a,b in boundary(s):
        turn = side*pi/2 if axis else (0 if side>0 else pi)
        mid=(a+b)*.5
        w=b-a
        if axis:
            s.exclude(line-.19*side,mid,1.29,w,12,y=0)
        else:
            s.exclude(mid,line-.19*side,w,1.29,12,y=0)
        if not axis and line==-6:
            sanctuary.descent(s)
            continue
        if not axis and line==84:
            fixture(s,'chapel',shrine.rose_end,mid,0,line,turn,1.12)
            for x in (mid-3,mid+3):
                fixture(s,'wall',vault.wall,x,0,line,turn)
            continue
        while a<b:
            width=min(6,b-a)
            c=a+width/2
            x,z=(line,c) if axis else (c,line)
            if width<6:
                fixture(s,'panel',shrine.panel,x,0,z,turn)
            else:
                glass = 'moon' if x<0 else 'amber'
                if abs(x)<32 and (int(z//6)%2 or not axis):
                    glass='red'
                blind = (abs(x)<31 and int((z+x)//6)%4==2)
                lancet.bay(k,x,z,turn,blind,glass)
            a+=width

    # Higher clerestory down the central vault. Both ends are open arches.
    for z in range(93,120,6):
        k.vault(0,0,z,width=24)
    for z in range(33,90,6):
        k.vault(0,4.35,z,width=18)
    for z,turn in ((30,0),(90,pi)):
        fixture(s,'crossing',shrine.crossing,0,0,z)
        for x in (-6,0,6):
            fixture(s,'upper',shrine.gallery,x,12,z,turn,.74)
    for sign in (-1,1):
        turn=-sign*pi/2
        for z in range(33,90,6):
            k.vault(15*sign,0,z,width=12)
            x=9*sign
            # 61 cm on either end of the opening matches the plan's piers.
            fixture(s,'arcade',lambda:vault.arcade(2.39),x,0,z,turn)
            fixture(s,'columns',lancet.pilasters,x,0,z,turn)
            fixture(s,'upper',shrine.gallery,x,12,z,turn,.74)
        for z in (30.305,89.695):
            s.exclude(9*sign,z,1.22,.61,10)
        fixture(s,'cenotaph',shrine.cenotaph,14*sign,0,38,glow=.67)
        for z in (57,63):
            k.vault(33*sign,0,z,width=24)
        for z in (69,75,81):
            k.vault(39*sign,0,z,width=12)

    # Above the third bell, a single vaulted canopy spans the crossing.
    fixture(s,'ciborium',shrine.canopy,0,0,18)
    fixture(s,'fan',shrine.fan,0,0,18,glow=1.48)
    for z in (-3,3):
        k.vault(0,0,z,width=12)
    fixture(s,'portal',portal.mass,0,0,0)
    fixture(s,'archivolts',portal.passage,0,0,0)
    for sign in (-1,1):
        fixture(s,'buttress',portal.pier,sign*5.16,0,0,glow=True)
        fixture(s,'cresset',portal.cresset,sign*5.16,2.911,2.802,glow=True,
                light=(1,.434,.148,36100,8))

    # Processional lights. Fixtures are placed outside the main fighting line.
    for z in (99,111):
        k.chandelier(0,0,z)
    fixture(s,'corona',shrine.corona,0,6.268,63,glow=3.15,
            light=(1,.508,.23,192000,18))
    for z in (39,81):
        k.chandelier(0,4.35,z)
    for sign in (-1,1):
        turn=-sign*pi/2
        for z in (42,54,66,78):
            k.sconce(sign*8.53,.78,z,turn)
        for z in (36,48,72,84):
            candles(s,7.233*sign,z,variant=(z//12)%2)
        for z in (96,108,116):
            k.sconce(sign*11.688,.78,z,turn)
        for z in (36,48,72,84):
            k.sconce(sign*20.694,.78,z,turn)
        for z in (12,24):
            k.sconce(sign*17.697,.78,z,turn)
        k.chandelier(15*sign,0,45)
        k.chandelier(15*sign,0,75)
        k.chandelier(33*sign,0,57)
        k.chandelier(39*sign,0,69)
        for x in (35.8,39,42.2):
            candles(s,sign*x,82.938,pi,variant=int(x)%2)
        for x in (8,12.1,16.2):
            candles(s,sign*x,7.038,variant=int(x)%2)
        for x in (23,31,42):
            candles(s,sign*x,55.087,variant=int(x)%2)
        for x,z in ((10.979,101.74),(19.914,42.66),(17.033,16.376)):
            fixture(s,'lectern',shrine.lectern,x*sign,0,z,turn)
            s.exclude(x*sign,z,1.046,5.938,2.72)
        candles(s,10.837*sign,95.4,turn)
        candles(s,10.837*sign,111.2,turn,variant=1)

    # The loom marks the main walk, then turns towards each of the chapels.
    import keep_vesture as cloth
    sanctuary.ledger(s)
    for z in (30,90):
        fixture(s,'walk60',lambda:cloth.carpet(60),0,0,z,glow=.62)
    for sign in (-1,1):
        fixture(s,'walk35',lambda:cloth.carpet(34.695),19.5*sign,.005,63,pi/2,glow=.58)
        fixture(s,'walk19',lambda:cloth.carpet(19.2),39*sign,.007,70.462,glow=.58)
        for z in (30,54,78,90):
            x=7.712*sign
            seed=(z//6+sign)%3
            fixture(s,'standard'+str(seed),lambda:cloth.standard(seed),x,11.367,z,glow=1.16)
            fixture(s,'pole',cloth.cornice,x,11.367,z)


def frontages(width, rng):
    """Cover a run exactly. Each gabled house occupies five to nine metres."""
    while width:
        if width<=9:
            yield width
            break
        w=rng.choice([n for n in range(5,10) if width-n>=5])
        yield w
        width-=w


def ward(s):
    """The Widow's Ward. Leave the two ascending streets open to the square."""
    from pathlib import Path
    from random import Random
    import shutil
    from keep_ward_finish import install
    import keep_houses as house
    import keep_foundry as works
    import keep_markets as street
    install(s.keep.models)
    rng=Random(31183)
    for ext in ('','_normal','_finish'):
        name='keep_joinery'+ext+'.png'
        shutil.copyfile(Path(__file__).with_name(name),s.keep.models/name)
    s.keep.gate(0,3,0)
    fixture(s,'foundry',works.casting_hall,0,0,96)
    fixture(s,'furnace',works.furnace,0,1.424,96.964,glow=1.392,
            light=(1,.281,.073,197000,15.46))
    fixture(s,'bellcote',works.bellcote,0,0,96)
    fixture(s,'moulds',works.back_kiln,0,3,72,pi,.897)
    fixture(s,'gate_stair',works.stair_end,0,3,-5,glow=1.175)
    for sign in (-1,1):
        fixture(s,'chimney'+str(sign),lambda:works.chimney(sign<0),11.677*sign,0,92,.212,1.46)
        s.keep.sconce(6.617*sign,4.613,96.15)
        s.keep.sconce(15.621*sign,.629,96.128)
        fixture(s,'return',works.lane_return,sign*18,0,91.362,sign*pi/2,1.07)
        fixture(s,'hoist' if sign<0 else 'vent',lambda:works.watch_hall(sign<0),
                49*sign,4.632,17.113,glow=1.16,
                light=(.468,.658,1,94400,11.86) if sign<0 else (1,.317,.082,143000,12.41))
        if sign>0:
            for x,z in ((46.643,11.153),(51.917,10.612)):
                fixture(s,'chimney'+str(1 if x<50 else -1),lambda:works.chimney(x>=50),
                        x,3,z,glow=1.39)
        for x in (45.743,52.243):
            s.keep.sconce(x*sign,3.969,16.113)
        s.keep.sconce(2.223*sign,4.328,-7.521,-sign*pi/2)
        # Close off the returns immediately behind the tower skirts. The
        # site portal already covers the front, out to the buttresses.
        s.exclude(6.25*sign,-4.478,7.5,1.144,19)

    edges=list(boundary(s))
    for axis,line,side,a,b in edges:
        turn=side*pi/2 if axis else (0 if side>0 else pi)
        mid=(a+b)*.5
        w=b-a
        recess=.339 if axis and abs(line)==5 else 0
        if axis:
            s.exclude(line-(.352+recess)*side,mid,1.724,w,25,y=-1)
        else:
            s.exclude(mid,line-.352*side,w,1.724,25,y=-1)
        if not axis and line in (-5,96,72):
            continue
        if axis and abs(line)==10:
            a=3
        if axis and abs(line)==18:
            b=87
        if not axis and line==16:
            a,b=max(a,-43),min(b,43)
        if b-a<5:
            fixture(s,'party'+str(w),lambda:house.return_wall(w),line,3,mid,turn,.67)
            continue
        prev=-1
        for i,width in enumerate(frontages(b-a,rng)):
            c=a+.5*width
            x,z=(line,c) if axis else (c,line)
            y=s.elevation(x,z)
            x-=recess*side
            kind=rng.choice([q for q in range(3) if q!=prev])
            prev=kind
            fixture(s,f'house{width}_{kind}',lambda:house.house(width,kind),x,y,z,turn,.796)
            if (i+int(abs(line)))%3==0:
                u,v=(side,0) if axis else (0,side)
                s.keep.sconce(x+.392*u,y+.974,z+.392*v,turn)
            a+=width


    for (i,j),m in sorted(street.gutters(s,edges).items()):
        fixture(s,f'gutter{i}_{j}',lambda:m,39*i+19.5,0,39*j+19.5)

    # Each trade has its mark. Repeating the emblem ties the fork to its watch.
    for sign in (-1,1):
        turn=-sign*pi/2
        trade='gear' if sign<0 else 'anvil'
        for x,z,angle in ((17,109,turn),(30,99,turn),(18,77,-turn),
                          (36,76,pi),(55,60,turn),(43,38,-turn),(29,20,0)):
            x*=sign
            y=s.elevation(x,z)
            fixture(s,'sign_'+trade,lambda:street.sign(trade),x,y,z,angle,.51)
    for x,z,turn,trade in ((17,126,-pi/2,'sun'),(-17,121,pi/2,'thorn'),
                 (-55,47,pi/2,'key'),(55,39,-pi/2,'sun'),(-35,41,0,'thorn'),
                 (31,53,pi,'sun'),(-17,53,pi,'gear'),(12,53,pi,'key'),
                 (-5,59,pi/2,'sun'),(10,12,-pi/2,'thorn'),(-10,17,pi/2,'key')):
        fixture(s,'sign_'+trade,lambda:street.sign(trade),x,s.elevation(x,z),z,turn,.56)

    for x,z,turn,warm in ((-24,81,0,False),(49,58,0,True),(-24,47,pi/2,True),
                           (21,26,pi/2,False)):
        fixture(s,'passage'+str(int(warm)),lambda:street.crossing(warm),x,
                s.elevation(x,z)+6.411,z,turn,.87)
    for x,z,turn,warm in ((24,84,0,True),(-39,70,pi/2,False),(49,37,0,True),
               (-49,59,0,False),(-49,39,0,True),(24,47,pi/2,True),(-18,26,pi/2,False)):
        fixture(s,'line'+str(int(warm)),lambda:street.bunting(warm),x,
                s.elevation(x,z)+5.923,z,turn)

    # Abandoned carts, wet cooperage and trestle stalls are fixed to the
    # shoulders of the street. The walkable paving is continuous beneath them.
    stock={'wares':(street.stack,2.911,1.591,1.301),
           'cart':(lambda:street.cart(True),3.911,2.074,2.162),
           'timber':(lambda:street.cart(False),3.911,2.074,1.833),
           'market':(lambda:street.stall(True),3.985,1.833,3.688),
           'casks':(lambda:street.stall(False),3.985,1.833,3.688)}
    for name,x,z,turn in (
            ('timber',-15.387,119,1),('market',-15.673,114,1),
            ('casks',15.711,121,-1),('wares',15.887,110,-1),('cart',-9.43,97.612,0),
            ('wares',-13.731,97.216,0),('market',13.412,97.438,0),
            ('wares',27.986,104.817,2),('timber',-22.467,104.33,2),
            ('wares',-21.538,65.166,0),('casks',-28.739,65.304,0),
            ('market',23.733,65.319,0),('cart',33.549,74.423,2),
            ('timber',-53.332,70.198,1),('market',-53.733,56.806,1),
            ('wares',-44.213,60,-1),('cart',-53.328,41.178,1),
            ('wares',-44.178,37,-1),('wares',-41.423,17.177,0),
            ('market',-37.278,32.704,2),('cart',-27.732,21.625,0),
            ('casks',-19.281,30.686,2),('wares',-36.529,42.167,0),
            ('casks',-19.911,51.683,2),('timber',-14.315,35.136,1),
            ('wares',13.613,51.854,2),('cart',28.288,42.633,0),
            ('wares',53.827,70.429,-1),('casks',53.638,61.127,-1),
            ('wares',53.833,51.301,-1),('timber',53.317,40.44,-1),
            ('wares',44.177,56,1),('cart',40.431,17.649,0),
            ('market',36.022,32.662,2),('wares',15.345,21.18,0),
            ('market',24.618,30.683,2),('wares',-8.786,9.418,1),
            ('wares',8.826,14.191,-1),('cart',-7.441,132.337,2)):
        mesh,w,d,h=stock[name]
        if turn%2:
            w,d=d,w
        if name in ('market','casks'):
            dx,dz=((0,1),(1,0),(0,-1),(-1,0))[turn]
            fixture(s,name,mesh,x+.575*dx,s.elevation(x,z)+1.926,z+.575*dz,turn*pi/2,
                    1.276,(1,.578,.239,17800,5.934))
        else:
            fixture(s,name,mesh,x,s.elevation(x,z),z,turn*pi/2)
        s.exclude(x,z,w,d,h)

    for i,(x,z,yaw) in enumerate(((-71,12,.167),(63,-2,.412),(82,41,.873),
                 (-83,59,.883),(62,95,1.506),(-68,99,.736),
                 (-21,161,.113),(34,145,.491),(-35,-12,.66),(25,-39,.482))):
        fort=i%2==1
        fixture(s,'city'+str(int(fort)),lambda:street.skyline(fort),x,0,z,yaw,.537)
