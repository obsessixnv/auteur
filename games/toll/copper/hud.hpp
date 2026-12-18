#pragma once
#include "lettering.hpp"
#include "camera.hpp"
struct Hud : Lettering {
    static constexpr float middle=640;
    void vignette(float x,float y,float a=1){
        gradient(0,y-54,1280,54,indigo*0,indigo*(a*.65f));
        gradient(0,y,1280,54,indigo*(a*.65f),indigo*0);
    }
    void rule(P2 p,float width,Ink ink=amber){
        diamond(p,4.2f,4.2f,ink);
        for(int s:{-1,1}){
            line(p+P2{8.f*s,0},p+P2{s*width,0},1,ink*.84f);
            diamond(p+P2{s*(width-5),0},2,2,ink);
        }
    }
    void key(string label,float x,float y,float height=14,Ink color=amber){
        float w=length(label,height,.30f)+17;
        rect(x-w*.5f,y-height*.5f-6,w,height+12,indigo*.91f);
        line({x-.5f*w,y+height*.5f+6},{x+.5f*w,y+height*.5f+6},1.6f,color);
        for(int side:{-1,1})line({x+side*.5f*w,y+height*.5f+5},{x+side*.5f*w,y-height*.5f-4},1,color*.73f);
        line({x-.5f*w,y-height*.5f-6},{x+.5f*w,y-height*.5f-6},1,color*.73f);
        text(label,x,y,height,color,.5f,.30f);
    }
    void hint(string key1,string words,string key2="",string words2="",Ink color=amber,float fade=1){
        float old=alpha;alpha*=fade;
        float h=15;
        auto pairWidth=[&](string a,string b){return length(b,h,.285f)+(a.empty()?0:length(a,h,.30f)+32);};
        float w1=pairWidth(key1,words),w2=words2.empty()?0:pairWidth(key2,words2)+40;
        float x=middle-(w1+w2)*.5f,y=653;
        gradient(x-125,y-24,98,48,indigo*0,indigo*.83f,true);
        gradient(1280-x+27,y-24,98,48,indigo*.83f,indigo*0,true);
        rect(x-27,y-24,w1+w2+54,48,indigo*.83f);
        auto pair=[&](string a,string b,float x){
            if(!a.empty()){
                float k=length(a,h,.30f)+17;
                key(a,x+k*.5f,y,h,color);
                x+=k+15;
            }
            text(b,x,y,h,ivory,0,.285f);
        };
        pair(key1,words,x);
        if(w2>0){
            diamond({x+w1+20,y},2.7f,4.6f,color*.8f);pair(key2,words2,x+w1+40);
        }
        alpha=old;
    }
    void health(const Game& g){
        P2 p={64,55};
        disc(p,26,indigo*.88f);arc(p,26,1.3f,amber);
        for(int s:{-1,1}){
            P2 o=p+P2{0,26.f*s};diamond(o,3.8f,6.1f,amber);
            line(p+P2{0,18.f*s},p+P2{0,33.f*s},1.1f,amber);
        }
        float f=1-g.h.cool/float(rollCD);
        if(f>.001f)arc(p,20.6f,2.1f,f<1?ice*.82f:amber,-PI/2,-PI/2+TAU*f);
        line(p+P2{-10,1},p+P2{10,1},1.5f,ivory);
        line(p+P2{0,-12},p+P2{0,13},1.5f,ivory);
        for(int s:{-1,1}){
            line(p+P2{0,-11},p+P2{9.f*s,1},1.5f,ivory);
            line(p+P2{8.f*s,2},p+P2{0,12},1.5f,ivory);
        }
        diamond(p,3,5,g.h.cool==0?ice:indigo);
        gradient(89,p.y-14,168,28,indigo*.82f,indigo*.25f,true);
        for(int s:{-1,1})line({88,p.y+14*s},{258,p.y+14*s},1,amber*.75f);
        for(int i=0;i<5;i++){
            P2 q={111.f+31.5f*i,p.y};
            diamond(q,12,16,indigo);diamond(q,10,14,amber);
            diamond(q,8.6f,12.3f,indigo);
            if(i<g.h.hp){
                diamond(q,6.92f,10.43f,Ink(0xd34324));diamond(q-P2{0,2},5.7f,7.9f,carmine);
                diamond(q-P2{0,3.54f},2.73f,4.13f,ivory*.83f);
            }else if(i==g.h.hp&&g.hurt>0)diamond(q,7.4f,11.3f,carmine*(g.hurt/46.f));
        }
        diamond({258,p.y},3.9f,4.45f,amber);
    }
    void sunClock(const Game& g){
        float f=g.dusk();
        P2 p={1198,64};
        gradient(1012,25,124,47,indigo*0,indigo*.68f,true);
        gradient(1136,25,144,47,indigo*.68f,indigo*.086f,true);
        line({1146,31},{1146,67},1,amber*.76f);
        diamond({1146,49},2.4f,3.8f,amber);

        arc(p,36,1.05f,amber*.87f,-PI,0,42);
        for(int i=0;i<=12;i++){
            P2 d=turn(-PI+i*PI/12);
            line(p+d*36,p+d*(i%3?32.f:29.f),1.1f,amber);
        }
        line(p+P2{-46,0},p+P2{46,0},1.14f,amber);
        P2 q=p+turn(blend(-PI*.53f,0,f))*24;
        disc(q,8,indigo);
        disc(q,6,f>=1?ice:amber);
        for(int i=0;i<8;i++){
            P2 d=turn(i*PI*.25f);line(q+d*8,q+d*10.4f,1.14f,f>=1?ice:amber);
        }
        int left=int(ceilf(max(0.f,sunset-g.sunAge)));
        string clock=std::to_string(left/60)+":"+(left%60<10?"0":"")+std::to_string(left%60);
        title(f>=1?"NIGHT":"SUNSET",1134,39,12,amber,1,.29f);
        title(f>=1?"ECHO":clock,1134,61,16,f>.85f?carmine:ivory,1,.29f);
    }
    void bar(const Game& g){
        float y=63,w=401;
        float f=sat(g.k.hp/fullKeeper);

        title(g.k.fierce?"THE HOLLOW KEEPER":"THE BELL KEEPER",middle,38,16,g.k.fierce?carmine:ivory,.5f,.27f);
        rect(middle-w*.5f-4,y-6,w+8,12,indigo*.93f);
        for(int s:{-1,1}){
            line({middle-w*.5f-4,y+6*s},{middle+w*.5f+4,y+6*s},1,amber);
            diamond({middle+(w*.5f+9)*s,y},7,7,amber);
            diamond({middle+(w*.5f+9)*s,y},3,4,indigo);
        }
        rect(middle-w*.5f,y-3,w*f,6,g.k.hit>8?ivory:Ink(g.k.fierce?0xff532a:0xc23828));
        rect(middle-w*.5f,y-3,w*f,1.54f,amber*.73f);
        diamond({middle,y},2.2f,4,amber*.8f);
    }
    void marker(const Camera& c,const Game& g,V target,Ink color){
        V a=c.screen(target);V d=(target-g.h.p).flat();
        if(d.len()<2.4f)return;
        float angle=wrap(d.yaw()-g.yawCam);
        bool edge=a.z>1||a.x<61||a.x>1219||a.y<113||a.y>596;
        if(edge){
            float s=angle<0?-1.f:1.f;
            P2 p={middle+s*590,328};
            diamond(p,13,13,indigo*.72f);
            line(p+P2{-4*s,-7},p+P2{5*s,0},2,color);
            line(p+P2{-4*s,7},p+P2{5*s,0},2,color);
            return;
        }
        P2 p={a.x,a.y+3*sinf(g.t()*2)};
        diamond(p,11,15,indigo*.66f);
        diamond(p,8.8f,12.3f,color);diamond(p,6.68f,9.52f,indigo);
        diamond(p,3.3f,5.1f,color);
        line(p+P2{0,13},p+P2{0,23},1.16f,color);
    }
    void banner(string word,float y,Ink c=amber){
        float w=length(word,14,.285f);
        rect(middle-w*.5f-15,y-14,w+30,28,indigo*.83f);
        diamond({middle-w*.5f-16,y},6,14,indigo*.83f);
        diamond({middle+w*.5f+16,y},6,14,indigo*.83f);
        text(word,middle,y,14,c,.5f,.285f);
    }
    void approach(const Game& g,const Camera& cam,bool resume){
        float z=g.h.p.z;
        if(g.age<288){
            alpha=S(254,182,float(g.age));
            gradient(0,0,W,211,indigo*.69f,indigo*0);
            title("THE LAST TOLL",640,103,39,ivory,.5f,.323f);
            rule({640,143},144,amber);
            alpha=1;
        }
        if(resume&&g.age<540){
            key("R",71,112,12);title("RESUME DUEL",98,112,12,ivory,0);
        }
        if(!g.seal){
            if(z<-81){
                hint("WASD","MOVE","MOUSE","LOOK");
                if(g.age>183){
                    key("P",58,679,12);
                    title("GUIDE",86,679,12,ivory,0,.285f);
                }
            }
            else hint("LMB","STRIKE THE WAX SEAL");
            if(z>-84&&z<gateZ-4)marker(cam,g,atGround(0,gateZ)+Y*2.9f,amber);
            return;
        }
        if(!g.gateOpen()){
            for(int i=0;i<2;i++)if(!g.lit[i])marker(cam,g,atGround(i?altarX:-altarX,altarZ)+Y*3.82f,ice);
            if(g.near>=0){
                hint("E","HOLD TO LIGHT THE CENSER");
                float f=g.interaction/36.f;
                if(f>0)rect(510,673,260*f,2.22f,amber);
            }else if(g.nextPulse<0){
                hint("","ENTER THE COURTYARD");
            }else if(z<-59||g.warning>=0||(!g.waves.empty()&&!g.usedRoll&&g.waves.back().r<38)){
                hint("SPACE","DODGE THE WAVE","","OR SHELTER BEHIND STONE",ice);
            }else if(g.lit[0]||g.lit[1])hint("","LIGHT THE OTHER CENSER");
            else hint("","LIGHT BOTH CENSERS TO OPEN THE GATE");
            if(g.warning>=0)banner("BRACE FOR THE TOLL",118,ice);
            else if((g.lit[0]&&g.clock-g.ignite[0]<122)||(g.lit[1]&&g.clock-g.ignite[1]<122))
                banner("DAYLIGHT RESTORED  +8",116,amber);
        }else{
            if(z<-24)marker(cam,g,atGround(0,courtEnd)+Y*3.27f,amber);
            if(g.clock-g.opened<176)banner("THE GATE OPENS",114);
            if(z<-25.f)hint("","ASCEND TO THE BELL KEEPER");
            else hint("",g.dusk()<1?"AT NIGHT THE TOWER JOINS THE FIGHT":"THE TOWER FIGHTS FOR HIM AT NIGHT");
        }
    }
    // A leader tied to the cord teaches this optional target. Move it away
    // from the centre so the keeper and the strike remain readable.
    bool prayerLabel(const Game& g,const Camera& cam){
        if(!g.prayer.hanging()||g.prayerDistance()>5.54f)return false;
        bool close=g.nearPrayer(),blue=g.canInterrupt();
        if(g.age>151&&!blue&&!close)return false;
        if((g.k.action==Action::Draw&&(!close||g.k.actionLength-g.k.age<16))||g.k.action==Action::Sweep)return false;
        V target=prayerAnchor+Y*1.24f,q=cam.screen(target);
        if(q.z>1||q.x<42||q.x>1238||q.y<178||q.y>566||sheltered(g.h.p,prayerAnchor))return false;
        float side=(q.x<231||(q.x>633&&q.x<1049))?1.f:-1.f;
        P2 a={q.x+side*15,q.y-15},elbow=a+P2{side*43,-43};
        P2 p=elbow+P2{side*84,-23};
        Ink c=blue?ice:amber;
        line(a,elbow,1.3f,c);
        line(elbow,elbow+P2{side*164,0},1.26f,c);
        diamond(elbow,3.8f,3.8f,c);
        rect(p.x-81,p.y-22,162,44,indigo*.84f);
        text("PRAYER BELL",p.x,p.y-8,13,ivory,.5f,.219f);
        bool launched=false;
        for(auto& w:g.waves)if(!w.across&&!w.touched)launched=true;
        string sub=blue&&close?"IN REACH":(launched||close)?"WAIT":"ONE CUT";
        text(sub,p.x,p.y+10,11,c,.5f,.231f);
        for(float s:{-1.f,1.f})diamond({p.x+s*61,p.y+10},2.4f,3.1f,c);
        return true;
    }
    void duel(const Game& g,const Camera& cam){
        bar(g);
        auto& k=g.k;
        if(g.towerWarning>=0)banner("NIGHT TOLL",147,ice);
        bool release=k.action==Action::Sweep&&k.age<=10;
        bool urgent=(release||(k.action==Action::Draw&&k.actionLength-k.age<=10))&&g.enemyDistance()<4.25f;
        bool echo=k.action==Action::Rest&&k.previous==Action::Slam&&k.echo&&k.age<38;
        if(k.action==Action::Draw||release)banner(urgent?"DODGE":"SWEEP",104,urgent?ivory:carmine);
        if(echo)banner("ECHO",104,ice);
        if(k.action==Action::Raise)banner(k.echo?"DOUBLE WAVE":"WAVE",104,ice);
        bool landing=k.action==Action::Slam&&k.age<slamContact;
        if(k.action==Action::Draw||k.action==Action::Raise||release||landing||echo){
            Ink color=k.action==Action::Draw||release?carmine:ice;
            int extra=(k.action==Action::Draw||release)?11:slamContact;
            int length=k.actionLength;
            if(landing)length=liftLength;
            if(release)length=k.fierce?fastWindup:normalWindup;
            float f=echo?k.age/38.f:(k.age+float((landing||release)?length:0))/(length+extra);
            float w=87.f;
            rect(middle-w-1,123,w*2+2,4,indigo*.85f);
            for(float side:{-1.f,1.f}){
                line({middle+side*w,125},{middle+side*w*(1-f),125},1.42f,color);
                diamond({middle+side*w*(1-f),125},2.52f,3.54f,ivory);
            }
        }
        if(k.action==Action::Frenzy)banner("THE SECOND TOLL",105,carmine);
        bool show=prayerLabel(g,cam);
        const auto& b=g.prayer;
        if(b.released>=0&&g.clock-b.released<96){
            int age=g.clock-b.released;
            if(b.interrupted()){
                banner("WAVE INTERRUPTED",104,amber);
                hint("","THE KEEPER REELS","LMB","CLOSE IN AND STRIKE");
                return;
            }
            bool late=b.result==Verdict::Late;
            bool warning=urgent||release||echo||g.canInterrupt()||k.action==Action::Draw||k.action==Action::Frenzy;
            banner(late?"TOO LATE  -  BELL SPENT":"BELL SPENT",warning?(g.towerWarning>=0?181:151):104,carmine);
            if(!warning&&late&&age<52&&g.h.hit==0){
                hint("SPACE","DODGE THE MOVING WAVE","","",ice);return;
            }
            if(!warning&&!late&&age<84){
                hint("","THE CORD MUST GLOW BLUE");return;
            }
        }
        if(show&&g.canInterrupt()){
            int timeLeft=landing?slamContact-k.age:liftLength-k.age+slamContact;
            int toContact=g.h.swing<0?17:max(0,17-g.h.swing);
            if(timeLeft<=toContact)hint("SPACE","DODGE THROUGH THE WAVE","","OR TAKE COVER",ice);
            else if(g.nearPrayer())hint("LMB","CUT NOW TO STOP THE WAVE","SPACE","DODGE",ice);
            else hint("","GET CLOSE","LMB","CUT THE BLUE KNOT TO STOP THE WAVE",ice);
            return;
        }
        if(show&&g.age<25){
            hint("LMB","CUT THE CORD ON BLUE","","STOP ONE WAVE");return;
        }
        if(show&&!echo){
            for(auto& w:g.waves)if(!w.across&&!w.touched){
                hint("SPACE","DODGE","","SAVE THE BELL FOR THE NEXT WAVE",ice);return;
            }
        }
        if(show&&g.nearPrayer()&&!echo&&k.action==Action::Stalk&&g.enemyDistance()>4.5f){
            hint("","WAIT FOR BLUE","LMB","CUT THE CORD");return;
        }
        if(echo)hint("","AN ECHO FOLLOWS", "", "",ice);
        else if((release||k.action==Action::Draw)&&g.stats.sweeps<3&&(release||k.phase()>.46f))hint("SPACE","DODGE AS THE HAMMER SWINGS", "", "",carmine);
        else if(g.shield>0)hint("","HE GUARDS DURING THE WINDUP","","STRIKE AFTER",carmine);
        else if(k.action==Action::Rest&&g.stats.landed<5)hint("LMB","HOLD TO CHAIN STRIKES");
        else if(k.action==Action::Raise&&g.stats.pulses<7)hint("SPACE","DODGE THROUGH THE WAVE","","OR TAKE COVER",ice);
        else if(k.action==Action::Draw&&g.stats.sweeps<3)hint("SPACE","DODGE AS THE HAMMER SWINGS", "", "",carmine);
        else if(g.age<272)hint("RMB",g.locked?"UNLOCK CAMERA":"LOCK ON","LMB","STRIKE");
        else if(!g.locked)hint("RMB","LOCK ON");
    }
    void letterbox(float size=56){rect(0,0,W,size,Ink(0x070b13));rect(0,H-size,W,size,Ink(0x070b13));}
    void opening(const Game& g,bool saved){
        letterbox();
        alpha=S(1.47f,2.11f,g.stageTime())*S(5.1f,4.54f,g.stageTime());
        title("THE BELL KEEPER",640,593,28,ivory,.5f,.34f);
        rule({640,621},153,amber);
        alpha=1;
        key("ENTER",1102,692,12);text("SKIP",1163,692,12,ivory,0);
        text(saved?"DUEL SAVED    ESC   QUIT":"CHECKPOINT IN MEMORY",48,692,12,amber,0,.29f);
    }
    void defeat(const Game& g){
        alpha=S(.25f,1.32f,g.stageTime());
        title("YOUR FLAME WENT OUT",640,315,32,ivory,.5f,.23f);
        rule({640,359},194,amber);
        hint("R",g.save.valid?"RETRY THE DUEL":"RETURN TO THE BRIDGE");
        alpha=1;
    }
    void choice(){
        gradient(0,0,W,H,indigo*.09f,indigo*.38f);
        gradient(0,289,W,150,indigo*0,indigo*.84f);
        gradient(0,439,W,281,indigo*.84f,indigo*.97f);
        title("ONE LAST TOLL",640,422,28,ivory,.5f,.26f);
        rule({640,463},151,amber);
        for(int i=0;i<2;i++){
            float x=i?891:389;
            key(i?"F":"E",x,511,14,i?ice:amber);
            text(i?"CUT THE ROPE":"RING THE BELL",x,557,21,i?ice:amber);
            text(i?"SET THE BOUND SOULS FREE":"BRING BACK THE SUN",x,596,13,ivory);
            text(i?"AND LET THE VALLEY SLEEP":"AND TAKE THE KEEPER'S PLACE",x,622,13,ivory);
        }
        line({640,507},{640,633},1,amber*.57f);diamond({640,570},4,7,amber);
        text("ESC   STEP AWAY",640,682,11,amber);
    }
    void ending(const Game& g){
        bool dawn=g.phase==Phase::Dawn;
        letterbox(47);
        float age=g.stageTime();
        alpha=S(9.51f,10.64f,age);
        gradient(0,332,W,343,indigo*0,indigo*.86f);
        title(dawn?"THE NEW KEEPER":"A QUIET SKY",640,513,31,dawn?ivory:ice,.5f,.32f);
        rule({640,553},149,dawn?amber:ice);
        title(dawn?"YOU GIVE THE VALLEY ANOTHER MORNING.":"NO BELL CAN CALL THEM BACK.",640,590,14,ivory);
        title(dawn?"THE NEXT TOLL IS YOURS.":"THE NIGHT BELONGS TO THE FREE.",640,619,14,ivory);
        alpha=S(13.18f,13.92f,age);
        text("ENTER   LINGER       R   NEW PILGRIMAGE       ESC   QUIT",640,696,12,amber);
        alpha=1;
    }
    void paused(const Game& g){
        rect(0,0,W,H,indigo*.77f);
        title("PAUSED",640,167,34);
        rule({640,210},138);
        int n=0;
        for(auto pair:std::array<std::pair<string,string>,8>{{
            {"WASD","MOVE"},{"MOUSE","LOOK"},{"LMB","STRIKE OR HOLD TO CHAIN"},
            {"SPACE","DODGE"},{"RMB","LOCK OR UNLOCK IN A DUEL"},{"E","INTERACT"},
            {"F11","FULLSCREEN"},{"ESC","QUIT TO DESKTOP"}}}){
            float y=266+42*n++;key(pair.first,493,y,13);text(pair.second,566,y,14,ivory,0);
        }
        if(g.phase==Phase::Duel){
            string status=g.prayer.hanging()?"CUT THE PRAYER BELL ON BLUE TO STOP ONE WAVE":"PRAYER BELL SPENT";
            title(status,640,601,13,g.prayer.hanging()?ice:amber);
        }
        hint("P","RETURN");
    }
    void render(const Game& g,const Camera& cam,bool resume,bool pause){
        if(pause){paused(g);flush();return;}
        if(g.canMove()){
            if(g.phase==Phase::Crossing)alpha=S(106,181,float(g.age));
            if(g.linger)alpha=0;
            gradient(0,0,W,127,indigo*.61f,indigo*0);
            health(g);sunClock(g);
            alpha=1;
            if(g.linger&&g.age<epilogueTicks+326)hint("R","NEW PILGRIMAGE","ESC","QUIT");
            if(g.phase==Phase::Crossing)approach(g,cam,resume);
            else if(g.phase==Phase::Duel)duel(g,cam);
            else if(g.phase==Phase::Rope){
                if(g.near==2)hint("E","TAKE THE ROPE");
                else {marker(cam,g,tower+Y*2.54f,amber);hint("","CLAIM THE KEEPER'S ROPE");}
            }
            if(g.covered>0)banner("SHELTERED",568,ice);
            else if(g.rollSuccess>0)banner("EVADED",568,ice);
        }else if(g.phase==Phase::Oath)opening(g,resume);
        else if(g.phase==Phase::Death)defeat(g);
        else if(g.phase==Phase::Choice){alpha=S(.18f,.76f,g.stageTime());choice();alpha=1;}
        else if(g.ending())ending(g);
        else if(g.phase==Phase::Silence){
            alpha=S(0,1.47f,g.stageTime());title("SILENCE",640,576,26,ivory,.5f,.33f);alpha=1;
        }
        flush();
    }
};
