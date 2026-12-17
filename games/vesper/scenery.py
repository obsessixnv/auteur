"""Silhouettes and architecture drawn around the combat floor plan."""


def district(s):
    import road
    road.surround(s)
    road.procession(s)
    for i in [-1,1]:
        for j in range(3):
            s.keep.wall((25+8*j)*i,0,-8)
        s.keep.tower(41*i,-8,-6,floors=2 if i<0 else 0)
        s.keep.turret(16*i,-5,7)
        for j in range(4):
            s.keep.turret(i*(27+j*14),s.rng.uniform(-17,-9),40+j*2)
        s.keep.tower(i*24,-12,56,floors=2)
        for j in range(5):
            s.keep.tower(i*(20+j*11),s.rng.uniform(-20,-14),62-j*3,floors=j%3)
    for j in range(11):
        s.keep.tower(s.rng.uniform(-78,78),s.rng.uniform(-21,6),-20-s.rng.uniform(0,36),floors=j%4)


def dress(s):
    import reliquaries
    fields=("rain .449 1.24 -.38","rain .56 2.4 -.8",None,
            "rain .784 -3.1 .76","ash .34 1.57 .22","ash .56 .45 -.23")
    if fields[s.index]:
        s.lines.append("world.weather "+fields[s.index])
    impacts={0:"1.45 .385",1:"1.4 .36",3:"1.57 .38"}
    if s.index in impacts:
        s.lines.append("world.ripples "+impacts[s.index])
    if s.index==0:
        from keep_march import RoadKeep
        s.keep=RoadKeep(s.root,s.lines)
    elif s.index==4:
        from ascent_gate import HighKeep
        s.keep=HighKeep(s.root,s.lines)
    reliquaries.furnish(s)
    if s.index in (0,4):
        s.keep.gate(0,s.elevation(0,0),0)
    if s.index in (1,2):
        import keep_districts
        if s.index==1:
            keep_districts.ward(s)
            import keep_paving
            keep_paving.ward(s)
        else:
            keep_districts.nave(s)
    if s.index==0:
        district(s)
        import causeway
        causeway.surface(s.lines,s.keep.models)
        import wayside
        wayside.build(s)
    elif s.index==3:
        import inundation
        inundation.flood(s)
    elif s.index==4:
        import ascent
        ascent.furnish(s)
    elif s.index==5:
        import oculus
        s.lines.extend(("value.rack 4","value.iris 0","world.focus rack iris"))
        oculus.summit(s)
    assert s.keep.lines is s.lines, f"{s.title} discarded its architecture"
