#pragma once
#include "camera.hpp"

namespace horizon {
const Paint wall(0x444655,Far),lead(0x20243a,Far),stone(0x706a70,Far),brass(0xa37e49,Far),sunset(0xff9b54,Far,3);
inline void pin(Mesh& m,V p,float h,float w,Paint roof,int sides=8){
    m.taper({p},h,w,0,sides,roof,false);
    m.taper({p+Y*h},.16f*h,.069f*w,.015f*w,5,brass,false);
    m.gem(p+Y*h,.119f*w,brass,5);
}
inline void spire(Mesh& m,Rng& r,V crown,float w,int detail){
    float h=38+crown.y;
    M rot=ry(r.f(0,1.3f));
    T t={crown,rot};
    int sides=r.chance(.42f)?4:8;
    Paint body=wall*r.f(.71f,1.4f);
    m.taper(t.at({0,-h,0}),h,w*1.12f,w,sides,body);
    m.taper(t,.22f*w,1.13f*w,1.06f*w,sides,stone*.92f);
    float slope=r.f(1.76f,3.98f)*w;
    if(r.chance(.16f))slope*=.31f;
    pin(m,crown+Y*(.22f*w),slope,1.134f*w,lead*r.f(.86f,1.31f),sides);
    if(detail>0){
        m.taper(t.at({0,-2.61f*w,0}),.19f*w,1.115f*w,1.019f*w,sides,stone);
        for(int i=0;i<sides;i++){
            T side=t.turn(ry(i*TAU/sides));
            V p=side*V{0,-3.11f*w,.953f*w};
            m.rod(p-Y*(h-3.11f*w),p+Y*(3.74f*w),.176f*w,.123f*w,5,body*.74f,false);
            m.taper({p+Y*(3.74f*w)},.92f*w,.228f*w,.005f,5,lead,false);
            side=side.turn(ry(PI/sides)).at({0,0,(cosf(PI/sides)+.019f)*w});
            for(int j=0;j<(detail==2?4:1);j++){
                float drop=(1.34f+2.35f*j)*w;
                bool lit=r.chance(.24f);
                Paint c=lit?sunset:lead*.68f;
                m.box(side.at({0,-drop,0}),{.293f*w,1.36f*w,.036f*w},c);
                m.tri(side*V{-.147f*w,-drop+.68f*w,0},side*V{.147f*w,-drop+.68f*w,0},side*V{0,-drop+1.02f*w,0},c);
                if(detail>1)m.box(side.at({0,-drop,.033f*w}),{.046f*w,1.46f*w,.041f*w},wall);
            }
        }
        if(detail==2){
            for(int j=0;j<4;j++){
                V a=crown+Y*(slope*(.13f+j*.14f));
                float rx=w*1.164f*(1-(.13f+j*.14f)+.22f*w/slope);
                m.taper({a},.042f*w,rx,rx,sides,brass);
            }
            m.hoop({crown+Y*(slope*1.073f+.227f*w),rot},.266f*w,.033f*w,brass,16,4);
        }
    }
}
inline void aqueduct(Mesh& m,Rng& r,T t,int arches,float w,float h){
    for(int i=0;i<=arches;i++){
        T q=t.at({i*w,0,0});
        float thick=w*.227f;
        m.box(q.at({0,-h*.5f,0}),{thick,h,thick},wall);
        m.box(q.at({0,-.741f*w,0}),{thick*1.32f,.085f*w,thick*1.32f},stone);
        if(i==arches)break;
        m.box(q.at({w*.5f,0,0}),{w+.05f,.24f*w,thick},wall);
        for(int j=0;j<10;j++){
            float a=PI*j/10,b=PI*(j+1)/10;
            V p=q*V{w*(.5f+.48f*cosf(a)),w*(-.78f+.587f*sinf(a)),0};
            V s=q*V{w*(.5f+.48f*cosf(b)),w*(-.78f+.587f*sinf(b)),0};
            m.beam(p,s,w*.157f,thick,stone*.81f,q.m.c);
        }
    }
}
inline void range(Mesh& m,Rng& r,int layer){
    constexpr int n=294,levels=7;
    V nodes[levels][n+1];
    float scale=1.f+layer*.6f;
    V center=xz(0,-42);
    float phase=r.f(0,TAU);
    for(int i=0;i<n;i++){
        float a=TAU*i/n;
        float h=25.f+14.f*sinf(9*a+phase)+8.7f*sinf(13*a-phase)+6.3f*cosf(33*a+phase)+r.f(-4.3f,4.3f);
        h=h*scale+layer*11-18;
        for(int j=0;j<levels;j++){
            float f=j/float(levels-1);
            float d=(72+57*f)*scale+r.f(-6.f,6.f)+10.f*sinf(8*a+phase);
            nodes[j][i]=center+polar(a+r.f(-.006f,.006f),d)+Y*blend(-31,h,f)+(j>0?randomUnit(r)*3.31f:O);
        }
    }
    for(int j=0;j<levels;j++)nodes[j][n]=nodes[j][0];
    for(int j=0;j<levels-1;j++)for(int i=0;i<n;i++){
        V a=nodes[j][i],b=nodes[j][i+1],c=nodes[j+1][i+1],d=nodes[j+1][i];
        Paint p=mix(rgb(0x242636),rgb(0x434a5d),j/7.f);
        p.m=Far;
        if(c.y>32&&j>=5)p=stone*1.83f;
        m.tri(a,b,d,p*r.f(.7f,1.24f));m.tri(b,c,d,p*r.f(.73f,1.13f));
    }
}
inline void build(Renderer& r){
    Mesh m;Rng rng(511);
    range(m,rng,1);range(m,rng,0);
    r.add(m);
    for(int s:{-1,1}){
        for(int i=0;i<8;i++){
            float z=-136+23.f*i;
            for(int j=0;j<18;j++){
                float x=rng.f(29,114);
                V p={s*x,rng.f(-14,4)+.11f*x,z+rng.f(-8,8)};
                if(j%5==0)p.y+=rng.f(2.f,8.f);
                spire(m,rng,p,rng.f(1.04f,3.66f),x<62?1:0);
            }
            r.add(m);
        }
        for(int j=0;j<5;j++){
            float z=-113+j*31.f;
            V p={s*rng.f(22,35),rng.f(-5.4f,11.3f),z+rng.f(-5.f,5.f)};
            spire(m,rng,p,rng.f(2.04f,3.55f),2);
            for(int v:{-1,1}){
                spire(m,rng,p+V{4.f*s,rng.f(-10.f,-2.f),6.1f*v},rng.f(.93f,2.1f),1);
            }
            r.add(m);
        }
        aqueduct(m,rng,{{s*25.f,-9.41f,-123},ry(-PI*.5f+.047f*s)},16,9,37);
        aqueduct(m,rng,{{s*48.f,-1.92f,-122},ry(-PI*.5f-.082f*s)},14,11,45);
        r.add(m);
    }
    for(int s:{-1,1}){
        for(int j=0;j<46;j++){
            V p={rng.f(-38.f,38.f),rng.f(-11.f,6.45f),s>0?rng.f(39,131):rng.f(-192,-138)};
            spire(m,rng,p,rng.f(.82f,3.4f),j%4==0?1:0);
        }
        r.add(m);
    }
}
} // namespace horizon
