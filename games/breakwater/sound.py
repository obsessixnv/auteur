"""One looping weather bed and positional deck and gantry sounds."""
from math import sin, tau
from score import air, silence, place, chamber, strike, plate, write, RATE


def build(path,lines):
    folder=path/'sounds'
    folder.mkdir(exist_ok=True)
    def save(name,data,rms=.09,limit=.42,loop=False):
        chamber(data,.32,loop)
        write(folder/(name+'.wav'),data,rms,limit,loop)
        lines.append(f'sound.{name} sounds/{name}.wav')
    bed=silence(12)
    for t in (0,3,6,9):
        place(bed,t,air(5,30+t,32,570,1.9,.27),.87)
        place(bed,t+.5,air(4.5,50+t,150,3500,2,.28),.056)
    for i in range(len(bed)):
        t=i/RATE
        bed[i]+=.02*sin(tau*49*t)+.014*sin(tau*97*t+.8*sin(tau*t/6))
        if 2<t<6:
            bed[i]+=.09*sin(tau*84*t)*sin(tau*(t-2)/8)**4
    save('squall',bed,.058,.22,True)
    impact=strike(38,2.4,4,3.8)
    place(impact,.014,air(1.7,30,44,2400,.005,3.9),1.9)
    place(impact,0,plate(109,2.4),.25)
    save('crash',impact,.145,.71)
    skid=air(.76,3,62,3100,.02,6.4)
    place(skid,.04,strike(82,.59,1.4,8),.6)
    save('grit',skid,.11,.44)
    drive=air(1.45,12,100,900,.08,2)
    for i in range(len(drive)):
        t=i/RATE
        drive[i]+=.47*sin(tau*(52*t+39*t*t))*min(t*10,1,max(0,1.45-t))
    save('motor',drive,.063,.28)
    save('brake',plate(184,.9),.073,.28)
    save('warning',strike(82,2.1,1,.65),.11,.41)
    end=silence(3)
    for i,hz in enumerate((146.83,220,329.63)):
        place(end,.28*i,plate(hz,2),.36)
    save('safe',end,.09,.38)
