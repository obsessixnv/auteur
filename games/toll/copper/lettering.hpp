#pragma once
#include "render.hpp"

struct P2 {
    float x,y;
    P2 operator+(P2 p)const{return {x+p.x,y+p.y};}
    P2 operator-(P2 p)const{return {x-p.x,y-p.y};}
    P2 operator*(float v)const{return {x*v,y*v};}
    float len()const{return sqrtf(x*x+y*y);}
    P2 unit()const{return *this*(1.f/max(.0001f,len()));}
};
inline P2 turn(float a){return {cosf(a),sinf(a)};}
struct Ink {
    V c;float a=1;
    Ink(u32 color,float alpha=1):c(rgb(color)),a(alpha){}
    Ink(V color,float alpha):c(color),a(alpha){}
    Ink operator*(float f)const{return {c,a*f};}
};
const Ink ivory(0xffefd0),amber(0xe3bd78),indigo(0x0d111f),carmine(0xff7143),ice(0x99deeb);
struct Mark {P2 p,edge;V color;float alpha;};
struct Stroke {P2 a,b;};
struct Letter {
    float width=8;
    vector<Stroke> strokes;
};
struct Lettering {
    Letter letters[128];
    Shader shader;
    vector<Mark> v;
    GLuint vao=0,vbo=0;
    float alpha=1;
    void open(){
        shader.load("ink.vert","ink.frag");
        glGenVertexArrays(1,&vao);glBindVertexArray(vao);
        glGenBuffers(1,&vbo);glBindBuffer(GL_ARRAY_BUFFER,vbo);
        for(int i=0;i<3;i++)glEnableVertexAttribArray(i);
        glVertexAttribPointer(0,2,GL_FLOAT,GL_FALSE,sizeof(Mark),(void*)offsetof(Mark,p));
        glVertexAttribPointer(1,2,GL_FLOAT,GL_FALSE,sizeof(Mark),(void*)offsetof(Mark,edge));
        glVertexAttribPointer(2,4,GL_FLOAT,GL_FALSE,sizeof(Mark),(void*)offsetof(Mark,color));
        // Original small capitals on a fourteen-unit em. Pairs encode XY in hex.
        auto letter=[&](char c,int w,const char* path){
            Letter& l=letters[(unsigned)c];l.width=float(w);
            P2 a;bool first=true;
            auto val=[](char c){return float(c>='A'?c-'A'+10:c-'0');};
            for(int i=0;path[i];){
                if(path[i]==' '){first=true;i++;continue;}
                P2 b={val(path[i]),val(path[i+1])};i+=2;
                if(!first)l.strokes.push_back({a,b});first=false;a=b;
            }
        };
        letter(' ',5,"");letter('-',7,"0777");letter('+',8,"0787 424C");
        letter('A',11,"0E60BE 2989 0E2E 9ECE");
        letter('B',10,"000E 00608192948167 076798A9AB8D6E0E");
        letter('C',10,"A3704012040A1C4E7EAB A0A4");
        letter('D',11,"000E 005082A4B7AA8C5E0E");
        letter('E',9,"9290000E9E9B 0777 7579");
        letter('F',9,"9390000E 0777 7579 0E3E");
        letter('G',11,"A3704012040A1C4E7EAC A8AC 78B8");
        letter('H',10,"000E A0AE 07A7 0020 80A0 0E2E 8EAE");
        letter('I',4,"0040 202E 0E4E");
        letter('J',7,"3070 505B4D3E1E0C");
        letter('K',10,"000E 09A0 47AE 0020 0E2E 80A0 8EAE");
        letter('L',9,"000E9E9B 0020");
        letter('M',13,"0E006D D0DE 6DD0 0E2E BEDE");
        letter('N',11,"0E00BE B0BE 90B0 0E2E");
        letter('O',11,"4070A2B5B9AC7E4E1C09051240");
        letter('P',9,"0E0060829395866808 0E2E");
        letter('Q',12,"4070A2B5B9AC7E4E1C09051240 6ABE");
        letter('R',10,"0E0060829395866808 58AE 0E2E 8EAE");
        letter('S',9,"927040210204166787999B7D5E2E0C 0A0E 9093");
        letter('T',10,"0300A0A3 505E 3E7E");
        letter('U',10,"00091C3E7E9CA9A0 0020 80A0");
        letter('V',11,"006EB0 0020 90B0");
        letter('W',15,"004E80BEF0 0020 D0F0");
        letter('X',10,"00AE 0EA0 0020 80A0 0E2E 8EAE");
        letter('Y',10,"0058A0 585E 0020 80A0 3E7E");
        letter('Z',10,"0300A00EAEAB");
        letter('0',9,"306082949A8C6E3E1C0A041230");
        letter('1',5,"03303E 0E6E");
        letter('2',9,"032040719395860E9E9C");
        letter('3',9,"0220508193937666899B7D5E2E0C");
        letter('4',10,"7E700AAA");
        letter('5',9,"90801006076687999B7D5E2E0C");
        letter('6',9,"82603012040A1C3E6E8C9A98765526");
        letter('7',9,"0200903E");letter('8',9,"306082949586671605031130 16879A9C6E3E0C0A28");
        letter('9',9,"0C2E5E8B959282603011031536658495");
        letter(':',2,"1415 1A1B");letter('.',2,"1D1E");letter(',',2,"2C0F");letter('/',7,"0E70");
        letter('!',2,"1019 1D1E");letter('?',8,"0220608284624727 471A 1D1E");letter('\'',1,"0003");
        v.reserve(64000);
    }
    void mark(P2 p,Ink c,float side=0,float width=1){v.push_back({p,{side,width},c.c,c.a*alpha});}
    void tri(P2 a,P2 b,P2 c,Ink x){mark(a,x);mark(b,x);mark(c,x);}
    void rect(float x,float y,float w,float h,Ink c){tri({x,y},{x+w,y},{x+w,y+h},c);tri({x,y},{x+w,y+h},{x,y+h},c);}
    void gradient(float x,float y,float w,float h,Ink a,Ink b,bool horizontal=false){
        mark({x,y},a);mark({x+w,y},horizontal?b:a);mark({x+w,y+h},b);
        mark({x,y},a);mark({x+w,y+h},b);mark({x,y+h},horizontal?a:b);
    }
    void line(P2 a,P2 b,float width,Ink c){
        if(c.a<=.001f)return;
        float r=.5f*width,k=r+1;
        P2 d=(b-a).unit(),n=P2{-d.y,d.x}*k;
        a=a-d*min(r,.66f);b=b+d*min(r,.66f);
        mark(a+n,c,k,r);mark(b+n,c,k,r);mark(b-n,c,-k,r);
        mark(a+n,c,k,r);mark(b-n,c,-k,r);mark(a-n,c,-k,r);
    }
    void arc(P2 p,float r,float w,Ink c,float a=-PI/2,float b=1.5f*PI,int segments=48){
        P2 prev=p+turn(a)*r;
        for(int i=1;i<=segments;i++){
            P2 to=p+turn(blend(a,b,i/float(segments)))*r;
            line(prev,to,w,c);prev=to;
        }
    }
    void disc(P2 p,float r,Ink c,int n=24){
        for(int i=0;i<n;i++)tri(p,p+turn(TAU*i/n)*r,p+turn(TAU*(i+1)/n)*r,c);
    }
    void diamond(P2 p,float w,float h,Ink c){
        tri(p-P2{w,0},p-P2{0,h},p+P2{w,0},c);tri(p-P2{w,0},p+P2{w,0},p+P2{0,h},c);
    }
    float length(const string& s,float h,float space=.23f){
        float w=0;
        for(unsigned char c:s)w+=letters[c].width/14.f+space;
        return max(0.f,(w-space)*h);
    }
    void text(const string& s,float x,float y,float h,Ink c,float align=.5f,float space=.23f,float weight=1){
        if(c.a<.004f)return;
        float cursor=x-length(s,h,space)*align;
        float stroke=clamp(.69f+h*.048f,1.12f,5.f)*weight;
        for(unsigned char ch:s){
            auto& gl=letters[ch];
            P2 base={cursor,y-h*.5f};
            for(auto& segment:gl.strokes){
                P2 a=base+segment.a*(h/14.f),b=base+segment.b*(h/14.f),d=b-a;
                float down=d.y/max(.1f,d.len());
                float factor=.91f+.19f*fabsf(down)+(down*d.x>0?.068f:0);
                line(a,b,stroke*factor,c);
            }
            cursor+=h*(gl.width/14.f+space);
        }
    }
    void title(const string& s,float x,float y,float h,Ink c=ivory,float align=.5f,float space=.23f){
        text(s,x+1,y+1.6f,h,indigo*(c.a*.82f),align,space,1.52f);
        text(s,x,y,h,c,align,space);
    }
    void flush(){
        if(v.empty())return;
        glDisable(GL_DEPTH_TEST);glEnable(GL_BLEND);
        glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
        shader.use();glBindVertexArray(vao);glBindBuffer(GL_ARRAY_BUFFER,vbo);
        glBufferData(GL_ARRAY_BUFFER,v.size()*sizeof(Mark),v.data(),GL_STREAM_DRAW);
        glDrawArrays(GL_TRIANGLES,0,int(v.size()));v.clear();
        glDisable(GL_BLEND);alpha=1;
    }
};
