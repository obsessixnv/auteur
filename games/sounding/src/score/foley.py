"""Performed cues and props. Gains assume one listener, centred about 4 m away."""
import numpy as np

from acoustics import (F, rng, clock, note, band, norm, colour, osc, fade, envelope, bend, spectrum,
                       reverb, add, tidy, window)
from objects import strike, bell, knock, rasp, spray, bubble, links, voice
from epilogue import harbour

# Length includes the return from the specific room assigned to each cue.
CUES = {
    'step':(.64,.199,'ship'),   'step2':(.67,.207,'ship'),
    'wetstep':(.82,.221,'yard'),'wetstep2':(.91,.228,'yard'),
    'roll':(.91,.286,'yard'),   'clean':(1.7,.34,'gate'),
    'slash':(.64,.289,'yard'),  'slash2':(.73,.314,'yard'),
    'heavy':(.91,.377,'gate'),  'thrust':(.72,.342,'yard'),
    'hit':(.9,.519,'yard'),     'crush':(1.61,.562,'gate'),
    'guard':(1.36,.535,'gate'), 'miss':(.95,.362,'yard'),
    'stagger':(1.8,.459,'nave'),'riposte':(1.8,.592,'gate'),
    'blocked':(.94,.386,'gate'),'hurt':(1.39,.436,'ship'),
    'die':(3.35,.392,'nave'),   'breath':(1.66,.175,'ship'),
    'tell':(1.1,.42,'gate'),    'warning':(1.78,.464,'gate'),
    'chant':(3.29,.34,'vault'), 'chain':(1.1,.386,'yard'),
    'latch':(.81,.476,'gate'),  'haul':(1.18,.321,'yard'),
    'hiss':(2.16,.272,'gate'),  'potion':(1.87,.294,'gate'),
    'shrine':(4.5,.322,'nave'), 'gate':(4.17,.423,'gate'),
    'chime':(3.84,.319,'nave'), 'bell':(7.5,.414,'vault'),
    'rise':(4.8,.413,'vault'),  'wave':(3.74,.458,'gate'),
    'win':(6.6,.392,'vault'),   'lever':(1.53,.39,'gate'),
    'drip':(2.24,.136,'nave'),  'click':(.44,.185,'ship'),
    'lamps':(3.8,.325,'gate'),  'drowned':(3.8,.325,'gate'),
}


def swish(r, speed=1, power=1):
    """Air rolls off the leading edge, then the blade falls away in pitch.

    The rules start a swing five ticks before its first possible contact. Even
    the broadest attack needs its first rush of air inside that interval.
    """
    t=clock(.42/speed)
    u=t*speed**.52
    amp=window(u,[(0,0),(.029,.24),(.054,.79),(.071,1),(.087,.65),
                  (.114,.19),(.169,.063),(.31,0)])
    air=band(r,t,85,512/power)+.68*band(r,t,315,1440)
    rush=band(r,t,1050,3690)*np.exp(-((u-.058)/.041)**2)
    edge=band(r,t,3010,8120)*np.exp(-((u-.061)/.026)**2)
    whistle=osc((481-238*np.tanh((u-.077)*47))*speed/power,t)
    wake=band(r,t,180,411)*window(u,[(0,0),(.046,0),(.1,.24),(.134,.13),(.23,0)])
    return norm(amp*(air+.47*rush+.53*edge+whistle*.119)+wake)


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


def shallows(r,left):
    """A boot pushes a lip of water out, then draws a pocket of air behind it."""
    t=clock(.52)
    wake=band(r,t,220,1050)*envelope(t,.012,.055)
    rim=band(r,t,1040,4780)*envelope(t,.008,.038)
    out=wake*.86+rim*.59
    toe=.052 if left else .074
    add(out,band(r,t,410,3210)*envelope(t,.016,.071),toe,.58)
    # Large rising cavities stay close to the heel. The scattered, lighter beads
    # fall back from different heights, with a much shorter life at higher pitch.
    for i in range(54):
        if i<4:
            at=(.014,toe,toe+.052,toe+.103)[i]+r.uniform(-.009,.013)
            hz=(385,252,472,641)[i]*r.uniform(.71,1.31)
            level=(.156,.128,.097,.063)[i]
        else:
            at=r.uniform(.019,.317)
            hz=r.uniform(530,3910)
            level=r.uniform(.047,.154)*(1-at/.39)
        add(out,bubble(r,hz),at,level)
    return norm(out)


def breath(r):
    """Air through the collar and a brief catch in the throat before the swing."""
    t=clock(1.18)
    air=band(r,t,120,7050)
    drawn=colour(air,[(0,0),(370,.54),(820,1),(1340,.37),(1970,.76),
                      (2300,.52),(3620,.17),(5760,.05),(6900,0)])
    spent=colour(air,[(0,0),(310,.37),(590,.98),(1250,.26),
                      (1650,.54),(2210,.22),(3920,.06),(6950,0)])
    intake=window(t,[(0,0),(.044,.54),(.102,.39),(.19,.87),(.256,1),(.32,.54),(.39,0)])
    release=window(t,[(.37,0),(.414,.72),(.486,1),(.54,.41),(.68,.27),(.937,.11),(1.18,0)])
    grain=np.interp(t,np.linspace(0,t[-1],41),r.uniform(.61,1.14,41))
    throat=voice(r,t,98+63*np.exp(-((t-.402)/.14)**2),'m','o',.989,.41,.8,.391)
    return norm((norm(drawn)*intake+.71*norm(spent)*release)*grain + throat*release*.41)


def shield(r):
    """The blade flexes, catches on the rim and sets the hollow boss ringing."""
    t=clock(1.25)
    boss=spectrum(r,t,209,[.71,1,1.79,1.83,2.77,3.98,5.73,7.36,9.43,12.4,19.1],
                  [.45,.81,.89,.33,.51,.47,.29,.26,.24,.14,.12],
                  [.072,.194,.312,.173,.347,.246,.142,.118,.089,.073,.064],.0011)
    rim=spectrum(r,t,1212,[.62,1,1.011,1.48,2.27,2.82,3.68,4.32,6.53],
                 [.23,.37,.31,.52,.78,.28,.37,.22,.21],
                 [.064,.13,.099,.174,.182,.137,.107,.079,.047],.0007)
    out=boss*1.13
    add(out,strike(r,'iron',2547,.31,.41,.69),.001,.69)
    add(out,rim,.005,.86)
    add(out,knock(r,111,1.16),.011,.75)
    add(out,strike(r,'shell',255,.53,.81,1.2),.017,.54)
    add(out,rasp(r,4170,958,.142,173),.023,.39)
    # A shorter, softer second contact. The arm absorbs the next bounce.
    add(out,rim,.051,.44)
    add(out,strike(r,'oak',342,.27,.68,.5),.061,.51)
    add(out,links(r,.171,7,-.29,1.22),.079,.217)
    return norm(out)


def cue(key):
    seconds,peak,room=CUES[key]
    if key in ('lamps','drowned'):
        return harbour(key=='drowned',seconds,peak,room)
    r=rng(('prop',key))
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
        pitch=f1+(hz-f1)*np.exp(-u/(sec*.28))+np.sin(u*29)*8
        pulse=voice(r,u,pitch,mouth,'o',size,.66,1.14,.36)
        stutter=window(u/sec,[(0,.18),(.087,1),(.19,.87),(.289,.52),(.43,.41),(.85,.13),(1,0)])
        pulse+=band(r,u,231,927)*.32+band(r,u,721,1910)*.23
        put(pulse*stutter*envelope(u,.024,sec*.64,sec*.34),at,loud)
    def toll(at,pitch,level,dark=False):
        put(bell(r,note(pitch),max(.31,seconds-at-.075),dark),at,level)
    wet=room in ['nave','vault']
    if key.startswith(('step','wetstep')):
        water=key.startswith('wet')
        left=key.endswith('2')
        offset=.043 if left else .062
        # Leather takes the heel. The toe catches loose grit or presses out water.
        put(knock(r,92 if left else 84,.62,.32),.002,.89 if water and left else .94)
        put(strike(r,'rock',169 if left else 197,.22,.54),offset,.29 if water else .54)
        put(knock(r,158 if left else 139,.31,.21),offset+.007,.33)
        air(.004,634,275,.139,.29,57)
        put(links(r,.089,3,.28,1.05,.29),offset+.019,.061)
        if water:
            put(shallows(r,left),.012 if left else .004,.98 if left else .85)
        else:
            air(offset-.019,3702,1358,.123,.23,153)
            for _ in range(9):
                put(strike(r,'rock',r.uniform(910,3610),.089,.29,.41),
                    offset+r.uniform(0,.121),r.uniform(.018,.074))
    elif key=='roll':
        air(0,1870,219,.317,.65)
        air(.19,342,2290,.296,.341,163)
        put(knock(r,86,1.36),.138,.93)
        put(links(r,.334,9,.33,1.37),.089,.265)
        put(strike(r,'shell',198,.43,.38,1.3),.181,.27)
        put(knock(r,127,.77,.41),.374,.67)
        air(.361,1140,343,.185,.334,127)
        metal(.413,645,.232,.24)
    elif key=='clean':
        air(0,1944,163,.362,.7)
        put(knock(r,67,1.77),.086,.86)
        put(strike(r,'sword',1415,1.36,1.08)[::-1][-4900:],.009,.42)
        put(strike(r,'sword',1415,1.36,1.08),.213,.68)
        toll(.267,86,.31)
    elif key in ('thrust','heavy','slash','slash2'):
        speed,weight={'thrust':(1.56,1.08),'heavy':(.72,1.76),'slash':(1,1),'slash2':(1.19,.92)}[key]
        put(swish(r,speed,weight),0,1.41)
        put(links(r,.107,4,.1,1.34,.34),.003,.154)
        put(strike(r,'sword',r.uniform(1370,1520)/weight,.37,.31),.031/speed,.168)
        if key=='heavy':
            air(.008,689,161,.319,.56)
            put(bend(t,215,48,.069)*envelope(t,.063,.071),.006,.267)
        elif key=='thrust':
            air(.015,681,5523,.128,.73)
            metal(.074,2597,.266,.23)
        elif key=='slash2':
            air(.004,4430,1244,.177,.67)
            put(bend(t,693,158,.057)*envelope(t,.047,.044),.004,.163)
        else:
            air(.023,804,3107,.127,.41)
    elif key in ('hit','crush','riposte'):
        mass={'hit':1,'crush':1.68,'riposte':1.32}[key]
        # A cutting edge parts the outer mail before the body takes the weight.
        metal(.001,1877/mass,.68,.29)
        put(strike(r,'rock',308/mass,.24,.68*mass,.68),.002,.89)
        put(knock(r,112/mass,mass),.006,1.18)
        air(.005,5740,1630,.093,.65,163)
        put(strike(r,'skin',117/mass,.67,.53*mass),.013,.42)
        put(strike(r,'oak',536/mass,.31,.64,.49),.022,.51)
        air(.023,2480,672,.144,.67,107)
        put(spray(r,41,.212,.051,669),.038,.41)
        put(links(r,.116,7,.14,1.48),.071,.193)
        if key!='hit':
            put(knock(r,59,1.84),.026,1.01)
            put(bend(t,148,51,.031)*envelope(t,.012,.132),.021,.441)
            put(strike(r,'oak',171,.52,1.21,1.43),.075,.45)
            put(links(r,.39,13,.63,1.73),.133,.347)
            put(strike(r,'shell',172,.83,.78),.174,.36)
        if key=='riposte':
            put(strike(r,'sword',1560,1.48,1.57),.002,.83)
            put(knock(r,83,1.7),.34,.77)
            air(.293,830,2907,.254,.51,107)
    elif key=='guard':
        put(shield(r),0)
    elif key=='blocked':
        # A wall scours the edge, with no free rim to sustain a note.
        put(strike(r,'rock',521,.31,1.19,.52),0,.87)
        metal(.003,1523,.51,.41)
        put(knock(r,134,.61),.006,.32)
        air(.006,5247,1164,.227,.86,153)
        put(strike(r,'sword',1932,.47,.38),.044,.24)
        for _ in range(17):
            at=r.uniform(.039,.326)
            put(strike(r,'rock',r.uniform(510,3640),.127,.62,.56),at,.31-.81*at)
    elif key=='miss':
        put(strike(r,'rock',421,.37,1.3,.57),0)
        air(.014,540,5400,.289,.94,193)
        metal(.031,1742,.74,.96)
        for _ in range(13):
            at=r.uniform(.019,.362)
            put(strike(r,'rock',r.uniform(960,3210),.094,.73,.42),at,.19-.44*at)
    elif key=='stagger':
        put(strike(r,'sword',929,1.25,1.35),0,.92)
        put(strike(r,'shell',241,.91,1.45),.013,.83)
        metal(.032,1842,.46,1.22)
        put(knock(r,74,1.15),.011,.62)
        put(links(r,.27,13,.44,1.62),.041,.27)
        put(baulk(r,.84),.043,.74)
        put(knock(r,79,1.84),.118,.82)
        toll(.17,82,.36)
    elif key in ('hurt','die','breath'):
        if key=='hurt':
            cough(.011,205,109,.441,1.97,'eh',.954)
            put(knock(r,103,1.22),.002,.88)
            put(strike(r,'iron',919,.337,.42),.006,.44)
            air(.052,1340,391,.39,.45)
            put(links(r,.21,5,.25,1.21),.077,.17)
        elif key=='die':
            cough(.033,233,83,1.13,1.54)
            air(.44,661,1466,.61,.29)
            put(links(r,.59,19,.15,1.36),.23,.38)
            put(knock(r,73,1.59),.838,.98)
            air(.76,1844,394,.72,.63,91)
            put(strike(r,'iron',891,1.11,1.56),.91,.54)
            metal(1.162,1047,.34,1.51)
        else:
            put(breath(r),.001)
    elif key in ('tell','warning','chant'):
        # Bright, single lift on ordinary attacks. The Keeper draws two heavy catches.
        if key=='tell':
            put(strike(r,'sword',2119,.89,.67),0,.84)
            air(.007,914,3990,.236,.74,105)
            metal(.078,2832,.46,.58)
        elif key=='warning':
            put(knock(r,89,.85),0,.59)
            for at,pitch in [(0,63),(.153,62)]:
                put(strike(r,'shell',note(pitch),.79,1.24),at,.76)
                metal(at+.006,note(pitch+24),.83,.77)
            air(.018,790,2760,.341,.57,56)
            put(links(r,.223,8,-.35,1.46),.011,.38)
            put(strike(r,'sword',note(74),.741,.797),.172,.42)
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
            # The wheel takes up the slack, pauses, then drops the final span.
            catch=out.copy()
            out[:]=0
            air(.009,98,318,2.79,.93,21)
            air(.069,963,257,2.68,.56,54)
            put(links(r,2.27,57,-.16,2.1),.074,.42)
            for i in range(13):
                at=.14+.165*i+r.uniform(-.019,.019)
                put(strike(r,'oak',r.uniform(146,218),.47,1.06),at,.32)
                metal(at+.027,r.uniform(530,715),.276,.39)
            # A hinge strains at the same rate as the capstan.
            u=clock(2.31)
            C=582+np.sin(34*u)*17-43*np.sin(7*u)
            groan=osc(C,u)+osc(C*.498,u)*.73+osc(C*2.045,u)*.38
            put(fade(groan,.37,.31)*(.32+.45*np.cos(23*u)+.23*np.sin(39*u)),.084,.131)
            out*=window(t,[(0,0),(.14,.49),(.29,.83),(.48,.62),(.81,.71),
                           (1.14,.36),(1.32,.19),(1.58,.53),(2.18,.87),(2.41,.22),(2.94,0)])
            out+=catch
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
            air(.624,141,536,2.63,.47,29)
            air(.961,2610,439,1.81,.32)
        else:
            put(baulk(r,1.26),.182,.71)
            put(knock(r,51,2.5),.214,.88)
            air(.007,67,419,1.67,.6)
            air(.093,3110,762,2.31,.53,13)
            put(spray(r,221,1.84,.61,836),.36,.389)
            for _ in range(119):
                at=r.uniform(.56,2.21)
                put(bubble(r,r.uniform(490,2710)),at,r.uniform(.046,.131)*(1-at/2.43))
    elif key=='drip':
        # A single drop breaks the skin, then the splash falls back in.
        u=clock(.13)
        put(band(r,u,1200,7340)*envelope(u,.00091,.007),.001,.77)
        put(bubble(r,443),.005,.42)
        put(spray(r,6,.157,.028,912),.012,.66)
        put(bubble(r,778),.126,.135)
        put(spray(r,3,.141,.02,1189),.139,.229)
    elif key=='click':
        put(strike(r,'oak',398,.15,.37,.337),.001,.86)
        metal(.021,1683,.82,.39)
    else:
        raise ValueError(key)
    out=norm(out)
    # Interior tails belong to the sound, even after the player leaves its source.
    reflected=reverb(out,room)
    if key in ('hit','crush','riposte','guard','blocked'):
        # A hard edge scatters off stone without setting the floor rumbling twice.
        reflected=colour(reflected,[(0,0),(110,.19),(420,.87),(1250,1),(3420,.71),(9310,.157)])
        out+=norm(reflected)*(.171 if key=='hit' else .249)
    else:
        out+=norm(reflected)*(.473 if wet else .217 if room=='gate' else .103)
    # Asymmetric transients can regain a small DC offset in the soft knee.
    # Compensate inside the tail window to keep the endpoints silent.
    edged=fade(np.ones(len(out),F),.00084,min(seconds*.173,.3))
    sound=tidy(out,peak)*edged
    sound-=edged*(np.sum(sound,dtype=np.float64)/np.sum(edged,dtype=np.float64))
    return norm(sound,peak)
