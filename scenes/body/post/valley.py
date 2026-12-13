"""Folded ridgelines beyond the lift, cut from one palette."""
from math import pi
from random import Random
from stylised import build as art


def ridge(name, width, distance, height, paint, rng):
    # The mesh faces +Z. One set of snow flutes and rock spurs
    # runs from the highest crest down to the shore.
    mesh = art.Mesh()
    lines = []
    for i, rise in enumerate(height):
        t = i/(len(height)-1)
        x = (2*t-1)*width
        if i not in (0,len(height)-1):
            x += rng.uniform(-.45, .45)
        drift = rng.uniform(-1.5, 1.5)
        z = -distance+rng.uniform(-.35, .35)
        lines.append([(x,rise,z), (x+.2*drift,rise*.82-.45,z+.7),
                      (x+.43*drift,rise*.6-1,z+1.35),
                      (x+.77*drift,rise*.19-3,z+2.7), (x+drift,-11.99,z+3.1)])
    for i, (left,right) in enumerate(zip(lines,lines[1:])):
        bright = left[0][1] > right[0][1]
        colors = paint[bright]
        for j in range(4):
            a,b,c,d = left[j],right[j],right[j+1],left[j+1]
            art.slope_face(mesh,a,b,d,colors[j])
            if j < 2:
                p = art.lerp(b, d, .41)
                q = art.lerp(d, c, .29)
                art.slope_face(mesh,b,c,p,colors[j])
                art.slope_face(mesh,p,c,q,colors[j+1])
                art.slope_face(mesh,d,q,p,colors[j if i%3 else j+1])
            else:
                art.slope_face(mesh,b,c,d,colors[j+1])
    mesh.export(name, 'Glacier, sunlit snow cornices and folded granite spurs')


def landscape(stage):
    rng = Random(art.SEED)
    far = [7,11,8,7.2,10,9,13,16,15,18,14,9,7,5,7.5,10,9,13,11,9,10,12,16,13,14,9,9.3,8,5.1,6,8,7,11]
    near = [4,5,3,2,1.2,2,5,7,6,5.6,4,1.7,1,1.4,2,2.4,4.6,3,3.8,1,2.3]
    distant = [['b1d6e0','86b9d1','689abc','5886a5','6090ae'],
               ['fff6d8','f8efe2','bddcde','83c3c6','71abbc']]
    closer = [['557e99','426589','2b5b79','245371','16415f'],
              ['e2eee3','b7d8d8','78aaaf','5998aa','2e7783']]
    for name, span, z, heights, paint in [('chain',39,46,far,distant), ('foothills',21,28,near,closer)]:
        ridge(name,span,z,heights,paint,rng)
        for angle in (0, pi/2, pi, -pi/2):
            stage.model(name,angle=angle)
    ridge('snowfields',22,86,[15,20,16,19,17,18,14,9,10,8,11,13,16,17,14],distant,rng)
    for i in range(4):
        stage.model('snowfields',angle=pi/4+i*pi/2)
    stage.box((0,-12.1,0), (98,.2,98), '45a3aa')
    firs = []
    paints = ['0b2637','103647','165065','7097a9']
    for i,h in enumerate((11.9,13.65,15.1)):
        firs.append(art.fir(f'fir{i}',h,h*.28,paints,5,i!=1)[0])
    for angle in (0, pi/2, pi, -pi/2):
        for i in range(5):
            x = -10+5*i
            name = rng.choice(firs)
            if i==2 and angle==-pi/2:
                continue
            stage.model(name,art.yaw(angle,(x,-12,-15)), angle)
    for x,z,index in [(-8,-7,1),(-7,1,2),(-8,8,2),(1,7,0),(8,6,1),(7,-5,2)]:
        stage.model(firs[index],(x,-12,z))
