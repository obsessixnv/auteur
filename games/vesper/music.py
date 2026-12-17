"""An original 6/8 score and spatial effects. Rebuild once per campaign."""
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
import json
from pathlib import Path
from random import Random
import subprocess
import sys
import zlib

HERE=Path(__file__).resolve().parent
MOTIFS=json.loads((HERE/"motifs.json").read_text())


def freq(midi):
    return 440*2**((midi-69)/12)


class Arrangement:
    def __init__(self,name,duration,*,loop=False,room=.62,level=.07,ceiling=.35):
        self.name=name
        seed=zlib.crc32(name.encode())
        self.random=Random(seed)
        self.rows=[(duration,int(loop),seed,room,level,ceiling)]

    def play(self,kind,time,hz,life,gain,pan=0,attack=.002,bend=0):
        self.rows.append((kind,time,hz,life,gain,pan,attack,bend))

    def notes(self,kind,time,midi,life,gain,pan=0,attack=.002,bend=0):
        self.play(kind,time,freq(midi),life,gain,pan,attack,bend)

    def room(self,kind,time,midi,life,gain,attack):
        # Four staggered desks. Independent vibrato and phase avoid a
        # single rigid keyboard chord made loud by doubling it.
        for offset,pan in ((-.056,-.72),(.023,.66),(-.012,.26),(.079,-.34)):
            self.notes(kind,time+self.random.uniform(0,.047),midi+offset,life,
                       gain*(.42+.135*self.random.random()),pan,attack)

    def write(self,organ,directory):
        data="\n".join(" ".join(str(item) for item in row) for row in self.rows)
        dest=directory/(self.name+".wav")
        subprocess.run([organ,dest],input=data,text=True,check=True)
        return dest


def phrase(theme):
    """Expand held and tied syllables before articulation."""
    notes=[]
    for bar in theme["melody"]:
        assert len(bar)==6
        for note in bar:
            if note==-1:
                if notes:
                    notes[-1][1]+=1
            else:
                notes.append([note,1])
    return notes


def score(theme):
    name=theme["name"]
    assert len(theme["chords"])==len(theme["bass"])==len(theme["melody"])==16
    beat=60/theme["tempo"]
    bar=2*beat
    eighth=beat/3
    sacred=name=="cloister"
    storm=name=="judgment"
    battle=name in ("judgment","requiem")
    a=Arrangement(name,bar*32,loop=True,room=.72 if sacred else .52,
                  level=.064 if battle else .057,ceiling=.256)
    rng=a.random
    for i in range(32):
        degree=i%16
        b=theme["bass"][degree]
        chord=theme["chords"][degree]
        at=i*bar
        force=(.72,.8,.67,.91)[(i//4)%4]*(.81 if i<16 else 1.)
        # A low stop anchors the bows against each harmonic turn.
        a.notes("organ",at,b,bar*1.41,.63*force,.03,.291)
        a.notes("bow",at+.01,b-.027,bar*1.45,.38,-.29,.201)
        a.notes("bow",at+.018,b+.042,bar*1.37,.42,.33,.173)
        for j,k in enumerate(chord):
            pan=(-.71,.15,.61,-.3)[j%4]
            voice="choir" if (sacred or (i>15 and j==2)) else "breath"
            if i%4!=3 or battle:
                a.room(voice,at+.013*j,k-12 if j==0 else k,bar*1.51,.43*force,
                       .44*beat if not battle else .19)
            if j<2:
                a.notes("bow",at+.055+j*.078,k-.03,bar*1.32,.19*force,pan,.391)
            if not battle and (j>0 or i%2==0):
                a.notes("glass",at+j*eighth*.87,k+12*(i%3==0),1.93*bar,
                       .143*force,pan,.003)
        if i%8==0 or i in (15,23,29,30):
            a.notes("bell",at+.015,b+12,bar*3,.291,(-.4,.37)[(i//8)%2])
        if battle:
            for j in range(6):
                strike=at+j*eighth+rng.uniform(.002,.013)
                pitch=b+([0,12,7,0,12,7] if storm else [0,7,12,7,12,0])[j]
                if not storm and j in (1,5):
                    continue
                a.notes("bow",strike,pitch,eighth*1.61,.426*force,-.42,.022,-.008)
                a.notes("bow",strike+.008,pitch+.041,eighth*1.32,.419*force,.44,.033,.014)
                if i>=16 or storm:
                    a.notes("reed",strike,chord[(j+1)%len(chord)]-12,eighth*1.13,.181,-.15,.048)
                if j==0 or j==3 and i%2 or j==5 and i%4==3:
                    a.play("drum",strike,56+2*j,.815,.911*force,0,.002,.83)
                    a.play("metal",strike+.012,664+43*j,.685,.28,.11)
                    a.play("grit",strike,3102,.36,.15,.04)
            if i%4 in (0,3) or storm:
                a.notes("brass",at+.026,b+7,beat*1.411,.53*force,.29,.17,-.021)
                a.notes("brass",at+.007,b+12,beat*1.18,.419*force,-.29,.241,-.012)
        elif i%4 in (0,3):
            a.play("drum",at,61,1.71,.27,-.11,.043,.245)
        if i%8==6:
            a.play("air",at,1657,3*beat,.092,-.44,2.4*beat)
            a.play("wind",at+.096,333,2.9*beat,.179,.46,1.77*beat)
    for repeat in range(2):
        t=repeat*16*bar
        for note,n in phrase(theme):
            length=n*eighth
            if note and (repeat or battle or int(t/bar)%8<6):
                k=note-(12 if repeat==0 and not battle else 0)
                offset=rng.uniform(.001,.036)
                if sacred or battle or repeat:
                    a.room("choir" if sacred or storm else "bow",t+offset,k,length+.162,
                           .311 if battle else .256,min(.127,length*.37))
                a.notes("psaltery" if not sacred else "glass",t+offset,k,1.62+length,
                        .28 if not battle else .21,rng.uniform(-.42,.42),.006)
                if repeat and n>=2:
                    a.notes("bow",t+.014,k-12,length+.291,.29,-.46,.267)
            t+=length
    return a


def weather(name):
    interior=name=="sanctum"
    a=Arrangement(name,19,loop=True,room=.7 if interior else .21,level=.044,ceiling=.175)
    for side in (-.81,.81):
        a.play("wind",1.3,247 if interior else 124,24,.63,side,5.6)
        a.play("wind",8.13,412 if interior else 290,19,.61,side,6.1)
        a.play("air",14,2027,15,.063 if interior else .162,side,4.2)
        a.play("air",1,3754,17,.079 if interior else .126,side,4.9)
    rng=a.random
    if not interior:
        for i in range(265):
            t=rng.random()*19
            a.play("grit",t,rng.uniform(1754,4555),rng.uniform(.038,.165),
                   rng.uniform(.033,.15),rng.uniform(-1,1))
        a.play("wind",10.6,64,5.296,.99,.43,1.77)
        a.play("drum",11.92,44,2.86,.107,.33,.36,.22)
    else:
        for i in range(12):
            t=rng.random()*19
            side=rng.uniform(-.86,.86)
            a.play("glass",t,rng.uniform(652,1136),.54,.114,side,.001,-.15)
            a.play("air",t,2700,.086,.092,side)
        a.notes("bell",5.991,43,9.24,.104,-.47,.212)
    return a


def effects():
    a=Arrangement("hush",1.33,room=.16,level=.041,ceiling=.19)
    a.notes("bell",0,38,1.034,.962)
    a.play("metal",.003,672,.782,.318)
    a.play("air",.53,314,.569,.431,0,.172)
    yield a
    # The bird sings the opening three notes of the daughter's theme.
    # Its far answer on the roof resolves to the tonic.
    for high in (False,True):
        a=Arrangement("answer" if high else "songbird",2.5,room=.78,level=.052,ceiling=.247)
        notes=(89,85,86) if high else (81,86,85)
        for i,k in enumerate(notes):
            pan=(i-1)*.132
            start=(0,.137,.327)[i]
            a.notes("whistle",start,k,(.133,.176,.394)[i],.63,pan,.013,-.106)
            a.notes("whistle",start+.059,k+.219,.258,.081,pan+.38,.029,-.15)
            a.notes("glass",start+.01,k-12,1.66,.25,-.28)
        a.play("metal",.419,1856,.309,.209,-.26)
        yield a
    a=Arrangement("flight",1.94,room=.38,level=.049,ceiling=.247)
    for i in range(8):
        start=i*.182+a.random.uniform(.01,.06)
        pan=-.5+i*.1
        a.play("wind",start,455-19*i,.138,.912,pan,.075)
        a.play("air",start+.006,1510,.096,.313,pan,.028)
        a.play("metal",start+.064,1703,.135,.096,pan)
    yield a
    a=Arrangement("flock",2.67,room=.45,level=.043,ceiling=.214)
    for i in range(12):
        start=a.random.uniform(.001,1.82)
        pan=a.random.uniform(-.72,.72)
        a.play("wind",start,478,.216,1.061,pan,.096)
        if i%4==0:
            for hz in (327,351,306):
                a.play("reed",start+.16,hz+i*13,.528,.068,pan,.09,.173)
            a.play("air",start+.12,716,.439,.323,pan,.14)
    yield a
    a=Arrangement("chain",1.43,room=.69,level=.042,ceiling=.214)
    for i in range(12):
        t=i*.072+a.random.uniform(0,.039)
        a.play("metal",t,a.random.uniform(677,1910),.502,.61,.41)
        a.play("grit",t+.009,2453,.123,.23,.26)
    yield a
    for stem,impact in (("splash",True),("ford1",False),("ford2",False)):
        a=Arrangement(stem,1.24 if impact else .72,room=.41,
                      level=.079 if impact else .047,ceiling=.323 if impact else .189)
        a.play("drum",.002,74 if impact else 117,.276,.253,0,.001,.49)
        a.play("air",.009,672,.434,.864,0,.026)
        a.play("wind",.004,386,.516,.591,0,.051)
        for i in range(73 if impact else 26):
            pan=a.random.uniform(-.69,.69)
            start=a.random.random()**2*(.627 if impact else .389)
            freq=a.random.uniform(620,2480)
            a.play("whistle",start,freq,.037,.036,pan,.002,-.356)
            a.play("grit",start+.016,1.5*freq,.124,.223,pan)
        yield a
    for i,name in enumerate(("step1","step2","step3","step4")):
        a=Arrangement(name,.55,room=.3,level=.046,ceiling=.237)
        a.play("metal",0,148+i*8,.294,.49,0,.003)
        a.play("drum",.014,109+i*3,.249,.38,0,.003,.534)
        a.play("grit",.006,1408+i*164,.265,.53)
        a.play("air",.011,3016+i*83,.087,.184)
        for j in range(3):
            a.play("glass",.029+j*.011,1834+j*137,.18,.036)
        yield a
    # The breath of the caster, then the cut of the air and brittle decay.
    for i,name in enumerate(("whisper","inhale","rush","sweep","breath","descend","evade")):
        life=(.25,.567,.252,.39,.395,.18,.583)[i]
        a=Arrangement(name,life+.41,room=.38,level=.069 if i<2 else .082,ceiling=.313)
        a.play("air",0,1350+43*i,life,.49,.18,life*.7)
        a.play("wind",.004,276,life,.92,-.13,life*.6)
        a.play("breath",0,160+17*i,life,.21,0,life*.52,-.72)
        a.play("grit",life*.64,1340,.143,.281)
        if name=="evade":
            a.notes("bell",.079,86,.672,.42)
        yield a
    for i,name in enumerate(("cast","hit","stone","crash","crack","guard","fall","pain","release","crumble")):
        life=(.86,.691,1.24,2.02,.756,.918,1.691,.498,1.216,3.98)[i]
        a=Arrangement(name,life,room=.54,level=.089,ceiling=.39)
        a.play("grit",.001,2690,.246,.996)
        a.play("metal",.002,631+i*26,.59,.78)
        a.play("drum",.006,75+5*(i%4),.84*life,.879,0,.002,1.176)
        if name in ("crash","fall","stone","crumble"):
            for j in range(5):
                a.play("metal",.03+j*.051,252+j*54,.63,.424)
            a.play("wind",.02,120,life,.96)
            a.play("air",.039,2376,.53*life,.31)
        if name in ("crack","guard","cast"):
            a.play("bell",.007,465 if i==5 else 1151,life,1.064,.04)
            for k in range(8):
                a.play("glass",.018+.016*k,2381+53*k,.312,.13)
        if name in ("pain","release","crumble"):
            for k in (45,50,53,60):
                a.notes("choir",.03,k,life,.727,0,.019,.61)
                a.play("wind",.037,257,life,.47)
        yield a
    for i,name in enumerate(("cry","rouse","snarl","curse","brass","death")):
        life=(1.024,.811,.709,1.398,1.416,3.04)[i]
        a=Arrangement(name,life,level=.081,ceiling=.321)
        for j,key in enumerate([46,45,34,61,32,49]):
            if j in (1,5):
                a.notes("brass",.077,key-12,life*.75,.34,-.16,.19,-.32)
        for j,k in enumerate((0,.273,-.621,7,-12)):
            a.notes("choir" if i>2 else "breath",j*.029,[46,45,34,61,32,49][i]+k,
                    life*.86,.722,0,.146 if i!=2 else .021,.56-i*.162)
        a.play("wind",0,274,life,.998,0,.04)
        a.play("metal",.034,194,life*.8,.491)
        if name=="brass":
            a.notes("brass",.047,39,life,.981,.062,.27,-.24)
        yield a
    # A two-note warning gives the ear the same lead as the flash on
    # the weapon. The return resolves the fifth in the lower register.
    a=Arrangement("warning",.417,room=.24,level=.051,ceiling=.234)
    a.notes("glass",0,89,.246,.83)
    a.notes("glass",.053,96,.267,.74)
    a.play("metal",.004,1274,.18,.26)
    yield a
    a=Arrangement("brace",.412,room=.28,level=.049,ceiling=.237)
    a.play("breath",0,176,.275,.58,.08,.048,-.38)
    a.play("air",0,1476,.194,.61,-.08,.063)
    for j in range(3):
        a.play("metal",.015+j*.022,468+j*144,.184,.42)
    yield a
    a=Arrangement("parry",1.381,room=.51,level=.095,ceiling=.413)
    a.play("metal",0,798,.578,1.3)
    a.play("grit",.001,3104,.114,.91)
    a.play("drum",.004,117,.361,.93,0,.002,1.08)
    a.notes("bell",.003,84,1.26,.81)
    for j,k in enumerate((89,96,101,96.32,89.11)):
        a.notes("glass",.009+j*.018,k,.71-j*.062,.34,-.24+.12*j)
    yield a
    a=Arrangement("riposte",1.632,room=.59,level=.082,ceiling=.357)
    a.play("drum",0,81,.741,1.1,0,.002,.82)
    a.play("metal",.003,361,.73,.68)
    for j,k in enumerate((53,60,65)):
        a.notes("bell",.004+j*.013,k,1.41,.63)
    yield a
    for i,name in enumerate(("lock","bottle","heal","gate","begin","toll","chorus")):
        life=(.347,1.29,1.648,2.67,4.19,2.065,2.669)[i]
        a=Arrangement(name,life,room=.67,level=.075 if i<4 else .084,ceiling=.342)
        if name=="gate":
            a.play("wind",.011,193,life,.91)
            for j in range(12):
                a.play("metal",j*.16,138+j*23,.72,.78)
                a.play("grit",j*.16+.043,1260,.356,.28)
        else:
            key=[81,77,69,32,50,38,57][i]
            a.notes("bell" if i>=3 else "glass",0,key,life,.991,0,.009)
            if i>0:
                a.notes("glass",.078,key+12,life*.84,.51)
                a.notes("bell",.132,key+7,life*.85,.29)
            if i in (2,4,6):
                a.room("choir",.129,key,life*.87,.41,.42)
            if i>=4:
                a.play("drum",.006,77,1.204,.41,0,.011,.64)
        yield a


def arrangements():
    return [score(theme) for theme in MOTIFS]+[weather("gale"),weather("sanctum"),*effects()]


def bake(directory):
    directory.mkdir(exist_ok=True)
    with TemporaryDirectory() as tmp:
        organ=Path(tmp)/("organ.exe" if sys.platform=="win32" else "organ")
        subprocess.run(["rustc","--edition","2024","-O",HERE/"organ.rs","-o",organ],check=True)
        with ThreadPoolExecutor(max_workers=4) as pool:
            return list(pool.map(lambda score:score.write(organ,directory),arrangements()))


def build(s):
    directory=s.root/"sounds"
    if not all((directory/(name+".wav")).is_file() for name in ("chorus","riposte")):
        bake(directory)
    score=("vesper","requiem","cloister","cloister","requiem","requiem")[s.index]
    ambience="sanctum" if s.inside else "gale"
    for sound in sorted(directory.glob("*.wav")):
        if sound.stem in ("flock","chain","flight","answer","songbird","hush") and s.index not in (0,5):
            continue
        if sound.stem in ("ford1","ford2","splash") and s.index!=3:
            continue
        if sound.stem in ("vesper","requiem","cloister","judgment","gale","sanctum"):
            if sound.stem not in (score,ambience) and not (s.index==5 and sound.stem in ("vesper","judgment")):
                continue
        s.lines.append(f"sound.{sound.stem} sounds/{sound.name}")


if __name__=="__main__":
    folder=Path(sys.argv[1])
    for result in bake(folder):
        print(f"{result.name:18} {result.stat().st_size/96000:5.2f} s")
