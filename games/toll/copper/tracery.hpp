#pragma once
#include "memorials.hpp"
namespace memorials {
inline void oldBridge(Renderer& r){
    Mesh m;Rng rng(511);
    for(int s:{-1,1}){
        float x=4.44f*s;
        for(float z:{-98.f,-90.f,-82.f,-74.f,-66.f}){
            V p=atGround(x,z);
            candles(m,rng,p-X*s*.99f-Z*.34f,rng.integer(4,8),rng.f(.69f,1.12f));
            m.taper({p+Y*1.094f},.081f,.62f,.62f,8,iron);
            m.taper({p+Y*1.181f},.024f,.628f,.626f,8,gold);
            if(z==-90||z==-74){
                V top=p+Y*4.616f-X*s*.567f;
                gonfalon(m,rng,{top,ry(PI*.5f*s)},1.05f,2.88f,true);
                sconces(m,{p-X*s*.522f+Y*.873f,ry(s*PI*.5f)},.75f);
            }else if(z==-82){
                m.block({p-X*s*.55f+Y*1.1f},{.93f,.42f,1.22f},.052f,pale*.73f,&rng);
                statue(m,rng,{p-X*s*.68f+Y*1.31f,ry(.94f*s)},.71f,s<0);
            }
            if(z<-66){
                V from=p+Y*1.69f;
                chain(m,from,from+Z*8,.75f,.093f,iron);
            }
            V foot=p-Y*18.5f;
            m.taper({foot},18.5f,1.45f,.77f,8,basalt);
        }
        V archPost=atGround(3.35f*s,gateZ);
        m.taper({archPost+Y*4.86f},.066f,.971f,.892f,8,gold);
        m.rod(archPost-Z*.64f+Y*4.51f,archPost-Z*.64f+Y*1.28f,.177f,8,basalt);
        symbol(m,{archPost-Z*.86f+Y*3.93f},.513f,gold);
        lantern(m,{archPost+Y*.41f-X*s*.562f-Z*.94f},.94f);
        V p=atGround(s*2.7f,-99.f);
        pinnacle(m,{p},1.6f,6.51f);
        parapet(m,rng,{atGround(s*2.34f,-99.7f)},4.5f);
        r.add(m);
    }
    for(float z:{-89.7f,-74.7f}){
        float h=z<-80?6.091f:6.11f;
        V a=atGround(-4.44f,z)+Y*h;
        V b=atGround(4.44f,z)+Y*h;
        chain(m,a,b,1.11f,.083f,iron);
        for(int i=-4;i<=4;i++){
            float x=i*.949f;
            float sag=1.11f*(1-sq(x/4.44f));
            V p=atGround(x,z)+Y*(h-sag);
            float l=rng.f(.18f,.76f);
            if(i%3==0){
                T anchor={p-Y*.74f};
                lantern(m,anchor,.688f);
            }else{
                V q=p-Y*l;
                m.rod(p,q,.017f,5,iron);bell(m,{q-Y*.236f},.183f,gold,9,false);
            }
        }
        r.add(m);
    }
    T gate={{0,low+5.33f,gateZ-.07f}};
    m.hoop(gate.at({0,2.7f,0}),1.05f,.159f,stone,24,6);
    rose(m,gate.at({0,2.7f,-.21f}),.958f,8,true);
    for(int s:{-1,1}){
        m.rod(gate*V{0,3.8f,0},gate*V{2.52f*s,.81f,0},.134f,7,stone);
        m.rod(gate*V{0,1.631f,0},gate*V{2.73f*s,1.361f,0},.101f,7,stone);
        garden::vines(m,rng,gate.at({s*2.93f,.06f,-.75f}),.54f,2.f,5);
    }
    r.add(m);
}
// Two orthogonal barrel profiles crossing give the soffit of a groin vault.
inline void vault(Mesh& m,Rng& r,V origin,bool broken){
    float w=3.71f,d=4,h=5.39f;
    auto height=[&](float x,float z){
        float f=min(fabsf(x),fabsf(z));
        return h*sqrtf(max(0.f,1.f-sq(f)));
    };
    int n=12;
    auto point=[&](int i,int j){
        float x=-1+2.f*i/n,z=-1+2.f*j/n;
        return origin+V{x*w,height(x,z),z*d};
    };
    for(int i=0;i<n;i++)for(int j=0;j<n;j++){
        if(broken&&sq(i-6)+sq(j-5)<r.f(8.f,41.f))continue;
        V a=point(i,j),b=point(i+1,j),c=point(i+1,j+1),e=point(i,j+1);
        m.quad(a,b,c,e,basalt*r.f(.71f,1.02f));
    }
    for(int s:{-1,1})for(int j=0;j<n;j++){
        V a=point(j,s>0?j:n-j),b=point(j+1,s>0?j+1:n-1-j);
        m.rod(a,b,.137f,.137f,7,stone,false);
        m.rod(a-Y*.103f,b-Y*.103f,.072f,.071f,6,pale*.8f,false);
    }
    V p=origin+Y*(h-.11f);
    m.taper({p},.171f,.493f,.371f,8,stone);
    symbol(m,{p-Y*.023f,rx(PI*.5f)},.377f,gold);
    float drop=r.f(1.38f,2.19f);
    chain(m,p,p-Y*drop,.02f,.064f);
    lantern(m,{p-Y*(drop+1.01f)},1.014f);
}
inline void cloister(Renderer& r){
    Mesh m;Rng rng(883922);
    for(int s:{-1,1}){
        for(int j=0;j<3;j++){
            float z=-51.f+8*j;
            V root=atGround(10.47f*s,z);
            vault(m,rng,root+Y*5.94f,j==1||(j==2&&s>0));
            V p=atGround(14.03f*s,z);
            rose(m,{p+Y*9.03f,ry(s*PI*.5f)},1.04f,9,true);
            if(j!=1)gonfalon(m,rng,{p-X*.21f*s+Y*6.28f,ry(s*PI*.5f)},1.74f,4.27f,s<0||j==0);
            candles(m,rng,p-X*.94f*s,9,.93f);
            r.add(m);
        }
        for(float z:{-55.f,-47.f,-39.f,-31.f}){
            V post=atGround(6.75f*s,z);
            V q=post+Y*1.61f;
            m.taper({q},.14f,.692f,.69f,8,basalt);
            m.taper({q+Y*.118f},.03f,.704f,.703f,8,gold);
            if(z==-47||z==-39)sconces(m,{post+X*s*.53f+Y*1.31f,ry(-s*PI*.5f)},.99f);
            if(z==-55||z==-31)gonfalon(m,rng,{post-Z*.724f+Y*5.94f},1.16f,3.38f,z==-31);
            candles(m,rng,post-Z*1.04f,rng.integer(3,8),.83f);
        }
        V p=atGround(8.7f*s,courtEnd);
        masonry(m,rng,{p-Z*.91f},11.57f,7.61f,.39f,.744f,stone*.91f);
        m.box({p+Y*7.71f},{11.75f,.28f,2.22f},pale*.84f);
        for(float x:{5.61f,8.74f,11.86f}){
            V q=atGround(s*x,courtEnd-1.11f);
            pier(m,rng,q,5.87f,.591f);
            pinnacle(m,{q+Y*5.87f},1.07f,rng.f(2.94f,4.1f));
        }
        for(float x:{7.15f,10.31f}){
            V q=atGround(s*x,courtEnd-1.24f);
            arch(m,rng,{q+Y*4.115f},1.19f,2.12f,.31f,.41f);
            m.block({q+Y*.36f},{1.81f,.73f,1.26f},.061f,basalt,&rng);
            statue(m,rng,{q-Z*.28f+Y*.72f},1.24f,x>8||s>0);
            candles(m,rng,q-Z*1.06f,8,1.13f);
        }
        garden::vines(m,rng,{p+Y*7.89f-Z*1.12f},5.1f,3.75f,22);
        V column=atGround(s*3.29f,courtEnd);
        sconces(m,{column+Y*1.43f-Z*.91f},1.24f);
        gonfalon(m,rng,{column+Y*7.41f-Z*1.15f},1.42f,4.37f);
        garden::vines(m,rng,{column+Y*5.34f-Z*1.14f},.83f,1.95f,6);
        V altar=atGround(s*altarX,altarZ);
        candles(m,rng,altar+X*.96f*s,6,.86f);
        m.hoop({altar+Y*.023f,rx(PI*.5f)},1.38f,.019f,gold,36);
        for(int j=0;j<12;j++){
            float a=j*TAU/12;
            V p=altar+polar(a,.676f)+Y*1.46f;
            m.rod(p,p+Y*.326f+polar(a,.129f),.043f,.002f,5,gold);
        }
        for(float z:{-64.f,-56.f,-48.f,-40.f,-32.f}){
            V p=atGround(s*14.15f,z);
            m.taper({p-Y*13},13,.971f,.73f,8,basalt);
            pinnacle(m,{p+Y*6.36f},1.3f,3.73f);
        }
        V p0=atGround(s*4.18f,-50);
        masonry(m,rng,{p0,ry(PI*.5f*s)},9.87f,1.12f,.241f,.53f,basalt);
        m.box({p0+Y*1.14f},{.43f,.146f,10.4f},pale*.7f);
        for(float z:{-54.16f,-48.47f,-45.42f})candles(m,rng,atGround(s*4.03f,z)+Y*1.22f,6,.71f);
        r.add(m);
    }
    V cenotaph=atGround(0,-55.14f);
    masonry(m,rng,{cenotaph},8.61f,1.01f,.201f,.511f,basalt);
    m.box({cenotaph+Y*1.061f},{8.9f,.143f,.31f},marble*.77f);
    for(int i=-3;i<=3;i++){
        V p=cenotaph+X*i*1.231f;
        m.hoop({p+Y*.57f-Z*.124f},.312f,.072f,stone*.73f,16,5);
        symbol(m,{p+Y*.57f-Z*.161f},.281f,strand,8,.041f);
        if(i%2==0)candles(m,rng,p-Z*.44f,6,.8f);
    }
    T gate={{0,low+5.27f,courtEnd-1.06f}};
    m.rod(gate*V{-2.82f,.258f,0},gate*V{2.82f,.258f,0},.196f,8,stone);
    rose(m,gate.at({0,1.8f,0}),1.414f,12,true);
    for(int s:{-1,1}){
        m.rod(gate*V{s*2.56f,.17f,0},gate*V{0,3.84f,0},.142f,7,stone);
        rose(m,gate.at({s*1.967f,1.12f,0}),.532f,7,false);
        for(int i=0;i<5;i++){
            V p=atGround(s*4.56f,courtEnd+1.21f+i*2.78f);
            m.taper({p+Y*.824f},.26f,.433f,.39f,8,basalt);
            lantern(m,{p+Y*1.07f},.942f);
            candles(m,rng,p-X*s*.93f,6,.8f);
        }
    }
    r.add(m);
}
inline void inlay(Mesh& m,float y,float a,float b,float r0,float r1,Paint p){
    m.quad(Y*y+polar(a,r0),Y*y+polar(a,r1),Y*y+polar(b,r1),Y*y+polar(b,r0),p);
}
inline void dial(Mesh& m,Rng& r){
    const Paint copper(0xae8041,Metal),brass(0xcb9e53,Metal),lead(0x282e37,Metal);
    for(int j=0;j<96;j++){
        float a=j*TAU/96,b=(j+1)*TAU/96;
        inlay(m,.011f,a,b,3.43f,4.17f,lead*r.f(.76f,1.21f));
        for(auto pair:std::array<std::pair<float,float>,7>{{
            {1.38f,.092f},{1.61f,.021f},{3.446f,.082f},{3.604f,.026f},
            {4.01f,.029f},{4.094f,.069f},{8.38f,.061f}}}){
            inlay(m,.016f,a,b,pair.first,pair.first+pair.second,copper*r.f(.79f,1.09f));
        }
        inlay(m,.019f,a+.013f,a+.018f,3.69f,j%2==0?3.984f:3.806f,brass);
        if(j%8==0){
            V p=polar(a,3.81f)+Y*.023f;
            T face={p,ry(a)};
            m.quad(face*V{0,0,.17f},face*V{.11f,0,0},face*V{0,0,-.17f},face*V{-.11f,0,0},brass);
        }
    }
    for(int i=0;i<16;i++){
        T f={Y*.018f,ry(i*TAU/16)};
        V a=f*V{0,0,.55f},b=f*V{0,0,i%2?2.45f:3.29f};
        for(int s:{-1,1}){
            V c=f*V{.289f*s,0,1.31f};
            m.tri(a,b,c,s>0?copper:lead);
        }
    }
    m.hoop({Y*.021f,rx(PI*.5f)},.54f,.023f,copper,36);
    m.hoop({Y*.021f,rx(PI*.5f)},.381f,.014f,copper,36);
    for(int s:{-1,1}){
        V a=X*.683f*s;
        m.line(Y*.017f+a-Z*10.34f,Y*.017f+a-Z*4.31f,.015f,brass);
        m.line(Y*.017f+a+Z*4.31f,Y*.017f+a+Z*10.3f,.015f,brass);
    }
}
inline void nave(Renderer& r){
    Mesh m;Rng rng(3994);
    dial(m,rng);
    for(int s:{-1,1}){
        for(int j:{-1,1}){
            V p=atGround(s*5.52f,j*4.5f);
            m.taper({p+Y*1.112f},.163f,.823f,.704f,8,basalt*.86f);
            m.taper({p+Y*1.244f},.044f,.731f,.731f,8,gold);
            m.taper({p+Y*2.63f},.058f,.734f,.731f,8,iron);
            candles(m,rng,p+polar(-s*2.25f,1.077f),4,.72f);
            V q=atGround(s*7.71f,j*10.91f);
            m.block({q+Y*.646f},{2.28f,1.312f,1.461f},.091f,basalt,&rng);
            statue(m,rng,{q+Y*1.296f,ry(j<0?PI-s*.33f:s*.33f)},1.33f,j>0||s<0);
            lantern(m,{atGround(s*4.531f,j*10.81f)+Y*.923f},1.027f);
            for(float x:{5.35f,6.16f,8.84f,9.7f})candles(m,rng,atGround(x*s,j*10.26f),rng.integer(4,9),rng.f(.76f,1.21f),x==6.16f);
        }
        r.add(m);
        for(int i=0;i<5;i++){
            float z=-10.89f+5.445f*i;
            V p=atGround(s*11.03f,z);
            if((i+s)%3!=0)pinnacle(m,{p+Y*5.94f},1.48f,4.42f);
            if(i%2==0){
                gonfalon(m,rng,{p-X*s*.71f+Y*5.33f,ry(s*PI*.5f)},1.17f,3.41f);
                sconces(m,{p-X*s*.72f+Y*.55f,ry(s*PI*.5f)},.84f);
            }
            if(i<4){
                T t={p+Z*2.72f,ry(PI*.5f*s)};
                rose(m,t.at({0,7.694f,0}),1.182f,8,i%2==1);
                for(int s2:{-1,1}){
                    m.rod(t*V{s2*2.331f,5.66f,0},t*V{0,8.47f,0},.088f,6,stone);
                    m.rod(t*V{s2*2.331f,5.66f,0},t*V{0,6.61f,0},.088f,6,stone);
                }
                if(i==1||i==2){
                    V q=t*V{0,.927f,0};
                    candles(m,rng,q,8,1.01f);
                    chain(m,t*V{-2.73f,2.11f,0},t*V{2.73f,2.11f,0},.961f,.087f);
                }
            }
        }
        r.add(m);
    }
}
inline void belfry(Renderer& r){
    Mesh m;Rng rng(323942);
    for(int i=0;i<4;i++){
        T t={{0,0,14.61f},ry(i*PI*.5f)};
        t=t.at({0,0,-3.62f});
        m.box(t.at({0,7.953f,0}),{7.76f,.19f,1.57f},basalt);
        m.box(t.at({0,8.806f,0}),{7.88f,.27f,1.92f},pale*.87f);
        m.box(t.at({0,8.98f,0}),{7.88f,.07f,1.91f},gold);
        for(int j=-4;j<=4;j++){
            T edge=t.at({j*.767f,8.36f,-.736f});
            m.hoop(edge,.292f,.072f,pale*.84f,10,5);
            m.box(edge.turn(rz(PI*.25f)),{.21f,.21f,.114f},gold);
        }
        rose(m,t.at({0,23.69f,0}),1.57f,10,true);
        m.box(t.at({0,20.23f,0}),{8.54f,.217f,1.71f},pale);
        m.box(t.at({0,27.56f,0}),{8.28f,.21f,1.72f},basalt);
        for(int s:{-1,1}){
            m.rod(t*V{s*3.41f,20.8f,0},t*V{s*2.57f,27.57f,0},.341f,7,stone);
            m.rod(t*V{s*2.83f,20.81f,0},t*V{s*2.32f,26.6f,0},.17f,7,stone);
            pinnacle(m,t.at({s*2.85f,27.6f,-.29f}),1.8f,6.36f);
            m.rod(t*V{s*3.8f,27.61f,-.11f},t*V{0,39.56f,3.64f},.14f,6,gold);
        }
        T top=t.at({3.62f,0,0});
        for(float y:{6.f,10.13f,16.3f,18.19f})m.taper(top.at({0,y,0}),.21f,1.24f,1.21f,8,basalt);
        for(float y:{10.31f,16.18f})m.taper(top.at({0,y,0}),.124f,1.23f,1.19f,8,gold);
        r.add(m);
    }
    for(int s:{-1,1}){
        T t={atGround(s*3.59f,10.96f)};
        gonfalon(m,rng,t.at({0,7.44f,-.97f}),1.38f,4.67f);
        symbol(m,t.at({0,1.956f,-.847f}),.654f,gold);
        garden::vines(m,rng,t.at({0,8.72f,-1.082f}),.86f,3.11f,7);
        V p=atGround(s*2.59f,14.95f);
        candles(m,rng,p,14,1.14f);
        lantern(m,{atGround(2.69f*s,16.73f)},1.35f);
        for(int i=0;i<6;i++)candles(m,rng,{s*2.61f,.22f*(i+1),10.58f+i*(3.7f/6)},4,.83f,i==0);
    }
    m.hoop({tower+Y*.017f,rx(PI*.5f)},1.23f,.028f,gold,36);
    m.hoop({tower+Y*.017f,rx(PI*.5f)},.96f,.019f,gold,36);
    r.add(m);
}
inline void build(Renderer& r){
    flames.clear();oldBridge(r);cloister(r);nave(r);belfry(r);
}
} // namespace memorials
