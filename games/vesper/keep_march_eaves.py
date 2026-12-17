"""The occupied side of the viaduct. String courses, rain heads and roof lead."""
from keep_march_grille import pin
from keep_march_quarry import stretchers


def window_x(variant,i):
    k=i-2
    return k*(2.521 if abs(k)==1 and variant in (0,3) else 2.039)


def corbel(m,x,y,z,width=.211):
    """The lower courses step out beneath the weight of the sill."""
    with m.at(x,y,z):
        m.stone(0,-.339,.105,width*.75,.206,.167,'stain',.014,chip=.042)
        m.stone(0,-.148,.276,width,.193,.292,'moss',.013,chip=.035)
        m.span((0,-.31,.064),(0,-.096,.26),width*.77,.145,'sill')
        m.box((0,-.044,.162),(width+.059,.087,.367),'slate')


def hood(m,x,y,z,half,height,upper):
    """Moulded keys and pegged shutters. Dark streaks collect under the sill."""
    spring=y+height-half*1.592
    tip=y+height
    scale=half/.537
    m.wedges(x,half,spring,tip,.065,.192 if upper else .206,z+.234,.25,
             5 if upper else 6,.014,.026)
    m.plate([(x-.087,tip+.20),(x-.053,tip+.042),
             (x+.053,tip+.042),(x+.087,tip+.20)],
            z+.265,.29,.011,'sill')
    for s in (-1,1):
        a=x+s*(half+.132)
        mid=y+.44*(spring-y)
        for low,high in ((y,mid),(mid,spring+.009)):
            m.stone(a,.5*(low+high),z+.168,.121,high-low-.014,
                    .205,'stain' if low==mid else 'moss',.012,chip=.037)
        m.stone(a,spring,z+.241,.218,.153,.289,'stone',.014,chip=.049)
        if not upper:
            corbel(m,x+s*(half-.035),y-.188,z,.249)
    m.stone(x,y-.092,z+.356,2*half+.509,.178,.409,m.rng.choice(('sill','sill','stain')),
            .018,chip=.06,edge='slate')
    m.box((x,y-.012,z+.177),(2*half+.553,.042,.413),'slate')
    if not upper:
        for i in (-1,1):
            m.stone(x+.384*scale*i,y-.366,z+.036,.738*scale,.402,.084,
                    'stain' if i>0 else 'sill',.019)
        m.box((x,y-.236,z+.057),(2*half-.23,.072,.149),'shadow')


def throat(m,x,z):
    """A projecting rain head joined to its copper downpipe with iron clamps."""
    m.span((x,19.255,z+.161),(x,19.586,z+.526),.192,.183,'copper')
    m.lathe(x,z+.556,[(19.463,.117,'lead'),(19.533,.134,'iron'),(19.618,.217,'copper'),
            (19.69,.251,'copper'),(19.749,.247,'lead')],7)
    for y in (14.563,16.384,18.677,19.277):
        m.box((x,y,z+.147),(.342,.135,.361),'iron')
        for side in (-1,1):
            u=x+.106*side
            pin(m,u,y,z+.332,.033,'lead')


def outlet(m,x,z):
    """Stone spout with its lead tongue folded over the lip."""
    m.box((x,19.416,z+.442),(.239,.199,.817),'moss')
    m.box((x,19.546,z+.482),(.225,.053,.916),'lead')
    for s in (-1,1):
        m.stone(x+s*.146,19.535,z+.947,.079,.186,.886,'sill',.017,chip=.043)
    m.box((x,19.468,z+.935),(.244,.081,.081),'iron')
    m.span((x,18.873,z+.039),(x,19.426,z+.674),.122,.16,'slate')


def gutter(m,z,piped):
    m.box((0,19.51,z+.492),(11.946,.166,.329),'iron')
    for j in range(8):
        x=(j-3.5)*1.48
        m.stone(x,19.565,z+.714,1.475,.219,.299,'copper' if j%3 else 'lead',
                .021,chip=.028,edge='iron')
        for s in (-1,1):
            a=x+.371*s
            m.box((a,19.552,z+.631),(.067,.299,.224),'lead')
            m.span((a,19.156,z+.087),(a,19.487,z+.589),.083,.091,'iron')
    for x in (-4.886,4.797):
        if piped:
            throat(m,x,z)
        else:
            outlet(m,x,z)


def dormer(m,x):
    """Lead apron and stone cheeks bedded on the steep roof."""
    with m.at(x,19.8,3.993):
        hood(m,0,.292,0,.344,1.293,True)
        for s in (-1,1):
            m.stone(s*.638,.661,.068,.186,.799,.296,
                    'sill' if s>0 else 'moss',.018)
            m.span((s*.899,1.116,.081),(0,2.741,.081),.117,.179,'lead')
            m.span((s*.722,.247,.155),(s*.722,.689,-.485),.194,.197,'slate')
        m.box((0,.112,.127),(1.541,.112,.314),'lead')
        m.plate([(-.172,1.94),(0,1.789),(.172,1.94),(0,2.179)],
                .116,.196,.019,'slate')
        pin(m,0,1.971,.118,.053)


def buttress(m,sign,z):
    x=sign*5.451
    y=11.369
    for j in range(17):
        h=.469
        w=.606 if j%2 else .718
        mat=m.rng.choice(('sill','stone','stone','slate','moss','stain'))
        m.stone(x,y+.5*h,z+.497,w,h-.014,.361,mat,.028,chip=.079)
        y+=h
    for h in (11.562,15.48,18.744,19.369):
        m.stone(x,h,z+.579,.811,.211,.506,'sill',.027)
        m.box((x,h-.143,z+.257),(.759,.092,.539),'shadow')


def frontage(m,variant):
    """Add the dressed side only on the four houses flanking the lower road."""
    z=3.62
    for j in range(5):
        x=window_x(variant,j)
        front=z+1.085 if variant in (0,3) and j==2 else z
        hood(m,x,16.794,front,.537,2.185,False)
        if j in (0,4):
            for h in (17.065,17.983):
                x0=x+(.651 if j==4 else -.651)
                m.box((x0,h,z+.139),(.127,.131,.287),'iron')
    for j in range(3):
        if j!=1 or variant in (1,2):
            dormer(m,(j-1)*3.735)
    for sign in (-1,1):
        buttress(m,sign,z)
    for y in (11.172,15.407):
        stretchers(m,-5.151,5.151,y,z+.386,.262,.245,9,
                   ('stain','sill','slate','stone'),bevel=.024,chip=.086)
        m.box((0,y+.151,z+.271),(10.546,.074,.299),'slate')
    gutter(m,z,variant in (1,3))
