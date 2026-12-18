#pragma once
#include "math.hpp"

enum Material : uint8_t {Stone,Metal,Fabric,Timber,Leaf,Skin,Slate,Glass,InkSurface,Turf,Far,ActorStone,ActorMetal,ActorCloth,ActorSkin,Magic,Wax};
struct Paint {
    V c;Material m;
    float glow,wind;
    Paint(V color,Material mat=Stone,float energy=0,float sway=0):c(color),m(mat),glow(energy),wind(sway){}
    Paint(u32 hex,Material mat=Stone,float energy=0,float sway=0):Paint(rgb(hex),mat,energy,sway){}
    Paint operator*(float f)const{return {c*f,m,glow,wind};}
    Paint tint(V t)const{return {c*t,m,glow,wind};}
    Paint emit(float g)const{return {c,m,g,wind};}
    Paint wave(float w)const{return {c,m,glow,w};}
};
struct Vertex {
    V p;
    int8_t n[4];
    uint8_t paint[4];
    float glow;
};
struct Light { V p,c; float range; };
struct Glow { V p,c; };
struct Mesh {
    vector<Vertex> vv;
    vector<Light> lights;
    vector<Glow> gleam;
    void clear(){vv.clear();lights.clear();gleam.clear();}
    // Additive ribbons and dust, depth-tested against the opaque relief before bloom.
    void radiate(V a,V b,V c,V ca,V cb,V cc){
        gleam.push_back({a,ca});gleam.push_back({b,cb});gleam.push_back({c,cc});
    }
    void ribbon(V a,V b,V c,V d,V ca,V cb,V cc,V cd){
        radiate(a,b,c,ca,cb,cc);radiate(a,c,d,ca,cc,cd);
    }
    void halo(V p,V dx,V dy,V color,int n=16){
        for(int i=0;i<n;i++){
            float a=TAU*i/n,b=TAU*(i+1)/n;
            radiate(p,p+dx*cosf(a)+dy*sinf(a),p+dx*cosf(b)+dy*sinf(b),color,O,O);
        }
    }
    void halo(V p,V eye,float radius,V color){
        M b=fromZ(eye-p);
        halo(p,b.a*radius,b.b*radius,color);
    }
    void lamp(V p,V color,float range){lights.push_back({p,color,range});}
    void point(V p,V n,Paint a){
        auto C=[](float v){return uint8_t(sat(v)*255+.5f);};
        auto N=[](float v){return int8_t(clamp(v,-1,1)*127);};
        vv.push_back({p,{N(n.x),N(n.y),N(n.z),N(a.wind)},
                      {C(a.c.x),C(a.c.y),C(a.c.z),uint8_t(a.m)},a.glow});
    }
    void tri(V a,V b,V c,Paint col){
        V n=cross(b-a,c-a).unit();
        point(a,n,col);point(b,n,col);point(c,n,col);
    }
    void tri(V a,V b,V c,Paint ca,Paint cb,Paint cc){
        V n=cross(b-a,c-a).unit();
        point(a,n,ca);point(b,n,cb);point(c,n,cc);
    }
    void quad(V a,V b,V c,V d,Paint ca,Paint cb,Paint cc,Paint cd){
        V n=cross(c-a,d-b).unit();
        point(a,n,ca);point(b,n,cb);point(c,n,cc);
        point(a,n,ca);point(c,n,cc);point(d,n,cd);
    }
    void quad(V a,V b,V c,V d,Paint col){quad(a,b,c,d,col,col,col,col);}
    void smoothQuad(V a,V b,V c,V d,V na,V nb,V nc,V nd,Paint col){
        point(a,na,col);point(b,nb,col);point(c,nc,col);
        point(a,na,col);point(c,nc,col);point(d,nd,col);
    }
    // Almost all solids in the cloister are stacks of lofted profiles.
    void ring(T t,float y0,float y1,float x0,float z0,float x1,float z1,int count,Paint col,
              bool smooth=false,float twist=0,float phase=0){
        V a=t*V{sinf(phase)*x0,y0,cosf(phase)*z0};
        V b=t*V{sinf(phase+twist)*x1,y1,cosf(phase+twist)*z1};
        float dh=y1-y0,slope=.5f*(x0+z0-x1-z1)/max(.0001f,fabsf(dh));
        V pn=t.m*(yaw(phase)+Y*slope).unit();
        for(int i=1;i<=count;i++){
            float r=TAU*i/count+phase;
            V d=t*V{sinf(r)*x0,y0,cosf(r)*z0};
            V c=t*V{sinf(r+twist)*x1,y1,cosf(r+twist)*z1};
            if(smooth){
                V n=t.m*(yaw(r)+Y*slope).unit();
                smoothQuad(a,d,c,b,pn,n,n,pn,col);pn=n;
            }else quad(a,d,c,b,col);
            a=d;b=c;
        }
    }
    void lid(T t,float y,float x,float z,int count,Paint col,float phase=0){
        V a=t*V{sinf(phase)*x,y,cosf(phase)*z};
        V o=t*V{0,y,0};
        for(int i=1;i<=count;i++){
            float r=TAU*i/count+phase;
            V b=t*V{sinf(r)*x,y,cosf(r)*z};
            tri(a,b,o,col);a=b;
        }
    }
    void taper(T t,float length,float r0,float r1,int count,Paint col,bool caps=true,bool smooth=false){
        ring(t,0,length,r0,r0,r1,r1,count,col,smooth);
        if(caps&&r0>0)lid(t,0,r0,r0,count,col);
        if(caps&&r1>0)lid(t,length,r1,r1,count,col);
    }
    void rod(V a,V b,float r0,float r1,int n,Paint c,bool caps=true,bool smooth=false){
        V d=b-a;if(d.len2()<.0000001f)return;
        taper({a,fromY(d)},d.len(),r0,r1,n,c,caps,smooth);
    }
    void rod(V a,V b,float r,int n,Paint c){rod(a,b,r,r,n,c);}
    void line(V a,V b,float r,Paint c){rod(a,b,r,r,4,c,false);}
    void ball(T t,V rad,Paint c,int n=10,int l=6,bool smooth=true){
        auto p=[&](float a,float b){return look(a,b);};
        auto N=[&](V n){return t.m*V{n.x/rad.x,n.y/rad.y,n.z/rad.z}.unit();};
        for(int i=0;i<l;i++){
            float b0=PI*(float(i)/l-.5f),b1=b0+PI/l;
            V a=p(0,b0),b=p(0,b1);
            for(int j=1;j<=n;j++){
                float r=j*TAU/n;
                V d=p(r,b0),u=p(r,b1);
                V pa=t*(rad*a),pb=t*(rad*b),pc=t*(rad*u),pd=t*(rad*d);
                if(smooth)smoothQuad(pa,pd,pc,pb,N(a),N(d),N(u),N(b),c);
                else quad(pa,pd,pc,pb,c);
                a=d;b=u;
            }
        }
    }
    void gem(V p,float r,Paint c,int n=6){ball({p},V(r),c,n,3,false);}
    void box(T t,V size,Paint c){
        V a=t.m.a*(size.x*.5f),b=t.m.b*(size.y*.5f),d=t.m.c*(size.z*.5f),o=t.p;
        for(int s:{-1,1}){
            V p=o+s*a;quad(p-b-d,p+b-d,p+b+d,p-b+d,c);
            p=o+s*b;quad(p-a-d,p+a-d,p+a+d,p-a+d,c);
            p=o+s*d;quad(p-a-b,p+a-b,p+a+b,p-a+b,c);
        }
    }
    void beam(V a,V b,float w,float depth,Paint c,V normal=Z){
        box({(a+b)*.5f,fromY(b-a,normal)},{w,(b-a).len(),depth},c);
    }
    // Bevel top and bottom plus the four upright edges. Independent chipped corners.
    void block(T t,V size,float bevel,Paint c,Rng* g=nullptr,bool bottom=false){
        float x=.5f*size.x,y=.5f*size.y,z=.5f*size.z;
        bevel=min({bevel,x*.55f,y*.8f,z*.55f});
        if(bevel<.002f){box(t,size,c);return;}
        V v[4][8];
        float f0=bevel*(bottom?1:0);
        for(int k=0;k<4;k++){
            float sx=k&2?-1:1,sz=(k==1||k==2)?-1:1;
            float b=bevel*(g?g->f(.55f,1.8f):1.f);
            float h=bevel*(g?g->f(.65f,1.2f):1.f);
            for(int j=0;j<2;j++){
                int i=k*2+j;
                float ax=x-((j^(k&1))?0:b),az=z-((j^(k&1))?b:0);
                v[0][i]=t*V{sx*(ax-f0*.72f),-y,sz*(az-f0*.72f)};
                v[1][i]=t*V{sx*ax,-y+f0,sz*az};
                v[2][i]=t*V{sx*ax,y-h,sz*az};
                v[3][i]=t*V{sx*(ax-h*.75f),y,sz*(az-h*.75f)};
            }
        }
        for(int i=0;i<8;i++){
            int j=(i+1)&7;
            quad(v[1][i],v[1][j],v[2][j],v[2][i],c);
            quad(v[2][i],v[2][j],v[3][j],v[3][i],c*1.07f);
            if(bottom)quad(v[0][i],v[0][j],v[1][j],v[1][i],c*.9f);
        }
        for(int i=1;i<7;i++){
            tri(v[3][0],v[3][i],v[3][i+1],c);
            if(bottom)tri(v[0][0],v[0][i],v[0][i+1],c*.88f);
        }
    }
    // Plane of this circular moulding is local XY.
    void hoop(T t,float radius,float tube,Paint c,int parts=24,int sides=5,float a0=0,float a1=TAU){
        for(int i=0;i<parts;i++){
            float a=blend(a0,a1,float(i)/parts),b=blend(a0,a1,float(i+1)/parts);
            V x=t.m*V{sinf(a),cosf(a),0},y=t.m*V{sinf(b),cosf(b),0};
            V p=t.p+x*(radius+tube),q=t.p+y*(radius+tube);
            for(int j=1;j<=sides;j++){
                float f=TAU*j/sides,r=radius+tube*cosf(f);
                V d=t.p+t.m.c*(tube*sinf(f));
                V u=d+x*r,v=d+y*r;
                quad(p,q,v,u,c);p=u;q=v;
            }
        }
    }
};
