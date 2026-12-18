#include "actors.hpp"
#include "prayer.hpp"
#include "souls.hpp"
#include "tracery.hpp"
#include "garden.hpp"
#include "horizon.hpp"
#include "hud.hpp"
#include "music.hpp"
#include <thread>

struct Options {
    bool native=false,mute=false,headless=false,simulate=false,full=false,fresh=false,load=false,vsync=true,throughSDL=false;
    string replay,record,trace,bellTrace,imagePath,videoPath,audioPath,savePath;
    int frames=-1,start=0,stride=2;
    vector<int> snaps;
    Options(int argc,char** argv){
        for(int i=1;i<argc;i++){
            string a=argv[i];
            auto val=[&](){if(i+1>=argc)fail("Missing value after "+a);return string(argv[++i]);};
            if(a=="--headless")headless=true;
            else if(a=="--through-sdl")throughSDL=true;
            else if(a=="--native")native=true;
            else if(a=="--mute")mute=true;
            else if(a=="--simulate"){simulate=true;headless=true;}
            else if(a=="--full")full=true;
            else if(a=="--fresh")fresh=true;
            else if(a=="--continue")load=true;
            else if(a=="--uncapped")vsync=false;
            else if(a=="--replay")replay=val();
            else if(a=="--record")record=val();
            else if(a=="--trace")trace=val();
            else if(a=="--bell-trace")bellTrace=val();
            else if(a=="--prefix")imagePath=val();
            else if(a=="--video")videoPath=val();
            else if(a=="--wav")audioPath=val();
            else if(a=="--save")savePath=val();
            else if(a=="--frames")frames=std::stoi(val());
            else if(a=="--from")start=std::stoi(val());
            else if(a=="--stride")stride=std::stoi(val());
            else if(a=="--snap"){std::stringstream s(val());string item;while(getline(s,item,','))snaps.push_back(std::stoi(item));}
            else if(a=="--help"){
                puts(R"(The Last Toll
  ./play [--full] [--fresh|--continue] [--native] [--mute] [--uncapped]
         [--save PATH] [--record FILE]
  ./play --replay FILE [--simulate|--headless|--through-sdl] [--trace FILE]
         [--bell-trace FILE] [--frames N] [--snap A,B,C --prefix PATH]
         [--video FILE --wav FILE --from A --stride 2]
See README.md for controls and examples.)");
                std::exit(0);
            }else fail("Unknown argument "+a);
        }
        if(throughSDL&&(headless||replay.empty()))fail("--through-sdl requires --replay and a realtime SDL device");
        if(stride<1||start<0)fail("Invalid --stride or --from");
    }
};
inline string names(unsigned bits){
    const char* labels="wsadxjeqrkcf";string t;
    for(int i=0;i<12;i++)if(bits&(1u<<i))t+=labels[i];
    return t.empty()?"-":t;
}
inline u32 bitsOf(const string& s){
    u32 value=0;string labels="wsadxjeqrkcf";
    for(char c:s){
        if(c=='-')continue;
        auto at=labels.find(c);
        if(at==string::npos)fail("Unknown input "+string(1,c));
        value|=1u<<at;
    }
    return value;
}
struct Controls {
    vector<Input> frames;
    void read(string file){
        std::ifstream in(file);if(!in)fail("Cannot read "+file);
        string line;
        while(getline(in,line)){
            std::istringstream s(line.substr(0,line.find('#')));
            int n=0;string keys;Input i;
            if(!(s>>n))continue;
            if(!(s>>keys)||n<1||n>600000)fail("Bad control frame "+line);
            s>>i.dx>>i.dy;i.held=bitsOf(keys);
            frames.insert(frames.end(),n,i);
        }
    }
    void write(string file)const{
        std::ofstream out(file);if(!out)fail("Cannot write "+file);
        out<<"# 60 Hz. ticks held mouse_dx mouse_dy\n";
        for(size_t i=0,j;i<frames.size();i=j){
            j=i+1;while(j<frames.size()&&frames[j]==frames[i])++j;
            out<<(j-i)<<" "<<names(frames[i].held)<<" "<<frames[i].dx<<" "<<frames[i].dy<<"\n";
        }
    }
};
inline string defaultSave(){
    const char* home=getenv("HOME"),*data=getenv("XDG_DATA_HOME");
    string base=data&&*data?data:home?string(home)+"/.local/share":".";
    return base+"/the-last-toll/checkpoint";
}
inline Checkpoint readSave(const string& path){
    std::ifstream f(path);string code;float t;
    if(f>>code>>t&&code=="TOLL1"&&std::isfinite(t)&&t>=0)return {t,true};
    return {};
}
inline void save(const string& path,const Checkpoint& c){
    namespace fs=std::filesystem;
    auto d=fs::path(path).parent_path();if(!d.empty())fs::create_directories(d);
    std::ofstream out(path+".new");
    out.precision(9);out<<"TOLL1 "<<c.sunAge<<"\n";out.close();
    if(!out)fail("Cannot save "+path);
    fs::rename(path+".new",path);
}
static const char* phases[]={"crossing","oath","duel","death","silence","rope","choice","dawn","night"};
static const char* moves[]={"stalk","draw","sweep","raise","slam","rest","frenzy","shift","reel"};
inline void traceGame(FILE* trace,const Game& g,const Input& input){
    if(!trace)return;
    const auto& h=g.h;const auto& k=g.k;
    fprintf(trace,"%d,%d,%s,%d,%.4f,%.4f,%.4f,%.4f,%d,%d,%d,%d,%.4f,%.4f,%.4f,%s,%d,%d,%d,%d,%d,%d,%d,%.3f,%s,%d,%d\n",
       g.tick,g.clock,phases[int(g.phase)],g.age,h.p.x,h.p.z,h.facing,g.yawCam,
       h.hp,h.roll,h.swing,h.hit,k.p.x,k.p.z,k.facing,moves[int(k.action)],k.age,k.hp,g.seal,
       g.lit[0],g.lit[1],int(g.waves.size()),g.near,g.sunAge,names(input.held).c_str(),input.dx,input.dy);
}
inline void tracePrayer(FILE* trace,const Game& g){
    if(!trace)return;
    const auto& b=g.prayer;const auto& k=g.k;const auto& h=g.h;
    const char* results[]={"none","interrupted","late","spent"};
    float radius=-1,tower=-1;int passed=0;
    for(auto& w:g.waves){
        if(w.across)tower=max(tower,w.r);
        else{radius=max(radius,w.r);passed+=w.touched;}
    }
    int soundMask=0;
    for(auto& c:g.cues)if(c.id>=Sound::Sever)soundMask|=1<<(int(c.id)-int(Sound::Sever));
    fprintf(trace,"%d,%d,%s,%d,%d,%d,%d,%d,%d,%s,%s,%d,%.5f,%.5f,%.5f,%.4f,%d,%d,%s,%d,%d,%d,%d,%.5f,%d,%.5f,%d,%d,%d,%d,%d\n",
       g.tick,g.clock,phases[int(g.phase)],g.stats.retries+1,b.armed,b.hanging(),g.canInterrupt(),
       b.tick,b.released<0?-1:g.clock-b.released,results[int(b.result)],moves[int(b.atAction)],b.atAge,
       b.contact.x,b.contact.y,b.contact.z,g.prayerDistance(),h.swing,h.hp,moves[int(k.action)],k.age,k.hp,
       g.stats.pulses,int(g.waves.size()),radius,passed,tower,g.stats.waveHits,g.stats.meleeHits,
       g.stats.iframes,g.stats.cover,soundMask);
}
inline void report(const Game& g){
    auto& s=g.stats;
    fprintf(stderr,"tick %d (%.2fs) %s  pos %.3f %.3f  HP %d  keeper %d  sun %.2f  seals %d %d %d\n",
        g.tick,g.tick*DT,phases[int(g.phase)],g.h.p.x,g.h.p.z,g.h.hp,g.k.hp,g.sunAge,g.seal,g.lit[0],g.lit[1]);
    fprintf(stderr,"gate %d  arrival %d  win %d  choice %d  deaths %d  retries %d\n",
        s.opened,s.arrive,s.won,s.finish,s.death,s.retries);
    fprintf(stderr,"attacks %d  landed %d  guarded %d  rolls %d  evaded %d  cover %d  sweeps %d  pulses %d  melee hits %d  wave hits %d\n",
        s.swings,s.landed,s.blocked,s.rolls,s.iframes,s.cover,s.sweeps,s.pulses,s.meleeHits,s.waveHits);
}
struct Live {
    Input i;
    u32 tapped=0;
    bool paused=false,quit=false,full=false;
    // Integration test. Feed an ordinary input tape through the application's
    // own SDL queue, then compare the state the player controls actually saw.
    // These are local process events, never system keypresses or mouse warps.
    void send(Input candidate){
        SDL_Scancode codes[12]={SDL_SCANCODE_W,SDL_SCANCODE_S,SDL_SCANCODE_A,SDL_SCANCODE_D,
            SDL_SCANCODE_SPACE,SDL_SCANCODE_UNKNOWN,SDL_SCANCODE_E,SDL_SCANCODE_UNKNOWN,
            SDL_SCANCODE_R,SDL_SCANCODE_RETURN,SDL_SCANCODE_ESCAPE,SDL_SCANCODE_F};
        u32 changes=i.held^candidate.held;
        auto push=[](SDL_Event& e){
            if(SDL_PushEvent(&e)!=1)fail(string("SDL event queue rejected input. ")+SDL_GetError());
        };
        for(unsigned n=0;n<12;n++){
            u32 mask=1u<<n;
            if(!(mask&changes))continue;
            SDL_Event e{};
            bool down=candidate.held&mask;
            if(mask==Slash||mask==Focus){
                e.type=down?SDL_MOUSEBUTTONDOWN:SDL_MOUSEBUTTONUP;
                e.button.button=mask==Slash?SDL_BUTTON_LEFT:SDL_BUTTON_RIGHT;
                e.button.state=down?SDL_PRESSED:SDL_RELEASED;
            }else{
                e.type=down?SDL_KEYDOWN:SDL_KEYUP;
                e.key.keysym.scancode=codes[n];
                e.key.keysym.sym=SDL_GetKeyFromScancode(codes[n]);
                e.key.state=down?SDL_PRESSED:SDL_RELEASED;
            }
            push(e);
        }
        if(candidate.dx||candidate.dy){
            SDL_Event e{};e.type=SDL_MOUSEMOTION;
            e.motion.xrel=candidate.dx;e.motion.yrel=candidate.dy;push(e);
        }
    }
    void events(Platform& device,const Game& g){
        SDL_Event e;
        while(SDL_PollEvent(&e)){
            if(e.type==SDL_QUIT)quit=true;
            if(e.type==SDL_WINDOWEVENT&&e.window.event==SDL_WINDOWEVENT_FOCUS_LOST){
                paused=true;i={};tapped=0;SDL_SetRelativeMouseMode(SDL_FALSE);
            }
            if(e.type==SDL_KEYDOWN&&!e.key.repeat){
                if(e.key.keysym.sym==SDLK_ESCAPE){
                    if(g.phase==Phase::Choice&&!paused)tapped|=Cancel;
                    else quit=true;
                }
                if(e.key.keysym.sym==SDLK_F11){full=!full;SDL_SetWindowFullscreen(device.window,full?SDL_WINDOW_FULLSCREEN_DESKTOP:0);}
                if(e.key.keysym.sym==SDLK_p){
                    paused=!paused;SDL_SetRelativeMouseMode(SDL_bool(!paused));i={};tapped=0;
                }
            }
            if(e.type==SDL_MOUSEBUTTONDOWN&&paused){paused=false;SDL_SetRelativeMouseMode(SDL_TRUE);continue;}
            if(paused)continue;
            if(e.type==SDL_MOUSEMOTION){i.dx+=e.motion.xrel;i.dy+=e.motion.yrel;}
            if(e.type==SDL_MOUSEBUTTONDOWN||e.type==SDL_MOUSEBUTTONUP){
                unsigned key=e.button.button==SDL_BUTTON_LEFT?Slash:e.button.button==SDL_BUTTON_RIGHT?Focus:0u;
                if(e.type==SDL_MOUSEBUTTONDOWN){i.held|=key;tapped|=key;}else i.held&=~key;
            }
            if(e.type==SDL_KEYDOWN||e.type==SDL_KEYUP){
                unsigned key=0;
                switch(e.key.keysym.scancode){
                    case SDL_SCANCODE_W:key=Advance;break;case SDL_SCANCODE_S:key=Back;break;
                    case SDL_SCANCODE_A:key=Left;break;case SDL_SCANCODE_D:key=Right;break;
                    case SDL_SCANCODE_SPACE:case SDL_SCANCODE_LSHIFT:key=Dodge;break;
                    case SDL_SCANCODE_J:key=Slash;break;case SDL_SCANCODE_E:key=Use;break;
                    case SDL_SCANCODE_Q:key=Focus;break;case SDL_SCANCODE_R:key=Retry;break;
                    case SDL_SCANCODE_RETURN:key=Skip;break;case SDL_SCANCODE_F:key=Cut;break;
                    case SDL_SCANCODE_LEFT:i.dx-=28;break;case SDL_SCANCODE_RIGHT:i.dx+=28;break;
                    default:break;
                }
                if(e.type==SDL_KEYDOWN){i.held|=key;if(!e.key.repeat)tapped|=key;}else i.held&=~key;
            }
        }
    }
    Input next(){Input f=i;f.held|=tapped;tapped=0;i.dx=i.dy=0;return f;}
};
int run(Options opt){
    Controls controls,record;
    Game g;Live live;
    bool replay=!opt.replay.empty();if(replay)controls.read(opt.replay);
    if(opt.frames<0&&replay)opt.frames=int(controls.frames.size());
    if(opt.frames<0&&opt.headless)opt.frames=opt.snaps.empty()?0:*std::max_element(opt.snaps.begin(),opt.snaps.end());
    bool disk=(!opt.headless&&!replay)||!opt.savePath.empty();
    if(opt.savePath.empty())opt.savePath=defaultSave();
    Checkpoint checkpoint=disk&&!opt.fresh?readSave(opt.savePath):Checkpoint{};
    if(opt.load){
        if(!checkpoint.valid)fail("No saved duel at "+opt.savePath);
        g.resume(checkpoint);
    }
    Platform p;Renderer r;Hud hud;
    if(!opt.simulate){
        double start=seconds();
        p.open(opt.headless,opt.full,opt.vsync);live.full=opt.full;
        r.open(opt.native);hud.open();horizon::build(r);abbey::build(r);garden::build(r);memorials::build(r);
        fprintf(stderr,"%d fixed triangles, ready in %.3f s\n",r.triangles,seconds()-start);
    }
    music::Soundscape music;music.open(!opt.headless&&!opt.mute,opt.audioPath);
    FILE* trace=nullptr,*bellTrace=nullptr,*video=nullptr;
    if(!opt.bellTrace.empty()){
        bellTrace=fopen(opt.bellTrace.c_str(),"w");if(!bellTrace)fail("Cannot write bell trace");
        fputs("tick,clock,stage,attempt,armed,hanging,windup,release,elapsed,result,atAction,atAge,cx,cy,cz,distance,swing,hp,attack,ba,bhp,pulses,waves,radius,touched,tower,waveHits,meleeHits,dodged,cover,bellSounds\n",bellTrace);
    }
    if(!opt.trace.empty()){
        trace=fopen(opt.trace.c_str(),"w");if(!trace)fail("Cannot write trace");
        fputs("tick,clock,stage,age,x,z,face,yaw,hp,roll,swing,hit,bx,bz,bface,attack,ba,bhp,seal,west,east,waves,near,sun,held,dx,dy\n",trace);
    }
    if(!opt.videoPath.empty()){
        video=opt.videoPath=="-"?stdout:fopen(opt.videoPath.c_str(),"wb");
        if(!video)fail("Cannot write video");
    }
    int draws=0,lastDraw=-1;
    auto draw=[&](bool force){
        if(opt.simulate)return;
        bool snap=std::find(opt.snaps.begin(),opt.snaps.end(),g.tick)!=opt.snaps.end();
        bool capture=video&&g.tick>=opt.start&&(g.tick-opt.start)%opt.stride==0&&g.tick<opt.frames;
        if(!force&&!snap&&!capture)return;
        Atmos a=makeAtmos(g);
        Mesh& m=r.moving;m.clear();
        memorials::fires(m,g,a);garden::falling(m,g,a);garden::ravens(m,g,a);abbey::changing(m,g);actors::keeper(m,g);actors::player(m,g);actors::effects(m,g,a);souls::tell(m,g,a);prayer::draw(m,g,a);
        r.render(a);hud.render(g,a.camera,checkpoint.valid,live.paused);
        if(snap||capture){
            auto px=readFrame(r.final.fbo);
            if(snap)savePNG(opt.imagePath+std::to_string(g.tick)+".png",px);
            if(capture&&fwrite(px.data(),1,px.size(),video)!=px.size())fail("Video stream failed");
        }
        p.present(r.final.fbo);draws++;lastDraw=g.tick;
    };
    auto advance=[&](){
        music.step(g,g.tick>=opt.start);
        Input input=replay?(g.tick<int(controls.frames.size())?controls.frames[g.tick]:Input{}):live.next();
        if(opt.throughSDL){
            live.send(input);
            live.events(p,g);
            Input actual=live.next();
            if(actual!=input)fail("SDL controls differ at tick "+std::to_string(g.tick));
            input=actual;
        }
        if(!opt.record.empty())record.frames.push_back(input);
        if(checkpoint.valid&&g.phase==Phase::Crossing&&(input.held&Retry))g.resume(checkpoint);
        g.step(input);
        if(g.storeSave){
            checkpoint=g.save;
            if(disk){
                try{save(opt.savePath,g.save);}
                catch(const std::exception& e){
                    fprintf(stderr,"Could not save this duel. %s\n",e.what());
                    if(!opt.savePath.empty()&&replay)throw;
                    checkpoint.valid=false;
                }
            }
            g.storeSave=false;
        }
        if(g.clearSave){
            std::error_code ec;
            if(disk)std::filesystem::remove(opt.savePath,ec);
            if(ec)fprintf(stderr,"Could not clear previous duel. %s\n",ec.message().c_str());
            checkpoint={};g.clearSave=false;
        }
        traceGame(trace,g,input);tracePrayer(bellTrace,g);
    };
    double wall=seconds();draw(!opt.headless);
    double last=seconds(),acc=0;
    while(!live.quit&&(opt.frames<0||g.tick<opt.frames)){
        if(opt.headless){advance();draw(false);continue;}
        bool wasPaused=live.paused;
        live.events(p,g);
        if(wasPaused!=live.paused){
            music.pause(live.paused);
            last=seconds();acc=0;
        }
        if(live.quit)break;
        double now=seconds();
        acc+=min(.13,now-last);last=now;
        if(live.paused){acc=0;draw(true);lastDraw=-1;SDL_Delay(60);continue;}
        while(acc>=1./60&&(opt.frames<0||g.tick<opt.frames)){
            advance();acc-=1./60;
            if(!opt.snaps.empty()||video)draw(false);
        }
        if(lastDraw!=g.tick)draw(true);else SDL_Delay(1);
    }
    if(bellTrace)fclose(bellTrace);if(trace)fclose(trace);if(video&&video!=stdout)fclose(video);
    if(!opt.record.empty())record.write(opt.record);
    music.close();
    report(g);
    double dt=seconds()-wall;fprintf(stderr,"%d renders / %.3f s (%.1f FPS)\n",draws,dt,draws/max(.0001,dt));
    if(!opt.simulate)p.close();
    return 0;
}
int main(int argc,char** argv){try{return run(Options(argc,argv));}catch(const std::exception& e){fprintf(stderr,"The Last Toll: %s\n",e.what());return 2;}}
