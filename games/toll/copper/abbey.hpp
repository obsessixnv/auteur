#pragma once
#include "camera.hpp"
namespace abbey {
const Paint stone(0x98938c),pale(0xc9bdab),basalt(0x555866),iron(0x41404a,Metal),gold(0xd99c49,Metal),dark(0x21222b,Slate),verdigris(0x44655d,Metal),wax(0xce3e29,Wax),flame(0xffac44,Magic,5);
inline Paint weather(Rng& q,float intensity=1){
    V c=mix(rgb(0x7d7b79),rgb(0xafa08b),q.f());
    return Paint(c*q.f(.76f,1.08f)*intensity);
}
inline void paving(Mesh& m,Rng& r,float x0,float x1,float z0,float z1,float y,float step=1.f){
    m.box({{(x0+x1)*.5f,y-.91f,(z0+z1)*.5f}},{x1-x0,1.56f,z1-z0},basalt*.59f);
    int rows=int(roundf((z1-z0)/step));float len=(z1-z0)/rows;
    for(int j=0;j<rows;j++){
        float x=x0;
        while(x<x1-.02f){
            float w=min(x1-x,r.f(1.02f,1.88f)*step);
            if(x1-x-w<.55f)w=x1-x;
            float z=z0+len*(j+.5f);
            V p={x+w*.5f,y-.12f+r.f(-.016f,.007f),z};
            m.block({p,ry(r.f(-.009f,.009f))},{w-.011f,.24f,len-.014f},r.f(.017f,.048f),weather(r,.86f),&r);
            x+=w;
        }
    }
}
inline void pier(Mesh& m,Rng& r,V p,float h,float w,bool ruined=false){
    float k=w/.84f;
    m.block({p+Y*.165f*k},V{1.73f,.33f,1.73f}*k,.07f*k,basalt,&r);
    m.taper({p+Y*.31f*k},.23f*k,.88f*k,.72f*k,8,stone);
    m.taper({p+Y*.54f*k},.15f*k,.73f*k,.73f*k,8,pale*.7f);
    m.taper({p+Y*.68f*k},.23f*k,.7f*k,.56f*k,8,stone*.74f);
    float y=.87f*k,maxY=ruined?h:h-.82f*k;
    while(y<maxY-.05f){
        float a=min(r.f(.66f,1.28f)*k,maxY-y);
        if(maxY-y-a<.16f*k)a=maxY-y;
        m.taper({p+Y*y,ry(PI/8)},a-.012f,.515f*k,.513f*k,8,weather(r));
        for(int i=0;i<4;i++){
            V q=p+Y*y+polar(i*PI*.5f,.488f*k);
            m.taper({q},a-.011f,.14f*k,.14f*k,6,weather(r,1.12f),false);
        }
        y+=a;
    }
    if(!ruined){
        m.taper({p+Y*y},.16f*k,.67f*k,.67f*k,8,pale*.84f);
        m.taper({p+Y*(y+.15f*k)},.44f*k,.62f*k,.91f*k,8,stone);
        m.block({p+Y*(h-.13f*k)},V{1.79f,.26f,1.79f}*k,.054f*k,pale*.77f,&r,true);
    }
}
inline void arch(Mesh& m,Rng& r,T t,float w,float h,float thick,float depth,bool ornament=true){
    float center=(sq(h)-sq(w))/(2*w),radius=w+center;
    float angle=acosf(center/radius);
    int steps=max(5,int(w*3.1f));
    for(int s:{-1,1}){
        auto at=[&](float a,float dr,float dz){return t*V{s*((radius+dr)*cosf(a)-center),(radius+dr)*sinf(a),dz};};
        for(int i=0;i<steps;i++){
            float a=angle*i/steps,b=angle*(i+1)/steps;
            Paint c=weather(r,1.06f);
            float z=depth*.5f+r.f(-.019f,.019f);
            V p0=at(a,0,-z),p1=at(b,0,-z),p2=at(b,thick,-z),p3=at(a,thick,-z);
            V d=t.m.c*(z*2);
            m.quad(p0,p1,p2,p3,c);m.quad(p0+d,p1+d,p2+d,p3+d,c);
            m.quad(p0,p0+d,p1+d,p1,c*.76f);m.quad(p3,p3+d,p2+d,p2,c*.87f);
            if(ornament){
                for(int face:{-1,1}){
                    m.rod(at(a,.036f,face*z),at(b,.036f,face*z),thick*.146f,thick*.146f,5,pale*.83f,false);
                    m.beam(at(a,thick*.92f,face*z),at(b,thick*.92f,face*z),thick*.22f,thick*.27f,basalt,t.m.c);
                }
            }
        }
    }
}
inline void window(Mesh& m,Rng& r,T t,float w,float h,float d){
    float a=.51f*h,thick=.11f*w;
    arch(m,r,t.at({0,a,0}),w,h-a,thick,d);
    for(int s:{-1,1}){
        m.box(t.at({s*w,a*.5f,0}),{thick*2,a,d},stone);
        arch(m,r,t.at({w*.5f*s,a,0}),w*.47f,(h-a)*.53f,thick*.59f,d*.77f,false);
    }
    m.rod(t.p,t*V{0,a,0},.68f*thick,6,pale*.84f);
    m.hoop(t.at({0,a+(h-a)*.657f,0}),.158f*(h-a),thick*.49f,pale*.79f,18);
}
inline void bell(Mesh& m,T t,float size,Paint body,int sides=32,bool trim=true){
    auto ring=[&](float a,float b,float w,float v,Paint c,bool sm=true){
        m.ring(t,a*size,b*size,w*size,w*size,v*size,v*size,sides,c,sm);
    };
    float prof[][2]={{0,1},{.055f,1.03f},{.16f,.98f},{.23f,.86f},{.36f,.784f},{.76f,.67f},{1.08f,.63f},{1.22f,.536f},{1.29f,.42f},{1.34f,.23f},{1.35f,.01f}};
    for(int i=0;i<10;i++)ring(prof[i][0],prof[i+1][0],prof[i][1],prof[i+1][1],body);
    ring(0,0,.91f,1,body*.72f,false);
    ring(0,.27f,.92f,.736f,body*.45f);
    ring(.27f,1.21f,.736f,.31f,body*.34f);
    if(trim){
        for(float f:{.066f,.161f,.29f,.325f,.896f,.94f,1.086f}){
            float r=f<.1f?1.034f:f<.24f?.993f:f<.35f?.835f:f<1.f?.664f:.633f;
            ring(f,f+.019f,r+.012f,r+.012f,gold);
        }
        for(int i=0;i<16;i++){
            T side=t.turn(ry(i*TAU/16)).at({0,.606f*size,.722f*size}).turn(rx(-.24f));
            m.box(side.turn(rz(PI*.25f)),V{.134f,.134f,.027f}*size,gold);
        }
    }
    m.rod(t*V{0,.994f*size,0},t*V{0,-.091f*size,0},size*.047f,8,iron);
    m.gem(t*V{0,-.10f*size,0},size*.135f,gold,10);
}
inline void parapet(Mesh& m,Rng& r,T t,float len,float h=.79f){
    int n=max(1,int(len/1.49f));
    float l=len/n;
    for(int i=0;i<n;i++){
        float x=l*(i+.5f)-len*.5f;
        bool lost=r.chance(.18f);float b=lost?h*.44f:h;
        m.block(t.at({x,b*.5f,0}),{l-.02f,b,.59f},.057f,weather(r,.86f),&r);
        if(!lost)m.block(t.at({x,b+.064f,0}),{l-.017f,.176f,.708f},.036f,pale*.69f,&r);
    }
}
inline void towerBody(Mesh& m,Rng& r){
    for(int i:{-1,1})for(int j:{-1,1}){
        V p={3.59f*i,0,14.61f+3.65f*j};
        pier(m,r,p,7.36f,1.03f);
        pier(m,r,p+Y*7.32f,11.1f,1.23f);
        m.taper({p+Y*18.4f},8.f,1.49f,.062f,8,dark);
        m.gem(p+Y*26.32f,.227f,gold);
    }
    for(int i=0;i<4;i++){
        T f={{0,0,14.61f},ry(i*PI*.5f)};
        f=f.at({0,0,-3.62f});
        arch(m,r,f.at({0,3.8f,0}),3.07f,4.27f,.71f,1.2f);
        m.box(f.at({0,8.35f,0}),{7.28f,.73f,1.43f},stone);
        arch(m,r,f.at({0,14.82f,0}),3.03f,5.6f,.87f,1.32f);
        m.box(f.at({0,20.56f,0}),{7.9f,.92f,1.38f},stone);
        window(m,r,f.at({0,20.98f,0}),2.28f,6.18f,.63f);
        m.box(f.at({0,27.23f,0}),{7.54f,.66f,1.28f},pale*.84f);
    }
    m.box({{0,19.1f,14.61f}},{1.12f,1.17f,7.74f},Paint(0x382927,Timber));
    m.box({{0,18.1f,14.61f}},{7.4f,.91f,1.05f},Paint(0x352123,Timber));
    m.taper({{0,27.56f,14.61f},ry(PI/4)},12.1f,5.83f,.24f,4,dark);
    m.rod({0,39.58f,14.61f},{0,43.72f,14.61f},.12f,8,gold);
    m.hoop({{0,41.41f,14.61f}},1.15f,.085f,gold);
}
inline void build(Renderer& r){
    Mesh m;Rng rng(81172);
    paving(m,rng,-4.58f,4.58f,-100,-65,low);
    for(int s:{-1,1}){
        parapet(m,rng,{{4.47f*s,low,-82.5f},ry(PI*.5f)},35);
        for(float z:{-98.f,-90.f,-82.f,-74.f,-66.f}){
            V p=atGround(s*4.44f,z);
            bool broken=rng.chance(.37f);
            pier(m,rng,p,broken?rng.f(1.6f,4.3f):6.2f,.77f,broken);
            if(!broken)m.taper({p+Y*6.2f},2.22f,.63f,.021f,6,dark);
        }
        pier(m,rng,atGround(3.35f*s,gateZ),5.47f,.94f);
    }
    arch(m,rng,{{0,low+5.46f,gateZ}},3.19f,4.18f,.57f,1.16f);
    r.add(m);
    paving(m,rng,-14.3f,14.3f,-65,courtEnd,low);
    for(int s:{-1,1}){
        parapet(m,rng,{{14.12f*s,low,-45},ry(PI*.5f)},40);
        parapet(m,rng,{{9.18f*s,low,-65}},9.65f);
        for(int j=0;j<6;j++){
            float z=-65+j*8;
            pier(m,rng,atGround(s*14.15f,z),6.36f,.91f);
            if(j<5)window(m,rng,{{14.19f*s,low+.56f,z+4},ry(PI*.5f)},3.52f,10.22f,.72f);
        }
        for(float z:{-55.f,-47.f,-39.f,-31.f}){
            V p=atGround(6.75f*s,z);
            pier(m,rng,p,5.94f,.87f);
            if(z<-31)arch(m,rng,{p+Y*5.94f+Z*4,ry(PI*.5f)},3.86f,5.15f,.56f,1.07f);
            arch(m,rng,{p+Y*5.94f+X*3.69f*s},3.55f,5.25f,.54f,1.02f);
        }
        V p=atGround(altarX*s,altarZ);
        pier(m,rng,p,1.27f,.7f,true);
        m.taper({p+Y*1.14f},.33f,.34f,.72f,12,gold);
        m.rod(p+Y*1.456f,p+Y*1.56f,.76f,12,iron);
        m.box({atGround(8.7f*s,courtEnd)+Y*3.78f},{11.5f,7.62f,1.75f},stone*.68f);
        pier(m,rng,atGround(3.29f*s,courtEnd),5.07f,1.09f);
    }
    arch(m,rng,{{0,low+5.07f,courtEnd}},2.94f,4.6f,.89f,1.82f);
    m.block({atGround(0,-50)+Y*.513f},{8.56f,1.09f,10.2f},.09f,basalt);
    bell(m,{atGround(0,-50)+Y*3.45f,rz(-1.07f)},2.72f,verdigris);
    r.add(m);
    for(int i=0;i<24;i++){
        float y=low+.22f*(i+1),z=courtEnd+(i+.5f)*14/24;
        for(int k=-3;k<=3;k++)m.block({{1.28f*k,y-.227f,z}},{1.27f,.454f,.589f},.027f,weather(rng),&rng);
        for(int s:{-1,1})m.block({{4.59f*s,y-.11f,z}},{.77f,1.7f,.595f},.045f,weather(rng),&rng);
    }
    paving(m,rng,-11.25f,11.25f,-11,11,0,1.09f);
    for(int s:{-1,1}){
        for(int z:{-1,1}){
            V p=atGround(s*5.52f,z*4.5f);
            pier(m,rng,p,4.21f+rng.f(0,2.4f),1.01f,true);
            parapet(m,rng,{{7.53f*s,0,10.85f*z}},7.4f);
        }
        parapet(m,rng,{{11*s*1.f,0,0},ry(PI*.5f)},22);
        for(int i=0;i<5;i++){
            float z=-10.89f+5.445f*i;
            V p=atGround(s*11.03f,z);
            pier(m,rng,p,5.94f,.84f);
            if(i<4)arch(m,rng,{p+Y*5.94f+Z*2.72f,ry(PI*.5f)},2.57f,4.18f,.48f,1.01f);
        }
    }
    r.add(m);
    for(int i=0;i<6;i++)m.block({{0,.22f*(i+1)-.253f,10.3f+(i+.5f)*(3.7f/6)}},{6.46f,.506f,.622f},.042f,weather(rng));
    paving(m,rng,-3.68f,3.68f,14,18.7f,1.32f);
    towerBody(m,rng);r.add(m);
}
inline void changing(Mesh& m,const Game& g){
    float t=g.t();
    if(g.h.p.z<gateZ+16){
        V p=atGround(0,gateZ);
        // Each severed link follows a short flight and rebounds on the causeway.
        Rng random(88094);
        for(int s:{-1,1}){
            V a=p+Y*.453f+X*s*3.23f+Z*s*.057f,b=p+Y*2.319f-X*s*3.23f+Z*s*.057f;
            for(int i=0;i<24;i++){
                V q=mix(a,b,(i+.5f)/24.f);
                M basis=fromY(b-a)*ry(i*PI*.5f+.31f);
                if(g.seal){
                    float t=max(0.f,(g.clock-g.shatter)*DT-.032f*fabsf(q.x));
                    float elevate=random.f(.24f,1.93f);
                    float dx=copysignf(random.f(.37f,1.2f),q.x);
                    V travel=V{dx,0,random.f(-.67f,1.92f)};
                    float floor=low+.065f,fall=6.9f;
                    float contact=(elevate+sqrtf(elevate*elevate+4*fall*(q.y-floor)))/(2*fall);
                    float dt=max(0.f,t-contact);
                    q+=travel*min(t,contact+.26f);
                    q.y=dt>0?floor+max(0.f,dt*(1.72f-fall*dt)):q.y+t*(elevate-fall*t);
                    float theta=min(t,contact+.18f)*random.f(3,13);
                    basis=rz(theta)*basis*rx(-.71f*theta);
                    if(dt>.156f)basis=rx(PI*.5f)*rz(theta);
                }
                m.hoop({q,basis},.167f,.038f,i%4==0?gold:iron,10,5);
            }
        }
        if(!g.seal){
            V disc=p+Y*1.36f-Z*.34f;
            m.rod(disc,disc+Z*.46f,.605f,18,wax);
            m.hoop({disc},.538f,.074f,wax*.79f,24,7);
            m.hoop({disc-Z*.016f},.416f,.018f,flame,28);
            Paint stamp=Paint(0xffc167,Metal,1.f);
            V face=disc-Z*.033f;
            for(int j=0;j<20;j++){
                float angle=j*TAU/20;
                V q=face+rz(angle)*Y*.514f;
                m.gem(q-Z*.056f,.032f,stamp,5);
            }
            V up=face+Y*.319f,down=face-Y*.319f;
            for(int s:{-1,1}){
                V mid=face+X*.244f*s;
                m.rod(up,mid,.017f,5,stamp);m.rod(down,mid,.017f,5,stamp);
            }
            m.rod(face-X*.31f,face+X*.31f,.012f,4,stamp);
            m.rod(up,down,.019f,4,stamp);
            m.gem(face,.092f,flame,6);
            m.lamp(disc-Z*.54f,{1.27f,.274f,.077f},3.6f);
        }
    }
    if(!g.gateOpen()||g.clock-g.opened<120){
        float y=g.gateOpen()?S(0,116,float(g.clock-g.opened))*6.33f:0;
        V p={0,low+y,courtEnd};
        for(int i=-5;i<=5;i++)m.rod(p+X*i*.47f,p+X*i*.47f+Y*6.2f,.082f,6,iron);
        for(float f:{.66f,3.76f,5.7f})m.box({p+Y*f},{5.52f,.18f,.31f},gold*.72f);
    }
    for(int i=0;i<2;i++){
        V p=atGround(i==0?-altarX:altarX,altarZ)+Y*1.76f;
        Paint col=g.lit[i]?flame:Paint(0x43bfee,Magic,3.f);
        m.hoop({p+Y*.54f,ry(t*.83f)},.48f,.033f,col);
        m.gem(p+Y*(.3f+.08f*sinf(t*3)),.19f,col);
        m.lamp(p,col.c*4.3f,5);
    }
    float stage=g.stageTime();
    bool cut=g.phase==Phase::Night;
    bool loose=cut&&g.age>=55;
    float sway=.013f*sinf(t*1.23f);
    if(g.phase==Phase::Dawn)sway+=.564f*sinf((stage-.79f)*2.68f)*S(.69f,1.36f,stage)*expf(-.097f*stage);
    if(g.phase==Phase::Oath)sway+=.3f*sinf(stage*2.7f);
    if(g.warning>=0)sway+=.18f*sinf((g.clock-g.warning)*.048f);
    if(g.towerWarning>=0)sway+=.28f*sinf((g.clock-g.towerWarning)*.041f);
    float fall=loose?sq(ramp(1.122f,164*DT,stage)):0;
    float bounce=loose&&stage>164*DT?.27f*fabsf(sinf((stage-164*DT)*9.f))*expf(-(stage-164*DT)*4.3f):0;
    T b={{0,18.22f-12.31f*fall+bounce,14.61f},rx(sway*(1-fall))*rz(fall*.12f)};
    b=b.at({0,-4.39f,0});
    bell(m,b,2.8f,Paint(loose?0x4b5963:0x97633b,Metal));
    m.rod(b*V{0,3.72f,0},b*V{0,4.62f,0},.35f,10,gold);
    for(int j=0;j<12;j++){
        T side=b.turn(ry(j*TAU/12));
        V p=side*V{0,.56f,2.55f},q=side*V{0,1.51f,2.017f},r=side*V{0,2.79f,1.82f};
        if(fall>.89f){
            Paint fissure(0x71d2ff,Magic,1.91f);
            V a=side*V{.166f,.172f,2.885f},d=side*V{-.186f,1.913f,2.04f};
            m.line(a,p,.039f,fissure);m.line(p,q,.032f,fissure);
            m.line(q,d,.031f,fissure);m.line(d,r,.032f,fissure);
        }
        m.rod(side*V{0,3.43f,.871f},side*V{0,4.33f,.442f},.093f,7,gold);
        T boss=side.chain({0,1.82f,1.986f},rx(-.224f));
        m.hoop(boss,.364f,.027f,gold,16,5);
        m.hoop(boss,.299f,.013f,iron,14,4);
        for(int s:{-1,1}){
            m.rod(boss*V{.144f*s,-.388f,0},boss*V{.426f*s,-.055f,0},.034f,.009f,5,gold);
            m.rod(boss*V{.144f*s,.388f,0},boss*V{.426f*s,.055f,0},.034f,.009f,5,gold);
        }
        m.rod(boss*V{0,-.624f,0},boss*V{0,.621f,0},.033f,5,gold);
        m.gem(boss.p,.116f,loose?Paint(0x71d2ff,Magic,1.32f):gold);
        m.hoop(side.at({0,.284f,2.778f}),.142f,.029f,iron,8,4);
    }
    V top=b*V{0,-.245f,0};
    float pull=g.phase==Phase::Dawn?pulse(stage,.26f,1.02f,1.89f):0;
    V tip=tower+Y*(.63f-.42f*pull);
    V knot=tower+Y*(1.351f-.42f*pull);
    bool grasp=g.phase==Phase::Choice||g.ending();
    float still=g.phase==Phase::Choice?S(.22f,.66f,stage):grasp?S(2.4f,1.33f,stage):0;
    knot-=Z*(still*.184f);
    auto rope=[&](V a,V b,float sway,int turns){
        V old=a;
        for(int i=1;i<=turns;i++){
            float u=i/float(turns);
            V p=mix(a,b,u)+X*(sinf(PI*u)*sway);
            m.rod(old,p,.046f,.046f,8,Paint(0xc38644,Timber),false);
            if(i%2==0)m.rod(p,p+(p-old).unit()*.022f,.051f,7,Paint(0xd8ae71,Timber));
            old=p;
        }
    };
    if(!loose){
        rope(tip,knot,.009f,13);rope(knot,top,.061f*sinf(t*1.4f),78);
        m.taper({tip},.104f,.114f,.081f,9,gold);m.gem(tip,.091f,iron);
        m.hoop({tip+Y*.314f},.19f,.032f,gold);
        m.hoop({tip+Y*.314f},.163f,.011f,flame);
    }else if(stage<164*DT){
        float f=ramp(.914f,2.71f,stage);
        V split=mix(knot,top,sat(f*.63f))+Y*1.76f*sinf(f*PI);
        if(split.y<top.y)rope(split,top,.76f*sinf(f*8.f),46);
    }
    if(!cut)m.lamp(tip+Y*1.1f,{4.2f,1.77f,.41f},5.1f);
    else m.lamp(tower+Y*1.72f,{.4f,1.47f,3.19f},5.1f);
}
} // namespace abbey
