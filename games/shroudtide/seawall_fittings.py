"""Small materials shared by the dock, slate spires and the breaker chains."""
from array import array
from math import cos, floor, sin, tau

from seawall_bake import sea_grade, sea_gate, sea_norm, sea_age
from seawall_scan import SEA_EDGE


SEA_PLATES = ('verdigris','iron','hawser','tar','slate','chalk','hollow','brass')


def sea_texel(kind, u, v, noise):
    wash, line, pit, grain = noise
    grit = .54*pit+.27*line+.24*grain
    field = .63*wash+.56*grit
    salt = sea_gate(4.21*(field-.324))
    splash = sea_gate((.35-field)*1.3)
    ridge = .5
    metal = 0
    if kind == 'slate':
        # Wide hand-cut slates. Each course covers the nail holes in the one below it.
        q = v*7+.073*line+.045*pit
        k = floor(q)
        s = 4*u+.365*(k%2)+.087*sin(7*k)+.023*pit
        j = floor(s)
        a,b = s-j,q-k
        brink = (.485+.069*line+.081*grain)*2
        crop = sea_gate(28*(min(a,1-a)-.036*brink))
        under = sea_gate((.242-b+.086*pit+.061*grain)*6)
        nick = sea_gate(24*(.127-b-a+.059*pit))
        ridge = crop*(.491+.286*b-.198*under-.285*nick)
        shade = 24*sin(153*j+19*k)+46*ridge+6*grain
        r,g,b = 34+shade,42+shade,52+shade
        rough,metal = 113+17*wash,5
    elif kind in ('verdigris', 'brass', 'iron'):
        a,b = (u*6)%1, (v*6)%1
        strike = .47+.53*cos((a-.5)**2*9+(b-.5)**2*11)
        fatigue = sea_gate((.47*wash+grit+.18*line-.187)*3.49)
        ridge = .45+.097*strike+.107*grit-.121*fatigue
        if kind == 'iron':
            r,g,b = 55+61*fatigue,59+5*fatigue,63-24*fatigue
        else:
            patina = sea_gate((field+(.33 if kind=='verdigris' else -.13))*2.09)
            r,g,b = 156-104*patina,107-6*patina,56+38*patina
        rough = 86+109*fatigue-27*splash
        metal = 227-155*fatigue
    elif kind == 'hawser':
        seam = 5*u-7*v+.064*wash
        cord = .46+.392*cos(tau*seam)
        thread = cos(tau*(7*seam+4*v))
        ridge = .361+.389*cord+.061*thread
        j = 36*cord+9*thread-16
        r,g,b = 131+j,106+j,77+j
        rough = 181-39*splash
    elif kind == 'tar':
        folds = sin(tau*(u*4+wash*.177+v*.93))
        patch = abs(u-.1-.009*line)
        stitch = 1 if patch<.009 and (v*25)%1>.37 else 0
        ridge = .48+.122*folds+.21*stitch
        j = 16*folds+79*stitch
        r,g,b = 55+j,49+j,37+j
        rough = 156-38*splash
    elif kind == 'chalk':
        p,q = (u*7+.097*line)%1-.5, (v*7+.174*wash)%1-.5
        holes = sea_gate(12*(.14-p*p-q*q))
        ring = sea_gate(27*(.173-p*p-q*q))-holes
        ridge = .526+.316*pit-.158*holes+.12*ring
        j = 22*ring-38*holes
        r,g,b = 188+j,182+j,159+j
        rough = 198-76*splash
    else:
        ridge = .182+.112*grit
        r,g,b = 22,27,34
        rough = 198-41*splash
    tint = (16 if kind=='hollow' else 41)*field+18*grit
    scale = .953+.24*wash-.121*splash
    value = (sea_grade((v+tint)*scale+14*salt) for v in (r,g,b))
    return (*value, sea_grade(rough+17*grit), sea_grade(metal), ridge+.093*grit)


def sea_plate(index):
    n = SEA_EDGE//4
    hue, normals, texture = bytearray(), bytearray(), bytearray()
    profile = array('f')
    name = SEA_PLATES[index]
    for i, noise in enumerate(sea_age(n, 9823+1718*index)):
        y,x = divmod(i,n)
        r,g,b,rough,metal,h = sea_texel(name, x/n, y/n, noise)
        hue.extend((r,g,b))
        profile.append(h)
        texture.extend((sea_grade(255*(1-h)),rough,metal))
    for k in range(n*n):
        y,x = divmod(k,n)
        # Positive Y tangent points toward decreasing row indices.
        a = profile[k-(x>0)]-profile[k+(x<n-1)]
        b = profile[k+n*(y<n-1)]-profile[k-n*(y>0)]
        normals.extend(sea_norm(1.47*a,1.47*b))
    return hue,normals,texture


def sea_panel():
    pieces = [sea_plate(i) for i in range(len(SEA_PLATES))]
    stride = 3*SEA_EDGE//4
    for_sheet = []
    for layer in zip(*pieces):
        table = bytearray()
        for i in range(0,len(layer),2):
            for j in range(0,len(layer[i]),stride):
                table.extend(layer[i][j:j+stride])
                table.extend(layer[i+1][j:j+stride])
        for_sheet.append(table)
    return for_sheet
