#pragma once
#include "keeper.hpp"
namespace actors {
const V iceLight={.098f,.62f,1.f},lava={1.f,.119f,.024f},amberLight={1,.5f,.116f};
inline void crest(Mesh& m,V a,V b,V normal,float time,float seed,float power){
    V color=iceLight*power;
    float w=.074f+.025f*sinf(seed+time*11);
    V aa=a+Y*w,bb=b+Y*w;
    m.ribbon(a+normal*.29f,b+normal*.29f,b,a,O,O,color*.66f,color*.66f);
    m.ribbon(a,b,bb,aa,color,color,color*2.83f,color*2.83f);
    m.ribbon(aa,bb,b-Y*.023f-normal*.32f,a-Y*.023f-normal*.32f,color*2.34f,color*2.34f,O,O);
    m.ribbon(a-normal*.31f,b-normal*.31f,b-normal*.58f,a-normal*.58f,color*.31f,color*.31f,O,O);
    m.line(aa,bb,.037f,Paint(0x9fe5ff,Magic,4.7f*power));
    float high=.09f+.21f*sq(cosf(seed*4.4f+time*7.82f));
    if(sinf(seed*7+time*12)>.32f){
        V tip=mix(a,b,.44f)+Y*high-normal*.12f;
        m.radiate(aa,bb,tip,color*1.38f,color*1.42f,O);
        V grit=tip+Y*(.013f+.161f*sq(sinf(seed*27+time*12)));
        m.rod(grit,grit+Y*.079f-normal*.041f,.016f,.001f,4,Paint(0x6bbce2,Magic,3.f),false);
    }
}
inline void breakOnStone(Mesh& m,const Wave& w){
    // Blue spray clings to the face of the piers, leaving the space behind dark.
    for(const Obstacle& b:solids){
        if(!b.round)continue;
        V source=w.across?atGround(b.p.x,w.p.z):w.p;
        if(w.across&&b.p.z>=source.z)continue;
        if(fabsf(b.p.y-source.y)>.2f)continue;
        V toward=(source-b.p).flat();
        float age=(w.r-(toward.len()-b.w))/w.speed;
        if(age<0||age>.64f)continue;
        V n=toward.unit();
        V rim=b.p+n*(b.w+.19f)+Y*.16f;
        if(sheltered(source,rim))continue;
        float brightness=S(.65f,.074f,age);
        m.lamp(rim+n*.23f+Y*.29f,iceLight*(brightness*1.67f),2.37f);
        for(int i=0;i<32;i++){
            float angle=(i-15.5f)*.082f;
            float u=age-.189f*sq(angle);
            if(u<=0)continue;
            V d=ry(angle)*n;
            V tangent=cross(Y,d);
            V start=b.p+d*(b.w+.152f)+Y*.116f;
            float speed=1.94f+sq(cosf(i*17.314f))*2.45f;
            V end=start+Y*(speed*u-4.9f*u*u)+d*(.66f*u);
            float length=.033f+.12f*sq(sinf(i*13.48f));
            m.radiate(start+tangent*.071f,start-tangent*.071f,end,
                iceLight*brightness,iceLight*brightness,O);
            V v=Y*length*(1-2*u)+d*.012f;
            if(end.y>b.p.y)m.rod(end,end+v,.012f,.002f,4,Paint(0x73ddfc,Magic,3.f*brightness),false);
        }
    }
}
inline void ripple(Mesh& m,const Game& g,const Wave& w){
    breakOnStone(m,w);
    float t=g.t();
    if(w.across){
        float z=w.p.z-w.r;
        float bounds=w.p.z>0?10.81f:z<-65?4.21f:13.81f;
        int n=int(ceilf(bounds*12));
        for(int i=0;i<n;i++){
            float x=blend(-bounds,bounds,float(i)/n),x1=blend(-bounds,bounds,float(i+1)/n);
            V a=atGround(x,z)+Y*.064f,b=atGround(x1,z)+Y*.064f;
            if(!sheltered(a,atGround(x,w.p.z)))crest(m,a,b,-Z,t,i,1.1f);
        }
    }else{
        int pieces=max(48,int(w.r*34.f));
        for(int i=0;i<pieces;i++){
            float u=i*TAU/pieces,v=(i+1)*TAU/pieces;
            V a=w.p+polar(u,w.r)+Y*.064f,b=w.p+polar(v,w.r)+Y*.064f;
            if(fabsf(a.x)<10.96f&&a.z>-10.74f&&a.z<10.36f&&!sheltered(w.p,a))
                crest(m,a,b,yaw((u+v)*.5f),t,i,1.06f);
        }
    }
}
inline void drawWarning(Mesh& m,const Game& g,const BellRig& r){
    auto& k=g.k;
    float tele=k.action==Action::Draw?k.phase():1;
    float done=k.action==Action::Sweep?k.phase():0;
    float intensity=S(0,.27f,tele)*(1-S(.44f,1,done));
    V p=k.p+Y*.043f;
    float a0=k.facing-2.12f,span=4.34f;
    for(int i=0;i<80;i++){
        float f=i/80.f;
        float a=a0+f*span,b=a0+(i+1)*span/80;
        V n=yaw(a),o=yaw(b);
        float radius=sweepReach;
        V x=p+n*radius,y=p+o*radius;
        if(fabsf(x.x)>10.75f||fabsf(x.z)>10.51f||sheltered(p,x))continue;
        float progress=S(tele-.026f,tele+.026f,f);
        float power=intensity*(1-.793f*progress);
        V col=lava*power;
        m.ribbon(x,y,p+o*.93f,p+n*.93f,col*.218f,col*.218f,col*.021f,col*.021f);
        m.ribbon(x,y,y-o*.052f,x-n*.052f,col*1.82f,col*1.82f,col*.34f,col*.34f);
        if(i%5==1){
            float len=.148f+.094f*sq(sinf(g.t()*5.13f+i));
            m.radiate(x-n*.064f,y-o*.064f,mix(x,y,.5f)-n*(len+.119f),col*.92f,col*.92f,O);
        }
    }
    V q=r.hammer.p;
    for(int j=0;j<20;j++){
        float f=fract(g.t()*1.34f+j*.613f);
        V d=look(j*2.4f,sinf(j*1.8f)*1.23f);
        V x=q+d*(.7f-f*.39f),v=cross(Y,d)*(.023f*intensity);
        m.radiate(x-v,x+v,x+d*.253f,lava*(f*3.1f),lava*(f*3.1f),O);
    }
    if(k.action==Action::Sweep){
        float to=k.phase();
        for(int j=0;j<13;j++){
            float f=max(0.f,to-j*.027f),e=max(0.f,to-(j+1)*.027f);
            V a=k.p+r.base.m*swingPose(f).clapper,b=k.p+r.base.m*swingPose(e).clapper;
            float w=sat(1.f-j/13.f);
            V n=(a-k.p).unit(),o=(b-k.p).unit();
            V ca=lava*w*w*2.4f,cb=lava*sq(max(0.f,w-.077f))*2.4f;
            m.ribbon(a+n*.49f,b+o*.49f,b-o*.27f,a-n*.27f,ca,cb,O,O);
            m.ribbon(a+Y*.28f,b+Y*.28f,b-Y*.367f,a-Y*.367f,O,O,cb,ca);
            if(w>.31f&&f>0)m.line(a+n*.39f,b+o*.39f,w*.024f,Paint(0xff7233,Magic,3.f));
        }
    }
}
inline void slamWarning(Mesh& m,const Game& g,const BellRig& r){
    auto& k=g.k;
    float t=g.t(),age=float(k.age);
    bool echo=k.action==Action::Rest&&k.previous==Action::Slam&&k.echo;
    float power=k.action==Action::Raise?S(0,.55f,k.phase()):echo?S(0,27,age):1;
    V ground=k.impact()+Y*.057f;
    float progress=k.action==Action::Raise?k.phase()*.87f:
                   echo?age/38.f:.87f+.13f*age/13.f;
    float extent=2.61f-1.98f*sat(progress);
    for(int i=0;i<42;i++){
        float a=TAU*i/42+.64f*t,b=a+TAU/42;
        V x=ground+polar(a,extent),y=ground+polar(b,extent);
        V c=iceLight*power;
        m.ribbon(x,y,ground+polar(b,extent-.094f),ground+polar(a,extent-.094f),c,c,O,O);
        if(i%2==0){
            V end=mix(x,y,.5f)+Y*(.155f+.46f*sat(progress));
            m.radiate(x,y,end,c*.78f,c*.78f,O);
        }
        m.ribbon(ground+polar(a,.48f),ground+polar(b,.48f),ground+polar(b,.57f),ground+polar(a,.57f),
                 c*1.42f,c*1.42f,O,O);
    }
    for(int i=0;i<24;i++){
        float f=fract(.87f*t+i*.3819f);
        float a=i*TAU/24+t*2.16f;
        V p=mix(ground,r.hammer.p,f)+polar(a,.73f*(1.f-.4f*f));
        V path=polar(a+PI*.5f,.068f)+Y*.31f;
        m.radiate(p,p+polar(a,.037f),p+path,iceLight*power,iceLight*power,O);
    }
    m.lamp(ground+Y*.26f,iceLight*(.86f*power),2.6f);
}
inline void shieldSpark(Mesh& m,const Game& g,const BellRig& r){
    float power=g.k.bounce/10.f;
    if(power<=0)return;
    V p=g.k.p+Y*1.55f;
    V d=(g.h.p-g.k.p).flat().unit();
    T shield={p+d*.794f,fromZ(d)};
    float radius=.57f+.38f*(1-power);
    for(int i=0;i<32;i++){
        V a=shield*(rz(i*TAU/32)*Y*radius),b=shield*(rz((i+1)*TAU/32)*Y*radius);
        m.radiate(a,b,shield.p,amberLight*power,amberLight*power,O);
    }
}
inline void effects(Mesh& m,const Game& g,const Atmos& a){
    for(auto& w:g.waves)ripple(m,g,w);
    if(g.phase==Phase::Duel){
        if(g.towerWarning>=0){
            float f=sat((g.clock-g.towerWarning)/118.f);
            V p=atGround(0,9.98f)+Y*.031f;
            V c=iceLight*(.32f+.68f*f);
            for(int j=0;j<3;j++){
                float gap=fract(f*2.7f+j/3.f);
                V a=p-X*10.26f-Z*(1-gap),b=a+X*20.52f;
                m.ribbon(a,b,b-Z*.055f,a-Z*.055f,c*gap,c*gap,O,O);
            }
            for(int j=-4;j<=4;j++){
                V a=p+X*(2.43f*j);
                m.radiate(a-X*.092f,a+X*.092f,a+Y*(.174f+1.982f*f),c,c,O);
            }
        }
        BellRig rig(g);auto& k=g.k;
        if(k.action==Action::Draw||k.action==Action::Sweep)drawWarning(m,g,rig);
        if(k.action==Action::Raise||(k.action==Action::Slam&&k.age<=slamContact)||
           (k.action==Action::Rest&&k.previous==Action::Slam&&k.echo&&k.age<38))slamWarning(m,g,rig);
        if(k.action==Action::Slam&&k.age>=slamContact){
            float f=(k.age-slamContact)/29.f;
            V p=k.impact()+Y*.18f;
            m.halo(p,a.camera.eye.p,1.52f,iceLight*(1.6f*sq(1-f)));
            m.lamp(p,iceLight*((1-f)*3.3f),3.7f);
        }
        shieldSpark(m,g,rig);
    }
    for(auto& s:g.sparks){
        Paint material=abbey::flame;
        float size=s.size*sat(s.life*5);
        V v=s.v*.04f;
        switch(s.type){
            case FX::Scarlet:material=Paint(0xff3621,Magic,2.02f);break;
            case FX::Azure:material=Paint(0x65ceff,Magic,3.8f);break;
            case FX::Wind:material=Paint(0x73c7eb,Magic,.88f);v*=1.33f;break;
            case FX::Shade:material=Paint(0x271226,Magic,.13f);break;
            case FX::Gold:material=Paint(0xffcf72,Magic,4.f);break;
            case FX::Spark:material=Paint(0xffc969,Magic,6.f);v*=1.33f;break;
            case FX::Dust:{
                float f=1-s.life/s.total;
                m.halo(s.p,a.camera.eye.p,size*(2.13f+f*5.87f),V{.103f,.071f,.043f}*(1.f-f));
                continue;
            }
            case FX::Stone:case FX::Shard:{
                M b=ry(s.phase+g.t()*6)*rz(s.phase*1.3f-g.t()*3);
                m.box({s.p,b},V{size,1.17f*size,.641f*size},s.type==FX::Shard?gilt:abbey::stone);continue;
            }
            default:break;
        }
        m.rod(s.p,s.p-v,size,.001f,4,material,false);
        if(s.type==FX::Spark||s.type==FX::Gold)m.halo(s.p,a.camera.eye.p,size*3.4f,amberLight*.23f);
    }
}
} // namespace actors
