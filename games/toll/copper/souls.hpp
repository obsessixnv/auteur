#pragma once
#include "actors.hpp"
namespace souls {
using actors::iceLight;
using actors::amberLight;
inline void wisp(Mesh& m,const Atmos& a,V p,V up,float s,float time,float seed,V tint){
    // A hollow votive, its wings and trails turning together in the wind.
    if(s<.004f)return;
    V view=(a.camera.eye.p-p).unit();
    V x=cross(up,view).unit();if(x.len2()<.5f)x=X;
    V y=cross(view,x).unit();
    if(dot(y,up)<0)y=-y;
    x*=s;y*=s;
    float flap=.42f+.66f*sinf(time*3.1f+seed);
    V head=p+y*.29f;
    m.halo(head,x*.43f,y*.45f,tint*.75f);
    m.halo(p,x*.74f,y*.96f,tint*.27f);
    m.gem(head,s*.086f,Paint(0xcdf9fc,Magic,3.f),6);
    V body=p+y*.083f;
    for(int side:{-1,1}){
        V wing=x*float(side);
        V shoulder=body+wing*.17f;
        V elbow=body+wing*.43f+y*(.33f*flap);
        V tip=body+wing*.728f+y*(flap*.818f+.05f);
        V skirt=p-y*.826f+wing*.256f+x*.16f*sinf(time*3.7f+seed);
        m.radiate(body,shoulder,skirt,tint*1.61f,tint,O);
        m.radiate(body,skirt,skirt-wing*.186f,tint*.84f,O,O);
        m.radiate(body,elbow,elbow-y*.129f,tint*.94f,tint*.76f,O);
        m.radiate(elbow,tip,shoulder-y*.168f,tint,tint*.36f,O);
        for(int i=0;i<5;i++){
            float f=i/5.f;
            V from=mix(elbow,tip,f),end=from-wing*(.08f+.047f*i)-y*(.237f+.066f*i);
            m.radiate(from,from+wing*.087f,end,tint*.82f,tint*.26f,O);
        }
    }
    for(int i=0;i<12;i++){
        float f=i*TAU/12,g=(i+1)*TAU/12;
        auto at=[&](float k,float width){return head+y*.181f+x*cosf(k)*width+y*sinf(k)*width*.36f;};
        m.ribbon(at(f,.169f),at(g,.169f),at(g,.147f),at(f,.147f),tint*2,tint*2,tint,tint);
    }
}
inline void stream(Mesh& m,const Atmos& a,V p,V q,float w,V c0,V c1){
    V axis=cross(p-q,p-a.camera.eye.p).unit()*w;
    m.ribbon(p-axis,q-axis,q,p,O,O,c1,c0);
    m.ribbon(p+axis,q+axis,q,p,O,O,c1,c0);
}
inline void vigil(Mesh& m,const Game& g,const Atmos& a){
    if(g.phase!=Phase::Crossing)return;
    for(int i=0;i<2;i++){
        V p=atGround(i?altarX:-altarX,altarZ);
        if(!g.lit[i]){
            V fire=p+Y*1.876f;
            for(int j=0;j<20;j++){
                float h=fract(.34f*a.t+j*.394f);
                V q=fire+polar(j*TAU/20+a.t*2,h*.313f)+Y*h;
                m.halo(q,a.camera.eye.p,.031f,iceLight*.89f);
            }
            continue;
        }
        float t=DT*(g.clock-g.ignite[i]);
        if(t>5.1f)continue;
        float f=sat(t/5.1f);
        V position=p+Y*(1.725f+7*f)+Z*(7.11f*f*f)+polar(6*f,1.3f*f);
        wisp(m,a,position,Y,1.13f*S(0,.27f,f)*S(1,.73f,f),t,i,iceLight);
        m.halo(position,a.camera.eye.p,1.05f,amberLight*(.47f*S(1,.18f,f)));
    }
}
inline void radiance(Mesh& m,const Game& g,const Atmos& a){
    float age=g.stageTime(),time=g.t();
    float spread=S(1.f,4.94f,age);
    V center={0,14.22f,14.61f};
    float radius=blend(1.5f,12.95f,spread),warm=S(9.58f,7.63f,age);
    V gold={1,.649f,.21f};
    // A meridian grows around the belfry and sends rings of morning down the valley.
    if(age>1.11f&&age<9.5f){
        T axis={center,ry(.322f)*rz(-.104f*age)};
        auto at=[&](float p,float k){return axis*V{radius*k*sinf(p),radius*k*cosf(p),0};};
        for(int i=0;i<120;i++){
            float f=i*TAU/120,b=(i+1)*TAU/120;
            V bright=gold*warm;
            m.ribbon(at(f,1),at(b,1),at(b,.967f),at(f,.967f),bright*2.7f,bright*2.7f,O,O);
            m.ribbon(at(f,1.06f),at(b,1.06f),at(b,1.068f),at(f,1.068f),O,O,bright,bright);
            float ray=i%5?1.12f+.036f*sinf(i+age):1.273f;
            m.radiate(at(f,1.046f),at(b,1.046f),at((b+f)*.5f,ray),bright*.76f,bright*.76f,O);
            if(i%5==1)m.radiate(at(f,.95f),at(b,.95f),at((b+f)*.5f,.46f),bright*.34f,bright*.34f,O);
        }
        for(int j=0;j<3;j++){
            float f=sat((age-j*1.14f-1.11f)/5.f);
            if(f<=0||f>=1)continue;
            V q=center-Y*1.24f*j;
            float radius=78*f;
            V light=gold*S(1,.28f,f)*.54f;
            for(int i=0;i<112;i++){
                V x=polar(i*TAU/112,radius),y=polar((i+1)*TAU/112,radius);
                m.ribbon(q+x,q+y,q+y-Y*1.44f,q+x-Y*1.44f,light,light,O,O);
                m.ribbon(q+x,q+y,q+y*.933f,q+x*.933f,light,light,O,O);
            }
        }
        m.halo(center,a.camera.eye.p,12.3f,gold*(.427f*warm));
    }
    if(age>1.8f){
        Rng r(7844);
        for(int i=0;i<327;i++){
            float p=r.f(0,TAU),scale=r.f(.017f,.074f);
            float f=fract(r.f()+time*.113f);
            V q=center+polar(p+f*.79f,r.f(4,26))+Y*(13.5f-26.f*f);
            if(dot(q-a.camera.eye.p,a.camera.eye.m.c)<.1f)continue;
            V v=look(time+p,sinf(7*f+time))*scale;
            m.tri(q+v,q+cross(Y,v),q-v,Paint(0xffcc66,Magic,2.4f));
            m.tri(q+v,q-cross(Y,v),q-v,Paint(0xfde49e,Magic,1.64f));
        }
    }
}
inline void freedom(Mesh& m,const Game& g,const Atmos& a){
    float age=g.stageTime();
    if(age<2.664f)return;
    float t=age-2.664f;
    V bell=tower+Y*2.28f;
    V frost={.25f,.76f,1.f};
    m.lamp(bell+V{0,1.48f,-1.77f},frost*4.74f,5.6f);
    m.halo(bell,a.camera.eye.p,3.98f,frost*(.63f+.24f*cosf(t*2)));
    for(int i=0;i<12;i++){
        float a0=i*TAU/12;
        V p=bell+polar(a0,2.354f)-Y*.77f;
        float height=.83f+.21f*cosf(i+t*2);
        m.halo(p,X*.29f,Y*height,iceLight*.96f);
        m.ribbon(p-X*.071f,p+X*.071f,p+Y*height*4.f,p+Y*height*3.9f,iceLight,iceLight,O,O);
    }
    for(int j=0;j<3;j++){
        float e=t-j*.34f;
        if(e<0||e>3.64f)continue;
        V center=bell+Y*e*.98f;
        float radius=5.1f*e+3.1f;
        for(int i=0;i<104;i++){
            V x=polar(i*TAU/104,radius),y=polar((i+1)*TAU/104,radius);
            V c=frost*S(3.64f,.478f,e);
            m.ribbon(center+x,center+y,center+y*.968f,center+x*.968f,c,c,O,O);
        }
    }
    // Volumes of liberated votives rise through the tower before dispersing over the roofs.
    Rng q(45184);
    for(int i=0;i<159;i++){
        float phase=q.f(0,TAU),at=q.f(0,5.37f),speed=q.f(2.16f,5.71f),s=q.f(.43f,1.39f);
        float forward=q.f(.67f,1.67f),coil=q.f(.36f,.88f);
        float u=t-at;
        if(u<=0||u>13.7f)continue;
        auto pos=[&](float f){
            float h=f*speed;
            float r=2.24f+2.56f*f*forward;
            float angle=phase+coil*(3.25f-3.25f*expf(-.48f*f));
            return bell+polar(angle,r)+Y*(h+.457f*sinf(1.43f*f+phase));
        };
        V p=pos(u);
        if(dot(p-a.camera.eye.p,a.camera.eye.m.c)<.5f)continue;
        float strength=S(0,.67f,u)*S(13.71f,7.19f,u);
        V drift=(p-pos(u-.036f)).unit();
        V tint=mix(frost,V{.54f,.97f,1.f},.5f+.5f*sinf(i*7.37f));
        wisp(m,a,p,drift,s*strength,t,phase,tint);
        for(int j=0;j<9;j++){
            V start=pos(u-.126f*j),end=pos(u-.126f*(j+1));
            V c=tint*(strength*.47f);
            stream(m,a,start,end,s*.106f,c*sq(1-j/9.f),c*sq(1-(j+1)/9.f));
        }
    }
    if(t>3.68f){
        for(int i=0;i<11;i++){
            float f=fract(t*.129f+.417f*i);
            float d=3.82f+.91f*sinf(i);
            float angle=TAU*(i*.172f+f*.5f)+2.41f;
            V p=bell+polar(angle,d)+Y*(-1.74f+7.13f*f);
            wisp(m,a,p,Y,.814f*S(0,.23f,f)*S(1,.79f,f),t,i,frost);
        }
    }
}
inline void tell(Mesh& m,const Game& g,const Atmos& a){
    vigil(m,g,a);
    if(g.phase==Phase::Dawn)radiance(m,g,a);
    if(g.phase==Phase::Night)freedom(m,g,a);
}
} // namespace souls
