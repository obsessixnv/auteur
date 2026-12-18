#pragma once
#include "platform.hpp"
#include "geometry.hpp"

struct Camera {
    T eye;
    float fov=58*PI/180, nearPlane=.045f,farPlane=420;
    Mat4 vp()const{float f=1/tanf(.5f*fov);return Mat4::proj(eye,f/ratio,f,nearPlane,farPlane);}
    V screen(V p)const{V q=vp().project(p);return {(q.x+1)*W*.5f,(1-q.y)*H*.5f,q.z};}
    void pointAt(V origin,V target,float roll=0){eye={origin,fromZ(target-origin)*rz(roll)};}
};
struct Atmos {
    Camera camera;
    V hero,enemy;
    float t=0,dusk=0,blood=0,lightning=0,ring=0,cut=0,flash=0,fade=0,damage=0,focus=0;
    float enemyRadius=0,veil=0,dissolve=0,transform=0;
    V sun()const{
        float h=blend(.295f,-.095f,dusk)+.38f*ring-.38f*cut;
        return look(.31f-dusk*.18f,h);
    }
};
struct Shader {
    GLuint id=0;
    void load(string vert,string frag,string extra=""){
        id=glCreateProgram();
        auto compile=[&](string name,GLenum mode){
            string src="#version 330 core\n"+extra+"\n"+slurp("shaders/"+name);
            const GLchar* c=src.c_str();
            GLuint stage=glCreateShader(mode);glShaderSource(stage,1,&c,nullptr);glCompileShader(stage);
            GLint ok=0;glGetShaderiv(stage,GL_COMPILE_STATUS,&ok);
            if(!ok){char log[8192]; glGetShaderInfoLog(stage,sizeof(log),nullptr,log);fail(name+"\n"+log);}
            glAttachShader(id,stage);glDeleteShader(stage);
        };
        compile(vert,GL_VERTEX_SHADER);compile(frag,GL_FRAGMENT_SHADER);
        glLinkProgram(id);
        GLint ok=0;glGetProgramiv(id,GL_LINK_STATUS,&ok);
        if(!ok){char log[8192];glGetProgramInfoLog(id,sizeof(log),nullptr,log);fail(vert+"+"+frag+"\n"+log);}
    }
    void use(){glUseProgram(id);}
    GLint loc(const char* name){return glGetUniformLocation(id,name);}
    void set(const char* name,float x){glUniform1f(loc(name),x);}
    void set(const char* name,int i){glUniform1i(loc(name),i);}
    void set(const char* name,V v){glUniform3f(loc(name),v.x,v.y,v.z);}
    void set(const char* name,const Mat4& m){glUniformMatrix4fv(loc(name),1,GL_FALSE,m.k);}
    void tex(const char* name,int unit,GLuint texture){
        glActiveTexture(GL_TEXTURE0+unit);glBindTexture(GL_TEXTURE_2D,texture);set(name,unit);
    }
};
struct Surface {
    GLuint fbo=0,c[2]{},depth=0;
    int w=0,h=0;
    void make(int width,int height,int count,GLenum format,bool hasDepth=false,bool shadow=false,bool linear=true){
        w=width;h=height;
        glGenFramebuffers(1,&fbo);glBindFramebuffer(GL_FRAMEBUFFER,fbo);
        auto tex=[&](GLuint& id,GLenum attachment,GLenum internal,bool depth){
            glGenTextures(1,&id);glBindTexture(GL_TEXTURE_2D,id);
            glTexImage2D(GL_TEXTURE_2D,0,internal,w,h,0,depth?GL_DEPTH_COMPONENT:GL_RGBA,GL_FLOAT,nullptr);
            GLenum filter=linear?GL_LINEAR:GL_NEAREST;
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,filter);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,filter);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
            if(shadow)glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_COMPARE_MODE,GL_COMPARE_REF_TO_TEXTURE);
            glFramebufferTexture2D(GL_FRAMEBUFFER,attachment,GL_TEXTURE_2D,id,0);
        };
        GLenum bufs[]={GL_COLOR_ATTACHMENT0,GL_COLOR_ATTACHMENT1};
        for(int i=0;i<count;i++)tex(c[i],bufs[i],format,false);
        if(hasDepth)tex(depth,GL_DEPTH_ATTACHMENT,GL_DEPTH_COMPONENT24,true);
        if(count)glDrawBuffers(count,bufs);
        else{glDrawBuffer(GL_NONE);glReadBuffer(GL_NONE);}
        if(glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE)fail("Framebuffer unavailable");
    }
    void bind(){glBindFramebuffer(GL_FRAMEBUFFER,fbo);glViewport(0,0,w,h);}
};
struct Batch {
    GLuint vao=0,vbo=0;
    int n=0;
    V lo,hi;
    void upload(const Mesh& mesh,bool dynamic=false){
        n=int(mesh.vv.size());
        if(!vbo){
            glGenBuffers(1,&vbo);glGenVertexArrays(1,&vao);glBindVertexArray(vao);
            glBindBuffer(GL_ARRAY_BUFFER,vbo);
            for(int i=0;i<4;i++)glEnableVertexAttribArray(i);
            glVertexAttribPointer(0,3,GL_FLOAT,GL_FALSE,sizeof(Vertex),(void*)offsetof(Vertex,p));
            glVertexAttribPointer(1,4,GL_BYTE,GL_TRUE,sizeof(Vertex),(void*)offsetof(Vertex,n));
            glVertexAttribPointer(2,4,GL_UNSIGNED_BYTE,GL_TRUE,sizeof(Vertex),(void*)offsetof(Vertex,paint));
            glVertexAttribPointer(3,1,GL_FLOAT,GL_FALSE,sizeof(Vertex),(void*)offsetof(Vertex,glow));
        }
        glBindBuffer(GL_ARRAY_BUFFER,vbo);
        glBufferData(GL_ARRAY_BUFFER,n*sizeof(Vertex),mesh.vv.data(),dynamic?GL_STREAM_DRAW:GL_STATIC_DRAW);
        if(!dynamic){
            lo=V(1e6f);hi=-lo;
            for(auto& v:mesh.vv){lo=minv(lo,v.p);hi=maxv(hi,v.p);}
        }
    }
    bool visible(const Mat4& vp)const{
        int bits=63;
        for(int j=0;j<8;j++){
            V p={j&1?hi.x:lo.x,j&2?hi.y:lo.y,j&4?hi.z:lo.z};
            auto d=[&](int i){return vp.k[i]*p.x+vp.k[4+i]*p.y+vp.k[8+i]*p.z+vp.k[12+i];};
            float x=d(0),y=d(1),z=d(2),w=d(3)+.3f;
            bits&=(x<-w)|((x>w)<<1)|((y<-w)<<2)|((y>w)<<3)|((z<-w)<<4)|((z>w)<<5);
            if(bits==0)return true;
        }
        return false;
    }
    void draw()const{if(n){glBindVertexArray(vao);glDrawArrays(GL_TRIANGLES,0,n);}}
};

// Seamless, band-limited value noise; RGBA stores cloud, derivatives of the
// chipped surface, and a crack / flake mask. No external texture files.
inline GLuint makeNoise(){
    constexpr int L=512;
    vector<float> base(L*L),bump(L*L),chips(L*L);
    auto noise=[](float x,float y,int k,u32 salt){
        int i=int(floorf(x)),j=int(floorf(y));
        auto h=[&](int a,int b){return (hash32(u32(a&(k-1))+u32(b&(k-1))*2693u+salt)>>8)*(1.f/16777216);};
        float u=smooth(x-i),v=smooth(y-j);
        return blend(blend(h(i,j),h(i+1,j),u),blend(h(i,j+1),h(i+1,j+1),u),v);
    };
    for(int y=0;y<L;y++)for(int x=0;x<L;x++){
        int i=x+y*L;float u=float(x)/L,v=float(y)/L;
        float f=0,h=0,a=.48f,b=.14f;
        for(int j=4;j<=512;j*=2){
            float n=noise(u*j,v*j,j,j*317)-.5f;
            f+=n*a;h+=n*b;a*=.65f;b*=.93f;
        }
        float warp=noise(u*32,v*32,32,941)-.5f;
        float edge=fabsf(noise(u*14+warp*.28f,v*14+f*.42f,16,771)-.5f);
        float cracks=S(.018f,.004f,edge)*S(-.02f,.16f,f+warp*.18f);
        float flake=S(.84f,.98f,noise(u*190,v*190,256,7));
        base[i]=sat(.5f+1.6f*f);
        bump[i]=h+.22f*floorf(f*7)-.38f*cracks-.2f*flake;
        chips[i]=sat(.78f*cracks+.68f*flake);
    }
    vector<uint8_t> data(4*L*L);
    for(int y=0;y<L;y++)for(int x=0;x<L;x++){
        int i=x+y*L;
        auto get=[&](int x,int y){return bump[(x&(L-1))+L*(y&(L-1))];};
        data[4*i]=uint8_t(255*base[i]);
        data[4*i+1]=uint8_t(255*sat(.5f+1.11f*(get(x-1,y)-get(x+1,y))));
        data[4*i+2]=uint8_t(255*sat(.5f+1.11f*(get(x,y-1)-get(x,y+1))));
        data[4*i+3]=uint8_t(255*chips[i]);
    }
    GLuint id;glGenTextures(1,&id);glBindTexture(GL_TEXTURE_2D,id);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,L,L,0,GL_RGBA,GL_UNSIGNED_BYTE,data.data());glGenerateMipmap(GL_TEXTURE_2D);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR_MIPMAP_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
    return id;
}
struct Renderer {
    Shader depth,geometry,light,post,blur,glints;
    Surface gBuffer,hdr,final,sun[2],bloom[2];
    Mesh moving;
    vector<Batch> fixed;
    vector<Light> lamps;
    Batch frame;
    GLuint noise=0,screenVAO=0,rayVAO=0,rayVBO=0;
    int triangles=0;
    void open(bool native=false){
        depth.load("mesh.vert","depth.frag","#define DEPTH");
        geometry.load("mesh.vert","surface.frag");
        light.load("screen.vert","light.frag");
        post.load("screen.vert","print.frag");
        blur.load("screen.vert","bloom.frag");
        glints.load("ray.vert","ray.frag");
        glGenVertexArrays(1,&rayVAO);glBindVertexArray(rayVAO);
        glGenBuffers(1,&rayVBO);glBindBuffer(GL_ARRAY_BUFFER,rayVBO);
        glEnableVertexAttribArray(0);glEnableVertexAttribArray(1);
        glVertexAttribPointer(0,3,GL_FLOAT,GL_FALSE,sizeof(Glow),(void*)offsetof(Glow,p));
        glVertexAttribPointer(1,3,GL_FLOAT,GL_FALSE,sizeof(Glow),(void*)offsetof(Glow,c));
        glGenVertexArrays(1,&screenVAO);
        int w=native?W:1920,h=native?H:1080;
        gBuffer.make(w,h,2,GL_RGBA16F,true,false,false);
        hdr.make(w,h,1,GL_RGBA16F);
        final.make(W,H,1,GL_RGBA8);
        for(int i=0;i<2;i++){
            int side=i==0?2048:2048;
            sun[i].make(side,side,0,0,true,true);
            bloom[i].make(W/4,H/4,1,GL_RGBA16F);
        }
        noise=makeNoise();
        moving.vv.reserve(256000);
    }
    void add(Mesh& stone){
        if(!stone.vv.empty()){
            fixed.emplace_back();fixed.back().upload(stone);triangles+=int(stone.vv.size()/3);
        }
        lamps.insert(lamps.end(),stone.lights.begin(),stone.lights.end());
        stone.clear();
    }
    void full(){glBindVertexArray(screenVAO);glDrawArrays(GL_TRIANGLES,0,3);}
    void render(const Atmos& a){
        frame.upload(moving,true);
        Mat4 vp=a.camera.vp(),sm[2];
        T eye=a.camera.eye;
        V sunDir=a.sun();
        V castDir=sunDir.withY(max(.19f,sunDir.y)).unit();
        auto draw=[&](Shader& s,const Mat4& view){
            s.set("transform",view);s.set("time",a.t);s.set("eye",eye.p);
            s.set("hero",a.hero);s.set("keeper",a.enemy);s.set("dissolve",a.dissolve);s.set("dawn",a.ring);s.set("night",a.cut);s.set("change",a.transform);
            for(auto& b:fixed)if(b.visible(view))b.draw();
            frame.draw();
        };
        glDisable(GL_BLEND);glEnable(GL_DEPTH_TEST);glDepthMask(GL_TRUE);
        glDepthFunc(GL_LESS);glDisable(GL_CULL_FACE);
        depth.use();
        glEnable(GL_POLYGON_OFFSET_FILL);glPolygonOffset(1.7f,3.8f);
        for(int i=0;i<2;i++){
            float r=i==0?13.f:58.f;
            V mid=eye.p+eye.m.c*(i==0?6.f:26.f);
            M bm=fromZ(-castDir);
            float step=2*r/sun[i].w;
            for(V d:{bm.a,bm.b})mid+=d*(step*roundf(dot(d,mid)/step)-dot(d,mid));
            sm[i]=Mat4::proj({mid+castDir*105,bm},1/r,1/r,1,235,true);
            sun[i].bind();glClear(GL_DEPTH_BUFFER_BIT);
            draw(depth,sm[i]);
        }
        glDisable(GL_POLYGON_OFFSET_FILL);
        gBuffer.bind();glClearColor(0,0,0,0);glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        geometry.use();geometry.set("veil",a.veil);geometry.tex("noiseMap",0,noise);draw(geometry,vp);
        glDisable(GL_DEPTH_TEST);
        hdr.bind();light.use();
        light.tex("baseMap",0,gBuffer.c[0]);light.tex("normalMap",1,gBuffer.c[1]);
        light.tex("depthMap",2,gBuffer.depth);light.tex("innerMap",3,sun[0].depth);
        light.tex("outerMap",4,sun[1].depth);light.tex("noiseMap",5,noise);
        light.set("inner",sm[0]);light.set("outer",sm[1]);
        light.set("eye",eye.p);light.set("camX",eye.m.a*(tanf(.5f*a.camera.fov)*ratio));
        light.set("camY",eye.m.b*tanf(.5f*a.camera.fov));light.set("camZ",eye.m.c);
        light.set("planes",V{a.camera.nearPlane,a.camera.farPlane,0});
        light.set("hero",a.hero);light.set("enemy",a.enemy);light.set("enemyRadius",a.enemyRadius);
        light.set("sun",sunDir);light.set("time",a.t);light.set("dusk",a.dusk);
        light.set("blood",a.blood);light.set("strike",a.lightning);light.set("ring",a.ring);light.set("cut",a.cut);
        vector<Light> visible=lamps;
        visible.insert(visible.end(),moving.lights.begin(),moving.lights.end());
        auto score=[&](const Light& p){
            V d=p.p-eye.p;
            return (d.len2()+sq(max(0.f,-dot(d,eye.m.c)))*55+2)/(p.range*p.range);
        };
        int nl=min(int(visible.size()),22);
        std::partial_sort(visible.begin(),visible.begin()+nl,visible.end(),[&](auto& l,auto& r){return score(l)<score(r);});
        float lc[22*4],lp[22*4];
        for(int i=0;i<nl;i++){
            auto& l=visible[i];
            for(int j=0;j<3;j++){lp[4*i+j]=l.p[j];lc[4*i+j]=l.c[j];}
            lp[4*i+3]=1.f/sq(l.range);lc[4*i+3]=0;
        }
        glUniform4fv(light.loc("lampPos"),nl,lp);glUniform4fv(light.loc("lampColor"),nl,lc);
        light.set("lampCount",nl);full();
        if(!moving.gleam.empty()){
            glints.use();glints.tex("depthMap",0,gBuffer.depth);glints.set("transform",vp);
            glBindVertexArray(rayVAO);glBindBuffer(GL_ARRAY_BUFFER,rayVBO);
            glBufferData(GL_ARRAY_BUFFER,sizeof(Glow)*moving.gleam.size(),moving.gleam.data(),GL_STREAM_DRAW);
            glEnable(GL_BLEND);glBlendFunc(GL_ONE,GL_ONE);
            glDrawArrays(GL_TRIANGLES,0,int(moving.gleam.size()));glDisable(GL_BLEND);
        }
        blur.use();
        for(int i=0;i<3;i++){
            bloom[i%2].bind();blur.tex("source",0,i==0?hdr.c[0]:bloom[1-i%2].c[0]);
            blur.set("pass",i);full();
        }
        final.bind();post.use();post.tex("source",0,hdr.c[0]);post.tex("bloom",1,bloom[0].c[0]);
        post.tex("depthMap",2,gBuffer.depth);
        post.set("ss",float(hdr.w)/W);post.set("time",a.t);post.set("damage",a.damage);post.set("flash",a.flash);
        post.set("fade",a.fade);post.set("focus",a.focus);full();
        GLenum err=glGetError();
        if(err!=GL_NO_ERROR)fail("OpenGL error "+std::to_string(err));
    }
};
