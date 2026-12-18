#pragma once
#include "body.hpp"
namespace actors {
const Paint cloak(0x116177,ActorCloth),collar(0xbb301d,ActorCloth),lining(0x76202a,ActorCloth),
            thread(0xdaa955,ActorCloth),mail(0x364856,ActorMetal),sole(0x201c24,ActorSkin);
inline float bladeAngle(const Hero& h,float frame){
    float side=h.combo?-1.f:1.f;
    float f=frame;
    if(f<0)return 1.07f;
    if(f<10)return blend(1.07f,1.37f*side,smooth(f/10));
    if(f<23)return blend(1.37f,-1.37f,smooth((f-10)/13.f))*side;
    return blend(-1.37f*side,1.07f,S(23.f,38.f,f));
}
struct Limb { V a,b,c; };
struct HeroRig {
    T root,hips,chest,head,blade;
    Limb legs[2],arms[2];
    float q,w,roll,death,attack,t,hit,reach;
    explicit HeroRig(const Game& g,float swing=-2){
        const auto& h=g.h;
        q=h.step;w=h.blend;t=g.t();
        if(swing==-2)swing=float(h.swing);
        float release=g.ending()?S(1.12f,2.44f,g.stageTime()):0;
        if(g.phase==Phase::Night&&g.age<90)swing=clamp((g.age-25)*.55f,0,38);
        float p=h.roll<0?0:h.roll/float(rollLength);
        roll=sinf(PI*p);float curl=smooth(sat(roll*1.28f));
        float angle=h.roll<0?0:TAU*S(.088f,.892f,p);
        death=g.phase==Phase::Death?S(.08f,1.22f,g.stageTime()):0;
        attack=S(0,9,swing)*S(38,23,swing);
        float cut=bladeAngle(h,swing),strength=pulse(swing,3,14,34);
        hit=S(0,25,float(h.hit));
        reach=0;
        if(g.phase==Phase::Choice)reach=S(.26f,.75f,g.stageTime());
        if(g.phase==Phase::Dawn)reach=1-release;
        if(g.phase==Phase::Night)reach=1-S(.008f,.512f,g.stageTime());
        float prayer=max(g.interaction/36.f,reach);
        float sway=.034f*w*cosf(q),breath=.011f*sinf(t*2.83f);
        float base=.948f+.049f*fabsf(cosf(q))*w+breath-.332f*curl-.619f*death-.124f*hit-.087f*prayer-.084f*strength;
        root={h.p,ry(h.facing)};
        M twist=rz(.37f*curl)*rx(angle)*rz(-.51f*curl);
        V rollCenter=V{sway,base+.113f*curl+.131f*roll*roll,-.093f*curl};
        V hipOffset=twist*V{0,-.235f*curl,-.092f*curl};
        hips=root.chain(rollCenter+hipOffset,twist*ry(-.146f*cosf(q)*w+.281f*attack*cut)*rx(-death*1.21f));
        float turn=.318f*w*cosf(q)+attack*(.482f*cut-.331f)-.172f*prayer;
        M lunge=ry(turn)*rx(.046f+.212f*w+.782f*curl+.332f*prayer+.313f*strength-.281f*hit)*rz(.04f*sinf(q)*w+.121f*attack*cut);
        chest=hips.turn(lunge);
        head=chest.chain({0,.763f,.046f},rx(-.166f*w-.06f+.429f*curl-.109f*prayer+.216f*hit)*ry(-turn*.69f)*rz(-.047f*w*sinf(q)));
        for(int index=0;index<2;index++){
            float s=index==0?-1.f:1.f;
            float f=q+(index?0:PI),lift=max(0.f,-sinf(f));
            // Heel forward, toe-off under the hips, knee follows a plane ahead of the stride.
            V a=hips*V{.123f*s,.015f,0};
            V foot=root*V{.139f*s,.099f+.256f*lift*w,.096f*s+cosf(f)*(.407f*w)+strength*(s*.148f+.018f)};
            if(h.roll<0)foot.y+=floorY(foot.z)-h.p.y;
            foot=mix(foot,hips*V{.177f*s,-.257f-.119f*s,-.373f},sat(curl+death));
            V knee=joint(a,foot,.464f,.449f,hips.m*V{.24f*s,0,1});
            legs[index]={a,knee,foot};
            V shoulder=chest*V{s*.274f,.438f,0};
            V hand=chest*V{s*.357f,-.076f+.063f*w,.152f-.258f*w*cosf(q)*s};
            if(s==1){
                float lift=pulse(swing,0,9,24);
                V aimed=root*V{.168f+.507f*sinf(cut),1.152f+.319f*lift-.11f*strength,.071f+.524f*cosf(cut)};
                hand=mix(hand,aimed,attack);
            }else{
                hand=mix(hand,chest*V{-.458f,.124f,-.31f},strength);
            }
            if(g.interaction>0)hand=mix(hand,chest*V{.131f*s,.429f,.61f},prayer);
            if(reach>0){
                float pull=g.phase==Phase::Dawn?pulse(g.stageTime(),.25f,1.04f,1.86f):0;
                V q=tower+Y*(1.321f-.145f*s-.419f*pull)-Z*.164f;
                hand=mix(hand,q,reach*(1-release));
            }
            hand=mix(hand,chest*V{.145f*s,.255f,.37f},sat(curl+death));
            V aim=hand-shoulder;
            if(aim.len2()>sq(.646f))hand=shoulder+aim.unit()*.646f;
            V elbow=joint(shoulder,hand,.328f,.326f,chest.m*V{.26f*s,-.37f,-1.f});
            arms[index]={shoulder,elbow,hand};
        }
        float lift=blend(-.374f+.05f*w*cosf(q),-.173f,attack)+.687f*pulse(swing,0,8,17)-.228f*pulse(swing,19,24,34);
        V direction=root.m*look(cut,lift);
        direction=mix(direction,chest.m*V{.09f,.16f,-1},sat(curl+death+reach*.67f)).unit();
        blade={arms[1].c,fromY(direction,root.m.c)};
    }
};
inline V bladePoint(T handle,float f,float x=0,float z=0){
    float w=blend(.056f,.032f,f)*S(1,.89f,f);
    float sweep=-.098f*f*f;
    return handle*V{x*w+sweep,.169f+1.23f*f,z*.028f*(1.f-.7f*f)};
}
// Subdivide the same blade used by the renderer. Find the shortest
// horizontal distance from the cord to each segment of the swept edge.
// Five poses per tick catch even a fast tip moving across the thin knot.
inline bool cutsCord(const Game& g,V& contact){
    for(int s=0;s<=5;++s){
        T handle=HeroRig(g,g.h.swing-1+s*.2f).blade;
        V a=bladePoint(handle,0);
        for(int i=1;i<=8;++i){
            V b=bladePoint(handle,i/8.f),d=b-a;
            float f=sat(dot((prayerAnchor-a).flat(),d)/max(.00001f,d.flat().len2()));
            V p=a+d*f;
            if(p.y>knotHeight&&p.y<3.65f&&(p-prayerAnchor).flat().len2()<=sq(.084f)){
                contact=p;return true;
            }
            a=b;
        }
    }
    return false;
}
inline void sword(Mesh& m,T handle){
    auto pt=[&](float x,float y,float z){return handle*V{x,y,z};};
    m.rod(pt(0,-.196f,0),pt(0,.134f,0),.031f,8,hides);
    for(int j=0;j<7;j++){
        float y=-.162f+j*.042f;
        m.rod(pt(0,y,0),pt(0,y+.012f,0),.035f,8,j%3?lacquer:gilt);
    }
    for(float side:{-1.f,1.f}){
        V a=pt(.172f*side,.128f,0),b=pt(.21f*side,.191f,0);
        m.rod(pt(0,.141f,0),a,.043f,.025f,7,gilt);
        m.rod(a,b,.027f,.009f,7,edge);
        m.gem(b,.021f,edge);
    }
    m.gem(pt(0,-.21f,0),.061f,gilt);
    m.gem(pt(0,.148f,0),.078f,gilt);
    m.gem(pt(0,.141f,-.063f),.031f,Paint(0x51d5e0,Magic,1.4f));
    auto blade=[&](float f,float x,float z){return bladePoint(handle,f,x,z);};
    for(int j=0;j<16;j++){
        float f=j/16.f,g=(j+1)/16.f;
        for(float face:{-1.f,1.f}){
            m.quad(blade(f,1,0),blade(g,1,0),blade(g,0,face),blade(f,0,face),steel.emit(.47f));
            m.quad(blade(f,-1,0),blade(g,-1,0),blade(g,0,face),blade(f,0,face),mail.emit(.46f));
        }
        m.line(blade(f,-1,0),blade(g,-1,0),.006f,Paint(0xc5eff5,Magic,2.14f));
        if(j<5)m.gem(blade(f,0,-1),.012f,gilt,4);
    }
    m.rod(pt(0,.171f,0),pt(0,.232f,0),.059f,.049f,7,gilt);
}
inline void boot(Mesh& m,const HeroRig& rig,int i){
    float s=i?1.f:-1.f;
    auto [hip,knee,foot]=rig.legs[i];
    m.rod(hip,knee,.119f,.079f,10,coal);
    m.rod(knee,foot,.094f,.069f,9,hides);
    T calf={foot,fromY(knee-foot,rig.hips.m.c)};
    float length=(knee-foot).len();
    m.ring(calf,.068f,.72f*length,.084f,.087f,.104f,.109f,10,lacquer);
    for(float v:{.07f,.22f,.73f,.781f}){
        float rad=v<.3f?.086f:.118f;
        cuff(m,foot,knee,v,.019f,rad,v==.73f||v==.07f?gilt:hides);
    }
    m.ball(calf.at({0,length,.044f}),{.098f,.109f,.081f},mail,9,5,false);
    m.gem(calf*V{0,length,.122f},.036f,gilt);
    m.line(calf*V{0,.081f,.087f},calf*V{0,.74f*length,.114f},.008f,steel);
    float gait=rig.q+(i?0:PI);
    T shoe={foot,rig.hips.m*ry(.083f*s)*rx(-.24f*sinf(gait)*rig.w)};
    m.ball(shoe.at({0,0,.057f}),{.093f,.091f,.173f},hides*.79f,9,5,false);
    m.ball(shoe.at({0,-.016f,.169f}),{.094f,.062f,.111f},lacquer,8,4,false);
    m.block(shoe.at({0,-.061f,.081f}),{.187f,.062f,.372f},.022f,sole,nullptr,true);
}
inline void plate(Mesh& m,T t,float w,float h,float z,Paint c){
    // Fluted shoulder plates, broad along the fore-aft direction.
    m.ring(t,-.46f*h,-.27f*h,w,z,w*1.012f,z*1.012f,12,c);
    m.ring(t,-.27f*h,.23f*h,w*1.012f,z*1.012f,w*.86f,z*.86f,12,c);
    m.ring(t,.23f*h,.52f*h,w*.86f,z*.86f,w*.61f,z*.58f,12,c);
    m.ring(t,.52f*h,.614f*h,w*.61f,z*.58f,.001f,.001f,12,c);
    m.ring(t,-.469f*h,-.376f*h,w*1.046f,z*1.046f,w*1.054f,z*1.054f,12,gilt);
    m.ring(t,-.37f*h,-.33f*h,w*1.038f,z*1.038f,w*1.036f,z*1.036f,12,steel);
    for(int j=0;j<6;j++){
        V u=yaw(j*PI/3);
        V a=t*(u*V{w,0,z}+Y*(-.222f*h)),b=t*(u*V{.648f*w,0,.578f*z}+Y*(.527f*h));
        m.line(a,b,w*.047f,steel*.85f);
        m.gem(a,w*.079f,gilt,5);
    }
}
inline void arm(Mesh& m,const HeroRig& rig,int i){
    auto [a,b,c]=rig.arms[i];
    float s=i?1.f:-1.f;
    m.rod(a,b,.114f,.081f,9,cloak);
    m.rod(b,c,.096f,.058f,9,hides);
    T bracer={b,fromY(c-b,rig.chest.m.c)};
    float d=(c-b).len();
    m.ring(bracer,.21f*d,.77f*d,.109f,.094f,.079f,.074f,9,lacquer);
    cuff(m,b,c,.2f,.029f,.113f,gilt);
    cuff(m,b,c,.76f,.018f,.086f,gilt);
    cuff(m,b,c,.83f,.012f,.077f,azure);
    T pauldron={a,fromY(a-b,rig.chest.m.c)};
    plate(m,pauldron.at({0,-.124f,0}),.131f,.149f,.141f,mail);
    plate(m,pauldron,.166f,.228f,.181f,lacquer);
    plate(m,pauldron.at({0,.078f,0}),.136f,.138f,.151f,mail);
    T hand={c,fromY(c-b,rig.chest.m.c)};
    if(i)hand=rig.blade;
    m.ball(hand,{.069f,.085f,.073f},hides*.86f,9,5,false);
    for(int j=0;j<4;j++){
        V p=hand*V{s*.029f,-.055f+.033f*j,.036f};
        m.rod(p,p+hand.m.a*.071f*(-s),.022f,5,hides);
        m.gem(hand*V{.056f*s,-.054f+.033f*j,-.036f},.023f,mail,5);
    }
}
inline void plume(Mesh& m,T base,float height,float width,float t,float phase){
    auto spine=[&](float f){
        return base*V{.016f*sinf(f*4)+.036f*sinf(t*3+phase)*f*f,
                      height*(f+.026f*sinf(t*2.7f+phase)*f*f),-.31f*height*f*f};
    };
    for(int j=0;j<16;j++){
        float a=j/16.f,b=(j+1)/16.f;
        V p=spine(a),q=spine(b);
        m.line(p,q,.006f,bone);
        for(int side:{-1,1}){
            float len=sinf(PI*b)*width*(j%5?.91f:.63f);
            V n=base.m.a*len*side;
            V u=mix(p,q,.14f)+base.m.b*len*1.4f+n;
            V v=q+base.m.b*len*1.46f+n*.8f;
            m.quad(p,q,v,u,side<0?Paint(0xc29969,ActorCloth):Paint(0xead8af,ActorCloth));
        }
    }
}
inline void mask(Mesh& m,const HeroRig& rig){
    T head=rig.head;
    // The undertaker's lacquered mask and a curved, bound travelling brim.
    m.ball(head,{.14f,.177f,.153f},coal,14,8);
    m.ring(head.at({0,0,.035f}),-.146f,.03f,.086f,.11f,.141f,.159f,14,lacquer);
    for(int side:{-1,1}){
        T eye=head.at({.065f*side,.003f,.167f}).turn(ry(.397f*side));
        m.ball(eye,{.052f,.041f,.029f},coal);
        m.hoop(eye.at({0,0,.023f}),.043f,.008f,gilt,12,5);
        m.ball(eye.at({0,0,.028f}),{.026f,.022f,.008f},Paint(0x84edee,Magic,2),8,4);
        V base=head*V{.116f*side,-.043f,.105f};
        V bridge=head*V{0,.026f,.186f};
        V tip=head*V{0,-.089f,.286f};
        V lower=head*V{0,-.129f,.16f};
        m.tri(base,tip,bridge,bone*.86f);m.tri(base,lower,tip,Paint(0xb3946e,ActorSkin));
        m.line(base,tip,.008f,gilt);m.line(bridge,tip,.009f,edge);
        m.rod(head*V{side*.134f,.019f,.072f},head*V{side*.141f,-.155f,.091f},.019f,.009f,6,gilt);
        m.hoop(head.at({side*.139f,-.124f,.016f}),.042f,.008f,gilt,10,5);
    }
    for(int j=-7;j<=7;j++){
        float a=PI+j*.17f;
        V off=polar(a,.133f);
        float len=.148f+.041f*sinf(j*3.1f);
        V u=head*(off+Y*.036f),v=head*(off*1.04f-Y*.087f);
        V w=head*(off*1.25f-Y*len-Z*.063f+X*(.021f*sinf(rig.t*4+j*.63f)));
        Paint c=Paint(0x39222b,ActorCloth)*(1.04f+.28f*cosf(j*2.7f));
        m.rod(u,v,.037f,.031f,5,c,false);m.rod(v,w,.035f,.002f,5,c,false);
    }
    T t=head.chain({0,.064f,0},rx(.086f)*rz(-.053f));
    auto brim=[&](float f,float r,float y){
        float z=cosf(f);
        float curl=.032f*cosf(f*2+.4f)-.019f*z+.017f*sinf(3*f);
        return t*V{r*sinf(f),y+curl*sq(r/.41f),r*z*.91f};
    };
    for(int j=0;j<36;j++){
        float a=j*TAU/36,b=(j+1)*TAU/36;
        m.quad(brim(a,.39f,.014f),brim(b,.39f,.014f),brim(b,.182f,.12f),brim(a,.182f,.12f),coal*.8f);
        m.quad(brim(a,.391f,-.004f),brim(b,.391f,-.004f),brim(b,.15f,.027f),brim(a,.15f,.027f),lining*.72f);
        m.quad(brim(a,.392f,-.005f),brim(b,.392f,-.005f),brim(b,.392f,.018f),brim(a,.392f,.018f),gilt);
        m.line(brim(a,.353f,.035f),brim(b,.353f,.035f),.005f,thread);
        if(j%3==0)m.gem(brim(a,.327f,.055f),.011f,gilt,5);
    }
    m.ring(t,.104f,.229f,.195f,.187f,.14f,.13f,16,coal);
    m.ring(t,.228f,.256f,.141f,.13f,.073f,.072f,16,coal);
    m.lid(t,.256f,.074f,.073f,16,coal);
    m.ring(t,.117f,.151f,.201f,.183f,.184f,.171f,16,collar);
    m.ring(t,.149f,.162f,.185f,.171f,.182f,.168f,16,gilt);
    T pin=t.at({-.164f,.122f,-.112f});
    m.gem(pin.p,.046f,gilt,8);
    m.gem(pin.p-Z*.024f,.024f,Paint(0x31a7a4,ActorMetal));
    for(int i=0;i<3;i++){
        float angle=.47f+i*.41f;
        plume(m,pin.turn(rz(angle)*rx(-.28f)),.361f-i*.044f,.054f-i*.007f,rig.t,i*.71f);
    }
}

inline void tails(Mesh& m,const HeroRig& rig){
    float t=rig.t,w=rig.w,q=rig.q;
    T hip=rig.hips;
    auto fold=[&](float a,float v,float panel,float bias){
        float x=sinf(a),z=cosf(a),back=sat(-z);
        float side=panel;
        float wind=sinf(1.82f*t+3.1f*a+1.6f*v)+.36f*sinf(t*5.2f-a+4.f*v);
        float crease=cosf(11*a+.6f*v+.16f*wind)+.4f*cosf(19*a+.5f*v);
        float pleat=.019f*crease*(.38f+v*.78f);
        float radius=.213f+v*(.154f+.078f*w+.018f*wind)+pleat+bias;
        float length=.59f-.181f*z+.057f*cosf(6*a)+.019f*sinf(31*a);
        length*=1-.194f*rig.roll-.07f*w;
        V p={radius*x,.035f-length*v,z*radius*.823f};
        float u=v*v;
        p.x+=u*(.038f*wind+.047f*sinf(1.6f*t)+.049f*side*back);
        p.z+=-.051f*u-.332f*w*u+.184f*x*w*v*cosf(q-.3f*v);
        p.y+=u*(.027f*wind+.014f*sinf(7*a+t*3));
        p.z-=.127f*rig.roll*u;
        return hip*p;
    };
    float levels[]={0,.25f,.46f,.68f,.84f,.87f,.915f,.951f,1};
    for(float side:{-1.f,1.f}){
        float start=.312f,stop=PI-.019f;
        auto at=[&](float u,float v,float bias=0){
            return fold(side*blend(start,stop,u),v,side,bias);
        };
        for(int i=0;i<32;i++){
            float a=i/32.f,b=(i+1)/32.f;
            for(int j=0;j<8;j++){
                float f=levels[j],g=levels[j+1];
                Paint color=j==4?azure*.72f:j==6?thread:j==7?ink:cloak;
                if(j<4)color=color*(.89f+.091f*cosf(2.17f*i));
                if(i==0||i==31)color=j==6?thread:ink;
                V A=at(a,f),B=at(b,f),C=at(b,g),D=at(a,g);
                m.quad(A,B,C,D,color);
                if(j==7)m.quad(D,C,at(b,g,-.012f),at(a,g,-.012f),lining);
                if(j==3&&i%4==0){
                    V p=at((a+b)*.5f,.791f,.007f);
                    m.tri(p,at(a,.841f,.004f),at(b,.841f,.004f),thread);
                }
                if(i==31||i==0)m.line(at(i?a:b,f,.003f),at(i?a:b,g,.003f),.004f,gilt);
                if(i%8==4&&j<4)m.line(A,D,.004f,azure*.87f);
            }
        }
        // Split scarlet lining just inside the tails.
        for(int i=0;i<12;i++){
            float a=i/12.f,b=(i+1)/12.f;
            m.quad(at(a,.46f,-.044f),at(b,.46f,-.044f),at(b,.963f,-.048f),at(a,.963f,-.048f),lining*.72f);
        }
    }
}
inline void heraldry(Mesh& m,T t,float k){
    auto pt=[&](float x,float y,float z){return t*(V{x,y,z}*k);};
    Paint crown=Paint(0xf8cb75,ActorMetal,.164f);
    m.hoop(t,k*.746f,k*.051f,gilt,32,5);
    m.hoop(t,k*.603f,k*.015f,crown,28,4);
    for(int j=0;j<24;j++){
        float f=j*TAU/24;
        V x={sinf(f),cosf(f),0},y={cosf(f),-sinf(f),0};
        auto q=[&](float r,float d){return t*((x*r+y*d)*k);};
        float d=j%3?.821f:1.027f;
        m.tri(q(.68f,.043f),q(.68f,-.043f),q(d,0),crown);
        if(j%3==0)m.gem(q(d,0),.044f*k,crown,4);
    }
    m.line(pt(0,-1.082f,-.031f),pt(0,.964f,-.031f),k*.041f,crown);
    m.line(pt(-.435f,-.24f,0),pt(.435f,-.24f,0),k*.041f,crown);
    for(int s:{-1,1}){
        m.line(pt(.446f*s,-.262f,0),pt(0,.424f,0),k*.03f,crown);
        m.line(pt(.236f*s,-.263f,0),pt(0,-.418f,0),k*.024f,crown);
    }
    m.gem(pt(0,.047f,-.044f),k*.127f,Paint(0x82ddd9,ActorMetal,.26f),8);
}
inline void tunic(Mesh& m,const HeroRig& r){
    T a=r.chest;
    m.ring(a,-.009f,.186f,.199f,.15f,.198f,.141f,14,ink);
    m.ring(a,.184f,.462f,.198f,.142f,.296f,.184f,14,mail);
    m.ring(a,.462f,.549f,.296f,.184f,.172f,.151f,14,lacquer);
    m.ring(a,.536f,.649f,.152f,.149f,.125f,.121f,14,ox);
    for(int s:{-1,1}){
        T side=a.at({s*.113f,.321f,.103f});
        m.ball(side,{.124f,.178f,.092f},lacquer,10,5,false);
        for(int j=0;j<5;j++){
            float y=.15f+j*.059f;
            V p=a*V{s*.061f,y,.194f},q=a*V{s*(.182f+y*.181f),y+.029f,.117f};
            m.line(p,q,.021f,mail);
            m.gem(q,.018f,gilt);
        }
    }
    // A yoke over the cuirass hangs as a separate layer behind the gorget.
    auto panel=[&](float u,float v){
        float w=blend(.319f,.186f,v);
        float x=u*w;
        float y=.486f-.435f*v+.094f*v*fabsf(u);
        float z=-.158f-.039f*sinf(v*PI)-.029f*(1-u*u)+.014f*sinf(9*u+v);
        z-=v*v*.029f*sinf(r.t*3.54f+u*5);
        return a*V{x,y,z};
    };
    for(int i=0;i<22;i++){
        float x=i/11.f-1,y=(i+1)/11.f-1;
        for(int j=0;j<9;j++){
            float v=j/9.f,w=(j+1)/9.f;
            V q=panel(x,v),r0=panel(y,v),s=panel(y,w),u=panel(x,w);
            m.quad(q,r0,s,u,(i==0||i==21?ink:cloak)*(1.f+.074f*sinf(i+v)));
            if(j==8)m.line(u,s,.009f,gilt);
            if(i==1||i==21)m.line(q,u,.006f,thread);
        }
    }
    heraldry(m,a.at({0,.294f,-.243f}),.151f);
    heraldry(m,a.at({0,.342f,.217f}).turn(ry(PI)),.122f);
    T belt=r.hips.chain({0,.026f,0},rz(-.084f));
    m.ring(belt,-.052f,.041f,.234f,.191f,.237f,.179f,18,hides);
    for(float y:{-.048f,.031f})m.ring(belt,y,y+.009f,.241f,.194f,.241f,.194f,18,gilt);
    for(int i=0;i<14;i++){
        V p=belt*(yaw(i*TAU/14)*V{.238f,0,.191f});
        m.gem(p,.016f,gilt,6);
    }
    T bag=belt.chain({-.213f,-.064f,-.046f},rx(.137f+r.w*.152f*sinf(r.q))*ry(1.21f));
    m.block(bag,{.152f,.148f,.108f},.036f,hides,nullptr,true);
    m.block(bag.at({0,.024f,-.052f}),{.146f,.081f,.032f},.012f,hides*1.41f,nullptr,true);
    m.gem(bag*V{0,.019f,-.07f},.015f,gilt);
    T charm=belt.chain({.196f,-.048f,-.133f},rz(.17f*sinf(r.t*4)+r.w*.37f*cosf(r.q)));
    m.hoop(charm,.039f,.007f,gilt,10,4);
    m.taper(charm.at({0,-.139f,0}),.106f,.064f,.021f,8,gilt);
    m.gem(charm*V{0,-.136f,0},.016f,edge);
}
inline void scarf(Mesh& m,const HeroRig& r){
    T a=r.chest;
    for(int i=0;i<4;i++){
        float y=.471f+i*.041f,w=.274f-i*.031f,d=.208f-i*.016f;
        T t=a.chain({0,y,0},rz((i%2?.13f:-.09f)+.03f*sinf(r.t*3.2f+i)));
        m.ring(t,-.024f,.046f,w,d,w-.015f,d-.014f,24,collar*(.84f+.044f*i),true);
        m.ring(t,.043f,.061f,w-.014f,d-.014f,w-.022f,d-.021f,24,lining);
    }
    V knot=a*V{-.166f,.533f,-.117f};
    m.ball({knot,a.m},{.082f,.094f,.079f},collar);
    for(int j=0;j<2;j++){
        auto ribbon=[&](float f,float side){
            float tail=j?.739f:1.034f;
            float u=f*tail;
            float wave=.155f*sinf(6*u-3*r.t)+.067f*sinf(12*u-5*r.t);
            float x=-.17f-u*(.477f+.161f*j)+u*wave;
            float y=.536f-u*(.686f-.392f*r.w-.132f*r.attack)+.114f*u*sinf(8*u-4*r.t+j);
            float z=-.155f-u*(.218f+.88f*r.w+.294f*r.roll+.147f*j)-.111f*u*cosf(4*u-2.2f*r.t);
            float twist=f*(.962f*sinf(7*u-2*r.t)+.34f*j);
            float half=(.052f-.011f*j)*(1.f-.21f*f);
            return a*V{x+side*half*cosf(twist),y+side*half*(-1.12f+.2f*sinf(5*f)),z+half*side*sinf(twist)};
        };
        for(int i=0;i<24;i++){
            float f=i/24.f,e=(i+1)/24.f;
            m.quad(ribbon(f,-1),ribbon(f,1),ribbon(e,1),ribbon(e,-1),
                   i==21||i==23?thread:Paint(j?0xb9291f:0xe24528,ActorCloth));
            m.line(ribbon(f,1),ribbon(e,1),.003f,thread);
        }
    }
}
inline void flourishes(Mesh& m,const Game& g,const HeroRig& rig){
    auto& h=g.h;
    if(h.swing>=10&&h.swing<=30){
        // Sample the identical articulated weapon poses used by the hit test.
        float first=max(10,h.swing-7),last=min(23,h.swing);
        float fade=S(30,22,float(h.swing));
        auto at=[&](float f,float length){return HeroRig(g,f).blade*V{-.078f*length,length,.009f};};
        for(float f=first;f<last;f++){
            float start=1.389f-.118f*fade*S(first-1,last,f),tip=1.394f;
            V a=at(f,start),b=at(f,tip),c=at(f+1,tip),d=at(f+1,start);
            float w=blend(.22f,1,S(first-1,last,f));
            Paint tint(0xffdf8d,Magic,3.f*w);
            m.quad(a,b,c,d,tint*.55f,tint,tint,tint*.55f);
            m.line(at(f,.954f),at(f+1,.954f),.011f*w*fade,Paint(0x8de2ef,Magic,3));
        }
        m.lamp(rig.blade*V{0,.88f,0},V{.83f,.64f,.27f}*fade,1.67f);
    }
    if(h.roll>=1&&h.roll<=24){
        float f=h.roll/24.f;
        m.lamp(rig.hips.p+Y*.23f,V{.06f,.64f,.79f}*sinf(PI*f),2.6f);
    }
}
inline void successor(Mesh& m,const Game& g,const HeroRig& rig);
inline void player(Mesh& m,const Game& g){
    HeroRig rig(g);
    for(int i=0;i<2;i++){boot(m,rig,i);arm(m,rig,i);}
    tails(m,rig);tunic(m,rig);scarf(m,rig);
    if(g.phase==Phase::Dawn&&g.age>=301)successor(m,g,rig);
    else mask(m,rig);
    if(rig.reach<.17f&&(g.phase!=Phase::Dawn||g.linger))sword(m,rig.blade);
    flourishes(m,g,rig);
}
} // namespace actors
