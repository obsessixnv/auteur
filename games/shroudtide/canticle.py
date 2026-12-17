"""An original chamber score for the six tides of the sea fortress.

The rising half step and falling tritone in the diver's call are answered
by an ascent in the last movement. Numbers in the score are MIDI pitches.
"""
from resonance import Hall


# Each row gives the bass, the middle voice and the entrances of the call.
# Pairs are subdivisions within a bar and the responding pitch.
TOW=[
    (38,45,[(0,62),(3,63),(4,57)]),
    (34,48,[(2,53),(5,57)]),
    (39,46,[(0,63),(4,62),(6,60)]),
    (33,49,[(1,61),(5,57)]),
    (31,50,[(2,58),(4,57),(5,55)]),
    (34,41,[(3,53),(5,60)]),
    (39,46,[(1,58),(2,57),(5,51)]),
    (33,45,[(0,52),(4,55),(6,61)]),
    (38,50,[(0,62),(3,63),(4,57),(7,53)]),
    (36,43,[(3,55),(5,52)]),
    (34,41,[(0,53),(3,57),(5,60)]),
    (33,49,[(0,61),(4,57)]),
    (39,43,[(0,63),(4,62),(6,58)]),
    (31,46,[(1,55),(3,57),(5,58)]),
    (33,45,[(0,57),(3,52),(4,53),(6,49)]),
    (38,45,[(2,50),(5,57)])
]


def approach(index):
    # The wreck breathes between phrases. Choir pipes answer the horns in
    # the close. In the dock each bell decays under a stuttering low bow.
    beat=(.438,.39,.357)[index]
    bar=beat*8
    out=Hall(16*bar,313+index,loop=True)
    for i,(base,mid,call) in enumerate(TOW):
        t=i*bar
        u=1. if i<8 else 1.15
        jitter=lambda:out.rng.uniform(-.021,.021)
        out.note(t-.085,"bow",base,.61*u,bar+.21,.214,detune=-3)
        if i%4 in (0,2):
            out.note(t-.08,"bow",mid,.387,bar*1.1,-.36,detune=4)
        if i%4==0:
            out.hit(t-.074,"gong",.164,.513+i*.004,.23,duration=5.9,fall=1.68)
        if index==0:
            if i in (0,4,8,12,14):
                out.note(t+.067,"horn",base+12,.28*u,bar+.03,.377,rise=.49,tail=.97)
            if i not in (2,3,7,10,11,15):
                out.note(t+.19,"ens",mid+12,.226*u,bar,-.49,rise=.74,tail=.76)
            if i in (1,5,9,13):
                out.note(t+beat*2.39,"harp",base,.28,2.1,-.031)
        elif index==1:
            out.note(t-.048,"organ",mid+12,.368,bar+.18,-.34)
            if i in (2,3,5,6,9,10,14):
                out.note(t+.048,"trem",mid+12,.192,bar,.286,rise=.61,tail=.72)
            if i%2==0:
                out.hit(t+2*beat,"drum",.327,.867,0)
                out.note(t+beat*6,"sp",mid,.261,.62,.377)
        else:
            out.note(t,"pedal",base,.371,bar+.19,-.052)
            if i%4 in (1,2):
                out.note(t+.325,"shake",base,.441,bar,.09,rise=.72)
            for j in ((0,3,4,6)if i%3==0 else (0,2,5)):
                out.note(t+beat*j+jitter(),"sp",base+12 if j in (2,4,5) else base,
                         .398 if j==0 else .244,.71,.312)
            if i%2==1:out.hit(t+beat*4,"bar",.121,.47,-.5,soft=.19)
        for j,(step,note) in enumerate(call):
            start=t+beat*step+jitter()
            length=beat*((call[j+1][0]if j+1<len(call)else 8)-step)
            if index==0:
                out.note(start,"harp",note,.389 if i%4==0 else .268,2.84,-.43)
                if i in (0,3,6,8,10,14):
                    out.note(start-.013,"fiddle",note+12,.134*u,length+.163,-.05,detune=3)
            elif index==1:
                if i%4 in (0,1,3):
                    out.note(start,"ens",note,.421,length+.147,-.37,rise=min(.209,length*.21))
                out.note(start+.012,"harp",note+12,.21,2.1,.45)
            else:
                if j==0:out.note(start,"horn",note-12,.462,length+.227,.167)
                out.note(start+.021,"harp",note-12,.327,2.01,-.36)
                if i>=8:out.note(start-.04,"bow",note,.223,length+.162,-.56)
    out.room([.281,.325,.431][index],[1.,1.43,1.19][index])
    return out


def widow(phase):
    # A missing eighth in the first march. At high tide the eighth comes
    # back as two short final blows. The hand telegraph remains independent.
    steps=7 if phase==1 else 8
    beat=.284 if phase==1 else .232
    bar=steps*beat
    out=Hall(16*bar,54+phase,loop=True)
    for i,(base,mid,call) in enumerate(TOW):
        t=i*bar
        left=i%2==0
        out.note(t-.04,"shake",base,.767,bar+.312,.16,detune=-2)
        out.note(t-.06,"trem",mid+12,.47,bar+.26,-.429,detune=5)
        if phase==2:
            out.note(t+.09,"organ",mid+12,.337,bar,.58)
        if i%4==0:
            out.hit(t-.044,"crash",.313,.835,-.364,duration=3.123,fall=1.27)
        if i in (3,7,14):
            out.hit(t-.79,"rake",.196,1.17,.54,back=True,duration=.865,rise=.64)
        out.hit(t,"thump" if i%2==0 else "drum",.867,.974,0)
        if i%4 in (0,1,3):
            out.note(t-.06,"horn",mid,.78,bar*.92,.17,rise=.052)
        for j in range(steps):
            main=j in (0,3,5)
            if not main and phase==1 and j in (2,6):continue
            velocity=out.rng.uniform(.763,1.01)
            start=t+beat*j+out.rng.uniform(-.012,.012)
            pitch=base if j in (0,3)else mid if main else base+12
            out.note(start,"sp",pitch,(.81 if main else .44)*velocity,.47,
                     .353 if left else .27,detune=2 if j%2 else -4)
            if main and j:
                out.note(start,"skin",base+7,.54 if j==3 else .321,.92,-.26)
            if phase==2 and j>=6:
                out.hit(start+.011,"slit",.218,.71+j*.017,-.58)
                if j==7 and i%3:out.hit(start,"drum",.61,1.12,-.101,duration=.52)
        pitch=call[0][1]
        if i<12:
            out.note(t,"ens",pitch+12,.371,bar*1.07,-.24,detune=-5)
        if i%4 in (0,2):
            out.note(t-.081,"bow",pitch,.48,bar*1.49,.18)
        if phase==2 or i>=8:
            for j,(k,pitch) in enumerate(call[:2]):
                if k>=steps:continue
                out.note(t+k*beat-.014,"fiddle",pitch+12,.327 if j==0 else .256,
                         beat*(3 if j==0 else 2.3),-.07)
    out.room(.261,1.44)
    return out


def ending(severed):
    # Let the final triad hang over the water. In the bound ending the top
    # voice returns to D. The broken stay leaves a major seventh unresolved.
    out=Hall(22.8,145,loop=True)
    phrase=[(38,45,62),(39,46,63),(34,41,57),(33,49,61)] if severed else [
            (38,45,62),(34,41,65),(36,43,64),(38,45,62)]
    for i,(base,mid,high) in enumerate(phrase):
        t=i*4.52
        out.note(t,"bow",base,.51,4.63,.32,rise=.91,tail=1.24)
        out.note(t+.21,"ens",mid+12,.36,4.369,-.48,rise=1.12,tail=1.24)
        out.note(t+.34,"fiddle",high,.244,3.8,.178,rise=.417,tail=.95)
        out.note(t+.451,"harp",high+12,.427,4.1,-.34)
        if i==0:out.hit(t+.451,"gong"if severed else "chime",.16,.45,.36)
        if i==3:out.note(t+1.93,"harp",mid,.21,3.6,.24)
    out.room(.431,1.78)
    return out


def weather(index):
    out=Hall(18.64,913+index,loop=True)
    for side in (-1,1):
        for j in range(5):
            gust=out.rng.uniform(-.367,.351)+3.71*j+1.417*side
            low=[.111,.048,.027,.169][index]
            out.air(gust,6.86,.52,side*.932,low=low,high=.0023,
                    rise=2.76,fall=2.84,swirl=.63)
            out.air(gust+.849,5.96,.21,side*.792,low=.024,high=.0047,
                    rise=1.34,fall=3.154,swirl=.69)
            if index==2:
                out.hit(gust,"foam",.23,.608+.07*j,side*.68,rise=.236,fall=.647)
                out.hit(gust+.51,"stone",.063,.416,side*.62,rise=.31,fall=.29)
            else:
                out.air(gust-.341,4.69,.081,side*.929,low=.66,high=.09,
                        rise=1.92,fall=1.342,swirl=.51)
    for i in range(6):
        at=out.rng.uniform(0,18.64)
        side=out.rng.uniform(-.75,.75)
        out.hit(at,"rattle",.048,.34+i*.021,side,rise=.572,fall=.92,soft=.107)
        if i%3==0:
            out.hit(at+.74,"bar",.069,.286,side,rise=.127,fall=.739,soft=.18)
        out.tone(at+.094,47+i*3.771,32,5.61,.043,side,attack=.62,decay=1.4,grain=.204)
    out.room(.254 if index==2 else .081,1.17)
    return out


LOOPS={"drift":(approach,0),"abbey":(approach,1),"drydock":(approach,2),
       "march":(widow,1),"flood":(widow,2),"breach":(ending,True),"yoke":(ending,False),
       "spray":(weather,0),"gust":(weather,1),"hold":(weather,2),"swell":(weather,3)}


def loop_file(models,name):
    method,index=LOOPS[name]
    bed=method(index)
    score=method!=weather
    bed.save(models/("sound_"+name+".wav"),.682 if score else .474,.111 if score else .068)
