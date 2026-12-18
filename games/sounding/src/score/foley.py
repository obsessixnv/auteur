"""Performed cues and props. Gains assume one listener, centred about 4 m away."""
import numpy as np

from acoustics import (F, rng, clock, note, band, norm, colour, osc, fade, envelope, bend,
                       reverb, add, tidy, window)
from objects import strike, bell, knock, rasp, spray, links, voice

# Length includes the return from the specific room assigned to each cue.
CUES = {
    'step':(.64,.232,'ship'),   'step2':(.67,.218,'ship'),
    'wetstep':(.82,.221,'yard'),'wetstep2':(.91,.228,'yard'),
    'roll':(.91,.286,'yard'),   'clean':(1.7,.34,'gate'),
    'slash':(.64,.289,'yard'),  'slash2':(.73,.286,'yard'),
    'heavy':(.91,.377,'gate'),  'thrust':(.72,.342,'yard'),
    'hit':(.9,.519,'yard'),     'crush':(1.61,.562,'gate'),
    'guard':(1.36,.497,'gate'), 'miss':(.95,.362,'yard'),
    'stagger':(1.8,.459,'nave'),'riposte':(1.8,.592,'gate'),
    'blocked':(.94,.386,'gate'),'hurt':(1.39,.404,'ship'),
    'die':(3.35,.392,'nave'),   'breath':(1.66,.196,'ship'),
    'tell':(1.1,.42,'gate'),    'warning':(1.78,.464,'gate'),
    'chant':(3.29,.34,'vault'), 'chain':(1.1,.386,'yard'),
    'latch':(.81,.476,'gate'),  'haul':(1.18,.321,'yard'),
    'hiss':(2.16,.272,'gate'),  'potion':(1.87,.294,'gate'),
    'shrine':(4.5,.322,'nave'), 'gate':(4.17,.423,'gate'),
    'chime':(3.84,.319,'nave'), 'bell':(7.5,.414,'vault'),
    'rise':(4.8,.413,'vault'),  'wave':(3.74,.458,'gate'),
    'win':(6.6,.392,'vault'),   'lever':(1.53,.39,'gate'),
    'drip':(2.24,.155,'nave'),  'click':(.44,.185,'ship'),
}


def swish(r, speed=1, power=1):
    """Turbulence peaks at the closest approach, then the edge drops in pitch."""
    t=clock(.42/speed)
    u=t*speed
    amp=window(u,[(0,0),(.045,.16),(.088,.78),(.116,1),(.141,.61),(.25,.11),(.42,0)])
    wind=band(r,t,78,513/power) + band(r,t,330,1380)*.62
    edge=band(r,t,2500,7900)*np.exp(-((u-.096)/.042)**2)
    whistle=osc((330-161*np.tanh((u-.115)*32))*speed/power,t)
    return norm(amp*(wind + .35*edge + whistle*.087))


def baulk(r, scale):
    result=np.zeros_like(clock(1.08),dtype=F)
    for i,at in enumerate([0,.021,.058,.103,.164,.176,.303]):
        add(result, strike(r,'oak',r.uniform(95,197)/scale,.57,1.3,1.4),at,.75**i)
    add(result,rasp(r,2344,260,.38,93),.017,.38)
    return norm(result)


def recede(r,t,level=1):
    breaking = band(r,t,110,429) + .66*band(r,t,360,1270)
    foam = band(r,t,1420,6200)
    lift = window(t/t[-1],[(0,0),(.2,.82),(.31,1),(.39,.7),(.64,.41),(.76,.19),(1,0)])
    crest = window(t/t[-1],[(0,0),(.22,.15),(.28,.92),(.42,.82),(.7,.19),(1,0)])
    return norm(breaking*lift + foam*crest*level)


def cue(key):
    r=rng(('prop',key))
    seconds,peak,room=CUES[key]
    t=clock(seconds)
    out=np.zeros(len(t),F)
    def put(sound,at,level=1):
        add(out,sound,at,level)
    def metal(at,hz,loud=1,life=.4):
        put(strike(r,'iron',hz,min(seconds,1.62*life),life),at,loud)
    def air(at,a,b,sec,loud,grit=0):
        put(rasp(r,a,b,sec,grit),at,loud)
    def cough(at,hz,f1,sec,loud,mouth='a',size=1.1):
        u=clock(sec)
        pitch=f1+(hz-f1)*np.exp(-u/(sec*.21))+np.sin(u*36)*12
        pulse=voice(r,u,pitch,mouth,'m',size,.72,1.9,.31)
        stutter=window(u/sec,[(0,.3),(.06,1),(.172,.69),(.368,.33),(.5,.46),(.85,.21),(1,0)])
        pulse+=band(r,u,231,927)*.38+band(r,u,721,1910)*.24
        put(pulse*stutter*envelope(u,.019,sec*.54,sec*.34),at,loud)
    def toll(at,pitch,level,dark=False):
        put(bell(r,note(pitch),max(.31,seconds-at-.075),dark),at,level)
    wet=room in ['nave','vault']
    if key.startswith(('step','wetstep')):
        water=key.startswith('wet')
        left=key.endswith('2')
        offset=.044 if left else .059
        # The heel and toe land apart. The chain follows after the impact.
        put(knock(r,119 if left else 98,.46,.29),.002,.62)
        put(strike(r,'rock',203 if left else 178,.24,.63),offset,.48)
        air(.002,962,381,.22,.61,138)
        air(.029,5123,1791,.17,.29,183)
        put(links(r,.08,4,.28,.84,.29),offset+.012,.096)
        put(strike(r,'oak',391,.18,.37,.31),offset+.039,.17)
        if water:
            put(spray(r,171,.47,.113,783 if left else 646),.008,.66)
            air(.018,5012,1567,.429,.73,110)
            put(spray(r,62,.32,.117,1489),.215,.32)
        else:
            for _ in range(7):
                put(strike(r,'rock',r.uniform(760,2620),.089,.33,.41),r.uniform(.062,.186),r.uniform(.02,.097))
    elif key=='roll':
        air(0,1410,225,.46,.91,33)
        air(.22,470,2466,.337,.58,211)
        put(knock(r,93,1.22),.143,.72)
        put(links(r,.34,11,.33,1.42),.078,.31)
        put(knock(r,141,.63,.4),.396,.54)
        metal(.425,488,.41,.26)
    elif key=='clean':
        air(0,1944,163,.362,.7)
        put(knock(r,67,1.77),.086,.86)
        put(strike(r,'sword',1415,1.36,1.08)[::-1][-4900:],.009,.42)
        put(strike(r,'sword',1415,1.36,1.08),.213,.68)
        toll(.267,86,.31)
    elif key in ('thrust','heavy','slash','slash2'):
        speed,weight={'thrust':(1.56,1.08),'heavy':(.72,1.76),'slash':(1,1),'slash2':(1.19,.92)}[key]
        put(swish(r,speed,weight),0,1.41)
        put(links(r,.12,4,.1,1.34,.34),.006,.17)
        put(strike(r,'sword',r.uniform(1240,1310)/weight,.41,.38),.052/speed,.18)
        if key=='heavy':
            air(.06,511,154,.54,.58,113)
            put(bend(t,145,48,.083)*envelope(t,.091,.092),.012,.23)
        if key=='thrust':
            air(.037,550,4831,.21,.53)
            metal(.11,2058,.23)
    elif key in ('hit','crush','riposte'):
        mass={'hit':1,'crush':1.68,'riposte':1.32}[key]
        put(knock(r,103/mass,mass),.004,1.07)
        put(strike(r,'rock',247/mass,.46,.71*mass),.009,.59)
        metal(.002,1107/mass,.428,mass*.52)
        air(.008,4120,455,.217,.85,321)
        put(spray(r,64,.231,.064,928),.036,.36)
        put(baulk(r,mass*.69),.045,.4)
        if key!='hit':
            put(knock(r,59,1.81),.074,.89)
            put(links(r,.51,18,.55,1.81),.106,.266)
            put(strike(r,'skin',67,.97,1.02),.183,.35)
        if key=='riposte':
            put(strike(r,'sword',1560,1.48,1.57),.002,.83)
            put(knock(r,83,1.7),.34,.77)
            air(.311,601,2705,.317,.65,140)
    elif key in ('guard','blocked','miss','stagger'):
        if key=='miss':
            put(strike(r,'rock',421,.37,1.3,.57),0)
            air(.014,540,5400,.289,.94,193)
            metal(.031,1742,.74,.96)
            for i in range(13):
                k=r.uniform(.019,.362)
                put(strike(r,'rock',r.uniform(960,3210),.094,.73,.42),k,.19-.44*k)
        else:
            strong=key=='stagger'
            put(strike(r,'sword',929 if strong else 1524,1.25,1.35),0,.92)
            put(strike(r,'shell',162 if key=='guard' else 241,.91,1.45),.013,.83)
            metal(.032,1842,.46,1.22)
            put(knock(r,74,1.15),.011,.62)
            put(links(r,.27,13,.44,1.62),.041,.27)
            if strong:
                put(baulk(r,.84),.043,.74)
                put(knock(r,79,1.84),.118,.82)
                toll(.17,82,.36)
            elif key=='blocked':
                air(.022,4960,1166,.329,.84,191)
                put(strike(r,'oak',334,.27,.68,.5),.09,.77)
    elif key in ('hurt','die','breath'):
        if key=='hurt':
            cough(0,281,131,.58,1.32,'eh')
            put(knock(r,109,1.2),.019,.61)
            air(.05,961,371,.395,.36)
            put(links(r,.21,5,.25,1.21),.077,.18)
        elif key=='die':
            cough(.007,302,129,1.24,1.3)
            air(.44,661,1466,.61,.29)
            put(links(r,.59,19,.15,1.36),.23,.38)
            put(knock(r,73,1.59),.838,.98)
            air(.76,1844,394,.72,.63,91)
            put(strike(r,'iron',891,1.11,1.56),.91,.54)
            metal(1.162,1047,.34,1.51)
        else:
            air(.001,625,2292,.443,.79)
            cough(.45,189,124,.74,.36,'m')
            air(.421,1692,561,.825,.91,48)
    elif key in ('tell','warning','chant'):
        # Bright, single lift on ordinary attacks. The Keeper draws two heavy catches.
        if key=='tell':
            put(strike(r,'sword',2119,.89,.73),0,.87)
            air(.012,418,2900,.287,.93,169)
            metal(.069,2832,.38,.76)
        elif key=='warning':
            put(knock(r,93,.83),0,.64)
            for at in (0,.145):
                put(strike(r,'shell',309-321*at,.79,1.37),at,.83)
                metal(at+.016,1249-1619*at,.93,1.03)
            air(.013,517,2531,.424,.84,91)
            put(links(r,.28,9,-.35,1.48),.007,.52)
        else:
            u=clock(1.42)
            for pitch,size,at in [(57,1.1,0),(45,.914,.028),(64,1.12,.074)]:
                hz=note(pitch)*(1-.078*np.exp(-u/.118)+.055*np.minimum(1,u**2))
                wail=voice(r,u,hz,'u','a',size,.094,.156,.39)
                env=window(u,[(0,0),(.103,.6),(.476,.87),(.845,1),(1.14,.42),(1.42,0)])
                put(wail*env,at,.84)
            put(links(r,.45,8,.35,1.65),.027,.33)
    elif key=='chain':
        put(strike(r,'shell',301,.47,.69),.002,.6)
        put(knock(r,146,.61),0,.88)
        put(links(r,.31,19,.49,1.15),.012,.93)
        put(swish(r,1.49,.9),.012,.84)
        air(.006,3950,572,.411,.66,207)
    elif key=='latch':
        put(strike(r,'sword',1753,.73,.77),0,1.03)
        put(knock(r,118,.73),.014,.86)
        metal(.035,634,.73,.77)
        put(links(r,.106,6,.47,1.34),.043,.673)
    elif key=='haul':
        put(links(r,.51,21,-.37,1.73),.001,1.11)
        air(.003,628,2123,.448,.85,142)
        put(knock(r,84,1.36),.287,.82)
        put(strike(r,'shell',289,.64,.78),.311,.52)
    elif key=='hiss':
        air(.004,1531,6310,.79,1.1,75)
        air(.025,3142,864,1.41,.84,51)
        put(spray(r,117,.821,.33,1230),.122,.38)
    elif key=='potion':
        put(strike(r,'cup',1185,.83,.62),.004,.76)
        put(bend(t,470,950,.022)*envelope(t,.003,.026),.025,.55)
        put(spray(r,83,.57,.177,317),.102,.83)
        air(.037,1991,589,.579,.64,56)
        toll(.374,78,.54)
        toll(.509,85,.27)
    elif key in ('shrine','chime','bell','win'):
        if key=='shrine':
            air(.001,216,2820,.92,.75,67)
            for i,hz in enumerate((62,69,76,77)):
                toll(.143+i*.186,hz,.86-i*.13)
            put(spray(r,102,.76,.33,1931),.124,.37)
        elif key=='chime':
            toll(.001,74,1)
            toll(.218,81,.57)
            put(links(r,.17,6,.28,.84),.009,.249)
        elif key=='bell':
            put(knock(r,61,1.96),.009,.61)
            toll(.007,50,1)
            toll(.014,38,.51,True)
            put(strike(r,'iron',361,2.4,2.58,2.18),.026,.472)
            put(links(r,.713,12,.17,2),.061,.234)
        else:
            toll(.002,38,.95,True)
            toll(.012,50,1)
            for i,pitch in enumerate((62,69,63,67,65)):
                toll(.29+i*.45,pitch,.64-i*.049)
            u=clock(4.29)
            for pitch in (50,53,57,62):
                x=voice(r,u,note(pitch),'a','m',1,.027,.12)
                put(x*envelope(u,.89,2.1,1.57),.47,.226)
    elif key in ('lever','gate'):
        put(knock(r,79,1.4),.007,.78)
        metal(.014,869,.69,1.27)
        put(baulk(r,1.15),.031,.54)
        if key=='lever':
            put(links(r,.23,8,-.25,1.61),.012,.49)
            air(.016,334,1362,.44,.69,31)
            put(knock(r,105,1.3),.397,.84)
            metal(.428,427,.64,1.36)
        else:
            air(.009,98,318,2.94,1.05,39)
            air(.069,963,257,2.68,.64,87)
            put(links(r,2.27,57,-.16,2.1),.074,.527)
            for i in range(13):
                at=.14+.165*i+r.uniform(-.019,.019)
                put(strike(r,'oak',r.uniform(146,218),.47,1.06),at,.32)
                metal(at+.027,r.uniform(530,715),.276,.39)
            # A hinge strains at the same rate as the capstan.
            u=clock(2.31)
            C=582+np.sin(34*u)*17-43*np.sin(7*u)
            groan=osc(C,u)+osc(C*.498,u)*.73+osc(C*2.045,u)*.38
            put(fade(groan,.37,.31)*(.32+.45*np.cos(23*u)+.23*np.sin(39*u)),.084,.087)
            put(knock(r,56,2),2.371,.971)
            put(baulk(r,1.52),2.406,.72)
            metal(2.439,509,.56,1.86)
    elif key in ('rise','wave'):
        put(recede(r,clock(2.6 if key=='rise' else 1.77),.79),0,.92)
        put(spray(r,231,1.39,.51,520),.339,.52)
        put(knock(r,61,2.04),.084,.72)
        if key=='rise':
            put(links(r,1.61,38,.051,2.32),.041,.41)
            toll(.092,39,.63,True)
            toll(.43,50,.41,True)
            put(baulk(r,1.7),.232,.52)
            air(.624,141,536,2.81,.74,71)
        else:
            put(baulk(r,1.26),.182,.71)
            put(knock(r,51,2.5),.214,.88)
            air(.007,67,419,1.67,.6)
            air(.093,3712,791,2.69,.67,82)
            put(spray(r,165,1.84,.53,836),.36,.41)
    elif key=='drip':
        put(spray(r,9,.227,.039,495),.001,.89)
        put(spray(r,4,.189,.03,778),.189,.46)
    elif key=='click':
        put(strike(r,'oak',398,.15,.37,.337),.001,.86)
        metal(.021,1683,.82,.39)
    else:
        raise ValueError(key)
    out=norm(out)
    # Interior tails belong to the sound, even after the player leaves its source.
    reflected=norm(reverb(out,room))
    out+=reflected*(.473 if wet else .217 if room=='gate' else .103)
    # Asymmetric transients can regain a small DC offset in the soft knee.
    # Compensate inside the tail window to keep the endpoints silent.
    edged=fade(np.ones(len(out),F),.00084,min(seconds*.173,.3))
    sound=tidy(out,peak)*edged
    sound-=edged*(np.sum(sound,dtype=np.float64)/np.sum(edged,dtype=np.float64))
    return norm(sound,peak)
