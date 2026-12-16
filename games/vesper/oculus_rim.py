"""A low parapet around the dial and the roof of the bronze wheelhouse."""
from math import cos, pi, sin, tau
from random import Random

from workshop import Z
from oculus_mesh import around, install


def coping(m):
    # The upper lip is below the lowest gameplay eye, even with camera shake.
    m.band([(19.12,.004,"bronze"),(19.15,.04,"bronze"),(19.23,.04,"brass"),
            (19.23,.089,"iron"),(19.18,.104,"bronze"),(19.18,.132,"brass"),
            (19.24,.148,"bronze"),(19.68,.148,"nero"),(19.72,.125,"brass"),
            (19.67,.089,"bronze"),(19.67,.044,"iron"),(19.91,.019,"bronze"),
            (20.1,.008,"brass")],24)
    for i in range(-2,3):
        a=i*pi/30
        for sign in (-1,1):
            with m.at(0,0,0,a+sign*.024):
                m.box((0,.149,19.46),(.04,.009,.39),"patina")
                m.box((0,.061,19.205),(.048,.041,.046),"brass")
        with m.at(0,0,0,a):
            for r in (19.31,19.61):
                m.flatdisk(0,r,.059,.157,"bronze",8)
                m.flatdisk(0,r,.042,.163,"brass",6)
    # No bright void shows between the open spokes and the masonry below.
    m.annulus(20.08,30.23,.009,"shadow",36)
    for r in (20.28,21.56,27.17,29.47):
        m.band([(r-.15,.012,"bronze"),(r-.12,.051,"iron"),(r+.09,.051,"bronze"),
                (r+.12,.013,"iron")],24)
    m.band([(29.73,.014,"bronze"),(29.81,.062,"iron"),(29.81,.166,"bronze"),
            (30.12,.195,"iron"),(30.42,.235,"brass"),(30.54,.11,"patina"),
            (30.39,-.27,"iron"),(30.22,-.45,"bronze"),(30.19,-1.06,"slate"),
            (30.4,-1.11,"iron"),(29.95,-1.67,"patina"),(29.84,-8,"shadow")],20)
    with m.at(0,0,0,pi/12):
        m.box((0,.065,24.76),(2.14,.11,9.82),"iron")
        for x in (-.87,.87):
            m.box((x,.123,24.76),(.14,.053,9.79),"bronze")
        for j in range(13):
            r=20.42+.724*j
            m.box((0,.132,r),(1.51,.031,.13),"patina")
            m.flatdisk(0,r,.103,.155,"bronze",8)
        m.stroke([(-1.48,20.1),(-1.48,29.48)],.17,.064,"iron")
        m.stroke([(1.48,20.1),(1.48,29.48)],.17,.064,"iron")


def horizontal(m):
    # The horizontal windlasses are sunk nearly flush with the roof.
    for a,b,mat in ((.85,1.14,"bronze"),(1.09,1.88,"iron"),
                    (3.4,3.98,"patina"),(3.91,4.14,"bronze")):
        m.annulus(a,b,.111+.003*a,mat,64,0,tau)
    for r in (1.13,1.68,3.58,3.93):
        m.annulus(r-.042,r+.042,.134,"brass",64,0,tau)
    for j in range(8):
        with m.at(0,0,0,j*tau/8):
            m.slab([(-.42,1.64),(-.39,3.56),(.17,3.56),(.23,1.64)],.101,"bronze")
            m.stroke([(-.07,1.66),(-.09,3.44)],.087,.122,"patina")
    for j in range(36):
        with m.at(0,0,0,j*tau/36):
            m.slab([(-.227,4.02),(-.16,4.53),(.16,4.53),(.227,4.02)],.107,"bronze")
            m.flatdisk(0,3.77,.066,.136,"iron",6)
    m.flatdisk(0,0,.92,.116,"patina",24)
    m.flatdisk(0,0,.55,.129,"bronze",16)
    m.flatdisk(0,0,.29,.136,"iron",10)


def candles(m,seed):
    rng=Random(170+seed)
    for j in range(-4,5):
        h=rng.uniform(.055,.107)
        x=j*.139+rng.uniform(-.023,.024)
        z=rng.uniform(-.124,.124)
        r=rng.uniform(.027,.051)
        t=h-.11
        m.lathe(x,z,[(-.118,r*1.6,"wax"),(-.101,r,"wax"),
                     (t-.019,r*.96,"wax"),(t,r*.78,"wax")],7)
        m.lathe(x,z,[(t-.004,r*.42,"wax"),(t+.013,r*.37,"flame"),
                     (t+.042,r*.27,"flame"),(t+.065,.002,"flame")],5)
        if j%2==0:
            m.pipe((x-.009,t-.009,z-r*.93),(x-.008,t-.054,z-r*.96),.009,"wax",4,tip=.006)
    # Pale windrows and the chips of burned offerings below the coping.
    for j in range(23):
        x=rng.uniform(-1.14,1.14)
        z=rng.uniform(-.684,-.343)
        r=rng.uniform(.011,.081)
        n=5
        m.slab([(x+r*sin(tau*i/n),z+r*.6*cos(tau*i/n))for i in range(n)],
               rng.uniform(-.248,-.241),"bone" if j%3 else "nero")


def wheel(m,r,n=48):
    """Freestanding two-sided brass escapement, axle along Z."""
    def hoop(profile):
        m.ring(0,0,[(s*r,z*r,mat)for s,z,mat in profile],n)
    hoop([(.71,-.045,"iron"),(.704,.02,"iron"),(.733,.057,"bronze"),
          (.761,.064,"brass"),(.79,.043,"patina"),(.832,.039,"bronze"),
          (.867,.057,"brass"),(.894,.04,"bronze"),(.93,.04,"patina"),
          (.944,.026,"iron"),(.944,-.026,"iron"),(.91,-.054,"bronze"),
          (.71,-.045,"bronze")])
    hoop([(.12,-.056,"iron"),(.128,.058,"patina"),(.17,.073,"brass"),
          (.28,.06,"bronze"),(.301,.048,"gold"),(.333,.01,"patina"),
          (.31,-.049,"bronze"),(.12,-.056,"iron")])
    m.pipe((0,0,-.211*r),(0,0,.134*r),r*.143,"iron",16)
    m.disk(0,0,r*.135,r*.137,"bronze",16)
    m.disk(0,0,r*.136,r*.085,"patina",10)
    m.disk(0,0,r*.137,r*.056,"brass",8)
    m.disk(0,0,r*.138,r*.031,"pearl",8)
    hoop([(.184,.067,"bronze"),(.196,.081,"gold"),(.208,.066,"brass")])
    hoop([(.366,.0,"iron"),(.378,.055,"brass"),(.404,.049,"bronze"),(.408,-.01,"iron")])
    def p(i,radius,z):
        a=tau*i/n
        return radius*r*cos(a),radius*r*sin(a),z*r
    for j in range(n):
        a=tau*j/n
        axis=(cos(a),sin(a),0),(-sin(a),cos(a),0),Z
        m.box(p(j,.955,0),(.098*r,2.77*r/n,.057*r),"bronze",axis)
        if j%2==0:
            x,y,z=p(j,.816,.041)
            m.disk(x,y,z,.014*r,"iron",6)
        if j%(n//8)==0:
            m.span(p(j,.243,0),p(j+.76,.756,0),.109*r,.058*r,"bronze")
            m.span(p(j,.319,.035),p(j+.76,.745,.035),.025*r,.016*r,"brass")
            for s in (-1,1):
                m.span(p(j+.39,.51,-.007),p(j+s*2.71,.742,-.007),.037*r,.051*r,"patina")
            m.pipe(p(j,.257,.044),p(j,.257,.076),.026*r,"gold",6)
            for s in (-1,1):
                m.pipe(p(j+s*.28,.429,.056),p(j+.62+s*.22,.699,.056),
                       .0093*r,"brass",5,tip=.0053*r)


def skirt(s):
    for i in range(12):
        a=i*tau/12
        install(s,"coping",coping,"Stepped parapet and windlass gallery",yaw=a)
        install(s,"windlass",horizontal,"A great horizontal wheel below the coping",
                around(24.81,a),yaw=a+i*.341)
    for i in range(24):
        a=tau*i/24
        seed=i%3
        lamp=(1,.46,.165,7930,5.59)if i%2==0 else None
        install(s,"wax_"+str(seed),lambda m:candles(m,seed),
                "A row of low funeral lights and ash caught under the parapet",
                around(19.46,a,.26),a,glow=(13.1,7.44,2.38),light=lamp)
