"""An original score in three bells and two endings.

The four notes D A C E reappear as clockwork pulses, and finally resolve
up into a major ninth or fall into a bare, open sonority.
"""
import organ as room
from organ import *
import sys

def pipe(note,duration,colour='choir',attack=.215,release=.362,motion=1):
    f=hz(note)
    t=timebase(duration)
    rng=room.rng
    voice=colour=='choir';string=colour=='bow';glass=colour=='glass'
    onset=rng.uniform(-.45,.45)
    vib=(.0023 if voice else .0012) * sine(rng.uniform(4.44,5.519),t,rng.uniform(0,TAU))
    variation=.0013*sine(.583,t,onset)+.00092*sine(1.38,t,onset)
    theta=np.cumsum(1+vib+variation)*TAU*f/SR
    wave=np.zeros_like(t)
    for i in range(1,18 if not glass else 9):
        x=i*f
        if x>9710:break
        if voice:
            a=(.386/(i**1.25)+.36*math.exp(-((x-558)/187)**2)+
               .166*math.exp(-((x-1197)/235)**2)+.052*math.exp(-((x-2380)/324)**2))
        elif string:a=(1+.387*math.sin(1.632*i))*i**-1.026
        elif glass:a=[1,.217,.078,.052,.043,.025,.02,.018][i-1]
        else:a=[1,.36,.19,.021,.032,.02,.011,.009][i-1] if i<=8 else .003
        mult=1
        if voice:
            mult=1+.171*sine(.474+.021*i,t,onset+.431*i)
        wave+=a*mult*np.sin(i*theta+rng.uniform(-pi,pi))
    if string or voice:
        wave+=noise(t,1235 if voice else 2164,418 if voice else 934)*.028
    wave=norm(wave)
    # A gentle, independent breath for every line of the choir.
    vol=1+motion*(.113*sine(.753,t,onset)+.038*sine(5.184,t,onset))
    return wave*vol*edge(t,min(attack,.35*duration),min(release,.5*duration))
def choir(track,when,notes,duration,gain=.28,vowel='choir',wrap=False,voices=2,spread=.77):
    for j,key in enumerate(notes):
        for i in range(voices):
            a=pipe(key+(.061 if i==0 else -.043 if i==1 else 0),duration,vowel,.411,.633)
            pan=(i-.5)*spread+.126*math.sin(j)
            place(track,when+j*.023+i*.039,a,gain/math.sqrt(voices),pan,wrap)
def pluck(note,duration=.71):
    t=timebase(duration)
    f=hz(note);p=np.zeros_like(t)
    for i in range(1,10):
        amp=(math.sin(i*1.059))**2/i**1.146
        p+=sine(f*(i+i**2*.00052),t,room.rng.uniform(0,TAU))*np.exp(-t*(1+.136*i)*3.215/duration)*amp
    noise0=noise(t[:611],1547,1332)*fade(t[:611],.001,.007)
    place(p,0,noise0,.168)
    return p*edge(t,.0023,.126)
def air():
    room.seed(2711)
    duration=24
    t=timebase(duration)
    out=silence(duration,2)
    for j in range(2):
        rustle=noise(t,416,276)+.19*noise(t,1844,862)+.073*noise(t,4342,2451)
        low=noise(t,111,53)*.92
        wind=.54+.22*sine(4/duration,t,.741+j*.42)+.083*sine(7/duration,t,1.14)+.112*sine(11/duration,t,j*.63)
        out[:,j]=wind*(rustle+low)*.292
    for j in range(9):
        x=room.rng.uniform(.31,23.349)
        ft=room.rng.uniform(461,862)
        t0=timebase(.43)
        cry=pitchcurve(t0,[ft*.615,ft,ft*.93,ft*.68,ft*.743])*edge(t0,.07,.29)
        place(out,x,cry,.063,room.rng.uniform(-1,1),True)
        place(out,x+room.rng.uniform(.23,.66),cry,.023,.8,True)
    for j in range(12):
        place(out,room.rng.uniform(0,duration),steel(hz([74,81,84][j%3]),.856,.096),.135,room.rng.uniform(-.83,.71),True)
    save('wind',out,.187,.233,.927,True,level=.039,drive=1.106)

def prelude():
    room.seed(17893)
    duration=32.
    out=silence(duration,2)
    chords=[[38,50,57,65],[36,48,55,64],[34,46,53,62],[33,45,57,64]]
    for j,q in enumerate(chords):
        start=j*8
        choir(out,start,q[0:2],9.17,.169,'organ',True)
        choir(out,start+.356,q[2:],7.64,.09,'choir',True)
        a=pipe(q[1]-12,7.88,'bow',1.9,1.681)
        place(out,start+.344,a,.069,-.16,True)
    # Four notes ring between unfinished phrases.
    motif=[(1,74),(3.25,69),(5.5,72),(6.75,76),(11.5,67),(13.5,64),(17,74),(20,77),(21.5,81),(25,76),(29.25,73)]
    for j,(when,key) in enumerate(motif):
        place(out,when,bell(hz(key)*2,4.27,.443),.137*([1,.74,.812][j%3]),math.sin(j*1.26)*.442,True)
        place(out,when+.041,pluck(key-12,1.44),.193,.29,True)
    for j in range(8):
        offset=j*4
        chord=chords[j//2]
        for k in range(3):
            place(out,offset+1+k*.825,pluck(chord[(j+k)%3]+12,1.116),.097,-.451,True)
    save('prelude',out,.239,.417,2.597,True,.064,drive=1.16)

def processional(dark=False):
    room.seed(481 if not dark else 8426)
    beat=.546875 if not dark else .46875
    bar=beat*3
    duration=16*bar
    out=silence(duration,2)
    tone=[(38,45,50,53,57),(38,45,50,53,60),(34,41,46,50,53),(36,43,48,52,55),
          (31,38,43,50,58),(34,41,46,50,53),(33,40,45,52,58),(33,40,45,49,57)]
    lead=[69,72,76,74,70,69,67,64,65,69,72,70,64,62,61,64]
    for j in range(16):
        start=j*bar
        chord=tone[j//2]
        # Frame drum. The three-beat measure cuts across a four-note ostinato.
        place(out,start,drum(.773,62 if not dark else 55,.174,.47),1.18,0,True)
        place(out,start+.039,drum(.524,136,.067,.4),.316,-.342,True)
        if dark or j%4 in [1,3]:
            place(out,start+beat,drum(.59,97,.114,.623),.597,.286,True)
        if j%2:
            place(out,start+1.516*beat,drum(.468,83,.126,.42),.577,-.36,True)
        place(out,start+beat*2.013,drum(.483,112,.096,.441),.734,.185,True)
        if dark:
            place(out,start+beat*2.538,drum(.35,171,.078,.815),.485,-.32,True)
            if j%4==3:
                place(out,start+beat*2.794,steel(2077,.316,.125),.124,.35,True)
        if j%2==0:
            choir(out,start,chord[:2],bar*2+.511,.196,'bow',True)
            choir(out,start+.321,chord[3:5],bar*2+.37,.094,'choir',True)
        for k in range(6):
            key=chord[[0,2,1,3,1,2][k]]
            a=pluck(key+12,beat*.923)
            place(out,start+k*beat*.5,a,.288 if k%2 else .452,.52*math.sin(k*1.519),True)
            if dark:
                b=pipe(key+12,beat*.43,'bow',.058,.136)
                place(out,start+k*beat*.5+.011,b,.093 if k%2 else .147,-.361,True)
        if j%4==0:
            place(out,start,bell(hz(chord[3]+12),3.37,.437),.136,-.526,True)
        if j>=6 or dark:
            for i in range(2):
                voice='choir' if i else 'bow'
                a=pipe(lead[j]+(-12 if not i and not dark else 0),bar*1.049,voice,.124,.415)
                place(out,start+.137*i,a,.085 if i else .071,(i-.5)*.81,True)
        if dark and j%2:
            place(out,start,bell(hz(lead[j]+12),1.983,.448),.134,.59,True)
    save('threnody' if dark else 'march',out,.329,.297,1.726,True,.071,drive=1.41)

def coda(ring):
    room.seed(617 if ring else 507)
    out=silence(12,2)
    if ring:
        choir(out,0,[38,45,50,54,57],10.75,.189,'organ')
        choir(out,.45,[62,66,69,76],9.86,.132,'choir')
        for j,key in enumerate([50,57,62,66,69,74,76,78,81,86,90,93]):
            place(out,.13+.297*j,bell(hz(key)*1.995,5.411,.437),.284/(1+.092*j),.65*math.cos(j),False)
        for j,key in enumerate([69,76,74]):
            place(out,.288+j*1.828,pipe(key,2.91,'glass',.721,.941),.175,.341)
        place(out,1.496,bell(146.831,7.188,.38),.417,-.242)
        place(out,3.588,bell(220.001,5.187,.563),.29,.341)
    else:
        choir(out,0,[38,45,50,58],5.78,.139,'choir')
        choir(out,3.64,[34,41,46,53],7.66,.136,'organ')
        for j,key in enumerate([76,74,69,65,62,58,53]):
            place(out,.642+j*.673,pluck(key,2.41),.643,.517*math.cos(j))
            place(out,.714+j*.671,pipe(key,2.54,'choir',.531,1.231),.117,-.387)
        for j in range(7):
            place(out,.383*j,swish(.774,312,2151,.288),.189,.529*math.cos(j))
    save('dawn' if ring else 'night',out,.407,.467,2.537,level=.106,drive=1.199)

if __name__=='__main__':
    args=set(sys.argv[1:] or ['wind','prelude','march','threnody','coda'])
    if 'wind' in args:air()
    if 'prelude' in args:prelude()
    if 'march' in args:processional(False)
    if 'threnody' in args:processional(True)
    if 'coda' in args:coda(True);coda(False)
