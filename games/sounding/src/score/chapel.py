"""Parts and placement of the chapel ensemble in a continuous score."""
import numpy as np

from acoustics import samples, norm, stereo, reverb, tidy, colour, rng
from players import sample

# Pulse in seconds, number of pulses, peak at unity fader, room, wet/dry.
SCORE = {
    'shore':(.875,96,.214,'nave',.62),
    'keep':(.9,96,.19,'vault',.68),
    'forge':(.58,120,.218,'gate',.37),
    'ora':(.675,96,.238,'nave',.52),
    'deluge':(.50,128,.256,'nave',.43),
    'elegy':(1,80,.219,'vault',.64),
}

SEAT = {
    'horn':-.42, 'organ':-.16, 'flute':.24, 'reed':.16,
    'viol':-.38,'gamba':.35,'spiccato':.26,
    'hush':-.04, 'chant':.22, 'alto':-.33, 'soprano':-.19,
    'pizz':.13, 'harp':-.49, 'glass':.47, 'rim':.21,
    'drum':.076,'anvil':.61,'swell':-.15,
}


class Chapel:
    def __init__(self,key):
        self.pulse,self.beats,self.level,self.room,self.wet=SCORE[key]
        self.r=rng(('hall',key))
        self.mix=np.zeros((2,samples(self.beats*self.pulse)),np.float32)
        self.calls=0

    def play(self,kind,at,pitch,length,level,pan=None):
        """Onsets in beats. A positive duration includes the release of each player."""
        if pitch is None:
            return
        assert pitch>=23 and pitch<=96 and 0<length<=16
        place=(pan if pan is not None else SEAT[kind])+self.r.uniform(-.041,.041)
        early=self.r.uniform(-.012,.013) if at else self.r.uniform(0,.009)
        repeatable=kind in ('drum','anvil','spiccato','pizz')
        n=sample(kind,pitch,samples(length*self.pulse),
                 int(self.r.integers(0,(2 if repeatable else 13))))
        stereo(self.mix,n,self.pulse*at+early,level*self.r.uniform(.943,1.055),place)
        self.calls+=1

    def line(self,kind,at,part,level,octave=0,sustain=1,pan=None):
        pos=at
        for pitch,beats,*velocity in part:
            if pitch is not None:
                self.play(kind,pos,pitch+12*octave,beats*sustain,level*(velocity or [1])[0],pan)
            pos+=beats
        return pos

    def finish(self):
        # A low-frequency mono centre holds the pulse under the wide strings.
        core=self.mix.mean(axis=0)
        dry=[]
        for side in self.mix:
            below=colour(core-side,[(0,.8),(117,.53),(249,0)])
            dry.append(side+below)
        direct=norm(np.stack(dry))
        stone=np.stack([reverb(core*.46+side*.54,self.room,i,True)
                        for i,side in enumerate(dry)])
        # Keep the returning bass from covering a change of harmony.
        stone=np.stack([colour(v,[(0,0),(68,.23),(192,.68),(514,1),(3900,.75),(9400,.21)])
                        for v in stone])
        mix=direct+self.wet*norm(stone)
        return tidy(mix,self.level,.096)


# Each row voices bass, tenor, alto and soprano in sounding pitch. Parallel fifths
# in the old hymn give way to the semitone in the diver's call.
D=(38,45,53,62)
E=(39,46,55,63)
B=(34,46,53,62)
G=(31,46,55,62)
F=(29,48,53,65)
A=(33,45,52,61)
C=(36,43,51,60)
N=(33,46,52,62)
H=(38,45,50,62)


def coast(c):
    chords=[D,D,E,B,G,C,B,N, D,F,E,C,G,B,E,N]
    for i,(bass,tenor,alto,top) in enumerate(chords):
        b=6*i
        strength=[.79,.68,.91,.72,.82,.59,1,.68,1.06,1.13,.91,.83,.94,.87,.75,.66][i]
        c.play('gamba',b,bass,6.52,.46*strength,.16)
        if i not in (1,5,11,15):
            c.play('viol',b+.17,alto,6.02,.244*strength,-.59)
        if i%4!=3:
            c.play('hush',b+.47,tenor+12,5.87,.163*strength,.29)
        if i in (0,3,7,8,11,14):
            c.play('horn',b,tenor,5.44,.34*strength,-.26)
        if i in (0,6,9,13):
            c.play('glass',b+.16,top-12,7,.356,.41)
        if i in (2,4,5,8,9,11,12,13):
            c.play('harp',b+2.02,alto+12,2.88,.191,-.39)
            c.play('harp',b+4.49,top+12,2.18,.136,-.26)
        if i in (6,7,8,9,10,11,12):
            c.play('pizz',b,tenor,1.03,.256)
            c.play('pizz',b+2.97,bass+12,.92,.191)
    call=[(62,3),(69,1.5,.87),(63,1.5,.84),(67,2.5),(65,3.5,.72)]
    c.line('viol',2,call,.462,sustain=1.069,pan=-.16)
    c.line('horn',17,[(55,2),(53,1.5),(50,4)],.301,sustain=1.03)
    c.line('flute',27,[(67,1),(65,2),(63,4),(60,1),(58,2),(57,1),(53,4)],.167,sustain=1.09)
    c.line('gamba',33,[(50,2),(46,3),(48,1),(50,5),(45,3)],.294,sustain=1.09)
    c.play('swell',43.8,62,5.4,.267)
    c.line('soprano',48,call,.317,sustain=1.116)
    c.line('viol',48,call,.34,sustain=1.063,pan=-.57)
    c.line('viol',60,[(70,3),(69,1),(67,1),(65,1),(63,4),(60,2),(58,3),(62,3),
                      (67,1.5),(65,1.5),(63,3),(62,4),(57,5)],.367,sustain=1.074)
    c.line('flute',72,[(74,3),(70,3),(69,4),(67,2),(70,2),(69,1),(67,1),(63,2),(61,4)],
           .164,sustain=1.044,pan=.54)
    c.play('glass',92.42,57,5.9,.26,-.5)
    c.line('rim',2,call,.253,1,1.072,.28)


def cloister(c):
    chords=[D,E,D,H,G,C,E,A, B,F,C,G,E,B,N,A]
    for i,(low,tenor,inner,high) in enumerate(chords):
        b=i*6
        depth=.893+.14*np.sin(i*1.21)
        c.play('organ',b,low,6.24,.31*depth,.03)
        if i%4!=1:
            c.play('hush',b+.16,tenor,6.16,.33*depth,.38)
        c.play('flute',b+.4,inner,5.89,.142*depth,-.37)
        if i in (1,3,6,9,11,13,14):
            c.play('glass',b+.42,high+12,6,.17,.63)
        if i in (0,1,2,6,7,8,9,10,11,13,15):
            c.play('harp',b+.62,tenor+12,3,.243)
            c.play('harp',b+2.09,high,3,.151)
            c.play('harp',b+3.46,inner+12,3,.171)
        if 5<=i<=13:
            c.play('gamba',b+1,tenor,4.76,.207,.28)
        if i in (5,8,9,10,11,12):
            c.play('alto',b+.4,inner+12,5.89,.227,-.46)
    c.line('soprano',.59,[(69,5),(70,1.5),(67,4.5),(65,4),(63,2),(62,5)],.319,sustain=1.122)
    c.line('viol',19,[(57,1.5),(63,1.5),(62,1.5),(58,5),(55,4),(60,2),(58,4),(57,4)],
           .303,sustain=1.09,pan=.45)
    c.line('soprano',34.1,[(67,1.5),(70,4.5),(69,3),(64,3),(61,3),(62,6),
                            (65,3),(72,3),(70,1.5),(67,1.5),(63,3),(62,5)],.324,sustain=1.106)
    c.line('flute',47.97,[(74,3),(81,1.5),(75,1.5),(79,2),(77,4)],.192,sustain=1.08,pan=.42)
    c.line('viol',67.5,[(58,3),(62,1.5),(67,2.5),(70,2),(67,1.5),(65,2.5),(62,4),
                         (58,2),(57,6)],.248,sustain=1.07)
    c.line('soprano',82.5,[(65,1.5),(64,2.5),(62,3),(61,4)],.254,sustain=1.103)
    c.play('glass',90.78,57,8,.198,-.46)


def foundry(c):
    chords=[D,D,B,N, G,C,D,N, D,E,F,E, D,C,B,A, G,B,C,D, F,E,N,A]
    for i,(low,tenor,inner,high) in enumerate(chords):
        b=5*i
        level=(.77,.68,.86,.92,1.04,.84)[i//4]
        c.play('drum',b,low,2.1,.71*level)
        c.play('pizz',b,tenor,.93,.49)
        c.play('pizz',b+1.52,low+12,.73,.318)
        c.play('pizz',b+3,inner,.93,.41)
        if i not in (7,15,23):
            c.play('drum',b+3,low+7,1.57,.382*level,-.21)
            c.play('gamba',b,low+12,3.54,.268)
        if i in (0,1,3,7,8,11,13,16,18,19,21):
            c.play('anvil',b+.04,high+7,1.48,.221,.61)
            c.play('anvil',b+3.03,high,1.48,.169,-.52)
        if i%4==3:
            c.play('pizz',b+4.33,tenor,.76,.44)
            c.play('drum',b+4.66,low+12,1.12,.238)
            c.play('glass',b+3.52,high,4.7,.218)
        if i>=4:
            c.play('reed',b+.12,inner,4.81,.171,-.317)
        if i in (7,15,22):
            c.play('swell',b-.61,62,7.58,.22)
        if 8<=i<12 or i>=16:
            c.play('hush',b+.21,tenor,5.13,.272)
            for j,h in enumerate((inner,high,tenor,inner)):
                c.play('spiccato',b+(.53,2,3.53,4)[j],h,.42,(.23,.33,.23,.28)[j],-.49)
        if 11<=i<16:
            c.play('harp',b+1.53,high+12,2.7,.214,-.4)
            c.play('harp',b+3,inner+12,2.7,.21,.33)
    c.line('horn',1.45,[(50,1.5),(57,2),(51,3),(55,1),(53,4),(50,1.5),(45,3.5)],.32,sustain=1.069)
    c.line('viol',21.46,[(62,1.5),(58,2),(55,2),(60,1),(63,2),(62,3.5),(57,1.5),
                        (58,2),(61,2),(64,3)],.316,sustain=1.078)
    c.line('horn',40,[(50,2),(53,1),(57,2),(58,3),(55,2),(53,1.5),(55,1.5),(57,2),(51,3.5)],
           .386,sustain=1.066)
    c.line('gamba',62,[(57,1),(53,2),(51,2),(48,1),(55,2),(58,3),(53,2),(52,2),(49,3)],.32,sustain=1.092)
    c.line('alto',78,[(57,2),(58,3),(62,2),(65,2),(62,1),(58,2),(60,5),(62,4),(69,1.5),
                       (67,1.5),(65,2),(63,4)],.28,sustain=1.15)
    c.line('viol',83,[(74,2),(70,3),(74,2),(72,1.5),(70,1.5),(67,2),(69,4),(65,1),
                      (60,1.5),(65,1.5),(69,2),(70,3),(67,2),(64,3),(61,6)],.259,sustain=1.089,pan=.24)
    c.line('horn',111,[(45,2),(46,2),(52,3),(49,2)],.294,sustain=1.19)


def keeper(c):
    chords=[D,E,D,E, B,G,E,N, D,C,B,E, F,B,G,A, D,E,G,B, D,C,E,A]
    for i,(low,tenor,inner,high) in enumerate(chords):
        b=4*i
        level=(1,.72,.92,.79,1.09,.93)[i//4]
        c.play('organ',b,low,4.19,.401*level,.042)
        if i not in (2,3,5,6,7,14,15):
            c.play('drum',b,low,1.89,.79*level)
            c.play('drum',b+2.49,low+7,1.34,.414*level,-.24)
        if i%4 in (0,2) and i!=2:
            c.play('chant',b+.16,tenor,4.31,.341*level,.32)
        if i in (1,4,8,11,15,16,19,22):
            c.play('glass',b+.08,low+12,5.67,.343*level)
        if i%4==3 and i!=3:
            for j,k in enumerate([.21,.17,.27,.39]):
                c.play('drum',b+3+j*.25,low+12,1.09,k,.31)
            c.play('swell',b-.31,62,5.83,.193)
        if i in (2,3):
            continue
        if i<2 or 8<=i<12 or i>15:
            for off,h,v in [(0,tenor,.34),(.51,inner,.26),(1.5,high,.314),
                            (2.51,inner,.321),(3.02,tenor,.253),(3.48,inner,.29)]:
                c.play('spiccato',b+off,h,.492,v*level,.48)
        else:
            c.play('viol',b,inner,4.04,.236,-.386)
            c.play('harp',b+1.54,high+12,2.36,.171,.57)
        if i>=12:
            c.play('gamba',b+.58,inner,3.77,.193,.294)
        if i>=16:
            c.play('alto',b+.13,inner+12,3.98,.202,-.27)
    answer=[(62,1.5),(69,.5),(63,2),(67,3),(65,1),(62,3),(57,1),
            (58,1.5),(57,.5),(61,2)]
    # Low brass behind the gates. The answer hangs in the space after they fall.
    c.line('horn',0,answer[:5],.429,-1,1.078)
    c.play('glass',8.09,50,5.4,.226)
    call=[(62,1.25),(69,.75,.86),(63,1.38),(67,1.62,.92),(65,1.73,.79)]
    c.line('rim',9.5,call,.473,1,1.126,.196)
    c.line('soprano',9.56,call,.397,sustain=1.16)
    c.play('drum',15.74,45,.95,.318,.31)
    c.line('viol',16,[(70,1),(69,.5),(67,.5),(65,2),(62,1.5),(58,.5),(55,2),
                      (63,2),(67,1.5),(70,.5),(69,2),(64,1),(61,1)],.396,sustain=1.121)
    c.line('horn',23.92,[(51,2),(55,2),(52,1),(49,3)],.348,sustain=1.09)
    c.line('alto',32,[(62,2.5),(57,1.5),(60,2),(63,2),(65,3.5),(62,.5),(63,4)],
           .361,sustain=1.112)
    c.line('viol',32,[(74,2),(69,2),(67,1.5),(63,.5),(60,2),(58,2),(65,1.5),
                      (62,.5),(67,2),(63,2)],.327,sustain=1.096)
    c.line('soprano',48,[(65,2.5),(69,1.5),(70,2),(65,2),(67,3),(62,1),
                         (61,1),(64,2),(69,1)],.374,sustain=1.137)
    c.line('chant',48,[(48,3),(53,1),(50,4),(46,4),(45,3)],.294,sustain=1.12)
    c.line('viol',64,answer,.413,1,1.052,-.437)
    c.line('rim',64,answer[:5],.291,1,1.07,.23)
    c.line('horn',64,answer,.357,-1,1.075)
    c.line('soprano',72,[(67,3),(69,1),(70,3),(65,1),(69,2),(65,2),
                         (63,1.5),(62,.5),(60,2),(63,4),(64,2),(61,2)],.317,sustain=1.19)
    c.line('gamba',79.5,[(57,.5),(50,2),(53,1.5),(57,.5),(55,1.5),(51,2.5),
                          (46,2),(51,2),(52,1.5),(49,2.5)],.354,sustain=1.128,pan=.196)


def breach(c):
    # Seven eighths answer nine. On the second half of a pair the accent comes
    # a half beat sooner than in the processional, then the swell catches up.
    chords=[D,E,D,E,B,G,C,E, D,D,E,A,F,B,E,A, G,C,D,B,E,C,N,A, D,E,F,E,G,B,N,A]
    for i,(low,tenor,inner,high) in enumerate(chords):
        odd=i%2==1
        b=i//2*8+(3.5 if odd else 0)
        beats=4.5 if odd else 3.5
        level=(1,.87,.91,1.08,.75,.91,1.1,1.1)[i//4]
        if i not in (17,18):
            c.play('drum',b,low,2.4,.91*level)
        if i not in (2,3,16,17,18):
            c.play('drum',b+1.5,low+12,1.12,.324*level,.34)
        c.play('gamba',b,low,beats+.35,.358*level,.174)
        if i not in (2,3,15,16,17,18,19):
            for j,h in enumerate((tenor,inner,high,inner,tenor,high,inner,tenor,inner)[:int(2*beats)]):
                v=[.52,.279,.31,.43,.27,.39,.29,.26,.24][j]
                c.play('spiccato',b+j*.5,h,.45,v*level,.49)
                if i>21 and j in (0,1,3,5,6):
                    c.play('pizz',b+.026+j*.5,h+12,.57,v*.56,-.39)
            c.play('reed',b,tenor,beats,.198,-.39)
            c.play('drum',b+(3 if odd else 2.52),low+7,1.91,.54*level,-.378)
        if 8<=i<16 or i>=24:
            c.play('organ',b,low,beats+.2,.32,.04)
            c.play('chant',b+.23,inner,beats+.12,.312*level,.29)
            c.play('anvil',b+.011,high,1.68,.243,-.56)
        if i in (0,3,7,10,13,16,23,26,30):
            c.play('glass',b,high-12,7,.34,.65)
        if i%4==3 and i!=15:
            for j in range(5):
                c.play('drum',b+3.25+j*.25,low+12,1.21,.19+j*.073,.14)
            c.play('swell',b-.64,65,6.99,.198)
        if 16<=i<20:
            c.play('harp',b+.06,high+12,3,.26)
            c.play('harp',b+1.52,inner+12,2.33,.23)
    theme=[(62,1.5),(69,1),(63,1),(67,2.5),(65,2),(62,1.5),(57,1),(58,1),
           (61,1.5),(64,1),(61,2)]
    # The first wave fills the lower register. The balance of seven and nine
    # eighths becomes audible in the high strings when the water draws back.
    c.line('horn',0,theme[:5],.425,-1,1.108)
    call=[(62,2.25,.87),(69,1.8,.93),(63,1.7),(67,2.31,.96),(65,2.19,.84)]
    c.line('viol',5.75,call,.442,1,1.107,-.48)
    c.line('rim',5.75,call,.489,1,1.121,.29)
    c.line('soprano',5.75,call,.358,sustain=1.17)
    c.line('soprano',16,[(65,4),(67,4),(63,3.5),(67,3),(70,1.5)],.347,sustain=1.106)
    c.line('viol',16,[(62,1.5),(65,1),(70,1),(69,1.5),(67,1),(62,2),(60,1.5),(63,1),
                     (67,1),(70,1.5),(67,1),(63,2)],.344,sustain=1.1)
    c.line('horn',32,[(50,3.5),(45,2),(50,1),(53,1.5),(51,3.5),(52,2.5),(49,2)],.483,sustain=1.1)
    c.line('alto',32,theme,.387,sustain=1.121)
    c.line('rim',32,theme[:5],.283,1,1.126,.36)
    c.line('viol',48,[(72,1.5),(69,1),(65,1),(70,1.5),(65,1),(62,2),
                      (67,1.5),(70,1),(75,1),(73,2),(69,2.5)],.419,sustain=1.1)
    c.line('soprano',47.96,[(69,3.5),(70,4.5),(67,3.5),(64,1.5),(61,3),
                             (62,3.5),(60,2),(63,2.5),(62,5.5),(58,2.5)],.37,sustain=1.11)
    c.line('alto',64,[(58,3.5),(55,4.5),(57,3.5),(53,4.5),(55,3.5),(51,2.5),
                       (48,2),(52,3.5),(49,4.5)],.364,sustain=1.116)
    c.line('horn',80,[(51,3.5),(48,1.5),(51,1.5),(55,1.5),(52,3.5),(49,2),(45,2.5)],.443,sustain=1.1)
    c.line('viol',93.5,[(64,1),(69,1.5)]+theme,.382,1,1.09)
    c.line('soprano',96,theme,.396,sustain=1.18)
    c.line('rim',96,theme[:5],.318,1,1.097,.21)
    c.line('horn',96,theme,.415,-1,1.09)
    c.line('viol',112,[(74,3.5),(77,2),(74,1),(70,1.5),(69,1.5),(70,1),(69,1),
                      (64,1.5),(61,3)],.457,sustain=1.112)
    c.line('soprano',112,[(67,3.5),(65,3),(62,1.5),(58,3.5),(61,4.5)],.331,sustain=1.121)


def farewell(c):
    chords=[D,B,F,C, G,E,D,H, B,F,C,G, B,N,D,(38,45,54,62)]
    for i,(low,tenor,inner,high) in enumerate(chords):
        b=5*i
        c.play('harp',b,low+12,3.71,.244 if i<2 else .387,-.34)
        if i not in (0,3,7,15):
            c.play('harp',b+1.48,inner+12,3,.214,-.45)
            c.play('harp',b+2,high+12,2.7,.154,-.49)
        if i in (0,3,5,6,9,10,11,14,15):
            c.play('hush',b+.137,tenor,5.32,.219,.288)
        if 2<=i<=13:
            c.play('gamba',b,low,5.46,.304,.071)
        if i in (0,5,7,11,14):
            c.play('glass',b+.113,high,6.07,.282)
        if i in (8,9,10,11,12,13,14,15):
            c.play('viol',b,inner,5.02,.216,.49)
        if i>8:
            c.play('organ',b,tenor,5.28,.211,.136)
    # The diver answers once more, with the wet bronze still sounding.
    call=[(62,1.53),(69,.92,.78),(63,1.34,.91),(67,2.16,.94),(65,3.32,.68)]
    c.line('rim',.73,call,.249,1,1.163,-.146)
    c.line('flute',.73,call+[(60,3),(65,2),(63,3),(60,2)],.226,sustain=1.113,pan=.21)
    c.line('gamba',5,[(50,3),(46,2),(48,3),(45,2),(43,3),(48,2)],.264,sustain=1.124)
    c.line('soprano',20,[(62,2),(58,3),(63,2.5),(67,2.5),(65,3),(62,4),(57,3)],.318,sustain=1.136)
    c.line('viol',33.42,[(57,1.58),(62,3),(69,1),(67,1),(65,3),(62,2),(60,2),(65,3),
                          (63,2.5),(60,2.5),(62,4)],.324,sustain=1.084)
    c.line('alto',50,[(55,5),(58,3),(62,2),(65,3),(62,2),(61,3),(57,2),
                       (62,6)],.239,sustain=1.123)
    c.line('soprano',59.82,[(62,2.5),(69,1.5),(70,1),(67,2.5),(64,2.5),(62,7.63)],
           .339,sustain=1.134)
    c.line('flute',69.94,[(74,3.5),(69,1.5),(66,4.5)],.179,sustain=1.13)


PIECES={'shore':coast, 'keep':cloister, 'forge':foundry, 'ora':keeper, 'deluge':breach, 'elegy':farewell}


def conduct(name):
    c=Chapel(name)
    PIECES[name](c)
    print(f'{name} has {c.calls} events',flush=True)
    return c.finish()
