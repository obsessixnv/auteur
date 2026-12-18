#pragma once
#include "math.hpp"

enum Key : unsigned {
    Advance=1, Back=2, Left=4, Right=8, Dodge=16, Slash=32, Use=64,
    Focus=128, Retry=256, Skip=512, Cancel=1024, Cut=2048
};
// A control frame is everything that can affect the player on one 1/60 s step.
struct Input {
    u32 held=0;
    int dx=0,dy=0;
    bool operator==(const Input&)const=default;
};
constexpr float low=-5.28f, gateZ=-71.5f,courtEnd=-25.f;
constexpr float altarZ=-40,altarX=10,ropeZ=14.75f;
constexpr float fullLife=5, fullKeeper=36, sunset=104;
constexpr int introTicks=312, fallTicks=196, epilogueTicks=835;
constexpr int rollLength=36,rollCD=52,swingLength=38;
constexpr int normalWindup=68,fastWindup=56,sweepLength=22;
constexpr int liftLength=100,slamContact=13;
constexpr float sweepReach=3.76f, bladeReach=2.61f;
constexpr V tower={0,1.32f,ropeZ};
constexpr V mark={-.152f,1.32f,14.028f};
inline float floorY(float z){
    if(z<0)return low*(1-ramp(courtEnd,-11,z));
    return 1.32f*ramp(10.3f,14.f,z);
}
inline V atGround(float x,float z){return {x,floorY(z),z};}
struct Obstacle { V p;float w,d,top;bool round; };
inline vector<Obstacle> architecture(){
    vector<Obstacle> b;
    auto post=[&](float x,float z,float r,float h=5){b.push_back({atGround(x,z),r,r,h,true});};
    auto slab=[&](float x,float z,float w,float d,float h=1){b.push_back({atGround(x,z),w,d,h,false});};
    for(float side:{-1.f,1.f}){
        post(3.35f*side,gateZ,.86f,7);
        slab(8.7f*side,courtEnd,5.75f,.91f,9);
        post(3.29f*side,courtEnd,.91f,9);
        for(float z:{-55.f,-47.f,-39.f,-31.f})post(6.75f*side,z,.88f);
        post(altarX*side,altarZ,.82f,1.65f);
        post(5.52f*side,-4.5f,.95f,5.4f);
        post(5.52f*side,4.5f,.95f,4.8f);
        post(3.59f*side,10.96f,.85f,10);
    }
    slab(0,-50,4.28f,5.1f,1.16f);
    return b;
}
inline const auto solids=architecture();
// Keep feet out of the relief around the outer railings. Interior piers
// remain in solids because their shadows intercept the travelling toll.
inline const auto railings=[]{
    vector<Obstacle> b;
    auto foot=[&](float x,float z,float r){b.push_back({atGround(x,z),r,r,1,true});};
    for(float side:{-1.f,1.f}){
        for(float z:{-98.f,-90.f,-82.f,-74.f,-66.f}){
            foot(4.44f*side,z,1.176f);
            foot(3.55f*side,z-.34f,.286f);
        }
        for(int j=0;j<6;j++)foot(14.15f*side,-65+j*8,1.06f);
        for(int j=0;j<5;j++)foot(11.03f*side,-10.89f+5.445f*j,1.057f);
        for(int j:{-1,1})foot(7.71f*side,j*10.91f,1.109f);
        foot(2.59f*side,14.95f,.61f);
        foot(2.7f*side,-99.f,.92f);
    }
    return b;
}();
inline V pushObstacle(V p,const Obstacle& b,float r){
    V d=(p-b.p).flat();
    if(fabsf(d.x)>b.w+r||fabsf(d.z)>b.d+r)return p;
    if(b.round){
        float m=b.w+r;
        if(d.len2()<m*m)return p+(d.len2()>.00001f?d.unit():X)*(m-d.len());
        return p;
    }
    V t=V{clamp(d.x,-b.w,b.w),0,clamp(d.z,-b.d,b.d)};
    V q=d-t;
    if(q.len2()>r*r)return p;
    if(q.len2()>1.e-7f)return p+q.unit()*(r-q.len());
    float a=b.w-fabsf(d.x),c=b.d-fabsf(d.z);
    return p+(a<c?X*copysignf(a+r,d.x):Z*copysignf(c+r,d.z));
}
inline bool sheltered(V from,V to,float r=.01f){
    V v=(to-from).flat();
    for(auto& b:solids){
        V d=(b.p-from).flat();
        float t=dot(d,v)/max(.001f,v.len2());
        if(t<0||t>1)continue;
        V e=d-v*t;
        if(b.round){if(e.len2()<sq(b.w+r))return true;}
        else if(fabsf(e.x)<b.w+r&&fabsf(e.z)<b.d+r)return true;
    }
    return false;
}

enum class Phase { Crossing, Oath, Duel, Death, Silence, Rope, Choice, Dawn, Night };
enum class Action { Stalk, Draw, Sweep, Raise, Slam, Rest, Frenzy, Shift, Reel };
// This small bell is distinct from the final rope in the tower.
constexpr V prayerAnchor={-2.35f,0,-6.10f};
constexpr float prayerReach=2.26f, knotHeight=.93f;
constexpr int dropTicks=15;
enum class Verdict { None, Interrupted, Late, Spent };
struct Prayer {
    bool armed=false,pending=false;
    int released=-1,tick=-1,atAge=-1;
    Action atAction=Action::Stalk;
    Verdict result=Verdict::None;
    V contact,fallDir;
    bool hanging()const{return armed&&released<0;}
    bool interrupted()const{return result==Verdict::Interrupted;}
};
struct Game;
namespace actors {inline bool cutsCord(const Game&,V& contact);}
enum class Sound {
    Step,Roll,Whoosh,Clash,Flesh,Shield,Hit,Alarm,Peal,Crash,Thump,Growl,
    Light,Open,Chain,Safe,Chime,Reverse,Wave,Death,Victory,Break,Ring,End,Tick,Chant,Viol,Drone,Pluck,FrameDrum,LargeDrum,Crow,Sever,Rescue,Clunk,Rattle,Count
};
enum class FX { Ember,Spark,Wind,Azure,Scarlet,Dust,Stone,Shard,Shade,Gold,Feather };
struct Cue {Sound id;V p;float volume;};
struct Spark {V p,v;FX type;float life,total,size,weight,phase;};
struct Wave {
    V p;float r,speed;bool across=false,touched=false;
};
struct Hero {
    V p=atGround(0,-94),v,rollDir,force;
    float facing=0,step=0,blend=0;
    int hp=int(fullLife),roll=-1,cool=0,hit=0,immune=0,swing=-1,combo=0,buffer=0;
    int duelRolls=0,chain=0;
    float deflect=0;
    bool connected=false;
    bool invulnerable()const{return (roll>=1&&roll<=24)||immune>0;}
};
struct Keeper {
    V p=atGround(0,2.1f);
    float facing=PI,step=0,blend=0;
    int hp=int(fullKeeper),age=0,actionLength=1,cycle=0,lastWave=-1000,hit=0,bounce=0;
    V retreat;
    bool contact=false,fierce=false,echo=false;
    Action action=Action::Stalk,previous=Action::Stalk;
    float groundReach()const{
        float length=1.48f;
        V f=yaw(facing);
        for(auto& post:solids)if(post.round&&fabsf(post.p.z)<10.3f){
            V d=post.p-p;float parallel=dot(f,d),across=dot(cross(Y,f),d);
            if(parallel>0&&fabsf(across)<post.w+.14f){
                float contact=parallel-sqrtf(sq(post.w+.14f)-sq(across));
                length=min(length,max(.52f,contact-.12f));
            }
        }
        return length;
    }
    V impact()const{return p+yaw(facing)*groundReach();}
    bool armored()const{return action==Action::Draw||action==Action::Raise||action==Action::Frenzy;}
    float phase()const{return sat(float(age)/max(1,actionLength));}
    float arc()const{return ::blend(-1.86f,1.95f,smooth(phase()));}
};
struct Checkpoint {
    float sunAge=0;
    bool valid=false;
};
struct Stats {
    int death=0,retries=0,swings=0,landed=0,blocked=0,rolls=0,waveHits=0,meleeHits=0,
        iframes=0,cover=0,pulses=0,sweeps=0,rituals=0,opened=-1,arrive=-1,won=-1,finish=-1;
};
struct Game {
    Hero h;
    Keeper k;
    Prayer prayer;
    Phase phase=Phase::Crossing;
    int tick=0,age=0,clock=0,freeze=0;
    float sunAge=0;
    float yawCam=0,pitchCam=-.065f,autoYaw=0,aimBias=0;
    V arriveAtRope;
    float arriveFacing=0;
    bool linger=false;
    bool locked=false,usedMove=false,usedLook=false,usedRoll=false,usedSwing=false;
    int lastMouse=-1000;
    bool seal=false,lit[2]{},pass=false;
    int shatter=-1,opened=-1,ignite[2]={-1,-1};
    int warning=-1,warningSpan=100,nextPulse=-1;
    int interaction=0,near=-1;
    int shake=0,burn=0,hurt=0,glint=0;
    int rollSuccess=0,covered=0,shield=0,slain=0,prelude=0;
    int towerWarning=-1,towerDeadline=-1;
    u32 last=0,pending=0;
    vector<Wave> waves;
    vector<Spark> sparks;
    vector<Cue> cues;
    Checkpoint save;
    Stats stats;
    bool storeSave=false,clearSave=false,resumed=false;
    Rng dice{76315};
    float t()const{return clock*DT;}
    float stageTime()const{return age*DT;}
    float dusk()const{return sat(sunAge/sunset);}
    bool ending()const{return phase==Phase::Dawn||phase==Phase::Night;}
    bool finished()const{return ending()&&age>=epilogueTicks;}
    bool inFight()const{return phase==Phase::Duel||phase==Phase::Oath||phase==Phase::Silence||(phase==Phase::Death&&save.valid);}
    bool canMove()const{return phase==Phase::Crossing||phase==Phase::Duel||phase==Phase::Rope||linger;}
    bool canInterrupt()const{
        return phase==Phase::Duel&&(k.action==Action::Raise||(k.action==Action::Slam&&k.age<slamContact));
    }
    float prayerDistance()const{return (h.p-prayerAnchor).flat().len();}
    bool nearPrayer()const{
        return phase==Phase::Duel&&prayer.hanging()&&prayerDistance()<=prayerReach&&!sheltered(h.p,prayerAnchor);
    }
    bool gateOpen()const{return lit[0]&&lit[1];}
    float enemyDistance()const{return (k.p-h.p).flat().len();}
    void sound(Sound id,V p,float volume=1){cues.push_back({id,p,volume});}
    void particles(V p,FX type,int count,float power=1,V bias=O){
        for(int i=0;i<count;i++){
            V v=randomUnit(dice)*dice.f(.15f,1.f)*power+bias;
            float life=dice.f(.18f,.76f);
            float weight=6.f,size=dice.f(.008f,.031f);
            switch(type){
                case FX::Ember:case FX::Gold:weight=-1.42f;life*=2.6f;break;
                case FX::Dust:weight=-.11f;life*=1.24f;size*=1.72f;break;
                case FX::Wind:weight=.12f;life*=.61f;break;
                case FX::Azure:weight=2.6f;break;
                case FX::Stone:case FX::Shard:weight=9;life*=1.9f;size*=2.8f;break;
                case FX::Feather:weight=.63f;life*=4;size*=3.2f;break;
                case FX::Shade:weight=-1.6f;life*=2.6f;size*=2;break;
                default:break;
            }
            sparks.push_back({p,v,type,life,life,size,weight,dice.f(0,TAU)});
        }
    }
    void setPhase(Phase p){phase=p;age=0;interaction=0;near=-1;}
    void act(Action a,int duration){k.previous=k.action;k.action=a;k.age=0;k.actionLength=duration;k.contact=false;}
    V bound(V p,float r,bool boss=false)const{
        if(boss||phase==Phase::Duel||phase==Phase::Oath){
            p.x=clamp(p.x,-10.65f+r,10.65f-r);
            p.z=clamp(p.z,-10.49f+r,10.14f-r);
        }else{
            p.z=clamp(p.z,-99.f+r,16.3f-r);
            if(!seal)p.z=min(p.z,gateZ-.32f-r);
            if(!gateOpen()||clock-opened<54)p.z=min(p.z,courtEnd-.34f-r);
            if(phase==Phase::Night&&linger)p.z=min(p.z,11.44f);
            if(phase==Phase::Rope||linger)p.z=max(p.z,-10.51f+r);
            float w=p.z<-65?4.16f:p.z<courtEnd?13.75f:p.z<-10.8f?4.3f:p.z<10.35f?10.65f:2.99f;
            if(fabsf(p.x)>w-r){
                if(p.z<-65&&fabsf(p.x)>4.4f)p.z=-65+r;
                else if(p.z>10.35f&&fabsf(p.x)>3.3f)p.z=10.35f-r;
                else p.x=clamp(p.x,-w+r,w-r);
            }
        }
        // The small casting has a footprint, but never provides wave cover.
        if(prayer.hanging())p=pushObstacle(p,{prayerAnchor,.45f,.45f,1,true},boss?r:r+.10f);
        for(auto& b:railings)p=pushObstacle(p,b,r);
        for(auto& b:solids)p=pushObstacle(p,b,r);
        p.y=floorY(p.z);
        return p;
    }
    void enterDuel(bool intro){
        h=Hero{};h.p=atGround(0,-8.6f);h.immune=30;
        k=Keeper{};prayer=Prayer{};prayer.armed=!intro;waves.clear();sparks.clear();freeze=0;
        shake=burn=hurt=glint=rollSuccess=covered=shield=0;
        seal=pass=lit[0]=lit[1]=true;
        shatter=opened=ignite[0]=ignite[1]=clock-300;
        warning=nextPulse=towerDeadline=towerWarning=-1;
        pitchCam=-.163f;yawCam=aimBias=autoYaw=0;locked=true;
        sunAge=save.sunAge;
        setPhase(intro?Phase::Oath:Phase::Duel);
        if(intro)sound(Sound::Peal,k.p,.87f);
        else sound(Sound::Growl,k.p);
    }
    void resume(Checkpoint s){
        save=s;resumed=true;
        enterDuel(false);
    }
    void hit(V origin,bool wave){
        if(h.hp<=0||h.immune>0)return;
        if(h.invulnerable()){
            stats.iframes++;rollSuccess=46;
            sound(Sound::Safe,h.p,.8f);
            particles(h.p+Y*.77f,FX::Gold,19,2.f);
            return;
        }
        if(wave)stats.waveHits++;else stats.meleeHits++;
        h.hp--;h.hit=29;h.immune=75;
        h.roll=h.swing=-1;h.buffer=0;h.force=(h.p-origin).flat().unit()*(wave?6.f:8.f);
        hurt=46;shake=max(shake,wave?18:26);freeze=max(freeze,wave?3:6);
        particles(h.p+Y,FX::Scarlet,39,4.2f,h.force*.26f);
        sound(Sound::Hit,h.p);
        if(h.hp==0){
            stats.death++;setPhase(Phase::Death);h.force={};
            sound(Sound::Death,h.p);
        }
    }
    void wavesStep(){
        for(auto& w:waves){
            float lastR=w.r;
            w.r+=DT*w.speed;
            if(!w.touched&&h.hp>0){
                float d=w.across?w.p.z-h.p.z:(h.p-w.p).flat().len();
                if(d>=lastR-.62f&&d<=w.r+.26f){
                    w.touched=true;
                    V start=w.across?atGround(h.p.x,w.p.z):w.p;
                    if(sheltered(start,h.p)){
                        stats.cover++;covered=54;sound(Sound::Safe,h.p,.55f);
                        particles(h.p+Y*.46f,FX::Azure,10,1.4f);
                    }else hit(start,true);
                }
            }
        }
        std::erase_if(waves,[](auto& w){return w.r>(w.across?(w.p.z>0?21.f:43.f):28.f);});
    }
    void breakSeal(){
        seal=true;shatter=clock;
        V p=atGround(0,gateZ)+Y*1.35f;
        shake=18;freeze=5;glint=11;
        sound(Sound::Chain,p);particles(p,FX::Shard,90,6.6f);particles(p,FX::Gold,68,4.8f);
    }
    void deathOfKeeper(){
        k.hp=0;setPhase(Phase::Silence);stats.won=tick;slain=clock;
        freeze=12;shake=28;glint=13;
        h.hit=0;h.force=O;h.v=O;
        waves.clear();sound(Sound::Victory,k.p);
        particles(k.p+2.42f*Y,FX::Gold,164,5.f);
        particles(k.p+2*Y,FX::Shard,74,5.1f);
    }
    // Hero and keeper advance on the same beat. Resolve the cut *after*
    // the keeper. A slam that made contact this tick is already in flight.
    // No wave, tower or damage state is edited here.
    void resolvePrayer(){
        if(!prayer.pending)return;
        auto& b=prayer;
        b.pending=false;b.released=clock;b.tick=tick;
        b.atAction=k.action;b.atAge=k.age;
        b.fallDir=ry(h.combo?.62f:-.62f)*(prayerAnchor-h.p).flat().unit();
        sound(Sound::Sever,b.contact);
        particles(b.contact,FX::Spark,26,2.52f,Y*.83f);
        if(canInterrupt()){
            b.result=Verdict::Interrupted;
            k.echo=false;act(Action::Reel,96);
            sound(Sound::Rescue,prayerAnchor+Y);
            particles(k.p+2.05f*Y,FX::Azure,61,3.54f,Y*1.1f);
            particles(b.contact,FX::Gold,23,1.67f);
            shake=max(shake,9);
        }else{
            bool launched=(k.action==Action::Slam||(k.action==Action::Rest&&k.previous==Action::Slam));
            for(auto& w:waves)if(!w.across)launched=true;
            b.result=launched?Verdict::Late:Verdict::Spent;
            sound(Sound::Clunk,prayerAnchor+Y);
        }
    }
    void strikeCheck(){
        if(h.connected||h.swing<11||h.swing>23)return;
        const float weapon=blend(1.37f,-1.37f,smooth((h.swing-10)/13.f))*(h.combo?-1.f:1.f);
        if(!seal&&h.p.z>gateZ-2.85f&&fabsf(h.p.x)<3.27f&&cosf(h.facing+weapon)>.56f){
            h.connected=true;breakSeal();
        }else if(phase==Phase::Duel){
            if(nearPrayer()&&actors::cutsCord(*this,prayer.contact)){
                h.connected=true;prayer.pending=true;return;
            }
            V d=k.p-h.p;
            if(d.len()>bladeReach||fabsf(wrap(d.yaw()-h.facing-weapon))>.57f||sheltered(h.p,k.p))return;
            h.connected=true;
            V p=k.p-d.unit()*.61f+Y*1.52f;
            if(k.armored()){
                k.bounce=10;freeze=3;shield=52;stats.blocked++;
                h.force=-d.unit()*1.72f;shake=max(shake,7);
                particles(p,FX::Spark,30,4.f);
                sound(Sound::Shield,p);
            }else{
                int dealt=k.action==Action::Rest?2:1;
                k.hp-=dealt;k.hit=13;freeze=dealt==2?5:3;shake=max(shake,10);stats.landed++;
                sound(Sound::Clash,p);sound(Sound::Flesh,p,.56f);
                particles(p,FX::Spark,36,5.f,d.unit());
                particles(p,FX::Scarlet,20,3.8f);
                if(k.hp<=0)deathOfKeeper();
            }
        }
    }
    void newSwing(){
        h.swing=0;h.connected=false;h.buffer=0;
        h.combo=h.chain>0?!h.combo:0;h.chain=65;
        usedSwing=true;stats.swings++;
        if(nearPrayer()&&prayerDistance()<enemyDistance())h.facing=(prayerAnchor-h.p).yaw();
        else if(phase==Phase::Duel&&enemyDistance()<4.25f)h.facing=(k.p-h.p).yaw();
        if(!seal&&h.p.z>gateZ-3.1f)h.facing=0;
    }
    void stepHero(Input i,u32 pressed){
        V f=yaw(yawCam),s=cross(Y,f);
        V wish=(f*(bool(i.held&Advance)-bool(i.held&Back))+s*(bool(i.held&Right)-bool(i.held&Left))).unit();
        if(wish.len2()>.5f)usedMove=true;
        auto dec=[](int& n){if(n>0)--n;};
        dec(h.cool);dec(h.hit);dec(h.immune);dec(h.chain);dec(h.buffer);
        if(h.roll>=0&&++h.roll>=rollLength)h.roll=-1;
        if(h.swing>=0&&++h.swing>=swingLength)h.swing=-1;
        if(pressed&Dodge)h.buffer=10;
        if(h.buffer&&!h.cool&&!h.hit&&(h.swing<0||h.swing>=18)){
            h.rollDir=wish.len2()>.5f?wish:(phase==Phase::Duel?-f:yaw(h.facing));
            h.cool=rollCD;h.roll=0;h.buffer=0;h.swing=-1;h.chain=0;
            h.deflect=0;
            if(phase==Phase::Duel&&enemyDistance()<4.25f&&dot(h.rollDir,(k.p-h.p).unit())>.965f)
                h.deflect=h.duelRolls%2?-1.f:1.f;
            ++h.duelRolls;
            h.facing=h.rollDir.yaw();stats.rolls++;usedRoll=true;sound(Sound::Roll,h.p);
        }
        if(((i.held|pressed)&Slash)&&h.swing<0&&h.roll<0&&!h.hit&&!h.buffer)newSwing();
        bool close=phase==Phase::Duel&&enemyDistance()<3.78f;
        if(h.roll<0&&h.swing<0&&!h.hit){
            float target=h.facing;
            if(close&&locked)target=(k.p-h.p).yaw();
            else if(wish.len2()>.5f)target=wish.yaw();
            else if(locked)target=yawCam;
            h.facing=stepAngle(h.facing,target,.232f);
        }
        float speed=phase==Phase::Crossing?3.77f:3.98f;
        if(h.hit>7)speed=0;
        if(h.swing>=0)speed*=h.swing<24?.18f:.52f;
        if(interaction>0)speed*=.17f;
        h.v=mix(h.v,wish*speed,h.hit?.23f:.26f);
        V old=h.p,d=(h.v+h.force)*DT;
        h.force*=.865f;
        if(h.roll>=0){
            float u=h.roll/float(rollLength);
            d=h.rollDir*(.047f+.135f*sq(sinf(PI*(u+.079f))));
            if(h.deflect!=0&&phase==Phase::Duel){
                // A fencer cannot somersault through the keeper. Glance off a planted foot.
                V to=(k.p-h.p).flat();
                float close=S(2.46f,1.67f,to.len());
                V flank=cross(Y,h.rollDir)*h.deflect;
                d+=flank*(.35f*close*d.len());
            }
            h.v=O;
            if(h.roll%3==0)particles(h.p+Y*.18f,FX::Dust,3,.6f);
            if(h.roll%2==0)particles(h.p+Y*.73f,FX::Wind,3,.49f);
        }
        if(h.swing>=0){
            if(h.swing==9)sound(Sound::Whoosh,h.p);
            if(h.swing>6&&h.swing<20&&(!close||enemyDistance()>1.89f))d+=yaw(h.facing)*.046f;
        }
        h.p=bound(h.p+d,.36f);
        if(phase==Phase::Duel)h.p=bound(pushObstacle(h.p,{k.p,1.31f,1.31f,4,true},.36f),.36f);
        float speedNow=(h.p-old).flat().len()/DT;
        float oldPhase=h.step;
        if(h.roll<0)h.step+=min(speedNow,4.f)*DT*3.54f;
        h.blend=blend(h.blend,h.roll<0?sat(speedNow/2.5f):0.f,.22f);
        if(int(h.step/PI)!=int(oldPhase/PI)){
            sound(Sound::Step,h.p,.62f+.13f*h.blend);
            particles(h.p+Y*.1f,FX::Dust,4,.63f);
        }
        strikeCheck();
    }
    void ritual(Input i){
        if(seal&&h.p.z>-67.6f&&nextPulse<0&&!gateOpen())nextPulse=clock+128;
        if(!gateOpen()&&nextPulse>=0){
            if(clock==nextPulse-warningSpan){warning=clock;sound(Sound::Alarm,atGround(0,-25),.95f);}
            if(clock>=nextPulse){
                warning=-1;nextPulse=clock+(dusk()<1?475:322);
                V p=atGround(0,-26.35f);
                waves.push_back({p,0,8.35f,true,false});stats.pulses++;
                sound(Sound::Wave,p);shake=7;
            }
        }
        near=-1;
        for(int s=0;s<2;s++){
            V p=atGround(s==0?-altarX:altarX,altarZ);
            if(!lit[s]&&(h.p-p).len()<2.45f)near=s;
        }
        if(near>=0&&(i.held&Use)&&h.roll<0&&!h.hit&&h.swing<0){
            V p=atGround(near==0?-altarX:altarX,altarZ)+Y*1.52f;
            h.facing=stepAngle(h.facing,(p-h.p).yaw(),.23f);
            if(++interaction>=36){
                lit[near]=true;ignite[near]=clock;interaction=0;stats.rituals++;
                particles(p,FX::Gold,62,2.15f,Y*1.41f);sound(Sound::Light,p);
                h.hp=min(int(fullLife),h.hp+1);sunAge=max(0.f,sunAge-8);
                shake=7;glint=7;
                if(gateOpen()){
                    opened=clock;warning=-1;nextPulse=-1;stats.opened=tick;
                    sound(Sound::Open,atGround(0,courtEnd));shake=19;
                }
            }
        }else interaction=0;
        if(h.p.z>-10){
            save={sunAge,true};storeSave=true;stats.arrive=tick;
            enterDuel(true);
        }
    }
    void towerAtNight(){
        if(dusk()<1)return;
        if(towerDeadline<0)towerDeadline=clock+223;
        if(clock==towerDeadline-118){
            towerWarning=clock;sound(Sound::Peal,tower,.8f);
        }
        if(clock>=towerDeadline){
            V p=atGround(0,10.02f);
            waves.push_back({p,0,6.65f,true,false});stats.pulses++;
            shake=13;sound(Sound::Wave,p);towerWarning=-1;towerDeadline=clock+740;
        }
    }
    void changeRange(){
        V away=(k.p-h.p).flat().unit();
        float best=-1;
        V choose=away;
        for(float angle:{.91f,-.91f,1.44f,-1.44f,.14f}){
            V d=ry(angle)*away;
            V test=k.p;
            for(int i=0;i<20;i++)test=bound(test+d*.19f,.79f,true);
            float score=(test-h.p).len()+.48f*(test-k.p).len()-.14f*test.len();
            if(score>best){best=score;choose=d;}
        }
        k.retreat=choose;act(Action::Shift,59);sound(Sound::Thump,k.p,.87f);
    }
    V routeToPlayer(V delta)const{
        V chase=delta.unit();
        // Circle tangents around the nearest pier that blocks the approach.
        float nearest=100;
        V original=chase;
        for(auto& b:solids)if(b.round&&fabsf(b.p.z)<10.4f){
            V w=(b.p-k.p).flat();
            float t=dot(w,original),l=dot(w,cross(Y,original));
            float radius=b.w+.841f;
            if(t<=0||t>=delta.len()||fabsf(l)>=radius||t>=nearest)continue;
            nearest=t;
            float offset=asinf(sat(radius/max(w.len(),.01f)));
            float sign=l>0?-1.f:1.f;
            chase=yaw(w.yaw()+sign*(offset+.043f));
        }
        if(prayer.hanging()){
            V w=(prayerAnchor-k.p).flat();
            float t=dot(w,chase),l=dot(w,cross(Y,chase));
            if(w.len()<1.46f&&t>0&&fabsf(l)<1.265f){
                float arc=asinf(sat(1.265f/w.len()));
                chase=yaw(w.yaw()+(l>0?-arc:arc));
            }
        }
        return chase;
    }
    void stepKeeper(){
        ++k.age;if(k.hit>0)--k.hit;if(k.bounce>0)--k.bounce;
        V delta=(h.p-k.p).flat();
        float theta=delta.yaw(),d=delta.len();
        V old=k.p;
        if(k.hp<=fullKeeper*.5f&&!k.fierce&&(k.action==Action::Stalk||k.action==Action::Rest)){
            k.fierce=true;act(Action::Frenzy,106);
            sound(Sound::Peal,k.p,.92f);shake=17;
        }
        switch(k.action){
            case Action::Stalk:{
                k.facing=stepAngle(k.facing,theta,.081f);
                if(k.age>24&&(clock-k.lastWave>390||k.cycle%3==0)&&
                   (d>5.34f||k.cycle%3==0)&&clock-k.lastWave>242){
                    act(Action::Raise,liftLength);k.lastWave=clock;k.cycle++;
                    k.echo=k.fierce||dusk()>=1;
                    sound(Sound::Alarm,k.p);break;
                }
                if(d<3.12f&&k.age>26&&!sheltered(k.p,h.p,.03f)){
                    act(Action::Draw,k.fierce?fastWindup:normalWindup);
                    k.cycle++;sound(Sound::Growl,k.p);break;
                }
                if(d>2.12f||sheltered(k.p,h.p,.046f)){
                    V chase=routeToPlayer(delta);
                    float speed=(k.fierce?2.54f:2.12f)+.28f*dusk();
                    k.p=bound(k.p+chase*(speed*DT),.79f,true);
                }
                break;
            }
            case Action::Draw:
                if(k.age==k.actionLength-10)sound(Sound::Tick,k.p,.86f);
                if(k.age<k.actionLength-20)k.facing=stepAngle(k.facing,theta,.06f);
                if(k.age>=k.actionLength){act(Action::Sweep,sweepLength);sound(Sound::Whoosh,k.p,1.45f);}
                break;
            case Action::Sweep:{
                if(k.age<=8&&d>1.92f)k.p=bound(k.p+yaw(k.facing)*.057f,.79f,true);
                float diff=wrap(theta-k.facing-k.arc());
                if(!k.contact&&fabsf(diff)<.45f&&d<sweepReach&&!sheltered(k.p,h.p,.046f)){
                    k.contact=true;hit(k.p,false);
                }
                if(k.age>=k.actionLength){act(Action::Rest,k.fierce?81:98);stats.sweeps++;}
                break;
            }
            case Action::Raise:
                k.facing=stepAngle(k.facing,theta,.051f);
                if(k.age>=k.actionLength){act(Action::Slam,42);sound(Sound::Whoosh,k.p);}
                break;
            case Action::Slam:
                if(k.age==slamContact){
                    V p=k.impact();
                    waves.push_back({p,0,k.fierce?8.21f:7.25f,false,false});stats.pulses++;
                    sound(Sound::Crash,p);sound(Sound::Wave,p);
                    particles(p+Y*.18f,FX::Azure,112,4.3f,Y*1.15f);particles(p,FX::Stone,27,3.5f,Y*2);
                    shake=24;burn=15;
                }
                if(k.age>=k.actionLength)act(Action::Rest,100);
                break;
            case Action::Reel:
                if(k.age>=k.actionLength)act(Action::Stalk,0);
                break;
            case Action::Rest:
                if(k.echo&&k.previous==Action::Slam&&k.age==38){
                    V p=k.impact();
                    waves.push_back({p,0,8.62f,false,false});stats.pulses++;
                    sound(Sound::Wave,p);shake=10;burn=7;
                    particles(p+Y*.22f,FX::Azure,54,3.3f);
                }
                if(k.age>=k.actionLength){
                    if(k.cycle%3==0&&d<4.2f)changeRange();
                    else act(Action::Stalk,0);
                }
                break;
            case Action::Shift:{
                k.facing=stepAngle(k.facing,theta,.053f);
                float rate=.137f*sq(sinf(k.phase()*PI));
                k.p=bound(k.p+k.retreat*rate,.79f,true);
                if(k.age%4==0)particles(k.p,FX::Dust,6,1.37f,-k.retreat*.91f);
                if(k.age>=k.actionLength)act(Action::Stalk,0);
                break;
            }
            case Action::Frenzy:
                if(k.age==59){
                    particles(k.p+Y*2.7f,FX::Scarlet,106,4.f);shake=23;glint=9;
                    sound(Sound::Growl,k.p);
                }
                if(k.age>=k.actionLength){k.lastWave=-1000;k.cycle=0;changeRange();}
                break;
        }
        V moved=k.p-old;
        float speedNow=moved.flat().len()/DT;
        k.blend=blend(k.blend,sat(speedNow/1.49f),.18f);
        float oldStep=k.step;k.step+=speedNow*DT*2.2f;
        if(int(k.step/PI)!=int(oldStep/PI)){sound(Sound::Thump,k.p,.7f);particles(k.p,FX::Dust,9,.97f);}
    }
    void handleCamera(Input i,u32 pressed){
        if(phase==Phase::Duel&&(pressed&Focus)){locked=!locked;aimBias=0;}
        if(i.dx||i.dy){lastMouse=clock;usedLook=true;}
        float x=.0034f*clamp(float(i.dx),-175,175),y=-.00292f*clamp(float(i.dy),-175,175);
        if(locked&&phase==Phase::Duel){
            float target=(k.p-h.p).yaw();
            aimBias=clamp(aimBias+x,-.94f,.94f);
            if(clock-lastMouse>44)aimBias*=.915f;
            yawCam=stepAngle(yawCam,target+aimBias,min(.071f,.004f+.21f*fabsf(wrap(target+aimBias-yawCam))));
            pitchCam=clamp(pitchCam+y,-.62f,.32f);
            if(clock-lastMouse>60)pitchCam=blend(pitchCam,-.155f,.068f);
        }else{
            yawCam=wrap(yawCam+x);
            pitchCam=clamp(pitchCam+y,-.86f,.69f);
        }
    }
    void restart(Input i){
        int old=tick;
        *this=Game{};
        tick=old;last=i.held;clearSave=true;
    }
    void step(Input i){
        tick++;cues.clear();
        u32 pressed=i.held&~last;last=i.held;
        if(freeze>0){pending|=pressed;--freeze;return;}
        pressed|=pending;pending=0;
        ++clock;++age;
        for(int* n:{&shake,&burn,&glint,&hurt,&rollSuccess,&covered,&shield})if(*n>0)--*n;
        for(auto& p:sparks){
            p.p+=p.v*DT;p.v.y-=p.weight*DT;p.v*=.984f;
            if(p.p.y<floorY(p.p.z)){p.p.y=floorY(p.p.z);p.v.y=fabsf(p.v.y)*.45f;p.v*=.72f;}
            p.life-=DT;
        }
        std::erase_if(sparks,[](auto& s){return s.life<=0;});
        if(prayer.released>=0&&clock-prayer.released==dropTicks){
            sound(Sound::Rattle,prayerAnchor);
            particles(prayerAnchor+Y*.07f,FX::Dust,17,1.42f,Y*.29f);
            particles(prayerAnchor+Y*.08f,FX::Spark,12,2.18f,Y*.54f);
        }
        if(linger&&(pressed&Retry)){restart(i);return;}
        if(canMove()){
            handleCamera(i,pressed);
            if(phase!=Phase::Rope&&!linger)sunAge+=DT;
            stepHero(i,pressed);
            if(phase==Phase::Crossing)ritual(i);
            else if(phase==Phase::Duel){towerAtNight();stepKeeper();resolvePrayer();}
            else if(phase==Phase::Rope){
                near=(h.p-tower).flat().len()<2.5f?2:-1;
                if(near==2&&(pressed&Use)){
                    arriveAtRope=h.p;arriveFacing=h.facing;
                    h.v=h.force=O;h.roll=h.swing=-1;h.cool=0;
                    setPhase(Phase::Choice);sound(Sound::Chime,tower);
                }
            }
            if(h.hp>0)wavesStep();if(h.hp==0)waves.clear();
        }else if(phase==Phase::Oath){
            if(age==143){shake=23;particles(k.p,FX::Dust,60,2.6f);sound(Sound::Thump,k.p);}
            if(age==225)sound(Sound::Growl,k.p);
            if(age>=introTicks||(pressed&(Skip|Use|Dodge|Slash))){
                setPhase(Phase::Duel);prayer.armed=true;locked=true;pitchCam=-.162f;yawCam=0;
            }
        }else if(phase==Phase::Death){
            if(age>48&&(pressed&(Retry|Use|Skip))){
                stats.retries++;
                if(save.valid)enterDuel(false);
                else {
                    Stats keep=stats;int old=tick;*this=Game{};stats=keep;tick=old;last=i.held;
                }
            }
        }else if(phase==Phase::Silence){
            if(h.swing>=0&&++h.swing>=swingLength)h.swing=-1;
            if(age>41&&age<165)particles(k.p+Y*(1.3f+sin(age*.071f)),FX::Gold,4,1.4f,Y*1.13f);
            if(age==96){sound(Sound::Break,k.p);shake=17;}
            if(age>=fallTicks||(age>64&&(pressed&(Skip|Use)))){
                setPhase(Phase::Rope);locked=false;yawCam=0;pitchCam=.054f;
                h.cool=0;h.facing=0;h.swing=-1;h.roll=-1;h.v=O;
                sound(Sound::Chime,tower);
            }
        }else if(phase==Phase::Choice){
            V old=h.p;
            h.p=mix(arriveAtRope,mark,S(0,42,float(age)));
            h.p.y=floorY(h.p.z);h.facing=lerpAngle(arriveFacing,(tower-mark).yaw(),S(0,37,float(age)));
            h.step+=(h.p-old).len()*3.54f;h.blend=blend(h.blend,sat((h.p-old).len()/DT*.38f),.27f);
            if(pressed&Cancel){setPhase(Phase::Rope);}
            else if(age>41&&(pressed&(Use|Cut|Slash))){
                bool ring=pressed&Use;setPhase(ring?Phase::Dawn:Phase::Night);
                stats.finish=tick;h.facing=(tower-h.p).yaw();
                if(ring)sound(Sound::Reverse,h.p);
            }
        }else if(ending()){
            if(phase==Phase::Night&&age==43)sound(Sound::Whoosh,h.p);
            if(phase==Phase::Night&&age>=68&&age<147){
                float old=h.p.z;
                h.p.z=blend(mark.z,9.33f,S(68,146,float(age)));
                h.p.y=floorY(h.p.z);h.step-=fabsf(h.p.z-old)*3.54f;
                h.blend=blend(h.blend,sat(fabsf(h.p.z-old)/DT*.34f),.31f);
                h.facing=stepAngle(h.facing,0,.03f);
            }
            if(age==55){
                bool daylight=phase==Phase::Dawn;
                sound(daylight?Sound::Ring:Sound::Break,tower);shake=34;glint=19;
                particles(tower+Y*1.5f,daylight?FX::Gold:FX::Shard,135,4.7f);
            }
            if(age==164&&phase==Phase::Night){
                shake=42;sound(Sound::Crash,tower);glint=12;
                particles(tower+Y*.41f,FX::Stone,178,7.23f,Y*4.04f);
                particles(tower+Y*1.03f,FX::Azure,172,8.52f,Y*1.88f);
            }
            if(phase==Phase::Dawn&&age>=145&&age<246){
                float old=h.p.x;
                h.p.x=blend(mark.x,-.986f,S(145,245,float(age)));
                h.facing=stepAngle(h.facing,.14f,.02f);
                h.step+=fabsf(h.p.x-old)*3.54f;h.blend=blend(h.blend,sat(fabsf(h.p.x-old)/DT),.28f);
            }
            if(age==267&&phase==Phase::Dawn){
                sound(Sound::Peal,tower,.73f);
                particles(h.p+Y*1.48f,FX::Gold,148,3.55f,Y*1.09f);
            }
            if(age==323&&phase==Phase::Dawn)sound(Sound::Light,h.p,.94f);
            if(age==270)sound(Sound::End,tower);
            if(age>=epilogueTicks&&(pressed&(Skip|Use))){
                linger=true;locked=false;pitchCam=-.146f;yawCam=PI;h.facing=PI;h.blend=0;
            }
            if(age>=epilogueTicks&&(pressed&Retry)){
                restart(i);
            }
        }
    }
};
