"""Stroke alphabets and spot-colour printing for the dial, cup, and trail map."""
from math import hypot, sin, cos, pi
from craft import sat, blend

# Six by ten, each pair is a point. A separate stroke starts after a space.
LETTERS = {
    '0':'105061685919080110', '1':'023039 0959', '2':'0210506163450969',
    '3':'005061634424 4465685909', '4':'5960500565', '5':'6000044465685909',
    '6':'60100108195968655404', '7':'006029', '8':'105061635414030110 031454656859190814',
    '9':'0959686150100103145463', 'A':'093069 1656', 'B':'09004061634404 4466684909',
    'C':'6250100108195967', 'D':'0900305162684909', 'E':'60000969 0454', 'F':'600009 0454',
    'G':'61502002071949686434','H':'0009 6069 0464', 'I':'103050 3039 1959',
    'J':'106068491907','K':'0009 600669','L':'000969','M':'0900356069',
    'N':'09006960','O':'105061685919080110','P':'09004061634404','Q':'105061675919080110 4669',
    'R':'09004061634404 3469','S':'625010010314546668591908','T':'0060 3039',
    'U':'000819596860','V':'003960','W':'0019345960','X':'0069 0960','Y':'003560 3539',
    'Z':'00600969','-':'0464', '.':'3839', '/':'0960', ' ':''
}


class Press:
    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.inks = {}

    def mark(self,x,y,c,a):
        if 0 <= x < self.w and 0 <= y < self.h and a > 0:
            k = (x,y)
            if k in self.inks:
                old, b = self.inks[k]
                self.inks[k] = blend(old,c,a), max(a,b)
            else:
                self.inks[k] = c,a

    def stroke(self,p,q,width,c,alpha=1):
        x,y = p
        w,h = q
        r = width*.5+.52
        dx,dy = w-x,h-y
        k = 1/max(.000001,dx*dx+dy*dy)
        for j in range(int(min(y,h)-r),int(max(y,h)+r)+1):
            for i in range(int(min(x,w)-r),int(max(x,w)+r)+1):
                a = sat(((i-x)*dx+(j-y)*dy)*k)
                d = hypot(i-x-dx*a,j-y-dy*a)
                if d < r:
                    self.mark(i,j,c,sat(r-d)*alpha)

    def path(self,points,*args):
        for a,b in zip(points,points[1:]):
            self.stroke(a,b,*args)

    def text(self,msg,x,y,height,c,width=1,angle=0,space=9,alpha=1):
        h = height/9
        s,k = sin(angle),cos(angle)
        for j,ch in enumerate(msg):
            for path in LETTERS[ch].split():
                pts = []
                for i in range(0,len(path),2):
                    a = (int(path[i])-3+(j-(len(msg)-1)*.5)*space)*h
                    b = (int(path[i+1])-4.5)*h
                    pts.append((x+a*k-b*s,y+a*s+b*k))
                self.path(pts,width,c,alpha)

    def circle(self,x,y,r,width,c,alpha=1):
        n = max(20, int(r*1.5))
        self.path([(x+r*sin(2*pi*i/n),y+r*cos(2*pi*i/n)) for i in range(n+1)],width,c,alpha)

    def colour(self,x,y,base):
        if (x,y) in self.inks:
            ink,a = self.inks[x,y]
            return blend(base,ink,a)
        return base
