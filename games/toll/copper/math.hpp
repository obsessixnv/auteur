#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <utility>
#include <chrono>
#include <stdexcept>

using std::string;
using std::vector;
using std::array;
using std::min;
using std::max;
using u32 = uint32_t;
using i64 = int64_t;
constexpr float PI = 3.14159265359f, TAU=2*PI, DT=1.f/60;
inline float sq(float x){return x*x;}
inline float sat(float a){return std::clamp(a,0.f,1.f);}
inline float clamp(float a,float lo,float hi){return std::clamp(a,lo,hi);}
inline float fract(float a){return a-floorf(a);}
inline float smooth(float a){a=sat(a); return a*a*(3-2*a);}
inline float ramp(float lo,float hi,float t){return sat((t-lo)/(hi-lo));}
inline float S(float lo,float hi,float t){return smooth((t-lo)/(hi-lo));}
inline float wrap(float x){return x-TAU*floorf((x+PI)/TAU);}
inline float stepAngle(float x,float y,float d){return x+clamp(wrap(y-x),-d,d);}
inline float blend(float a,float b,float f){return a+(b-a)*f;}
inline float lerpAngle(float a,float b,float f){return a+wrap(b-a)*f;}
inline float pulse(float t,float t0,float t1,float t2){return S(t0,t1,t)*S(t2,t1,t);}
inline u32 hash32(u32 n){n^=n>>16;n*=0x7feb352du;n^=n>>15;n*=0x846ca68bu;return n^(n>>16);}
struct Rng {
    u32 a;
    explicit Rng(u32 seed=1):a(seed){}
    u32 gen(){return hash32(a+=0x9e3779b9u);}
    float f(){return (gen()>>8)*(1.f/16777216);}
    float f(float lo,float hi){return blend(lo,hi,f());}
    int integer(int lo,int hi){return lo+int(gen()%u32(hi-lo+1));}
    bool chance(float p){return f()<p;}
    float sign(){return gen()&1 ? 1.f:-1.f;}
};
struct V {
    float x=0,y=0,z=0;
    constexpr V()=default;
    constexpr V(float xx,float yy,float zz):x(xx),y(yy),z(zz){}
    explicit constexpr V(float a):V(a,a,a){}
    float& operator[](int i){return (&x)[i];}
    float operator[](int i)const{return (&x)[i];}
    V operator+(V v)const{return {x+v.x,y+v.y,z+v.z};}
    V operator-(V v)const{return {x-v.x,y-v.y,z-v.z};}
    V operator-()const{return {-x,-y,-z};}
    V operator*(float f)const{return {x*f,y*f,z*f};}
    V operator*(V v)const{return {x*v.x,y*v.y,z*v.z};}
    V operator/(float f)const{return *this*(1.f/f);}
    V& operator+=(V v){return *this=*this+v;}
    V& operator-=(V v){return *this=*this-v;}
    V& operator*=(float s){return *this=*this*s;}
    float len2()const{return x*x+y*y+z*z;}
    float len()const{return sqrtf(len2());}
    V unit()const{return *this*(1.f/sqrtf(max(1.e-18f,len2())));}
    V flat()const{return {x,0,z};}
    V withY(float h)const{return {x,h,z};}
    float yaw()const{return atan2f(x,z);}
};
inline V operator*(float a,V b){ return b*a; }
constexpr V X{1,0,0},Y{0,1,0},Z{0,0,1},O{};
inline V xz(float x,float z){return {x,0,z};}
inline V yaw(float r){return {sinf(r),0,cosf(r)};}
inline V polar(float a,float r){return yaw(a)*r;}
inline V look(float r,float up){return yaw(r)*cosf(up)+Y*sinf(up);}
inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline V mix(V a,V b,float t){return a+(b-a)*t;}
inline V rgb(unsigned hex){return V{float((hex>>16)&255),float((hex>>8)&255),float(hex&255)}/255;}
inline V minv(V a,V b){return {min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)};}
inline V maxv(V a,V b){return {max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};}
inline V randomUnit(Rng& g){float h=g.f(-1,1);return yaw(g.f(0,TAU))*sqrtf(1-h*h)+h*Y;}

struct M {
    V a=X,b=Y,c=Z;
    V operator*(V p)const{return a*p.x+b*p.y+c*p.z;}
    M operator*(M m)const{return {*this*m.a,*this*m.b,*this*m.c};}
    M tr()const{return {{a.x,b.x,c.x},{a.y,b.y,c.y},{a.z,b.z,c.z}};}
};
inline M ry(float v){float s=sinf(v),c=cosf(v);return {{c,0,-s},Y,{s,0,c}};}
inline M rx(float v){float s=sinf(v),c=cosf(v);return {X,{0,c,s},{0,-s,c}};}
inline M rz(float v){float s=sinf(v),c=cosf(v);return {{c,s,0},{-s,c,0},Z};}
inline M fromY(V up,V hint=Z){
    V b=up.unit();if(fabsf(dot(b,hint))>.99f)hint=X;
    V a=cross(b,hint).unit();if(a.len2()<.5f)a=cross(b,Y).unit();
    return {a,b,cross(a,b)};
}
inline M fromZ(V d,V hint=Y){V c=d.unit();if(fabsf(dot(c,hint))>.99f)hint=X;V a=cross(hint,c).unit();return {a,cross(c,a),c};}
struct T {
    V p; M m;
    V operator*(V v)const{return p+m*v;}
    T operator*(T t)const{return {p+m*t.p,m*t.m};}
    T at(V v)const{return {*this*v,m};}
    T turn(M r)const{return {p,m*r};}
    T chain(V v,M r)const{return {*this*v,m*r};}
};
struct Mat4 {
    float k[16]{};
    static Mat4 proj(T frame, float sx,float sy,float zn,float zf,bool ortho=false){
        Mat4 m;
        float sz=ortho ? 2/(zf-zn):(zn+zf)/(zf-zn);
        float tz=ortho ? -(zf+zn)/(zf-zn):(-2*zn*zf)/(zf-zn);
        V axes[]={frame.m.a*sx,frame.m.b*sy,frame.m.c*sz,frame.m.c*(ortho?0.f:1.f)};
        for(int i=0;i<4;i++){for(int j=0;j<3;j++)m.k[4*j+i]=axes[i][j];m.k[12+i]=-dot(axes[i],frame.p);}
        m.k[14]+=tz;m.k[15]+=ortho?1.f:0.f;
        return m;
    }
    V project(V a)const{
        auto row=[&](int i){return k[i]*a.x+k[4+i]*a.y+k[8+i]*a.z+k[12+i];};
        float w=row(3);if(w<.01f)return {4,4,2};
        return {row(0)/w,row(1)/w,row(2)/w};
    }
};
[[noreturn]] inline void fail(const string& s){throw std::runtime_error(s);}
inline bool existsFile(const string& path){std::ifstream f(path);return bool(f);}
inline string slurp(const string& path){std::ifstream f(path);if(!f)fail("Cannot open "+path);std::stringstream s;s<<f.rdbuf();return s.str();}
inline double seconds(){using namespace std::chrono;return duration<double>(steady_clock::now().time_since_epoch()).count();}
