"""Small repairs and household details for the houses on both sides of the fork."""
from random import Random


def keyplate(m,x,y,z,latched):
    """Fixed hinge screws and a swinging iron drop below the face of the lock."""
    m.face([(x-.094,y-.154,z),(x+.089,y-.149,z),(x+.057,y+.117,z),
            (x-.061,y+.116,z)],'bronze')
    m.disk(x,y+.017,z+.012,.033,'pitch',7)
    if latched:
        m.box((x-.282,y-.181,z+.064),(.721,.067,.071),'iron')
        for d in (-.127,.059):
            m.box((x+d,y-.179,z+.062),(.061,.144,.123),'bronze')
    else:
        m.ring(x,y-.162,[(.063,z+.079,'iron'),(.076,z+.108,'brass'),
                         (.103,z+.083,'bronze'),(.101,z+.041,'iron')],8)
        m.box((x,y-.061,z+.049),(.058,.093,.119),'gold')


def shop(m,width,count,kind,bay,door):
    """Expose the mortises in boarded shops, with a different threshold at each trade."""
    rng=Random(1391*width+kind*181)
    for i in range(count):
        x=bay*(i-(count-1)*.5)
        if i==door:
            for h in (.727,1.911):
                for dx in (-.446,-.247,.247,.446):
                    m.disk(x+dx,h,.18,.024,'brass',4)
                for side in (-1,1):
                    m.strip(x+.378*side,h,.187,x+.229*side,h+.116,.047,'iron')
                    m.strip(x+.378*side,h,.187,x+.229*side,h-.116,.047,'iron')
            u=x+(.431 if kind==1 else -.431)
            keyplate(m,u,1.231,.196,kind==0)
            m.box((x,2.426,.176),(1.323,.091,.119),'bronze')
            m.pane(x,.163,2.419,.527,2.471,3.012,
                   ('black','rush','moonglass')[kind],5)
            for k in (-2,-1,0,1,2):
                m.strip(x+k*.159,2.374,.202,x+k*.159,2.968-.129*abs(k),.038,'iron')
            for j in range(2):
                q=x+(-.431 if j==0 else .431)
                m.box((q,.248,.347),(.671,.093,.17),'ashlar')
                m.strip(q-.166,.291,.441,q+.083,.226,.018,'soot')
            # An old stamped seal holds a sheet of folded paper to the door.
            if width%2==kind%2:
                m.face([(x-.106,.978,.154),(x+.181,1.022,.154),
                        (x+.156,1.467,.153),(x-.163,1.443,.155)],'ivory')
                m.strip(x-.099,1.399,.169,x-.108,1.315,.026,'damask')
                m.strip(x-.103,1.398,.172,x-.058,1.392,.014,'damask')
                for j in range(6):
                    a=x+(-.042 if j<2 else -.104)
                    b=x+rng.uniform(.069,.134)
                    v=1.392-.034*j
                    m.strip(a,v,.161,b,v+.006,.009 if j<2 else .006,'umber')
                    m.strip(a+.008,v-.003,.162,a+.021,v+.009,.008,'umber')
                m.strip(x-.013,1.124,.171,x-.041,1.056,.023,'damask')
                m.strip(x+.002,1.111,.172,x+.023,1.052,.024,'damask')
                m.disk(x+.003,1.133,.182,.046,'damask',9)
                m.disk(x+.004,1.131,.187,.021,'brass',7)
        else:
            span=min(.74,.2735*bay)
            for j in (-1,1):
                q=x+j*(span+.113)
                m.casing((q,1.941,.091),(.087,1.741,.199),'oak',ends=False)
                m.box((q,1.219,.169),(.129,.191,.144),'bronze' if kind else 'iron')
                m.strip(x+.112*j,2.588,.193,x+.549*j,2.262,.043,'iron')
            if kind==0:
                h=rng.uniform(1.331,1.822)
                m.span((x-span-.104,h-.242,.221),(x+span+.115,h+.341,.214),.072,.162,'ash')
                m.span((x-span-.091,h+.551,.228),(x+span+.147,h+.013,.275),.057,.128,'pitch')
            if kind==2:
                m.box((x,1.011,.232),(span*2+.216,.095,.412),'oak')
                for j in range(-1,2):
                    a=x+.307*j
                    h=rng.uniform(1.211,1.394)
                    shade=rng.choice(('lead','umber','verdigris','rust'))
                    m.lathe(a,.327,[(1.063,.059,shade),(1.139,.083,shade),
                            (h-.042,.032,shade),(h,.049,'bronze')],5)
            for k in range(1,5):
                m.strip(x-span*.897,.611+.094*k,.118,x+span*.936,.613+.094*k,.063,'pitch')
    for i in range(count+1):
        q=bay*(i-count*.5)
        if i==count:
            q-=.279
        if not i:
            q+=.108
        m.casing((q,1.921,.041),(.195,2.877,.187),'pitch',ends=False)
        for h in (.719,2.746):
            m.strip(q-.122,h,.156,q+.122,h,.177,'ash')
            m.disk(q,h,.164,.04,'iron',5)
        for k in (-1,1):
            if i==0 and k<0 or i==count and k>0:
                continue
            m.strip(q,2.994,.173,q+.221*k,3.161,.076,'ash')
    # Hem of a worn copper flashing, tilted over the shopfront.
    q=bay*count*.503
    m.face([(-q,3.116,.41),(q,3.116,.41),(q,3.267,.192),(-q,3.267,.192)],'verdigris')
    m.box((0,3.098,.386),(2*q,.088,.092),'bronze')


def pins(m,w,front,base,count,j,kind,bay,h):
    """The jetty sits on oak knees. Exposed endgrain and iron dogs show on the underside."""
    for i in range(count+1):
        x=bay*(i-.5*count)
        if j==0:
            m.casing((x,base+.126,front+.176),(.218,.272,.397),'ash')
            m.disk(x,base+.137,front+.383,.049,'iron',6)
        else:
            m.strip(x-.106,base+.08,front+.291,x+.115,base+.184,.07,'lead')
    for i in range(count):
        x=bay*(i-.5*count+.5)
        for side in (-1,1):
            m.strip(x+side*bay*.462,base+h-.494,front+.097,x+side*bay*.326,
                    base+h-.101,.122,'oak')
        if kind==1 and j==0:
            continue
        if (j+i+kind)%3==1:
            for q in (-.39,0,.39):
                m.strip(x+q,base+.341,front+.062,x+q,base+.683,.084,'oak')
        elif j==0:
            m.face([(x-.131,base+.286,front+.11),(x+.138,base+.287,front+.11),
                    (x+.21,base+.723,front+.079),(x-.204,base+.713,front+.079)],
                   'malachite' if i%2 else 'damask')


def eaves(m,w,front,base,kind):
    """Frail coping over the top rail. Spare slats are let into lead straps."""
    if kind==0:
        q=w*.496
        m.box((0,base+.271,front+.168),(w,.122,.221),'ash')
        for i in range(8):
            x=-q+2*q*(i+.5)/8
            if i not in (2,6):
                m.strip(x,base+.013,front+.187,x+.096,base+.174,.153,'boards')
    else:
        for i in range(3):
            x=(i-1)*w*.36
            m.box((x,base-.193,front+.174),(.193,.157,.359),'ash')
