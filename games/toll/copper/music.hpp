#pragma once
#include "game.hpp"
#include "platform.hpp"
#include <memory>

namespace music {
constexpr int rate=48000,block=rate/60;
constexpr float tickRate=1.f/rate;
struct Sample {
    vector<float> data;
    void size(float duration){data.assign(int(duration*rate)+2,0);}
    // Exponentially damping partial with attack and an optional plucked / struck pitch transient.
    void mode(float hz,float amplitude,float decay,float attack=.0008f,float at=0,float bend=0,float relaxation=.04f){
        int n=min<int>(data.size()-int(at*rate),int(8*decay*rate));
        if(n<=0)return;
        float gain=amplitude,phase=0,step=TAU*hz/rate,pitch=TAU*bend/rate;
        float damping=expf(-1/(rate*decay)),settle=expf(-1/(rate*relaxation));
        int offset=int(at*rate);
        for(int i=0;i<n;i++){
            data[offset+i]+=sinf(phase)*gain*sat(i/(attack*rate));
            phase+=step+pitch;if(phase>TAU)phase-=TAU;else if(phase<0)phase+=TAU;
            gain*=damping;pitch*=settle;
        }
    }
    void noise(Rng& g,float gain,float decay,float lo,float hi,float attack=.001f,float at=0){
        int offset=int(at*rate),n=min<int>(data.size()-offset,int(8*decay*rate));
        float low=0,high=0,dh=1-expf(-TAU*hi/rate),dl=1-expf(-TAU*lo/rate);
        float damper=expf(-1.f/(rate*decay));
        for(int i=0;i<n;i++){
            high+=dh*(g.f(-1,1)-high);low+=dl*(high-low);
            data[i+offset]+=gain*(high-low)*sat(i/(attack*rate));
            gain*=damper;
        }
    }
    void bell(float root,float gain,float decay,float at=0){
        // Hum, prime, tierce, quint and nominal. Slightly split partials beat after the attack.
        constexpr float notes[][3]={
            {.5f,.52f,1.3f},{1,.64f,1.12f},{1.19f,.43f,.73f},{1.498f,.37f,.86f},
            {2.01f,.45f,.68f},{2.54f,.28f,.42f},{3.17f,.16f,.49f},{4.24f,.091f,.182f},
            {4.92f,.1f,.22f},{6.67f,.076f,.14f},{8.445f,.056f,.083f},{11.59f,.034f,.064f}};
        for(auto& row:notes){
            float f=root*row[0],a=gain*row[1],t=decay*row[2];
            mode(f,a*.69f,t,.007f,at,.91f,.057f);
            mode(f*1.00136f+.32f,a*.31f,t*.84f,.004f,at);
        }
    }
    void steel(float f,float gain,float decay,float at=0){
        for(float n:{1.f,1.284f,1.947f,2.52f,3.376f,5.487f,7.23f})
            mode(f*n,gain/sqrtf(n),decay/sqrtf(n),.00074f,at,n*3.f,.012f);
    }
    void finish(){
        int n=int(data.size());
        for(int i=max(0,n-7100);i<n;i++)data[i]*=smooth(float(n-1-i)/7100);
    }
};
struct Instruments {
    array<Sample,int(Sound::Count)> clips;
    Rng q{782137};
    Sample& make(Sound id,float duration){
        auto& m=clips[int(id)];m.size(duration);return m;
    }
    void cast(){
        {auto& s=make(Sound::Step,.41f);
            s.mode(91,.17f,.042f,.002f,0,45);s.mode(158,.067f,.036f);
            s.noise(q,.84f,.046f,63,680,.004f);s.noise(q,.16f,.028f,2104,6100,.002f,.031f);
            for(int i=0;i<5;i++)s.mode(1421+i*88,.016f,.038f,.001f,.028f+i*.009f);
        }
        {auto& s=make(Sound::Roll,.88f);
            s.noise(q,.77f,.174f,176,1680,.064f);s.noise(q,.38f,.16f,2000,5300,.14f,.02f);
            s.mode(56,.24f,.084f,.006f,.25f,71,.025f);
            s.noise(q,.92f,.079f,85,514,.006f,.263f);
            s.steel(462,.018f,.099f,.317f);
        }
        {auto& s=make(Sound::Whoosh,.47f);
            s.noise(q,1.23f,.077f,212,1900,.055f);
            s.noise(q,.37f,.055f,2374,10300,.051f,.027f);
            s.mode(123,.246f,.071f,.058f,0,453,.044f);
            s.mode(335,.074f,.093f,.046f,0,1331,.032f);
        }
        {auto& s=make(Sound::Clash,1.52f);
            s.steel(515,.146f,.196f);s.steel(912,.055f,.337f,.006f);
            s.mode(91,.41f,.064f,.001f,0,181,.011f);
            s.noise(q,.67f,.047f,711,11616);s.noise(q,1.44f,.083f,65,913);
        }
        {auto& s=make(Sound::Flesh,.612f);
            s.mode(68,.39f,.08f,.001f,0,77,.031f);s.mode(123,.19f,.041f);
            s.noise(q,1.58f,.064f,112,1712);s.noise(q,.84f,.037f,300,3402,.001f,.045f);
        }
        {auto& s=make(Sound::Shield,1.76f);
            s.steel(846,.136f,.41f);s.steel(1101,.081f,.48f,.019f);
            s.noise(q,.47f,.034f,2200,12500);s.mode(184,.32f,.048f);
        }
        {auto& s=make(Sound::Hit,1.27f);
            s.mode(48,.67f,.169f,.001f,0,155,.032f);
            s.mode(92,.23f,.153f,.003f,.01f,71,.024f);
            s.noise(q,2.16f,.105f,44,1140);s.noise(q,.67f,.057f,781,5921,.002f,.028f);
            s.steel(328,.072f,.251f,.043f);
        }
        {auto& s=make(Sound::Alarm,2.9f);
            s.bell(246.94f,.217f,.957f);
            s.mode(493.88f,.116f,1.15f,.79f,0,-66,.27f);
            s.noise(q,.68f,.61f,160,1693,.84f);
        }
        {auto& s=make(Sound::Peal,7.8f);
            s.bell(146.84f,.386f,2.21f);s.noise(q,1.42f,.176f,43,549,.012f);
            s.steel(628,.041f,.315f);
        }
        {auto& s=make(Sound::Crash,3.44f);
            s.mode(41,.694f,.25f,.003f,0,106,.026f);
            s.mode(72,.254f,.196f,.003f,.04f,87,.039f);
            s.noise(q,3.1f,.251f,32,390);s.noise(q,.92f,.095f,617,3960);
            s.bell(131,.21f,.631f,.021f);
            for(int i=0;i<23;i++)s.noise(q,.13f,.073f,724,5760,.001f,q.f(.06f,.55f));
        }
        {auto& s=make(Sound::Thump,.71f);
            s.mode(51,.334f,.105f,.002f,0,104,.012f);s.noise(q,1.5f,.081f,62,654);
            s.steel(232,.036f,.16f,.035f);
        }
        {auto& s=make(Sound::Growl,1.73f);
            s.noise(q,1.51f,.377f,75,557,.24f);
            for(int i=1;i<13;i++){
                float a=i==4||i==7?.126f:.085f;
                s.mode(60.2f*i,a,.51f,.23f,0,15*i,.37f);
                s.mode(61.67f*i,a*.69f,.42f,.2f,0,12*i,.36f);
            }
            s.steel(238,.058f,.39f,.36f);
        }
        {auto& s=make(Sound::Light,3.1f);
            s.bell(440,.184f,.63f);s.bell(660,.132f,.55f,.15f);
            s.mode(880,.092f,.69f,.23f,.24f);s.noise(q,.48f,.18f,250,7089,.17f);
        }
        {auto& s=make(Sound::Open,3.65f);
            s.noise(q,2.71f,.79f,24,318,.125f);
            for(int i=0;i<16;i++){
                float t=.089f*i;
                s.mode(74,.183f,.078f,.002f,t,27);
                s.noise(q,.59f,.062f,237,3199,.005f,t);
                s.steel(313,.025f,.14f,t+.032f);
            }
            s.mode(48,.41f,.196f,.002f,1.45f,89);
            s.bell(196,.108f,.69f,1.46f);
        }
        {auto& s=make(Sound::Chain,1.97f);
            s.noise(q,1.43f,.091f,228,5200);
            s.mode(75,.43f,.124f,.002f,0,68);
            for(int i=0;i<18;i++)s.steel(q.f(627,1251),.066f,.15f,q.f(.001f,.67f));
        }
        {auto& s=make(Sound::Safe,.979f);
            s.mode(716,.119f,.203f,.025f,0,-160,.053f);
            s.mode(1061,.059f,.234f,.017f,.048f,-168,.052f);
            s.noise(q,.37f,.139f,2160,8510,.055f);
        }
        {auto& s=make(Sound::Chime,4.27f);s.bell(293.66f,.236f,1.02f);s.mode(880,.074f,.85f,.25f,.214f);}
        {auto& s=make(Sound::Reverse,1.33f);
            s.bell(146,.39f,.267f);
            std::reverse(s.data.begin(),s.data.begin()+43000);
            std::fill(s.data.begin()+43000,s.data.end(),0);
            s.noise(q,.74f,.5f,175,1796,.85f);
        }
        {auto& s=make(Sound::Wave,2.9f);
            s.noise(q,1.78f,.51f,61,558,.072f);
            s.noise(q,.51f,.29f,1503,4600,.084f,.057f);
            s.mode(47,.245f,.566f,.045f,0,113,.38f);
            s.mode(91,.094f,.51f,.062f,.175f,228,.341f);
            s.mode(147,.09f,.69f,.19f,.06f,130,.48f);
        }
        {auto& s=make(Sound::Death,6.32f);
            s.bell(110,.29f,1.52f);s.mode(73.4f,.24f,1.23f,.31f);
            s.mode(146.8f,.17f,1.16f,.36f,.25f,24,.23f);
            s.mode(138,.081f,.91f,.25f,.399f);
        }
        {auto& s=make(Sound::Victory,6.77f);
            s.bell(196,.26f,1.53f);s.bell(293.66f,.16f,1.35f,.48f);
            s.mode(98,.25f,1.37f,.17f);s.noise(q,1.34f,.44f,36,397,.055f);
        }
        {auto& s=make(Sound::Break,2.46f);
            s.noise(q,.82f,.066f,516,13935);s.mode(241,.34f,.079f,.002f,0,513,.02f);
            for(int i=0;i<35;i++)s.mode(q.f(1357,4161),.046f,.16f,.001f,q.f(.037f,.69f));
            s.noise(q,.84f,.56f,116,3615,.31f,.06f);
        }
        {auto& s=make(Sound::Ring,11.86f);
            s.bell(146.832f,.52f,3.02f);
            s.bell(220,.237f,2.1f,1.91f);s.bell(293.66f,.198f,2.48f,3.72f);
            s.mode(45,.41f,.36f,.01f,0,75,.045f);
            s.noise(q,1.46f,.234f,47,670);
        }
        {auto& s=make(Sound::End,7.31f);
            s.bell(440,.17f,1.56f);s.bell(587.33f,.132f,1.34f,.74f);
            s.bell(880,.107f,1.85f,1.49f);
        }
        {auto& s=make(Sound::Tick,.42f);s.mode(630,.092f,.08f);s.noise(q,.27f,.036f,2000,9550);}
        // Three source pitches for the continuously arranged score.
        {auto& s=make(Sound::Chant,5.1f);
            for(int i=1;i<=16;i++){
                float hz=220.f*i;
                float amp=.67f/i+.26f*expf(-sq((hz-710)/174))+.118f*expf(-sq((hz-1195)/183));
                s.mode(hz,amp*.51f,1.34f,.53f,0,-5.f*i,.15f);
                s.mode(hz*1.0021f,amp*.33f,1.28f,.59f,0,-2.f*i,.21f);
                s.mode(hz*.9963f,amp*.16f,1.71f,.43f,0,-7.f*i,.16f);
            }
            for(size_t i=0;i<s.data.size();i++)s.data[i]*=(.93f+.07f*sinf(.00063f*i))*S(5.1f,3.17f,i*tickRate);
        }
        {auto& s=make(Sound::Viol,3.16f);
            for(int i=1;i<13;i++){
                float amplitude=.58f/i*(i%2?1.f:.61f);
                s.mode(146.832f*i,amplitude,.91f,.13f);
                s.mode(146.51f*i,amplitude*.71f,1.05f,.24f,0,1.2f,.21f);
            }
            s.noise(q,.034f,.426f,700,2713,.178f);
        }
        {auto& s=make(Sound::Drone,8.75f);
            for(float ratio:{.5f,1.f,1.5f,2.f}){
                s.mode(110*ratio,.29f/ratio,3.74f,1.12f);
                s.mode(110.53f*ratio,.152f/ratio,3.12f,.93f);
            }
            for(size_t i=0;i<s.data.size();i++)s.data[i]*=S(8.72f,6.44f,i*tickRate);
        }
        {auto& s=make(Sound::Pluck,3.85f);
            s.mode(293.66f,.43f,.615f,.005f,0,1.6f);
            s.mode(294.31f,.26f,.58f,.003f,0,1.2f);
            s.mode(588.1f,.15f,.419f,.004f);s.mode(882.4f,.086f,.299f,.002f);
            s.mode(1181,.061f,.186f);s.mode(1469,.03f,.114f);s.noise(q,.13f,.029f,2104,7757);
        }
        {auto& s=make(Sound::FrameDrum,.83f);
            s.mode(114,.34f,.149f,.001f,0,114,.019f);s.mode(197,.178f,.111f,.002f);
            s.noise(q,.43f,.069f,186,3480);s.noise(q,.26f,.136f,2200,8100);
        }
        {auto& s=make(Sound::LargeDrum,1.57f);
            s.mode(49,.56f,.214f,.003f,0,84,.026f);s.mode(77.8f,.237f,.217f,.004f);
            s.mode(127,.156f,.164f);s.noise(q,1.22f,.13f,76,1061);
        }
        {auto& s=make(Sound::Crow,1.33f);
            s.noise(q,.39f,.166f,553,1845,.066f);
            for(int i=1;i<7;i++)s.mode(482*i,.109f/i,.147f,.069f,0,192*i,.142f);
        }
        // Snap the fibres first. A clean interruption climbs to the fifth,
        // a missed chance damps immediately. The stone impact is timed in Game.
        {auto& s=make(Sound::Sever,.63f);
            s.noise(q,.84f,.021f,1148,9187);s.noise(q,.41f,.063f,1915,6290,.003f,.019f);
            s.mode(618,.195f,.059f,.001f,0,792,.014f);
            s.steel(925,.055f,.117f,.018f);
        }
        {auto& s=make(Sound::Rescue,4.52f);
            s.bell(587.33f,.281f,1.12f);s.bell(880,.143f,.88f,.161f);
            s.mode(111,.26f,.244f,.004f,0,417,.089f);
            s.noise(q,.78f,.287f,92,1902,.028f);
            s.mode(1760,.043f,.93f,.13f,.069f);
        }
        {auto& s=make(Sound::Clunk,1.15f);
            s.bell(587.33f,.273f,.119f);
            s.mode(207,.233f,.132f,.003f,0,188,.083f);
            s.noise(q,.38f,.072f,266,3418,.016f);
        }
        {auto& s=make(Sound::Rattle,1.77f);
            s.mode(132,.187f,.077f,.002f,0,77,.031f);
            s.noise(q,.65f,.063f,155,2018);
            for(float at:{0.f,.148f,.232f,.276f}){
                float vol=.104f*expf(-at*6);
                s.steel(296,vol,.24f,at);s.bell(587.33f,vol*.81f,.25f,at+.013f);
            }
        }
        for(auto& c:clips)c.finish();
    }
};
struct Reverb {
    // Orthogonal eight-line feedback network. High frequencies decay faster than lows.
    array<vector<float>,8> lines;
    array<int,8> index{};
    array<float,8> smooth{};
    vector<float> early;
    int pos=0;
    void open(){
        int taps[]={2111,2531,2969,3217,3907,4201,4651,5077};
        for(int i=0;i<8;i++)lines[i].resize(taps[i]);
        early.resize(4096);
    }
    void tick(float input,float& l,float& r){
        float v[8];float sum=0;
        for(int i=0;i<8;i++){
            float u=lines[i][index[i]];
            smooth[i]+=(u-smooth[i])*.57f;
            v[i]=smooth[i];sum+=v[i];
        }
        for(int i=0;i<8;i++){
            lines[i][index[i]]=input*(i%2?.32f:-.32f)+(v[i]-.25f*sum)*.798f;
            if(++index[i]==int(lines[i].size()))index[i]=0;
        }
        l+=(v[0]+v[1]-v[3]+v[5]-v[6])*.253f+
           early[(pos-1148)&4095]*.162f+early[(pos-2774)&4095]*.103f;
        r+=(v[2]+v[0]-v[4]+v[7]-v[1])*.253f+
           early[(pos-1526)&4095]*.156f+early[(pos-3293)&4095]*.107f;
        early[pos]=input;pos=(pos+1)&4095;
    }
};
struct Voice {
    const Sample* sample;
    float cursor,speed,left,right,send;
};
struct Soundscape {
    Instruments orchestra;
    vector<Voice> voices;
    Reverb hall;
    Rng rng{317},wind{13521};
    SDL_AudioDeviceID device=0;
    std::ofstream wav;
    uint32_t bytes=0;
    float breezeL=0,breezeR=0,rumble=0,prevL=0,prevR=0,dcL=0,dcR=0;
    float pressure=0,storm=0,master=.74f;
    Phase previous=Phase::Crossing;
    int section=0;
    bool enabled=false,priming=true;
    int dry=0,full=0;
    int16_t tail[2]{};
    double cursor=0;
    float queueMean=1500.f;
    // The soundcard and simulation clocks do not necessarily run in lockstep.
    // Leave the sample rate alone through normal queue jitter. For persistent
    // drift, vary only the submission rate to SDL, smoothing over many blocks.
    // This is downstream of both the synthesizer and the optional WAV sink.
    void submit(const int16_t* out){
        unsigned queued=SDL_GetQueuedAudioSize(device);
        if(!queued&&!priming){
            ++dry;SDL_PauseAudioDevice(device,1);priming=true;
        }
        if(queued>rate*4/8){
            ++full;SDL_PauseAudioDevice(device,1);
            SDL_ClearQueuedAudio(device);priming=true;queued=0;
        }
        if(priming){cursor=0;queueMean=1500;}
        else queueMean=blend(queueMean,queued*.25f,.028f);
        float offset=queueMean-1500.f;
        double shift=min(.022f,max(0.f,fabsf(offset)-205.f)/30500.f);
        double speed=1.+std::copysign(shift,double(offset));
        int16_t adjusted[2*(block+32)];
        int count=0;
        while(cursor<=block-1){
            int a=int(floor(cursor)),b=min(block-1,a+1);
            float f=float(cursor-a);
            for(int ch=0;ch<2;ch++){
                float value=a<0?tail[ch]:out[2*a+ch];
                adjusted[count++]=int16_t(blend(value,out[2*b+ch],f));
            }
            cursor+=speed;
        }
        cursor-=block;
        tail[0]=out[2*block-2];tail[1]=out[2*block-1];
        SDL_QueueAudio(device,adjusted,count*sizeof(int16_t));
        if(priming&&queued>=2*block*4u){
            priming=false;SDL_PauseAudioDevice(device,0);
        }
    }
    void header(){
        auto word=[&](uint32_t t,int n=4){for(int i=0;i<n;i++)wav.put(char(t>>(i*8)));};
        wav.seekp(0);wav.write("RIFF",4);word(36+bytes);wav.write("WAVEfmt ",8);word(16);
        word(1,2);word(2,2);word(rate);word(rate*4);word(4,2);word(16,2);
        wav.write("data",4);word(bytes);
    }
    void open(bool live,const string& file){
        if(!live&&file.empty())return;
        if(!file.empty()){wav.open(file,std::ios::binary);if(!wav)fail("Cannot open WAV");header();}
        orchestra.cast();hall.open();voices.reserve(96);
        if(live){
            SDL_AudioSpec want{};want.freq=rate;want.channels=2;want.format=AUDIO_S16SYS;want.samples=512;
            if(SDL_InitSubSystem(SDL_INIT_AUDIO)==0)device=SDL_OpenAudioDevice(nullptr,0,&want,nullptr,0);
            if(!device)fprintf(stderr,"Audio unavailable: %s\n",SDL_GetError());
        }
        enabled=device||wav.is_open();
    }
    void pause(bool paused){
        if(device&&!priming)SDL_PauseAudioDevice(device,paused?1:0);
    }
    void close(){
        if(device){
            fprintf(stderr,"Audio started. Empty queue %d, resync %d\n",dry,full);
            SDL_CloseAudioDevice(device);device=0;
        }
        if(wav.is_open()){header();wav.close();}
    }
    void play(Sound id,float gain,float pitch=1,float pan=0,float room=.73f){
        if(gain<.0005f)return;
        pan=clamp(pan,-.97f,.97f);
        voices.push_back({&orchestra.clips[int(id)],0,pitch,
            gain*sqrtf(.5f-.5f*pan),gain*sqrtf(.5f+.5f*pan),gain*room});
    }
    static float pitch(int note,int base){return exp2f((note-base)/12.f);}
    void arrange(const Game& g){
        if(g.phase!=previous){
            previous=g.phase;
            if(previous==Phase::Duel||g.ending()||g.phase==Phase::Death||g.phase==Phase::Silence)section=0;
        }
        bool combat=g.phase==Phase::Duel,quiet=g.phase==Phase::Death||g.phase==Phase::Silence;
        float strength=quiet?.18f:combat?.96f:.72f;
        if(g.tick==0)play(Sound::Peal,.51f,.75f,.39f,.91f);
        if(!combat&&!g.ending()&&g.tick%1013==330)play(Sound::Crow,.23f,rng.f(.82f,1.f),rng.sign()*.68f);
        if(section%360==0){
            int roots[4]={38,34,41,33};int note=roots[(section/360)%4];
            if(g.phase==Phase::Dawn)note=38;
            play(Sound::Drone,.164f*strength,pitch(note,45),-.14f,1.06f);
            play(Sound::Drone,.071f*strength,pitch(note+7,45),.23f,1.f);
        }
        if(!quiet){
            int beat=combat?32:48,n=section/beat,b=n%32;
            const int song[32]={
                62,0,69,65,64,0,57,0,58,65,0,62,60,0,0,0,
                57,0,62,64,65,0,69,0,67,65,64,0,61,0,57,0};
            const int chant[8]={57,53,55,50,53,57,52,49};
            if(section%beat==0){
                int note=song[b];
                if(g.phase==Phase::Dawn&&note==65)note=66;
                if(note)play(Sound::Pluck,.144f*strength*(b%4?.64f:.96f),pitch(note,62),b%2?.47f:-.36f,.94f);
                if(b%4==0){
                    int f=chant[b/4]+(g.ending()?12:0);
                    if(g.phase==Phase::Dawn&&f==65)f++;
                    play(Sound::Chant,.116f*strength,pitch(f,57),.22f,1.51f);
                    play(Sound::Chant,.064f*strength,pitch(f+7,57),-.46f,1.33f);
                }
                if(combat){
                    int bass[]={38,34,41,33};
                    int base=bass[b/8];
                    float heat=g.k.fierce?1.32f:1;
                    play(Sound::Viol,.112f*heat,pitch(base+(b%4==3?7:0),50),-.19f);
                    if(b%4==0||b%8==5)play(Sound::LargeDrum,.38f*heat,b%8?.97f:.86f,0);
                    if(b%4==2||b%8==7)play(Sound::FrameDrum,.18f*heat,b%8==7?1.2f:.86f,.24f);
                }
            }
            if(combat&&g.k.fierce&&section%beat==beat/2&&b%4!=3)
                play(Sound::FrameDrum,.107f,1.17f,-.41f);
        }
        ++section;
    }
    void step(const Game& g,bool write){
        if(!enabled)return;
        arrange(g);
        for(auto& cue:g.cues){
            V offset=cue.p-g.h.p;
            float distance=offset.len();
            float pan=dot(offset,cross(Y,yaw(g.yawCam)))/max(2.f,distance);
            float attenuation=1/sqrtf(1+sq(distance*.104f));
            bool tune=int(cue.id)>=int(Sound::Light)||cue.id==Sound::Peal||cue.id==Sound::Alarm;
            float variation=tune?1.f:rng.f(.911f,1.089f);
            if(cue.id==Sound::Whoosh&&cue.volume>1.3f)variation*=.653f;
            if(cue.id==Sound::Step)pan=int(g.h.step/PI)%2?.29f:-.29f;
            if(tune)attenuation=max(.51f,attenuation);
            play(cue.id,cue.volume*attenuation,variation,pan*.73f,.78f+.37f*(1-attenuation));
        }
        float proximity=0;
        for(auto& w:g.waves){
            float d=fabsf((w.across?w.p.z-g.h.p.z:(w.p-g.h.p).len())-w.r);
            proximity+=expf(-.43f*d);
        }
        storm=blend(storm,min(1.f,proximity),.46f);
        float t=g.tick*DT;
        float air=.108f+.049f*sinf(t*.521f)+.024f*sinf(1.11f+t*1.583f)+.58f*storm;
        float tremor=.139f+.13f*g.dusk()+.49f*storm;
        float room=.78f;
        int16_t out[block*2];
        float buf[block][3]{};
        for(auto& v:voices){
            const auto& d=v.sample->data;
            // Silence only the keeper's unfinished windup. A moving wave and
            // the tower each have their own distinct sample and continue.
            bool damp=g.k.action==Action::Reel&&v.sample==&orchestra.clips[int(Sound::Alarm)];
            for(int i=0;i<block;i++){
                if(v.cursor>=d.size()-1)break;
                int a=int(v.cursor);
                float y=blend(d[a],d[a+1],v.cursor-a);
                if(damp)y*=1.f-float(i)/block;
                buf[i][0]+=y*v.left;buf[i][1]+=y*v.right;buf[i][2]+=y*v.send;
                v.cursor+=v.speed;
            }
            if(damp)v.cursor=float(d.size());
        }
        std::erase_if(voices,[](auto& v){return v.cursor>=v.sample->data.size()-1;});
        for(int i=0;i<block;i++){
            float l=buf[i][0],r=buf[i][1];
            breezeL+=.068f*(wind.f(-1,1)-breezeL);
            breezeR+=.052f*(wind.f(-1,1)-breezeR);
            rumble+=.011f*(wind.f(-1,1)-rumble);
            l+=breezeL*air+rumble*tremor;
            r+=breezeR*air+rumble*tremor;
            hall.tick(buf[i][2]*room,l,r);
            float lp=l-prevL+.9977f*dcL,rp=r-prevR+.9977f*dcR;
            prevL=l;prevR=r;dcL=lp;dcR=rp;
            float peak=max(fabsf(lp),fabsf(rp));
            pressure=max(peak,pressure*.99978f);
            float amp=master/(1.f+.25f*max(0.f,pressure-.63f));
            auto clip=[&](float v){float a=v*amp;return int16_t(32100.f*a/sqrtf(1+a*a));};
            out[2*i]=clip(lp);out[2*i+1]=clip(rp);
        }
        if(write&&wav.is_open()){
            wav.write(reinterpret_cast<char*>(out),sizeof(out));bytes+=sizeof(out);
            if(!wav)fail("WAV write error");
        }
        if(device)submit(out);
    }
};
} // namespace music
