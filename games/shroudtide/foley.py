"""Short mono and stereo cues. The scene supplies direction at playback."""
from math import cos,exp,pi,sin,tau
from resonance import Hall,RATE,zeros


DURATIONS={
    "plank0":.57,"plank1":.53,"slab0":.51,"slab1":.54,"wade0":.64,"wade1":.73,
    "wind":.37,"shoot":.784,"clasp":1.09,"land":.86,"skid":.68,
    "evade":.68,"clean":1.27,"cut":.421,"sunder":.624,"miss":.41,
    "gash":.68,"cleft":.976,"plate":1.45,"hurt":1.19,"fall":3.17,
    "uncork":.67,"mend":1.87,"relic":2.51,"return":1.93,"save":2.17,
    "gate":3.88,"depart":2.36,"sink":1.51,"see":1.48,"warn":.68,
    "tell":.24,"whip":.51,"prime":1.13,"shot":2.37,"timber":1.62,
    "scream":1.47,"crash":2.08,"plume":2.13,"break":1.86,
    "surface":4.37,"surge":4.56,"sea":5.11,"iron":3.36,
    "opening":6.39,"arrival":2.47,"shut":2.13,"rest":1.042,
    "low":2.96,"lightning":4.1,"abyss":2.43,"impact":1.16,
}
STEREO={"opening","arrival","shut","lightning","low","abyss","impact"}


def throat(out,time,freq,end,seconds,level,pan=0):
    """Breath passing two resonant cavities. No sampled speech."""
    n=round(seconds*RATE)
    rng=out.rng
    phase=0
    signal=zeros(n)
    v=last=0.
    # A voiced reed, a soft flutter and a moving vowel.
    for i in range(n):
        pos=i/n
        v+=.029*(rng.random()-.5-v)
        phase+=tau*(freq+(end-freq)*pos+.032*freq*sin(17*pos)+v*freq*.24)/RATE
        grain=.31+.23*sin(21*pos-.7)
        source=sin(phase)+sin(2*phase+.61)*.52+sin(3*phase+.23)*.26
        vowel=.28*sin(5*phase+.63*sin(13*pos))+.14*sin(9*phase)+.087*sin(13*phase)
        last+=.237*(source+vowel+grain*v-last)
        signal[i]=last*(.354+.091*sin(32*pos))
    out.lay(time,signal,level,pan,rise=.118*seconds,fall=.47*seconds)
    out.air(time,seconds,.32*level,pan,low=.19,high=.054,rise=.06,fall=seconds*.69)


def foot(out,name):
    odd=int(name[-1])
    out.tone(.006,127-14*odd,43,.152,.39,decay=5.1,bend=3)
    out.hit(.004,"slit",.106,.446+odd*.064,duration=.087,soft=.19,fall=.061)
    out.hit(.03,"shaker",.12,1+odd*.033,duration=.131,fall=.08)
    if name.startswith("plank"):
        out.hit(0,"slit",.592,.576+.064*odd,duration=.217)
        out.hit(.03,"stone",.27,.813+odd*.132,offset=.13,duration=.24,soft=.267,fall=.118)
        out.tone(.045,521+odd*27,397,.19,.021,attack=.062,grain=.323)
    elif name.startswith("slab"):
        out.hit(.002,"stone",.437,1.08+odd*.164,offset=.036,duration=.246)
        out.hit(.019,"cap",.314,1.42-.086*odd,duration=.162)
        out.hit(.067,"links",.11,1.04+odd*.332,offset=.127,duration=.179)
        out.air(.005,.256,.52,low=.573,high=.041,fall=.214)
    else:
        out.hit(.002,"foam",.449,.97+odd*.12,offset=.394+odd*.48,duration=.4,fall=.296)
        out.air(.02,.44,.74,low=.321,high=.052,fall=.33,swirl=.921)
        for i in range(7):
            f=out.rng.uniform(223,1280)
            out.tone(out.rng.uniform(.028,.213),f,1.56*f,.058,.031,grain=.69)


def iron(out,name):
    hit=out.hit
    if name=="wind":
        hit(.002,"stone",.521,1.357,duration=.182)
        hit(.078,"rattle",.52,.981,duration=.191)
        out.tone(.004,82,266,.179,.172,decay=.418,grain=.76)
    elif name=="shoot":
        out.tone(.001,271,36,.315,.853,decay=6.9,bend=5)
        hit(0,"cap",.761,1.144,duration=.277)
        hit(.021,"links",.712,1.417,duration=.376)
        out.air(.014,.336,.78,low=.586,rise=.002,fall=.287)
    elif name=="clasp":
        hit(0,"bar",.739,.89,duration=.71)
        hit(0,"brake",.386,.677,duration=.72)
        hit(.03,"rattle",.618,1.52,duration=.28)
        out.tone(.003,143,73,.421,.703,decay=5.1,bend=4)
        for i in range(5):hit(.087+.039*i,"iron",.314-.051*i,1.21-.11*i,duration=.134)
    elif name=="land":
        hit(0,"drum",.589,1.614,duration=.632)
        hit(0,"bar",.268,.712,duration=.286)
        hit(.041,"stone",.56,.741,offset=.513,duration=.313)
        hit(.118,"shaker",.25,.84,duration=.274)
    elif name=="skid":
        hit(0,"rake",.649,1.616,duration=.313)
        hit(.113,"rattle",.57,1.41,duration=.246)
    elif name=="gate":
        hit(.002,"cap",.628,.831)
        hit(.031,"links",.532,.419,duration=1.89)
        hit(.052,"stone",.732,.371,duration=2.052)
        out.tone(.087,41,71,1.76,.161,attack=.31,decay=.706,grain=.562)
        for k in range(13):
            hit(.129+.121*k,"slit",.249,.464+k*.014,duration=.216)
        hit(1.621,"thump",.97,.821,duration=2.1,fall=1.61)
        hit(1.618,"bar",.96,.417,soft=.64)
    elif name=="break":
        hit(0,"bar",.837,.659)
        hit(.017,"glass",.546,.622)
        hit(.071,"crash",.491,1.321)
        hit(.129,"rattle",.581,.793)
        out.tone(.003,219,24,.794,.841,decay=6,bend=6)
    else:
        hit(.002,"brake",.78,.547,duration=1.89)
        hit(.017,"rattle",.506,.422,duration=1.242)
        hit(.418,"gong",.62,.62,duration=2.797,fall=1.083)
        hit(.637,"iron",.394,.434)
        out.note(.13,"bow",38,.67,2.822,.15)


def steel(out,name):
    hit=out.hit
    if name in ("evade","cut","sunder","miss","whip"):
        strong=name=="sunder"
        length=DURATIONS[name]-.043
        out.air(0,length,.75,low=.136 if strong else .239,high=.013,rise=.079,fall=length-.09)
        out.air(.054,.192,.527,low=.684,high=.069,rise=.039,fall=.111)
        if name=="evade":
            hit(.106,"shaker",.293,.878,duration=.21)
            hit(.227,"stone",.513,.561,offset=.19,duration=.31)
            hit(.237,"slit",.483,.467)
        elif name=="miss":
            out.tone(.017,734,378,.217,.092,attack=.05,grain=.38)
        elif name=="whip":
            hit(0,"links",.319,.911,offset=.08,duration=.31)
        else:
            hit(.027,"rake",.173,.46 if strong else .692,offset=.13,duration=.26,soft=.27)
            out.tone(.023,143 if strong else 234,59,.269,.192,attack=.036,decay=4.2,grain=.46)
    elif name=="clean":
        hit(.009,"chime",.51,.865,duration=1.01,fall=.503)
        hit(.079,"ring",.471,.634)
        out.tone(.033,217,76,.32,.49,attack=.005,bend=3)
    elif name=="plate":
        hit(.001,"brake",.814,.807)
        hit(0,"iron",.694,.74)
        hit(.022,"slit",.751,.689)
        hit(.048,"rattle",.572,1.19,duration=.29)
    elif name=="hurt":
        hit(0,"bar",.739,.69)
        hit(.012,"stone",.57,.82,duration=.44)
        out.tone(.004,172,46,.57,.721,decay=4.3,bend=6)
        throat(out,.029,116,72,.547,.74)
    else:
        heavy=name=="cleft"
        out.air(0,.321,.837,low=.654,high=.024,rise=.001,fall=.286)
        out.tone(.002,254,31 if heavy else 76,.38,.99,bend=7,decay=5.21)
        hit(0,"cap",.82,.642 if heavy else .831,duration=.356)
        hit(.026,"foam",.576,1.139,offset=1.32,duration=.288)
        hit(.062,"glass",.327,.47,offset=.014,duration=.342,soft=.221)
        if heavy:
            hit(.008,"drum",.739,1.406,duration=.87,fall=.427)
            hit(.013,"slit",.839,.575)
            hit(.11,"rattle",.28,1.07,duration=.327)


def warning(out,name):
    hit=out.hit
    if name in ("see","warn"):
        throat(out,.037,84 if name=="see" else 156,137 if name=="see" else 112,
               1.24 if name=="see" else .474,.72)
        hit(0,"rake",.28,.738,duration=.512,soft=.358)
        hit(.02,"rattle",.223,.924,offset=.218,duration=.29)
    elif name=="tell":
        hit(0,"ring",.423,1.614,duration=.16)
        hit(.02,"links",.25,1.32,duration=.103)
    elif name=="prime":
        hit(.025,"stone",.673,1.27,duration=.23)
        hit(.127,"iron",.613,1.521,duration=.49)
        hit(.352,"cap",.812,1.79,duration=.191)
        out.tone(.241,490,811,.647,.114,attack=.414,decay=.58,grain=.17)
    elif name=="shot":
        out.air(.002,1.54,1.,low=.721,rise=.0007,fall=1.537)
        out.tone(0,311,41,.63,1.1,bend=11,decay=5.2)
        hit(0,"thump",1.14,1.718,duration=1.94)
        hit(.001,"glass",.76,.548,soft=.28)
        hit(.027,"bar",.81,.517)
        hit(.138,"drum",.393,1.232)
    elif name=="timber":
        hit(.002,"stone",.662,.461,duration=1.42,rise=.27)
        hit(.033,"rattle",.781,.523,duration=1.12,rise=.081)
        out.tone(.014,56,94,.783,.239,grain=1.3,attack=.16,decay=.61)
        throat(out,.211,64,124,.77,.67)
    elif name=="scream":
        for i,p in enumerate((293.66,349.23,440,554.36)):
            throat(out,.064*i,p*.718,p,1.287,.42)
        out.hit(0,"chime",.425,.623,back=True,duration=1.329,rise=.887)
        out.tone(.06,74,236,1.21,.214,attack=.93,decay=.117,grain=.144)
    elif name=="sink":
        hit(.008,"links",.342,.43,duration=.731)
        throat(out,.096,92,38,.887,.52)
        hit(.224,"stone",.515,.461,duration=.627)
        hit(.43,"bar",.671,.633,duration=.852)


def water(out,name):
    hit=out.hit
    length=DURATIONS[name]
    if name=="crash":
        hit(.002,"thump",1.18,.922)
        hit(.021,"glass",.58,.493)
        hit(.016,"bar",.721,.617)
        out.tone(.001,218,33,.98,.872,bend=9,decay=5.88)
    if name in ("surface","surge","sea"):
        hit(0,"gong",.525,.524,duration=length-.09,fall=1.32)
        throat(out,.357,61,131 if name=="surge" else 47,2.803,.653)
        hit(.131,"thump",.572,.637)
    if name=="plume":out.tone(.006,82,219,.64,.496,attack=.081,grain=.776)
    out.air(.006,length-.02,.837,low=.078,high=.003,rise=.081,fall=.667*length,swirl=.962)
    for k in range(5):
        dt=length*k*.082
        hit(dt,"foam",.639,.621+.198*k,offset=.085*k,duration=length*.563,
            rise=.11 if k else .028,fall=.421)
        out.air(.07+dt,.73,.331,low=.31,high=.08,rise=.073,fall=.51,swirl=.723)


def breath(out,name):
    hit=out.hit
    if name=="uncork":
        out.tone(.179,376,667,.093,.37,attack=.003,bend=2.)
        hit(.002,"shaker",.382,.574,duration=.23)
        hit(.166,"slit",.19,1.32,duration=.18)
        hit(.213,"foam",.48,1.68,duration=.372)
    if name=="mend":
        hit(.006,"foam",.46,1.12,duration=.412)
        hit(.006,"chime",.145,.871,duration=1.63)
        out.note(.031,"harp",62,.57,1.71,0)
        out.note(.129,"harp",69,.37,1.54,0)
    if name in ("relic","save","return","depart"):
        relic=name=="relic"
        hit(.034,"ring",.296,.618)
        hit(.11,"chime",.216,.709)
        for i,tone in enumerate([50,57,65,74] if relic else [38,45,53,62]):
            out.note(.024+.149*i,"harp",tone,.52-.061*i,1.423,.15)
        if name=="save":
            out.air(.041,1.62,.34,low=.4,rise=.084,fall=1.29)
            hit(.794,"cap",.47,.84,duration=.343)
        if name=="depart":out.tone(.31,57,36,1.41,.138,attack=.572)
    elif name=="fall":
        hit(0,"thump",.86,.753)
        hit(.006,"gong",.613,.546)
        hit(.632,"stone",.63,.713,duration=.612)
        out.tone(.036,84,31,2.886,.273,decay=2.14,bend=2)
        throat(out,0,124,69,1.61,.48)
    elif name=="rest":
        out.air(0,.924,.43,low=.091,high=.004,rise=.312,fall=.57)
        out.tone(.128,58,51,.571,.093)


def accent(out,name):
    hit=out.hit
    if name in ("opening","arrival","shut"):
        hit(.021,"gong",.61,.711 if name=="opening" else .946,.174)
        hit(.314,"chime",.24,.592,-.35)
        if name=="opening":
            out.note(.841,"horn",38,.578,4.986,.43)
            out.note(1.67,"trem",50,.27,3.719,-.37)
            hit(2.563,"links",.183,.473,-.29)
            out.air(2.196,3.531,.36,.176,low=.217,rise=1.69,fall=1.577)
        else:hit(.011,"cap",.29,.817,-.361)
    elif name=="lightning":
        hit(.005,"thump",.97,.614,.41)
        hit(.079,"bar",.738,.322,-.61)
        out.air(.023,3.342,.78,.347,low=.028,high=.004,rise=.067,fall=2.319,swirl=.87)
    elif name=="impact":
        hit(.028,"drum",.79,1.085,.105)
        out.tone(.001,139,32,.73,.452,decay=5.39,bend=7.)
    else:
        out.tone(.005,92,39,1.83,.38,bend=3)
        hit(.123,"foam",.36,.584,-.49,soft=.196)
        throat(out,.14,71,48,1.54,.411,.293)
        if name=="abyss":
            hit(.054,"drum",.61,.882,.17)
            hit(.043,"ring",.334,.574,-.26)


def cue_file(models,name):
    seconds=DURATIONS[name]
    out=Hall(seconds,sum(ord(c)*(1+i)for i,c in enumerate(name)),stereo=name in STEREO)
    step=name[:-1] in ("plank","slab","wade")
    if step:foot(out,name)
    elif name in ("wind","shoot","clasp","land","skid","gate","iron","break"):iron(out,name)
    elif name in ("evade","cut","sunder","miss","whip","clean","plate","hurt","gash","cleft"):steel(out,name)
    elif name in ("see","warn","tell","prime","shot","timber","scream","sink"):warning(out,name)
    elif name in ("surface","surge","sea","plume","crash"):water(out,name)
    elif name in STEREO:accent(out,name)
    else:breath(out,name)
    # Thin room reflections on close foley. Stone and hull space get
    # their longer tails from the loop and the large transition cues.
    weight=.13 if step else .24 if seconds<1 else .319
    size=.367 if step else .617 if seconds<1 else 1.341
    out.room(weight,size)
    # The thunder lands underneath a blade strike. Likewise the low
    # drum doubles a positional crash in the centre of the stereo mix.
    trim={"impact":.548,"lightning":.549,"shut":.727,"low":.719}.get(name,1.)
    out.save(models/("sound_"+name+".wav"),(.59 if step else .804)*trim,
             (.107 if step else .144)*trim)
