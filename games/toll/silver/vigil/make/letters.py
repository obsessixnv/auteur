"""An original set of inscriptional capitals. All paths use a 16 unit cap height.

Each stroke carries its own nib width. The same skeleton becomes plainer and
more open on the little action cards. This keeps small letters readable.
"""
from math import *
from PIL import Image,ImageDraw,ImageFilter
import numpy as np

def cubic(a,b,c,d,n=13):
    p=[]
    for i in range(n+1):
        t=i/n; u=1-t
        p.append((a[0]*u*u*u+3*b[0]*u*u*t+3*c[0]*u*t*t+d[0]*t*t*t,
                  a[1]*u*u*u+3*b[1]*u*u*t+3*c[1]*u*t*t+d[1]*t*t*t))
    return p

def metrics(s,cap,serif=False,spacing=2.86,ratio=1):
    widths={'A':14,'B':11.5,'C':13,'D':13,'E':10,'F':10,'G':14,'H':12,'I':3.1,'J':9,'K':12,
            'L':10,'M':16,'N':13,'O':14,'P':11,'Q':14,'R':12,'S':11,'T':13,'U':12,'V':14,'W':19,
            'X':13,'Y':14,'Z':12,' ':5.44,'-':7,'/':7,'+':10,"'":3,'.':2.6,',':2.9,'1':6,'0':10,
            '2':10,'3':10,'4':10,'5':10,'6':10,'7':10,'8':10,'9':10,'!':2.8,'?':10,'·':4}
    ls=1.28 if serif else 0
    glyphs=[]
    x=0
    for ch in s:
        k=.822 if ch.islower() else 1
        f=cap/16*k
        a=widths[ch.upper()]
        glyphs.append((ch.upper(),x+ls*.5*f*ratio,f,cap-k*cap,a))
        x+=f*ratio*(a+ls+spacing)
    return (x-cap/16*spacing*ratio if s else 0),glyphs

def lettering(draw,origin,text,cap,color,align='center',serif=False,spacing=2.86,ratio=1,weight=1):
    asc,glyphs=metrics(text,cap,serif,spacing,ratio)
    left=origin[0]-asc*(.5 if align=='center' else 1 if align=='right' else 0)
    for ch,dx,k,dy,W in glyphs:
        if ch==' ':continue
        pos=lambda x,y:(left+dx+x*k*ratio,origin[1]+dy+y*k)
        def poly(q):
            draw.polygon([pos(x,y) for x,y in q],fill=color)
        thick=(2.19 if serif else 1.81)*weight
        thin=(.793 if serif else 1.64)*weight
        def stroke(x,y,r,s,a=thick,b=None):
            if b is None:b=a
            h=hypot(r-x,s-y)
            if h<.00001:return
            u=(y-s)/h*.5;v=(r-x)/h*.5
            poly([(x+u*a,y+v*a),(r+u*b,s+v*b),(r-u*b,s-v*b),(x-u*a,y-v*a)])
        def line(points,w=thin,t=0):
            pts=[]
            for p in points:
                if not pts or pts[-1]!=p:pts.append(p)
            sides=[[],[]]
            for j,(x,y) in enumerate(pts):
                a=pts[max(0,j-1)];b=pts[min(len(pts)-1,j+1)]
                dx=b[0]-a[0];dy=b[1]-a[1]
                mag=(hypot(dx,dy)+.0001)
                q=w
                if t==1:q=w+(thick-w)*min(1,abs((dy+dx*.17)/mag))
                if t==2:q=w+(thick-w)*sin(pi*j/len(pts))**1.87
                for i in [0,1]:
                    sign=i-.5
                    sides[i].append((x-dy/mag*sign*q,y+dx/mag*sign*q))
            poly(sides[0]+sides[1][::-1])
        def foot(x,y,scale=1):
            if not serif:return
            ix=2.47*scale; h=1 if y<=8 else -1
            poly([(x-ix,y),(x+ix,y),(x+ix,y+.42*h),(x+.98,y+.845*h),(x+.852,y+1.97*h),
                  (x-.843,y+1.97*h),(x-.98,y+.845*h),(x-ix,y+.42*h)])
        def stem(x,start=0,end=16,size=thick):
            stroke(x,start,x,end,size)
            if start==0:foot(x,start)
            if end==16:foot(x,end)
        def bar(y,a,b,h=thin):
            stroke(a,y,b,y,h)
        def tip(x,y,i):
            if serif:
                h=1 if y<=8 else -1
                poly([(x,y),(x,y+3.03*h),(x-.41*i,y+2.94*h),(x-1.01*i,y+1.23*h),(x-2.85*i,y+.46*h),(x-2.85*i,y)])
        def oval(cx,cy,rx,ry):
            pts=[(cx+rx*cos(j*2*pi/36),cy+ry*sin(j*2*pi/36)) for j in range(37)]
            line(pts,thin,1)
        if ch=='A':
            stroke(.46,16,6.99,.052,thin)
            stroke(6.7,.321,13.3,15.92,thick)
            bar(10.43,2.77,10.48)
            poly([(5.94,1.44),(6.78,-.31),(7.67,.43),(7.02,1.61)])
            foot(.968,16,.91);foot(13.127,16)
        elif ch=='B':
            stem(1.03)
            line([(1.05,.43),(5.24,.43)]+cubic((5.24,.43),(11.4,.43),(11.66,7.596),(5.461,7.641))+[(.91,7.641)],thin,1)
            line([(.97,7.641),(5.338,7.641)]+cubic((5.338,7.641),(12.47,7.563),(12.33,15.54),(5.887,15.54))+[(.84,15.54)],thin,1)
        elif ch in 'CG':
            line(cubic((12.35,2.56),(10.1,-.64),(1.151,-1.621),(1.013,8.118))+cubic((1.013,8.118),(.88,16.928),(9.564,17.274),(12.585,13.865)),thin,1)
            if serif:
                poly([(12.49,0),(12.86,4.427),(12.354,4.427),(10.593,1.321),(11.886,1.672)])
            if ch=='G':
                stem(12.38,8.367,14.701)
                bar(8.552,7.82,13.52)
        elif ch=='D':
            stem(1)
            line([(.61,.437),(4.336,.437)]+cubic((4.336,.437),(14.36,.452),(14.5,15.536),(4.395,15.536))+[(.88,15.536)],thin,1)
        elif ch in 'EF':
            stem(.899)
            bar(.48,.88,10)
            bar(7.86,.89,8.571)
            if ch=='E':bar(15.518,.89,10.1);tip(10.284,16,1)
            tip(10,0,1)
            if serif:stroke(8.428,6.193,8.428,9.546,.571)
        elif ch=='H':
            stem(.881);stem(11.13)
            bar(7.996,.751,11.311)
        elif ch=='I':
            stem(1.55)
        elif ch=='J':
            stem(8.01,0,11.19)
            line(cubic((8.01,11.19),(8.011,16.74),(1.377,17.27),(.648,12.784)),thin,1)
            if not serif:bar(.7,3.8,8.02)
        elif ch=='K':
            stem(.871)
            stroke(.933,9.841,11.57,.102,thin)
            stroke(4.034,6.918,11.432,15.73,thick,thick*.911)
            foot(10.828,0,.79);foot(11.058,16,.832)
        elif ch=='L':
            stem(.879)
            bar(15.511,.911,10.117)
            tip(10.137,16,1)
        elif ch=='M':
            stem(.62,0,16,thin)
            stem(15.05)
            stroke(.605,.297,8.077,15.842,thick)
            stroke(7.753,15.886,14.912,.249,thin)
        elif ch=='N':
            stem(.7,0,16,thin)
            stem(12.237,0,16,thin)
            stroke(.727,.41,12.313,15.638,thick)
        elif ch in 'OQ':
            oval(7,8,6.216,7.681)
            if ch=='Q':line(cubic((7.422,11.735),(8.675,14.557),(12.983,18.483),(15.434,16.815)),thick*.744)
        elif ch in 'PR':
            stem(.913)
            line([(.883,.443),(5.242,.443)]+cubic((5.242,.443),(11.61,.443),(11.686,8.65),(5.568,8.698))+[(1.451,8.698)],thin,1)
            if ch=='R':
                line(cubic((5.11,8.627),(7.329,9.632),(9.621,15.516),(12.443,15.844)),thick*.852)
        elif ch=='S':
            curve=cubic((10.117,2.399),(7.525,-1.336),(1.054,.211),(1.049,3.694))
            curve+=cubic((1.049,3.694),(1.08,7.986),(10.033,7.878),(10.033,11.995))
            curve+=cubic((10.033,11.995),(10.032,16.462),(3.174,17.268),(.599,13.327))
            line(curve,thin,2)
            if serif:tip(10.332,.941,1);tip(.686,15.397,-1)
        elif ch=='T':
            stem(6.5)
            bar(.486,-.078,13.089)
            tip(0,0,-1);tip(13,0,1)
        elif ch=='U':
            stem(.937,0,10.37)
            stem(11.236,0,10.446,thin)
            line(cubic((.937,10.338),(.937,17.819),(11.236,17.416),(11.236,10.433)),thin,1)
        elif ch=='V':
            stroke(.783,0,7.031,15.793,thick)
            stroke(6.828,15.859,13.462,.061,thin)
            foot(1.22,0);foot(13.027,0,.8)
        elif ch=='W':
            stroke(.68,0,5.616,15.824,thick)
            stroke(5.306,15.838,9.5,.562,thin)
            stroke(9.062,.631,13.584,15.928,thick)
            stroke(13.199,15.931,18.475,.018,thin)
            foot(1.246,0);foot(17.92,0,.913)
        elif ch=='X':
            stroke(.677,.099,12.426,15.846,thick)
            stroke(.512,15.889,12.488,.146,thin)
            for x in [1.213,11.765]:
                for y in [0,16]:foot(x,y,.887)
        elif ch=='Y':
            stem(7.066,8.777,16)
            stroke(.59,.021,7.257,9.45,thick)
            stroke(13.577,.077,6.701,9.579,thin)
            foot(1.093,0);foot(13.057,0,.84)
        elif ch=='Z':
            bar(.466,.417,11.792)
            stroke(11.271,.53,.754,15.718,thick)
            bar(15.538,.216,11.956)
            tip(.38,0,-1);tip(12,16,1)
        elif ch=='0':
            oval(5,8,4.282,7.521)
        elif ch=='1':
            stem(4.41)
            stroke(.31,3.923,4.557,.53,thin)
        elif ch=='2':
            line(cubic((.688,4.753),(1,-1.651),(9.318,-.117),(9.188,4.366))+cubic((9.188,4.366),(9.12,8.786),(1.482,11.118),(.73,15.373))+[(9.791,15.373)],thin,1)
        elif ch=='3':
            line(cubic((.47,2.857),(3.744,-1.183),(9.318,.223),(9.106,3.964))+cubic((9.106,3.964),(9.041,6.71),(6.455,7.591),(3.684,7.613))+cubic((3.684,7.613),(12.051,7.611),(10.708,15.718),(5.194,15.428))+cubic((5.194,15.428),(3.215,15.312),(1.141,14.854),(.554,12.525)),thin,1)
        elif ch=='4':
            line([(7.354,.191),(.574,10.625),(10.42,10.625)],thin)
            stem(7.287)
        elif ch=='5':
            line([(9.525,.676),(1.379,.676),(.944,7.099)]+cubic((.944,7.099),(9.851,3.542),(12.076,14.955),(5.307,15.422))+[(2.766,15.085),(.447,12.947)],thin,1)
        elif ch in '69':
            oval(4.969,10.832 if ch=='6' else 5.115,4.176,4.468)
            if ch=='6':line(cubic((.793,10.832),(.637,2.95),(4.355,-.47),(8.899,.971)),thin,1)
            else:line(cubic((9.145,5.115),(9.631,13.041),(5.645,16.47),(1.101,15.029)),thin,1)
        elif ch=='7':
            line([(.141,.621),(9.396,.621),(2.815,15.788)],thin)
        elif ch=='8':
            oval(5,4.017,3.877,3.612);oval(5,11.58,4.166,3.966)
        elif ch=='+':
            bar(8,0,10);stem(5,3,13,thin)
        elif ch=='-':bar(8,0,7)
        elif ch=='/':stroke(0,16,7,0,thin)
        elif ch in [',', '.',"'","·","!"]:
            x=W/2;y=1.3 if ch=="'" else 8 if ch=='·' else 14.89
            poly([(x,y-1.483),(x+1.271,y),(x,y+1.431),(x-1.232,y)])
            if ch in [',',"'"]:stroke(x+.66,y,x-.156,y+3.253,thin*.713,thin*.433)
            if ch=='!':stem(x,0,11)
        elif ch=='?':
            line(cubic((.764,3.646),(.824,-1.753),(9.361,-.495),(9.255,4.171))+[(5.172,9.855),(5.172,11.158)],thin)
            stroke(5.16,13.66,5.16,15.853,thick)
    return asc
