#pragma once
#include "garden.hpp"
namespace memorials {
using namespace abbey;
const Paint red(0x9f2822,Fabric),wine(0x561725,Fabric),steel(0x32424a,Metal);
const Paint strand(0xd5a754,Metal),clothGold(0xcf8d42,Fabric);
const Paint marble(0xbab4ac),shade(0x343542),velvet(0x24203d,Fabric);
struct Wick{V p;float size;bool lamp;};
inline vector<Wick> flames;
inline void symbol(Mesh& m,T t,float radius,Paint p,int count=12,float width=.022f){
    m.hoop(t,radius*.79f,width*radius,p,28,5);
    m.hoop(t,radius*.54f,width*radius*.68f,p,24,4);
    for(int i=0;i<count;i++){
        float f=i*TAU/count;
        V d=t.m*V{sinf(f),cosf(f),0},s=cross(t.m.c,d);
        V a=t.p+d*radius*.54f,b=t.p+d*radius*(i%3?.91f:1.161f);
        V c=t.p+d*radius*.743f+t.m.c*.019f;
        m.tri(a,b,c+s*radius*.061f,p);m.tri(a,b,c-s*radius*.061f,p*.86f);
    }
    m.line(t*V{0,-radius*.69f,0},t*V{0,radius*.71f,0},radius*width*1.35f,p);
    m.line(t*V{-radius*.35f,-radius*.124f,0},t*V{radius*.35f,-radius*.124f,0},radius*width,p);
    m.gem(t.p,.138f*radius,p,6);
}
inline void candles(Mesh& m,Rng& r,V p,int n,float scale=1,bool light=true){
    Paint wax(0xe4c18e,Wax);
    float h=0;
    for(int i=0;i<n;i++){
        V q=p+polar(i*2.39f,scale*sqrtf(float(i))*.118f);
        float w=scale*r.f(.034f,.071f),y=scale*r.f(.091f,.437f);
        if(i==0)y=.457f*scale;
        h=max(h,y);
        m.taper({q},y,w,w*.95f,7,wax*r.f(.76f,1.08f));
        m.taper({q},.037f*scale,w*1.55f,w*1.26f,7,wax*.83f);
        V a=q+Y*(y+.027f*scale);
        m.line(q+Y*y,a,.006f*scale,iron);
        for(int j=0;j<2;j++){
            V d=polar(r.f(0,TAU),w);
            m.rod(q+d+Y*y*r.f(.22f,.7f),q+d+Y*y,w*.108f,w*.16f,4,wax,false);
        }
        if(r.chance(.82f)||i==0)flames.push_back({a,scale*.077f,false});
    }
    if(light)m.lamp(p+Y*h,{1.71f,.64f,.114f},2.75f*scale);
}
inline void lantern(Mesh& m,T t,float scale=1){
    T a=t;
    float w=.182f*scale;
    Paint body(0x554331,Metal);
    m.taper(a,.112f*scale,.82f*w,1.36f*w,8,body);
    a=a.at({0,.112f*scale,0});
    m.taper(a,.028f*scale,1.36f*w,1.36f*w,8,gold);
    a=a.at({0,.028f*scale,0});
    float h=.49f*scale;
    for(int j=0;j<8;j++){
        V d=polar(j*TAU/8,w);
        m.rod(a*d,a*(d+Y*h),.021f*scale,5,body);
        V e=polar((j+1)*TAU/8,w);
        m.tri(a*(d+Y*h),a*(e+Y*h),a*((d+e)*.5f+Y*h*.72f),gold);
    }
    V p=a*V{0,.098f*scale,0};
    flames.push_back({p,.285f*scale,true});
    m.lamp(p+Y*.172f*scale,{3.03f,1.03f,.217f},4.18f*scale);
    a=a.at({0,h,0});
    m.taper(a,.051f*scale,w*1.34f,w*1.21f,8,gold);
    m.taper(a.at({0,.049f*scale,0}),.244f*scale,w*1.28f,.027f*scale,8,steel);
    m.hoop(a.at({0,.337f*scale,0}),.067f*scale,.014f*scale,gold,10,4);
}
inline void sconces(Mesh& m,T t,float scale){
    m.taper(t.turn(rx(-PI*.5f)),.19f*scale,.217f*scale,.092f*scale,8,iron);
    m.rod(t.p,t*V{0,.348f*scale,-.428f*scale},.045f*scale,6,gold);
    lantern(m,t.at({0,.348f*scale,-.428f*scale}),scale);
}
inline void spitFire(Mesh& m,V p,float h,float t,float k,Paint hue){
    V d=xz(sinf(t*8+k),cosf(t*6+k));
    V q=p+d*.127f*h+Y*h*.43f;
    V tip=p+Y*h*(1+.18f*sinf(t*10+k))+.24f*h*xz(sinf(t*3+k),cosf(t*4+k));
    m.rod(p,q,.091f*h,.249f*h,5,hue,false);
    m.rod(q,tip,.254f*h,.001f,6,hue,false);
    m.gem(q,.194f*h,Paint(0xfff5aa,Magic,8),5);
}
inline void fires(Mesh& m,const Game& g,const Atmos& a){
    int i=0;
    for(auto& wick:flames){
        i++;
        V v=wick.p-a.camera.eye.p;
        if(!g.ending()&&(dot(v,a.camera.eye.m.c)<.1f||v.len2()>sq(wick.lamp?61.f:25.f)))continue;
        float f=a.cut>.08f?sat(1.f-a.cut*1.4f):1.f;if(f<.011f)continue;
        spitFire(m,wick.p,wick.size*f,g.t(),i*1.83f,Paint(0xffa036,Magic,7.7f));
    }
}
// Venetian-red brocade. Damage towards the edge is part of the cut of each pennant.
inline void gonfalon(Mesh& m,Rng& r,T t,float w,float h,bool crimson=true){
    Paint dye=crimson?red:velvet;
    V a=t*V{-.71f*w,0,0},b=t*V{.71f*w,0,0};
    m.rod(a,b,.043f*w,8,gold);m.gem(a,.084f*w,gold);m.gem(b,.084f*w,gold);
    float seed=r.f(0,TAU);
    auto cloth=[&](float x,float v,float bias=0){
        float f=cosf(x*26.f+seed+.87f*v);
        float bottom=.84f+.16f*(1.f-2*fabsf(x));
        float drop=v*bottom;
        return t*V{w*(x+.046f*sinf(v*6+seed)*v),-h*drop,-w*(.101f+.047f*f+.122f*v*v)+bias};
    };
    float last=1;
    for(int i=0;i<24;i++){
        float x=-.5f+i/24.f,y=x+1/24.f;
        float rag=r.chance(.23f)?r.f(.68f,.95f):r.f(.94f,1.02f);
        for(int j=0;j<12;j++){
            float v=j/12.f,u=(j+1)/12.f;
            Paint c=(i==1||i==22||j==1||j==10?clothGold:dye)*(1+.137f*cosf(.87f*i+seed));
            auto vert=[&](float x,float v,float rag){return cloth(x,v+(rag-1)*powf(v,4));};
            m.quad(vert(x,v,last),vert(y,v,rag),vert(y,u,rag),vert(x,u,last),
                   c.wave(.57f*v*v),c.wave(.57f*v*v),c.wave(.57f*u*u),c.wave(.57f*u*u));
        }
        last=rag;
    }
    auto point=[&](float x,float y){return cloth(x,.394f-y*w/h,-.044f*w);};
    for(int i=0;i<32;i++){
        float f=TAU*i/32,f2=TAU*(i+1)/32;
        auto at=[&](float f,float k){return point(k*sinf(f),k*cosf(f));};
        m.quad(at(f,.225f),at(f,.245f),at(f2,.245f),at(f2,.225f),clothGold.wave(.091f));
        if(i%2==0)m.tri(at(f,.242f),at(f2,.242f),at((f+f2)*.5f,i%4?.29f:.351f),clothGold.wave(.091f));
    }
    m.quad(point(-.022f,.21f),point(.022f,.21f),point(.016f,-.21f),point(-.016f,-.21f),clothGold.wave(.091f));
    m.quad(point(-.13f,-.037f),point(.13f,-.037f),point(.13f,-.067f),point(-.13f,-.067f),clothGold.wave(.091f));
}
inline void chain(Mesh& m,V a,V b,float sag,float size,Paint c=iron){
    int n=std::clamp(int((b-a).len()/(2.27f*size)),5,45);
    auto curve=[&](float f){return mix(a,b,f)-Y*(4*f*(1-f)*sag);};
    for(int i=0;i<n;i++){
        V x=curve(i/float(n)),y=curve((i+1)/float(n));
        float d=(y-x).len()*.59f;
        M basis=fromY(y-x)*ry(PI*.5f*(i%2)+.32f);
        T t={(x+y)*.5f,basis};
        m.hoop(t,d,size*.224f,c,8,4);
    }
}
inline void pinnacle(Mesh& m,T b,float w,float h){
    m.taper(b,.18f*h,.63f*w,.54f*w,8,basalt);
    m.taper(b.at({0,h*.163f,0}),h*.077f,.69f*w,.63f*w,8,pale*.7f);
    m.taper(b.at({0,h*.24f,0}),.71f*h,.594f*w,.031f*w,8,dark);
    for(int j=0;j<4;j++){
        V p=b*polar(j*PI*.5f,w*.46f)+b.m.b*h*.19f;
        m.rod(p,p+b.m.b*h*.45f,.142f*w,.005f,5,stone);
    }
    m.gem(b*V{0,h*.96f,0},.084f*w,gold);
}
inline void rose(Mesh& m,T t,float r,int petals,bool glass){
    m.hoop(t,r,r*.081f,stone*.92f,28,6);
    m.hoop(t.at({0,0,-r*.047f}),r*.89f,r*.031f,pale*.82f,28,5);
    m.hoop(t,r*.332f,r*.047f,stone,18,6);
    m.hoop(t,r*.236f,r*.022f,gold,16,5);
    for(int j=0;j<petals;j++){
        float angle=j*TAU/petals;
        T side=t.turn(rz(angle));
        V a=side*V{0,r*.31f,0},b=side*V{0,r*.94f,0};
        m.rod(a,b,.028f*r,5,pale*.83f);
        T u=side.turn(rz(PI/petals));
        m.hoop(u.at({0,.645f*r,0}),r*.61f*sinf(PI/petals),.036f*r,stone,14,4);
        if(glass){
            float w=.641f*r*sinf(PI/petals);
            V q=u*V{0,.622f*r,.012f};
            Paint tint(j%3==1?0x365985:j%3==2?0xa03929:0xe6972f,Glass,.82f);
            for(int s:{-1,1}){
                m.tri(q,u*V{w*s,.594f*r,.01f},u*V{0,.914f*r,.01f},tint);
                m.tri(q,u*V{w*s,.594f*r,.01f},u*V{0,.329f*r,.01f},tint*.82f);
            }
        }
    }
    symbol(m,t,r*.228f,gold,8,.046f);
}
inline void masonry(Mesh& m,Rng& r,T t,float width,float height,float thick,float coursing,Paint c){
    int rows=max(1,int(roundf(height/coursing)));
    float h=height/rows;
    for(int j=0;j<rows;j++){
        float x=0;
        while(x<width-.04f){
            float w=min(r.f(1.24f,2.52f)*h,width-x);
            if(width-x-w<.42f*h)w=width-x;
            float z=r.f(-.024f,.024f);
            m.block(t.at({x+w*.5f-width*.5f,h*(j+.5f),z}),{w-.016f,h-.012f,thick},.037f,c*r.f(.74f,1.074f),&r,true);
            x+=w;
        }
    }
}
inline void statue(Mesh& m,Rng& r,T t,float k,bool hood=true){
    Paint cloak=marble*r.f(.73f,.92f),detail=pale*.91f;
    auto p=[&](float x,float y,float z){return t*(V{x,y,z}*k);};
    T base=t.at({0,.106f*k,0});
    m.block(base,V{1.29f,.22f,1.18f}*k,.051f*k,stone,&r,true);
    m.taper(t.at({0,.24f*k,0}),.258f*k,.689f*k,.546f*k,8,marble);
    m.ring(t,.43f*k,1.54f*k,.514f*k,.403f*k,.301f*k,.203f*k,12,cloak);
    m.ring(t,1.54f*k,2.09f*k,.317f*k,.228f*k,.396f*k,.246f*k,12,cloak);
    for(int i=0;i<18;i++){
        float a=i*TAU/18;
        V u=V{.41f*sinf(a),2.01f,.23f*cosf(a)}*k;
        V v=V{.289f*sinf(a+.16f),1.41f,.217f*cosf(a+.16f)}*k;
        V w=V{.476f*sinf(a),.434f,.384f*cosf(a)}*k;
        m.rod(t*u,t*v,.082f*k,.051f*k,5,cloak*r.f(.76f,1.12f),false);
        m.rod(t*v,t*w,.052f*k,.121f*k,5,cloak*r.f(.71f,1.09f),false);
    }
    for(int s:{-1,1}){
        V a=p(s*.331f,2.01f,0),b=p(s*.417f,1.49f,-.116f),c=p(s*.081f,1.72f,-.49f);
        m.rod(a,b,.181f*k,.148f*k,8,detail);
        m.rod(b,c,.164f*k,.096f*k,8,cloak);
        m.ball({c,t.m},V{.091f,.164f,.088f}*k,detail,8,4,false);
        m.ball({a,t.m},V{.164f,.189f,.169f}*k,detail,8,4,false);
    }
    if(hood){
        T head=t.chain({0,2.268f*k,-.078f*k},rx(-.35f));
        m.ball(head,V{.244f,.318f,.257f}*k,cloak,10,6,false);
        m.ball(head.at({0,-.045f*k,-.118f*k}),V{.17f,.228f,.199f}*k,shade,8,5,false);
        m.ball(head.at({0,-.061f*k,-.186f*k}),V{.131f,.176f,.154f}*k,detail,8,5,false);
        m.box(head.at({0,-.045f*k,-.318f*k}),V{.236f,.048f,.031f}*k,gold);
        m.hoop(t.at({0,2.293f*k,.146f*k}),.397f*k,.047f*k,strand,18,5);
    }else m.taper(t.at({0,2.046f*k,0}),.104f*k,.292f*k,.167f*k,7,stone);
    candles(m,r,p(0,1.86f,-.516f),1,k*.71f,true);
}
} // namespace memorials
