#pragma once
#include "abbey.hpp"
namespace garden {
using namespace abbey;
const Paint red(0xa32a20,Fabric),ochre(0xc15a19,Leaf),leaf(0x687439,Leaf),wood(0x452a24,Timber);
inline Paint autumn(Rng& g){
    return Paint(mix(rgb(0x821b12),rgb(0xeb5b19),g.f()),Leaf).wave(.23f);
}
inline void foliage(Mesh& m,Rng& r,V p,float h,int n,Paint base){
    for(int i=0;i<n;i++){
        V offset=polar(r.f(0,TAU),h*r.f(.14f,.72f));
        V center=p+offset,d=offset.unit(),s=cross(Y,d)*(.052f*h);
        V tip=center+Y*h*r.f(.37f,1.43f)+offset*r.f(.27f,.82f);
        Paint c=base*r.f(.61f,1.16f);
        m.tri(center+s,center-s,tip,c*.44f,c*.51f,c.wave(.33f*h));
    }
}
inline void flowers(Mesh& m,Rng& r,V p,float h){
    for(int i=0;i<5;i++){
        V d=polar(r.f(0,TAU),h*r.f(.12f,.58f));
        V a=p+d,b=p+d*1.35f+Y*r.f(.6f,1.16f)*h;
        m.rod(a,b,.007f,.004f,3,leaf,false);
        Paint c=r.chance(.36f)?Paint(0xf1c486,Leaf):Paint(0xcf361e,Leaf);
        for(int j=0;j<4;j++){
            V s=polar(PI*.5f*j,.036f);
            V q=b+s+Y*.037f;
            m.tri(b,q+s*.41f,q+cross(Y,s)*.96f,c);
        }
        m.gem(b+Y*.01f,.018f,ochre,4);
    }
}
inline void rubble(Mesh& m,Rng& r,V p,float radius,int count){
    for(int i=0;i<count;i++){
        V pos=p+polar(r.f(0,TAU),r.f(0,radius));
        float w=radius*r.f(.036f,.34f);
        M mat=ry(r.f(0,TAU))*rz(r.f(-.26f,.26f))*rx(r.f(-.552f,.552f));
        m.box({pos,mat},{w,.53f*w,.79f*w},weather(r,.86f));
    }
}
inline void border(Mesh& m,Rng& r,V a,V b,int number,float spread,float high,bool rocky=true){
    V side=cross(Y,(b-a).unit());
    for(int i=0;i<number;i++){
        V p=mix(a,b,r.f())+side*r.f(-spread,spread);
        float size=high*r.f(.27f,1.04f);
        float f=r.f();
        if(f<.08f&&rocky)rubble(m,r,p,r.f(.3f,.93f),r.integer(7,14));
        else if(f<.12f)flowers(m,r,p,size*1.3f);
        else foliage(m,r,p,size,r.integer(9,24),r.chance(.38f)?Paint(0x967936,Leaf):leaf);
    }
}
inline void drift(Mesh& m,Rng& r,V a,V b,float w,int n){
    V s=cross(Y,(b-a).unit());
    for(int i=0;i<n;i++){
        V p=mix(a,b,r.f())+s*r.f(-w,w);
        p.y=floorY(p.z)+r.f(.012f,.038f);
        V d=polar(r.f(0,TAU),r.f(.038f,.099f));
        V e=cross(Y,d)*.58f;
        Paint c=autumn(r).wave(0)*r.f(.68f,1.17f);
        V tip=p+d+Y*r.f(.003f,.023f),tail=p-d*.71f;
        m.tri(tip,p+e,tail,c);m.tri(tip,p-e,tail,c*.81f);
    }
}
// Curved, tapering growth with a few retaining roots piercing the old masonry.
inline void branch(Mesh& m,Rng& r,V p,V aim,float size,float thick,int tier,float foliageDensity){
    V d=aim.unit(),a=p;
    Paint c=wood*r.f(.67f,1.12f);
    for(int j=0;j<3;j++){
        V b=a+d*(size/3);
        float r0=thick*(1-.12f*j),r1=thick*(.88f-.12f*j);
        m.rod(a-d*(thick*.1f),b+d*(thick*.11f),r0,r1,7,c,false);
        if(tier>=3){
            for(int i=0;i<5;i++){
                V s=fromY(d)*yaw(i*TAU/5);
                m.rod(a+s*(r0*.84f),b+s*(r1*.84f),r0*.24f,r1*.19f,4,c*(1.15f-.17f*(i%2)),false);
            }
        }
        a=b;
        d=(d+randomUnit(r)*.38f+Y*.19f).unit();
    }
    if(tier>0){
        int n=tier==4?4:tier==3?3:(r.chance(.22f)?3:2);
        float angle=r.f(0,TAU);
        for(int j=0;j<n;j++){
            float a0=angle+j*TAU/n;
            V side=polar(a0,j==0?.33f:r.f(.81f,1.43f));
            V tangent=(d*(j==0?.94f:.46f)+side+Y*r.f(-.44f,.42f)).unit();
            branch(m,r,a,tangent,size*r.f(.53f,.84f),thick*r.f(.39f,.66f),tier-1,foliageDensity);
        }
    }
    if(tier<=1&&r.chance(foliageDensity)){
        Paint tone=autumn(r);
        int n=r.integer(32,57);
        for(int i=0;i<n;i++){
            V b=a+randomUnit(r)*V{.98f,.54f,.98f}*r.f(.12f,1.04f);
            V x=polar(r.f(0,TAU),r.f(.081f,.228f));
            V y=cross(Y,x)*.57f+Y*r.f(-.095f,.071f);
            Paint color=tone*r.f(.63f,1.21f);
            m.tri(b+x,b+y,b-x,color);
            m.tri(b+x,b-y,b-x,color*.86f);
        }
    }
}
inline void tree(Mesh& m,Rng& r,V p,float size,V d,float density=1){
    for(int i=0;i<9;i++){
        V dir=polar(i*TAU/9,size*r.f(.37f,.94f));
        V a=p+Y*(size*.46f),b=p+dir*.54f+Y*.097f,c=p+dir;
        m.rod(a,b,size*.119f,size*.064f,7,wood,false);
        m.rod(b,c,size*.068f,.011f,5,wood,false);
    }
    branch(m,r,p,d,size,size*.167f,4,density);
}
inline void vines(Mesh& m,Rng& r,T t,float w,float h,int n){
    for(int i=0;i<n;i++){
        float x=r.f(-w,w),length=r.f(.23f,1.04f)*h;
        int seg=max(4,int(length*4));
        V a=t*V{x,0,0};
        for(int j=0;j<seg;j++){
            V b=t*V{x+.076f*sinf(j*1.17f+x),-length*(j+1)/seg,-.043f*cosf(.73f*j+x)};
            m.line(a,b,r.f(.006f,.015f),wood);
            for(int k=0;k<4;k++){
                float sign=k%2?-1:1;
                V q=mix(a,b,k/4.f),dir=t.m*V{sign,-1,r.f(-.37f,.37f)}*.136f;
                V e=cross(t.m.c,dir)*.53f;
                Paint color=(r.chance(.08f)?ochre:leaf)*r.f(.54f,1.12f);
                m.tri(q,q+dir+e,q+dir*1.51f,color.wave(.033f));
                m.tri(q,q+dir-e,q+dir*1.51f,color.wave(.033f));
            }
            a=b;
        }
    }
}
inline void build(Renderer& r){
    Mesh m;Rng rng(34112);
    for(int s:{-1,1}){
        border(m,rng,atGround(3.91f*s,-99),atGround(3.91f*s,-65),129,.52f,.51f);
        drift(m,rng,atGround(3.2f*s,-98),atGround(3.2f*s,-65),1.85f,588);
        drift(m,rng,atGround(s,-98),atGround(s,-65),1.25f,74);
        for(float z:{-97.f,-90.f,-82.f,-74.f,-66.f}){
            V p=atGround(s*4.44f,z);
            rubble(m,rng,p,.996f,13);
            if(rng.chance(.60f))vines(m,rng,{p+Y*4.26f-X*s*.57f,ry(s*PI*.5f)},.23f,2.4f,5);
        }
        r.add(m);
    }
    for(int s:{-1,1}){
        border(m,rng,atGround(13.54f*s,-65),atGround(13.54f*s,-26),161,.72f,.67f);
        for(float z:{-55.f,-47.f,-39.f,-31.f}){
            V p=atGround(6.75f*s,z);
            for(int j=0;j<8;j++)foliage(m,rng,p+polar(rng.f(0,TAU),1.01f),rng.f(.11f,.38f),13,leaf);
            rubble(m,rng,p,1.34f,15);
            vines(m,rng,{p+Y*6.02f-Z*.72f},.47f,3.f,rng.integer(1,5));
        }
        border(m,rng,atGround(4.41f*s,-55),atGround(4.41f*s,-45),29,.21f,.31f);
        border(m,rng,atGround(4.32f*s,-55)+Y*1.04f,atGround(4.32f*s,-45)+Y*1.04f,38,.44f,.53f,false);
        border(m,rng,atGround(4.35f*s,-26.1f),atGround(13.6f*s,-26.1f),90,.57f,.58f);
        for(float z:{-60.f,-48.f,-33.f})drift(m,rng,atGround(s*7.f,z),atGround(s*7.f,z+4.89f),6.69f,249);
        r.add(m);
    }
    border(m,rng,atGround(-4.3f,-55.29f),atGround(4.3f,-55.29f),47,.42f,.66f);
    border(m,rng,atGround(-3.76f,-54.39f)+Y*1.04f,atGround(3.76f,-54.39f)+Y*1.04f,47,.51f,.51f);
    tree(m,rng,atGround(-2.56f,-51.8f)+Y*1.04f,3.54f,{-.27f,1,.25f},.91f);
    vines(m,rng,{atGround(0,-55.12f)+Y*1.12f},4.1f,1.03f,18);
    r.add(m);
    for(int s:{-1,1}){
        for(int z:{-1,1}){
            V p=atGround(s*5.52f,z*4.5f);
            for(int j=0;j<19;j++)foliage(m,rng,p+polar(rng.f(0,TAU),rng.f(.82f,1.17f)),rng.f(.21f,.48f),11,leaf);
            rubble(m,rng,p,1.36f,11);
            drift(m,rng,p-X*1.7f,p+X*1.7f,1.58f,76);
        }
        border(m,rng,atGround(s*10.48f,-10.85f),atGround(s*10.48f,10.32f),129,.66f,.55f);
        border(m,rng,atGround(s*4.28f,10.38f),atGround(s*10.48f,10.38f),41,.47f,.44f);
        border(m,rng,atGround(s*4.22f,-10.48f),atGround(s*10.54f,-10.48f),41,.47f,.44f);
        drift(m,rng,atGround(s*9.39f,-10.5f),atGround(s*9.39f,10.51f),1.36f,343);
        for(float z:{-8.f,-2.f,4.f}){
            vines(m,rng,{atGround(s*11.f,z)+Y*5.5f,ry(PI*.5f)},.66f,2.75f,5);
        }
        r.add(m);
    }
    tree(m,rng,{12.2f,-1.2f,7.63f},3.28f,{.42f,1,.15f},.67f);
    tree(m,rng,{-12.01f,-1.7f,-3.82f},3.93f,{-.27f,1,-.36f},.38f);
    r.add(m);
}
inline void falling(Mesh& m,const Game& g,const Atmos& a){
    Rng q(4742);
    float t=g.t();
    // Global wind field anchored to the stones. Passing through leaves doesn't drag them.
    for(int i=0;i<2750;i++){
        float x=q.f(-18,18),z=q.f(-101,25);
        float seed=q.f(0,1),v=q.f(.56f,1.24f),h=q.f(5.1f,12.41f);
        V p={x,0,z};
        float k=fract(seed+t*v/h);
        p.x+=k*6.29f+sinf(t*.811f+seed*37.f);p.z+=k*1.92f+cosf(t*1.09f+i);
        p.y=floorY(z)+h*(1-k);
        if((p-a.camera.eye.p).len2()>sq(27)||dot(p-a.camera.eye.p,a.camera.eye.m.c)<.24f)continue;
        float size=(i%3?.016f:.053f)*S(0,.1f,k)*S(1,.944f,k);
        M dir=ry(5.f*i+t*1.36f)*rz(t*2.7f+i)*rx(seed*31+t);
        V u=dir.a*size,d=dir.c*(size*.54f);
        Paint c=i%3?Paint(0xffad48,Magic,3.f+.9f*sinf(i+t*2)):Paint(i%2?0xb13214:0xe37b28,Leaf);
        m.tri(p+u,p-u,p+d,c);m.tri(p+u,p-u,p-d,c);
    }
}
inline void ravens(Mesh& m,const Game& g,const Atmos& a){
    float t=g.t();
    for(int j=0;j<4;j++){
        V center=V{0,7.f+j*2.16f,-88.f+j*33.f};
        for(int i=0;i<17;i++){
            float k=t*.114f+.9f*j+.04f*i+.05f*sinf(i*4.8f);
            float r=21.f+6.6f*cosf(i*2.7f);
            V p=center+polar(k,r)+Y*(sinf(t*.63f+i*3.71f)*1.69f+1.6f*cosf(i*.96f));
            if(dot(p-a.camera.eye.p,a.camera.eye.m.c)<.2f)continue;
            T b={p,ry(k+PI*.5f)*rz(.27f)};
            Paint c(0x161523,Far);
            float flap=sinf(t*8.14f+4.14f*i)*smooth(.33f+.83f*sinf(t*1.6f+6.81f*i));
            for(int s:{-1,1}){
                V a1=b*V{.23f*s,.081f+.136f*flap,.022f},a2=b*V{.49f*s,.31f*flap,-.182f};
                m.tri(b*V{0,0,.076f},a1,b*V{0,0,-.11f},c);
                m.tri(b*V{0,0,-.11f},a1,a2,c);
            }
            m.tri(b*V{0,0,.208f},b*V{-.057f,0,-.201f},b*V{.057f,0,-.201f},c);
        }
    }
}
} // namespace garden
