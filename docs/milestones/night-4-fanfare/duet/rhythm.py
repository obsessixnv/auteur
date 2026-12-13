"""The same press times can still win when the held durations differ."""
from controls import Flight, build, log, WIN


def taps(events, extra, cycles, release):
    pilot=[event for event in events if event[1]==1]
    for i in range(cycles):
        t=906+i*(extra+3)
        v=t+1+extra
        pilot.extend([(t,1,"+heat"),(t+1,1,"-heat"),(v,1,"+vent"),(v+1,1,"-vent")])
    crew=[(t+(release if key=="-heat" else 0),2,
           key.replace("heat","haul").replace("vent","lower")) for t,_,key in pilot]
    return log(pilot+crew)


def check():
    f=Flight(build(),WIN)
    for extra,cycles,state in [(1,22,"c79f94e38bf876fe"),(6,4,"3d4edec642a9f416")]:
        for release in (0,extra):
            route=taps(f.events,extra,cycles,release)
            rows=f.observe(route,[899,996,1013,WIN])
            record=rows[WIN]
            net=rows[899]["line"]-rows[996]["line"]
            print(f"{cycles} pairs. Release {release} ticks later. Net haul {net:.3f} m.",
                  record["outcome"],record["score"],record["hash"])
            if release:
                assert record["hash"]==state and record["outcome"]=="won" and record["score"]=="650"
                assert abs(net-.036*cycles*extra)<1e-6
            else:
                assert rows[1013]["outcome"]=="lost" and record["hit"]==6
                assert abs(net)<1e-6


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    check()
