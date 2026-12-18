#pragma once
#include "pilgrim.hpp"
namespace actors {
const Paint bronze(0xa36735,ActorMetal),darkBrass(0x71412c,ActorMetal),patina(0x425554,ActorMetal),
            black(0x26202e,ActorMetal),scarlet(0x882431,ActorCloth),ember(0xff511c,Magic,4.6f),surge(0x5bdaff,Magic,5.3f);
struct Bearing {
    float bend=0,turn=0,lean=0,drop=0,crown=0,step=0,assist=0;
    V clapper;
    Bearing toward(Bearing b,float f)const{
        return {blend(bend,b.bend,f),blend(turn,b.turn,f),blend(lean,b.lean,f),
           blend(drop,b.drop,f),blend(crown,b.crown,f),blend(step,b.step,f),
           blend(assist,b.assist,f),mix(clapper,b.clapper,f)};
    }
};
inline Bearing swingPose(float f){
    float angle=blend(-1.86f,1.95f,smooth(f));
    V p=polar(angle,3.012f-.09f*f)+Y*(1.105f+.643f*S(.55f,0,f)+.177f*S(.6f,1,f));
    return {.13f+.137f*sinf(PI*f),angle+.447f,-.163f*cosf(f*PI),.076f+.091f*sinf(PI*f),
          -.13f,.181f+.346f*sinf(PI*f),0.f,p};
}
struct BellRig {
    T base,hips,chest,head,hammer;
    Limb legs[2],arms[2];
    float q,w,t,fall,frenzy,rise,recoil,hurt,heat,charge,recovery;
    V shaft;
    Paint vest=scarlet,plates=bronze,fire=ember;
    explicit BellRig(const Game& g){
        const auto& k=g.k;
        t=g.t();q=k.step;w=k.blend;
        float age=g.stageTime(),f=k.phase(),a=float(k.age);
        fall=g.phase==Phase::Silence?S(.07f,2.4f,age):0;
        rise=g.phase==Phase::Crossing?0:g.phase==Phase::Oath?S(1.77f,3.24f,age):1;
        frenzy=!k.fierce?0:k.action==Action::Frenzy?S(.44f,.67f,f):1;
        hurt=k.hit/13.f;recoil=k.bounce/10.f;
        heat=k.action==Action::Draw?S(.08f,.86f,f):k.action==Action::Sweep?1:
              k.action==Action::Rest&&k.previous==Action::Sweep?S(24,0,a):0;
        charge=k.action==Action::Raise?S(.06f,.64f,f):k.action==Action::Slam?1:
               k.action==Action::Rest&&k.previous==Action::Slam?S(k.echo?61.f:24.f,0,a):0;
        recovery=k.action==Action::Rest?S(0,12,a)*S(1,.76f,f):0;
        vest=Paint(mix(rgb(0x6a1725),rgb(0xb72d20),frenzy),ActorCloth);
        plates=bronze.emit(.37f*hurt);
        fire=Paint(mix(rgb(0xff5124),rgb(0x5fdfff),charge),Magic,3.f+3.1f*heat+2.7f*charge);
        float walk=.306f*w*cosf(q),breath=sinf(t*2.15f)*.037f;
        Bearing rest={.13f+breath,-.11f+.47f*walk,.037f*w*sinf(q),-.059f*w*fabsf(cosf(q)),
            .03f,-.11f,0,{-2.15f,.67f+breath+fabsf(walk)*.391f,1.108f+walk}};
        Bearing kneel={.59f,-.24f,.07f,.716f,.344f,.38f,0,{-1.34f,.452f,1.276f}};
        Bearing high={-.35f,-.23f,-.187f,.039f,-.14f,.153f,1,{-1.117f,4.312f,-.658f}};
        Bearing impact={.718f,.13f,.035f,.655f,.047f,.375f,1,{0,.442f,k.groundReach()}};
        // Reconstruct the pose at the exact interrupted animation frame.
        // Reel away from it instead of completing the slam or snapping to idle.
        auto lifting=[&](float f){
            Bearing b=rest.toward(high,S(0,.72f,f));
            b.clapper.x-=.981f*sinf(PI*S(0,.72f,f));
            b.bend+=.046f*sinf(PI*f);return b;
        };
        auto falling=[&](float a){
            float j=S(0,slamContact+.24f,a);
            Bearing b=high.toward(impact,j);
            b.clapper.z+=2.06f*sinf(j*PI);
            b.clapper.y+=.74f*sinf(j*PI);
            b.bend+=.086f*pulse(a,13,16,27);return b;
        };
        Bearing b=rest;
        if(k.action==Action::Draw){
            float j=S(0,.81f,f);
            b=rest.toward(swingPose(0),j);
            b.clapper.z+=.281f*sinf(PI*j);
            b.clapper.y+=.124f*sinf(PI*j);
        }else if(k.action==Action::Sweep)b=swingPose(f);
        else if(k.action==Action::Raise)b=lifting(f);
        else if(k.action==Action::Slam)b=falling(a);
        else if(k.action==Action::Reel){
            auto& bell=g.prayer;
            Bearing broken=bell.atAction==Action::Raise?
                lifting(float(bell.atAge)/liftLength):falling(bell.atAge);
            Bearing arch={-.573f,-.574f,.245f,.134f,-.351f,.43f,.12f,{-2.273f,3.376f,.715f}};
            Bearing shaken={.664f,-.35f,-.264f,.712f,.447f,.34f,0,{-1.814f,.444f,1.506f}};
            b=broken.toward(arch,S(0,.16f,f)).toward(shaken,S(.16f,.41f,f)).toward(rest,S(.65f,1,f));
            b.crown+=.127f*pulse(f,.1f,.57f,.87f)*sinf(a*.63f);
        }else if(k.action==Action::Rest){
            if(k.previous==Action::Slam)b=impact.toward(rest,S(.55f,1,f));
            else{
                Bearing droop={.508f,.574f,.215f,.311f,.263f,.232f,0,{1.71f,.413f,1.756f}};
                float e=S(0,.44f,f);
                b=swingPose(1).toward(droop,e).toward(rest,S(.49f,1,f));
                b.clapper.z+=.79f*sinf(PI*S(.49f,1,f));
            }
        }else if(k.action==Action::Shift){
            Bearing sidestep={-.166f,-.53f,.218f,.322f,.342f,.33f,0,{-1.85f,1.39f,1.42f}};
            b=rest.toward(sidestep,sinf(PI*f));
        }else if(k.action==Action::Frenzy){
            Bearing arch={-.492f,-.32f,.11f,.068f,-.35f,.2f,0,{-2.733f,2.042f,.08f}};
            b=rest.toward(kneel,S(0,.37f,f)).toward(arch,S(.34f,.58f,f)).toward(rest,S(.71f,1,f));
        }
        b=kneel.toward(b,rise).toward(kneel,sat(fall*1.94f));
        float slump=S(.52f,1,fall);
        b.bend+=slump*.38f;b.drop+=.422f*slump;
        b.bend-=.228f*hurt+.122f*recoil;
        b.turn+=.122f*hurt;
        base={k.p,ry(k.facing)};
        hips=base.chain({.042f*w*cosf(q),1.295f-b.drop,.168f*b.step},ry(.264f*b.turn-.12f*walk));
        chest=hips.turn(ry(.736f*b.turn)*rx(b.bend)*rz(b.lean));
        head=chest.chain({0,.925f+.026f*sinf(t*2.17f),.081f},ry(-.71f*b.turn)*rx(b.crown-.083f)*rz(-.49f*b.lean));
        for(int i=0;i<2;i++){
            float s=i?1.f:-1.f;
            float a=q+(i?0:PI);
            V start=hips*V{.243f*s,0,0};
            V foot=base*V{.35f*s,.159f+.28f*w*max(0.f,-sinf(a)),.52f*w*cosf(a)+s*(.184f+b.step)};
            V knee=joint(start,foot,.668f,.629f,base.m*V{s*.37f,0,1});
            knee=mix(knee,base*V{-.29f,.19f,.43f},i?0.f:S(.28f,.61f,b.drop));
            legs[i]={start,knee,foot};
        }
        V tip=base*b.clapper;
        V socket=chest*V{-.556f,.668f,.02f};
        V grip=tip+(socket-tip).unit()*1.71f;
        grip+=base.m*(V{0,-.093f,.091f}*(1.f-heat));
        if((grip-socket).len()>1.208f)grip=socket+(grip-socket).unit()*1.208f;
        shaft=(tip-grip).unit();
        V elbow=joint(socket,grip,.627f,.594f,chest.m*V{-.46f,-.59f,-.88f});
        arms[0]={socket,elbow,grip};
        hammer={tip,fromY(shaft,base.m.c)};
        V shoulder=chest*V{.551f,.669f,0};
        V freeHand=chest*V{.711f+.241f*heat,-.224f+.392f*heat,.394f+.28f*walk-.56f*heat};
        freeHand=mix(freeHand,grip-shaft*.341f,b.assist);
        if(k.action==Action::Frenzy)freeHand=mix(freeHand,base*V{1.45f,2.45f,.13f},pulse(f,.4f,.63f,.93f));
        if((freeHand-shoulder).len()>1.208f)freeHand=shoulder+(freeHand-shoulder).unit()*1.208f;
        V armJoint=joint(shoulder,freeHand,.626f,.598f,chest.m*V{.67f,-.44f,-.86f});
        arms[1]={shoulder,armJoint,freeHand};
    }
};
inline void greatHammer(Mesh& m,const BellRig& r){
    T a=r.hammer;
    float grip=(a.p-r.arms[0].c).len();
    auto cyl=[&](float y,float h,float r0,float r1,Paint c,int n=10){
        m.taper(a.at({0,y,0}),h,r0,r1,n,c);
    };
    float length=grip+.739f;
    cyl(-length,length-.15f,.071f,.098f,Paint(0x592c24,ActorSkin));
    for(int j=0;j<12;j++){
        float y=-length+.188f*j;
        if(y>-.291f)break;
        cyl(y,.034f,.101f,.096f,j%4==0?gilt:black);
    }
    m.gem(a*V{0,-length,0},.133f,gilt,8);
    cyl(-.65f,.37f,.112f,.261f,black);
    cyl(-.46f,.079f,.313f,.337f,gilt);
    cyl(-.381f,.56f,.379f,.439f,patina,12);
    cyl(-.352f,.072f,.413f,.427f,r.plates,12);
    cyl(.087f,.124f,.453f,.452f,gilt,12);
    cyl(.212f,.069f,.39f,.39f,black,12);
    cyl(.281f,.11f,.338f,.272f,r.fire,12);
    cyl(.391f,.064f,.265f,.209f,gilt,12);
    for(int j=0;j<12;j++){
        float angle=j*TAU/12;
        T side=a.turn(ry(angle));
        V p=side*V{0,-.34f,.384f},q=side*V{0,.138f,.433f};
        m.rod(p,q,.064f,.048f,5,r.plates);
        m.gem(side*V{0,.131f,.468f},.037f,edge);
        if(j%2)m.rod(p,p+a.m.b*(-.219f)+side.m.c*.074f,.082f,.003f,5,black);
        T slot=side.turn(ry(PI/12)).chain({0,-.078f,.393f},rx(.114f));
        m.box(slot.turn(rz(PI*.25f)),{.114f,.114f,.021f},r.fire);
    }
    float power=max(r.heat,r.charge);
    m.lamp(a.p+a.m.b*.19f,r.fire.c*(.62f+power*4.22f),2.02f+power*2.15f);
}
inline void bellCrown(Mesh& m,const BellRig& r){
    T b=r.head;
    // The mask is a casting broken into twelve panels. A flame shines through the joints.
    float split=.008f+.018f*r.frenzy+.029f*r.heat+.017f*r.charge+.084f*r.fall;
    struct Level{float y,w;};
    Level shape[]={{0,.675f},{.047f,.682f},{.099f,.651f},{.133f,.591f},{.308f,.503f},
       {.531f,.449f},{.633f,.444f},{.714f,.389f},{.779f,.296f},{.801f,.126f}};
    m.taper(b.at({0,.064f,0}),.594f,.48f,.381f,16,r.fire.emit(1.11f));
    m.taper(b.at({0,.659f,0}),.152f,.381f,.107f,16,black);
    for(int j=0;j<24;j++){
        float a=(j-.5f)*TAU/24,f=a+TAU/24;
        float cut=(j%3==0?1.f:.126f)*split;
        float next=((j+1)%3==0?1.f:.126f)*split;
        auto at=[&](int i,float radians){
            float wave=.021f*sinf(i*8.15f+radians*21.18f);
            float drop=i<2&&j%5==1?-.039f:0;
            return b*(polar(radians+wave,shape[i].w+split*.319f)+Y*(shape[i].y+drop));
        };
        for(int i=0;i<9;i++){
            if(j==0&&i==3)continue;
            Paint material=i==0||i==2||i==5||i==7?gilt:r.plates;
            if(i==5)material=patina;
            if(i==1||i==6)material=darkBrass;
            m.quad(at(i,a+cut),at(i,f-next),at(i+1,f-next),at(i+1,a+cut),material*(.947f+.092f*cosf(j*7.7f)));
        }
        if(j%3==1){
            T stamp=b.turn(ry(j*TAU/24)).chain({0,.424f,.484f+split*.32f},rx(-.227f));
            m.box(stamp.turn(rz(PI*.25f)),{.117f,.117f,.028f},gilt);
            m.gem(stamp*V{0,0,.026f},.037f,black,5);
        }
    }
    // Deep open visor with a suspended iris rather than a painted dot.
    T eye=b.chain({0,.248f,.523f+split*.3f},rx(-.236f));
    m.ball(eye,{.282f,.123f,.113f},black,16,6,false);
    m.ball(eye.at({0,0,.051f}),{.236f,.076f,.096f},r.fire,16,6);
    m.ball(eye.at({0,0,.126f}),{.058f,.102f,.031f},black,8,5);
    m.ball(eye.at({0,0,.147f}),{.031f,.073f,.024f},Paint(0xffdfa1,Magic,6.f),8,5);
    for(int s:{-1,1}){
        V p=eye*V{.057f*s,.114f,.089f};
        m.rod(p,eye*V{.344f*s,.018f,-.033f},.052f,.009f,5,gilt);
        m.rod(b*V{.276f*s,.068f,.621f},b*V{.27f*s,-.231f,.44f},.072f,.004f,5,r.plates);
    }
    m.rod(b*V{0,.789f,0},b*V{0,.883f,0},.139f,9,gilt);
    m.hoop(b.at({0,.944f,0}),.121f,.044f,r.plates,14,5);
    T halo=b.chain({0,.403f,-.436f},rz(.063f*sinf(r.t*1.172f)+r.frenzy*r.t*.167f));
    float size=.841f+.087f*r.frenzy+.063f*r.heat;
    for(int i=0;i<12;i++){
        float a=TAU*i/12;
        T ring=halo.turn(rz(a));
        float len=.2618f-.019f*r.frenzy;
        m.hoop(ring,size,.031f,gilt,4,5,-len,len);
        m.hoop(ring,size+.067f,.011f,r.fire.emit(.247f+1.251f*r.frenzy),4,4,-len,len);
        float spike=.193f+.111f*(i%3==0)+.079f*r.heat;
        V p=ring*V{0,size-.019f,0},top=ring*V{0,size+spike,0};
        m.rod(p,top,.061f,.001f,6,gilt);
        m.gem(p,.064f,r.plates);m.gem(p+ring.m.c*.035f,.032f,r.fire);
        if(r.frenzy>0){
            T shard=ring.turn(rz(.218f));
            V p=shard*V{0,size+.18f+.061f*sinf(r.t*3+i),0};
            m.rod(p,p+shard.m.b*.12f,.039f,.001f,4,r.fire);
        }
    }
    m.lamp(b*V{0,.189f,.739f},r.fire.c*(1.05f+r.heat+r.charge),2.68f);
}
inline void stole(Mesh& m,const BellRig& r){
    T t=r.chest;
    m.ring(t,-.074f,.373f,.338f,.269f,.429f,.299f,16,black);
    m.ring(t,.37f,.733f,.431f,.308f,.567f,.387f,16,patina);
    m.ring(t,.724f,.917f,.568f,.392f,.336f,.311f,16,black);
    for(int j=0;j<4;j++){
        float y=.051f+.098f*j;
        float k=.37f+.022f*j;
        m.ring(t,y,y+.079f,k,k*.771f,k+.011f,k*.771f+.004f,14,j%2?darkBrass:r.plates);
    }
    m.ring(t,-.061f,.056f,.386f,.318f,.391f,.311f,16,gilt);
    for(int s:{-1,1}){
        auto strip=[&](float u,float v){
            float f=sat(v*1.75f),g=sat((v-.43f)*1.75f);
            return t*V{s*(.351f-f*.133f+u*.094f+.043f*g*sinf(r.t*2+u)),
                       .872f-v*1.61f+.049f*u*u,
                       .326f+.058f*f+.097f*g+.038f*g*sinf(r.t*3+v*5)};
        };
        for(int j=0;j<16;j++){
            float a=j/16.f,b=(j+1)/16.f;
            m.quad(strip(-1,a),strip(1,a),strip(1,b),strip(-1,b),j%7==0?thread:r.vest);
            for(int i:{-1,1})m.line(strip(i,a),strip(i,b),.008f,thread);
        }
        for(int l=0;l<2;l++){
            V a=t*V{.487f*s,.684f,.26f};
            for(int i=0;i<8;i++){
                float f=(i+1)/8.f;
                V q=t*V{s*.487f*(1.f-f),.684f-(.261f+l*.129f)*sinf(f*1.57f),.291f+.143f*sinf(f*1.57f)};
                m.rod(a,q,.016f,5,gilt);
                if(i%2==0)m.gem(q,.032f,r.plates);
                a=q;
            }
        }
    }
    T sign=t.at({0,.326f,.447f}).turn(ry(PI));
    m.hoop(sign,.157f,.023f,gilt,18,5);
    m.gem(sign.p,.118f,r.fire.emit(.71f+2.13f*r.recovery),8);
    for(int s:{-1,1}){
        m.line(sign*V{0,.159f,0},sign*V{s*.081f,0,-.114f},.014f,gilt);
        m.line(sign*V{s*.081f,0,-.114f},sign*V{0,-.159f,0},.014f,gilt);
    }
    // Heavy pleats and a wind-caught outer chasuble.
    auto hem=[&](float u,float f){
        float a=.161f+u*(TAU-.322f);
        float flap=.099f*sinf(a*10)+.079f*sinf(15*a+r.t*1.63f);
        float wave=.096f*sinf(3*a+2.54f*r.t-f*9.1f);
        float rad=.357f+(.339f+flap)*f+.042f*cosf(13*a);
        float len=1.026f+flap-.131f*cosf(a);
        float x=rad*sinf(a)+f*f*wave;
        float z=rad*.814f*cosf(a)-f*f*(.208f+r.w*.171f+.214f*r.frenzy);
        V p=r.hips*V{x,.021f-len*f,z};
        p.y=max(.034f,p.y);
        return p;
    };
    for(int j=0;j<36;j++){
        float a=j/36.f,b=(j+1)/36.f;
        for(int i=0;i<7;i++){
            float f=i/7.f,g=(i+1)/7.f;
            V p=hem(a,f),q=hem(b,f),x=hem(b,g),y=hem(a,g);
            m.quad(p,q,x,y,(j==0||j==35?lining:r.vest)*(.8f+.218f*cosf(j*2.41f)));
            if(i==5||i==6)m.line(x,y,.012f,thread);
            if(j%6==0||j==35)m.line(p,y,.009f,gilt);
        }
    }
}
inline void limbs(Mesh& m,const BellRig& r){
    for(int i=0;i<2;i++){
        float s=i?1.f:-1.f;
        auto [a,b,c]=r.legs[i];
        m.rod(a,b,.203f,.157f,9,coal);
        m.rod(b,c,.181f,.129f,9,black);
        cuff(m,b,c,.23f,.235f,.197f,r.plates);
        m.ball({b+r.base.m.c*.09f,r.base.m},{.175f,.202f,.139f},patina);
        T boot={c,r.base.m*ry(.132f*s)};
        m.block(boot.at({0,-.043f,.132f}),{.327f,.212f,.512f},.081f,black,nullptr,true);
        m.ball(boot.at({0,.024f,.19f}),{.177f,.109f,.246f},r.plates,9,5,false);
        for(int j=0;j<3;j++){
            V p=boot*V{-.11f+j*.106f,.024f,.329f};
            m.rod(p,p+r.base.m.c*.136f-Y*.106f,.052f,.008f,5,gilt);
        }
        auto [shoulder,elbow,hand]=r.arms[i];
        m.rod(shoulder,elbow,.187f,.154f,9,r.vest);
        m.rod(elbow,hand,.151f,.097f,9,black);
        T vambrace={hand,fromY(elbow-hand,r.chest.m.c)};
        float length=(elbow-hand).len();
        m.ring(vambrace,.113f,length*.78f,.139f,.134f,.173f,.18f,9,r.plates);
        m.taper(vambrace.at({0,length*.75f,0}),.071f,.197f,.213f,9,gilt);
        m.taper(vambrace.at({0,.104f,0}),.051f,.153f,.159f,9,gilt);
        m.ball({hand,vambrace.m},{.141f,.162f,.144f},black,9,5,false);
        for(int j=0;j<4;j++){
            V p=vambrace*V{.085f*s,-.052f,(j-1.5f)*.054f};
            V q=p-vambrace.m.b*.143f-vambrace.m.a*.074f*s;
            m.rod(p,q,.038f,.031f,5,r.plates);
            m.rod(q,q-vambrace.m.a*.073f*s,.029f,.006f,5,gilt);
        }
        T pauldron={shoulder,fromY(shoulder-elbow,r.chest.m.c)};
        plate(m,pauldron.at({0,-.194f,0}),.261f,.227f,.281f,r.plates);
        plate(m,pauldron.at({0,-.062f,0}),.326f,.298f,.352f,black);
        plate(m,pauldron.at({0,.096f,0}),.291f,.306f,.321f,patina);
        for(int j=0;j<4;j++){
            float f=j/3.f;
            V p=pauldron*V{(.048f+.165f*f)*s,.191f-.131f*f,-.138f+.28f*f};
            V q=p+pauldron.m*V{(.074f+.174f*f)*s,.419f-.193f*f,.071f};
            m.rod(p,q,.086f,.001f,6,gilt);
        }
    }
}
inline void successor(Mesh& m,const Game& g,const HeroRig& rig){
    BellRig bell(g);
    bell.head=rig.head.at({0,-.139f,-.044f});
    bell.fire=Paint(0x82e0ea,Magic,3.f);bell.plates=gilt;
    bell.heat=0;bell.charge=0;bell.frenzy=0;bell.fall=0;
    float scale=.516f*S(4.86f,5.37f,g.stageTime());
    size_t first=m.vv.size();
    bellCrown(m,bell);
    for(size_t i=first;i<m.vv.size();i++)m.vv[i].p=mix(bell.head.p,m.vv[i].p,scale);
    m.lights.back().p=mix(bell.head.p,m.lights.back().p,scale);
    m.lights.back().c*=.46f;
}
inline void keeper(Mesh& m,const Game& g){
    if(!(g.inFight()||g.phase==Phase::Crossing))return;
    if(g.phase==Phase::Crossing&&g.h.p.z<-39)return;
    BellRig rig(g);
    if(rig.fall<.99f){
        size_t first=m.vv.size();
        greatHammer(m,rig);limbs(m,rig);stole(m,rig);bellCrown(m,rig);
        for(size_t i=first;i<m.vv.size();i++)m.vv[i].paint[3]+=32;
    }
}
} // namespace actors
