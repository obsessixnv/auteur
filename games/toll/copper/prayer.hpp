#pragma once
#include "actors.hpp"
namespace prayer {
constexpr float lintel=3.82f, lip=.438f;
const Paint iron(0x45323a,Metal),brass(0xc68a43,Metal,.16f),red(0xde3621,Fabric,.16f);
const V sun={1,.51f,.124f},blue={.136f,.709f,1};
// A wrought bracket fastened to the first broken pier on the left.
inline void bracket(Mesh& m){
    V root={-5.52f,lintel,-4.5f},end=prayerAnchor+Y*lintel;
    V d=(end-root).unit(),side=cross(Y,d);
    m.beam(root,end+d*.2f,.13f,.13f,iron,side);
    m.rod(root+Y*.077f,end+d*.23f+Y*.077f,.026f,7,brass);
    V a=root+d*.83f-Y*1.36f;
    m.rod(root-Y*1.36f,a+d*.051f,.096f,8,iron);
    m.gem(a,.084f,brass);
    m.rod(a,root+d*.831f,.032f,6,iron);
    for(int i=1;i<=16;i++){
        float f=i/16.f;
        V b=root+d*(.83f+2.32f*(1-cosf(1.571f*f)))-Y*(1.36f-1.296f*sinf(1.571f*f));
        m.rod(a,b,.055f,6,iron);
        m.line(a+Y*.051f,b+Y*.051f,.017f,brass);
        a=b;
    }
    for(int j=0;j<4;j++){
        V p=root+d*(1.01f+j*.724f);
        m.rod(p-Y*.089f,p+Y*.143f,.111f,8,brass);
        m.rod(p+Y*.121f,p+Y*(j==0?.93f:.497f),.094f,.001f,6,iron);
        m.gem(p+Y*.243f,.078f,brass);
    }
    m.hoop({end-Y*.073f,fromZ(side)},.137f,.033f,brass,16);
    m.gem(end+d*.257f,.103f,brass,8);
}
// A braided red cord drops from the bracket. On severing, the two ends
// separate at the sword's actual height and the upper tail lashes back.
inline void string(Mesh& m,const Game& g,float age,V knot){
    const auto& b=g.prayer;
    bool broken=!b.hanging();
    float loose=broken?S(0,20,age):0;
    float height=broken?b.contact.y:knot.y;
    float time=g.t();
    float ring=broken?expf(-.025f*age)*sinf(age*.148f):0;
    V tip=prayerAnchor+Y*blend(height,2.24f+.15f*ring,loose)+X*(.533f*ring+.088f*loose*sinf(time*1.89f));
    auto point=[&](float f){
        V p=mix(prayerAnchor+Y*(lintel-.14f),tip,f);
        p+=Z*(.195f*ring*sinf(f*PI));
        return p;
    };
    for(int j=0;j<38;j++){
        V a=point(j/38.f),c=point((j+1)/38.f);
        m.rod(a,c,.038f,.038f,7,red,false);
        for(float o:{0.f,PI}){
            float s=o+j*1.34f;
            m.line(a+polar(s,.035f),c+polar(s+1.34f,.035f),.008f,brass);
        }
    }
    for(int i=0;i<4;i++){
        float f=.03f+i*.042f;
        V center=point(f);
        m.gem(center,.069f,i==0?iron:brass,8);
    }
    if(!broken)return;
    V tail=mix(prayerAnchor+Y*height,knot+Y*.062f+Z*.16f,S(0,23,age));
    V a=knot;
    for(int i=1;i<=7;i++){
        float f=i/7.f;
        V c=mix(knot,tail,f)+X*(.19f*sinf(f*PI)*sin(age*.19f)*loose);
        m.rod(a,c,.038f,6,red);a=c;
    }
    for(int i=0;i<8;i++){
        V s=polar(i*2.39f,.033f);
        m.rod(tip+s*.38f,tip+s*1.93f-Y*(.046f+i*.012f),.011f,.002f,4,i%3?red:brass);
        m.rod(tail+s*.35f,tail+s*1.47f+Y*.076f,.012f,.002f,4,i%3?red:brass);
    }
}
inline T falling(const Game& g,float age){
    auto& b=g.prayer;
    float t=g.t()-DT*age;
    float u=sat(age/dropTicks),flop=S(dropTicks,39,age);
    float tilt=.033f*sinf(t*2.53f)*(1-u)+.228f*u+1.77f*flop+.132f*pulse(age,39,46,54);
    float angle=blend(.41f,b.fallDir.yaw(),u);
    M body=ry(angle)*rx(tilt)*ry(-angle+.154f*sinf(t*1.53f)+flop*.48f);
    // Support height comes from the rim, clapper, shoulder and crown.
    float s=sinf(tilt),c=cosf(tilt);
    float clearance=max({.458f*s-.019f*c,.095f*c,.29f*s-.483f*c,.139f*s-.642f*c});
    float y=blend(.342f,.022f+clearance,u*u);
    y+=.092f*pulse(age,dropTicks,19,24)+.036f*pulse(age,24,27,30)+.018f*pulse(age,30,32,34);
    V p=prayerAnchor+(body*Y).flat()*(-.643f*(1-u))+Y*y;
    p+=b.fallDir*(.14f*u+.216f*S(15,49,age));
    return {p,body};
}
inline void cast(Mesh& m,const Game& g,T t,float heat,float age){
    bool hanging=g.prayer.hanging();
    Paint glow(mix(rgb(0xffac31),rgb(0x6feaff),heat),Metal,
               hanging?1.32f+2.72f*heat:.14f+.74f*S(23,0,age));
    abbey::bell(m,t,lip,Paint(0xbc692c,Metal,hanging?.22f:.077f),32,true);
    for(float side:{-1.f,1.f}){
        m.hoop(t.at({.068f*side,.59f,0}),.073f,.018f,brass,14);
        m.hoop(t.chain({0,.593f,.068f*side},ry(PI*.5f)),.073f,.018f,brass,14);
    }
    m.hoop(t.chain({0,.033f,0},rx(PI*.5f)),.452f,.0095f,glow,36);
    m.hoop(t.chain({0,.395f,0},rx(PI*.5f)),.294f,.007f,glow,32);
    for(int i=0;i<8;i++){
        T face=t.turn(ry(i*PI*.25f));
        V p=face*V{0,.274f,.324f};
        for(float side:{1.f,-1.f}){
            V b=face*V{side*.066f,.274f,.317f};
            m.line(face*V{0,.157f,.355f},b,.012f,brass);
            m.line(face*V{0,.381f,.301f},b,.011f,brass);
        }
        m.gem(p,.032f,glow);
    }
    V knot=t*V{0,.643f,0};
    string(m,g,age,knot);
    m.gem(knot,.099f,red,8);
    m.rod(knot-Y*.019f,knot+Y*.019f,.103f,9,glow);
    // The pair of narrow votive ribbons follows the crown throughout the fall.
    for(float side:{-1.f,1.f}){
        V a=knot;
        V w=t.m.c*.041f;
        for(int i=1;i<=15;i++){
            float u=i/15.f,d=u*.78f;
            float f=g.t()*3.24f-u*6+side*.61f;
            V p=t*V{side*(.484f*S(0,.82f,u)+.079f*u+.035f*d*sinf(f)),
                      .637f-.612f*u*u+.058f*d*cosf(f),.196f*u+.096f*d*sinf(f)};
            p.y=max(.034f,p.y);
            V q=t.m*V{side*.036f*sinf(f),.019f*cosf(f),.059f*(1-.39f*u)};
            m.quad(a-w,a+w,p+q,p-q,i==12||i==14?brass:red);
            m.line(a-w,p-q,.006f,brass);
            a=p;w=q;
        }
    }
}
// Threads of blue draw up toward the hammer. When the prayer succeeds, the
// last gold pulse runs up the same path and breaks around the keeper.
inline void resonance(Mesh& m,const Game& g,const Atmos& a,float age,float heat){
    bool broke=g.prayer.interrupted();
    float power=broke?S(26,9,age):heat;
    if(power<=.001f)return;
    V eye=a.camera.eye.p;
    V start=prayerAnchor+Y*1.24f;
    actors::BellRig rig(g);
    V end=rig.hammer.p;
    V color=broke?sun:blue;
    V n=cross((end-start).unit(),Y).unit();
    for(int j=0;j<2;j++){
        V prev=start;
        for(int i=1;i<=56;i++){
            float f=i/56.f;
            float q=f*15-g.t()*6+j*PI;
            V p=mix(start,end,f)+(n*(.103f*sinf(q))+Y*(.721f+.107f*cosf(q)))*sinf(PI*f);
            float pulse=broke?S(.38f,0,fabsf(age/12-f)):sq(sinf(f*5-g.t()*3));
            float bright=power*(.16f+.79f*pulse)*(broke?2.36f:1);
            V c=color*bright;
            V width=cross((eye-p).unit(),(p-prev).unit())*(broke?.038f:.011f);
            m.ribbon(prev,p,p+width*4,prev+width*4,c*.29f,c*.29f,O,O);
            m.ribbon(prev,p,p-width,prev-width,c,c,O,O);
            if(i%7==j)m.halo(p,eye,.124f,c*.84f);
            prev=p;
        }
    }
    if(!broke)return;
    V chest=g.k.p+Y*2.08f;
    float burst=pulse(age,-1,8,25);
    for(int i=0;i<32;i++){
        V delta=look(i*2.39f,sinf(i*1.51f));
        V p=chest+delta*(.31f+age*.092f);
        V w=cross(eye-p,delta).unit()*.042f;
        m.radiate(p+w,p-w,p+delta*.749f,color*burst*1.6f,color*burst*1.6f,O);
    }
    m.lamp(chest+(g.h.p-g.k.p).unit(),sun*(burst*2.8f),3.12f);
    m.halo(chest,eye,2.45f,sun*(burst*.72f));
}
inline void draw(Mesh& m,const Game& g,const Atmos& a){
    auto& b=g.prayer;
    if(!b.armed)return;
    bool hanging=b.hanging();
    float age=hanging?0:float(g.clock-b.released);
    float heat=hanging&&g.canInterrupt()?.78f+.22f*sq(sinf(g.t()*5.28f)):0;
    V color=mix(sun,blue,heat);
    T body=falling(g,age);
    bracket(m);
    // Inlaid metal beneath the bell also catches its rim as it topples.
    T inlay={prayerAnchor+Y*.013f};
    m.taper(inlay,.009f,.781f,.779f,36,Paint(0x413b46,Slate));
    for(float r:{.613f,.694f,.775f})
        m.hoop(inlay.chain({0,.008f,0},rx(PI*.5f)),r,.0067f,brass,36,4);
    for(int i=0;i<16;++i){
        T rose=inlay.turn(ry(TAU*i/16));
        V center=rose*V{0,.011f,.696f};
        for(float side:{-1.f,1.f}){
            m.tri(center,rose*V{.088f*side,.011f,.559f},rose*V{0,.011f,.38f},brass*.72f);
            m.tri(center,rose*V{.028f*side,.011f,.737f},rose*V{0,.011f,.765f},brass);
        }
    }
    cast(m,g,body,heat,age);
    V eye=a.camera.eye.p;
    V p=prayerAnchor+Y*1.239f;
    float front=S(-.38f,.46f,(eye-p).len()-(eye-(g.h.p+Y)).len());
    if(hanging){
        m.lamp(body.p-Y*.12f,color*(.64f+.41f*heat),1.75f);
        m.lamp(p+Y*.27f,sun*.56f,1.34f);
        float sparkle=.681f+.32f*sinf(g.t()*6.17f);
        m.halo(p,eye,.34f,color*(sparkle*.47f*front));
        m.halo(body.p-Y*.088f,eye,.382f,color*(front*.34f));
        for(int i=0;i<13;i++){
            float u=fract(g.t()*.41f+i*.385f);
            V q=p+Y*(u*1.193f-.564f)+polar(i*2.42f+g.t(),.417f+.109f*sinf(u*6));
            m.halo(q,eye,.049f,color*(front*3*u*(1-u)));
            m.gem(q,.009f,Paint(color,Metal,2.1f*front));
        }
        if(g.canInterrupt()){
            m.rod(p-Y*.126f,p+Y*.118f,.052f,8,Paint(0x8beaff,Metal,2.59f));
            m.hoop({p,fromZ(eye-p)},.142f,.011f,Paint(0x8beaff,Metal,3.8f),18);
        }
    }else if(age<28){
        float flash=S(15,0,age);
        V flashColor=b.interrupted()?sun:V{1.f,.147f,.031f};
        m.lamp(b.contact,flashColor*(3*flash),1.96f);
        m.halo(b.contact,eye,1.04f,flashColor*(1.62f*flash*front));
        float strike=pulse(age,12,15,28);
        m.lamp(body.p+Y*.11f,sun*strike,1.75f);
        m.halo(prayerAnchor+Y*.05f,eye,.78f,sun*(strike*.73f));
    }
    if(g.phase==Phase::Duel)resonance(m,g,a,age,heat);
}
} // namespace prayer
