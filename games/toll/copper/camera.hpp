#pragma once
#include "render.hpp"
#include "game.hpp"
inline Atmos makeAtmos(const Game& g){
    Atmos a;
    auto& h=g.h;auto& k=g.k;
    float t=g.t(),age=g.stageTime();
    a.hero=h.p;a.enemy=k.p;
    a.veil=g.phase==Phase::Duel?2.f:g.canMove()||g.phase==Phase::Silence||g.phase==Phase::Death?1.f:0.f;
    a.enemyRadius=g.inFight()?1.f:0.f;
    a.t=t;a.dusk=g.dusk();a.blood=k.fierce&&g.inFight()?.36f:0;
    a.damage=sq(g.hurt/46.f);a.flash=.32f*sq(g.glint/13.f);a.lightning=.73f*g.burn/15;
    Camera& c=a.camera;
    float cg=g.yawCam,pitch=g.pitchCam;
    bool fight=g.inFight();
    float d=g.enemyDistance();
    float close=S(6.6f,1.64f,d);
    if(fight&&g.locked)cg-=.084f+.605f*close;
    V front=yaw(cg),right=cross(Y,front);
    float boom=fight?4.04f+.126f*close:3.41f;
    float shoulder=fight?.686f:.73f;
    V target=h.p+Y*(fight?1.31f+.096f*close:1.26f)+right*shoulder;
    V origin=target-look(cg,pitch)*boom;
    origin.y=max(origin.y,floorY(origin.z)+.48f);
    c.fov=(fight?60.f+3.f*close:55.f)*PI/180;
    c.pointAt(origin,target);
    if(g.phase==Phase::Oath){
        float f=age/(introTicks*DT);
        if(age<1.4167f){
            float j=age/1.4167f;
            V p=mix(V{2.1f,11.02f,3.3f},V{.61f,11.93f,6.51f},j);
            c.pointAt(p,{0,15.076f,14.61f},-.028f+.038f*j);
            c.fov=(52.f+4.f*j)*PI/180;
        }else{
            float j=ramp(1.4167f,5.2f,age);
            V a0={4.9f,2.1f,-2.61f},a1={2.48f,.63f,-1.62f},a2={-1.36f,1.56f,-.89f};
            V p=mix(mix(a0,a1,smooth(j*1.94f)),a2,S(.37f,.94f,j));
            V center=k.p+Y*blend(1.274f,2.582f,S(.13f,.71f,j));
            c.pointAt(p,center,-.038f+.061f*j);
            c.fov=(57.f-15.f*smooth(j))*PI/180;
        }
        a.lightning=pulse(f,.394f,.452f,.58f);
        a.flash=.42f*pulse(age,1.332f,1.416f,1.58f);
        a.fade=max(S(.08f,0,f),S(.958f,1,f));
    }
    if(g.phase==Phase::Death){
        V p=h.p+Y*(1.84f+smooth(age*.31f)*3.1f)-front*3.4f+right*(.6f+smooth(age*.4f)*1.69f);
        c.pointAt(p,h.p+Y*.6f,-.03f);
        a.fade=.64f*S(.48f,1.91f,age);
    }
    if(g.phase==Phase::Silence){
        a.blood=.3f*S(1,.1f,age);a.enemyRadius=S(2,1.21f,age);
        a.dissolve=S(.61f,2.24f,age);
        float s=S(1.88f,3.27f,age);
        V lookAt=h.p+Y*1.26f+X*.73f;
        V eye=lookAt-look(0,.054f)*3.41f;
        V goal=mix(target,lookAt,s);
        float facing=lerpAngle(cg,0,s);
        V view=goal-look(facing,blend(pitch,.054f,s))*blend(boom,3.41f,s);
        view.y=max(view.y,floorY(view.z)+.48f);
        if(s>=.999f)view=eye;
        c.pointAt(view,goal);
        c.fov=blend(c.fov,55*PI/180,s);
    }
    if(g.phase==Phase::Choice||g.ending()){
        bool dawn=g.phase==Phase::Dawn;
        float f=g.ending()?S(.88f,6.16f,age):0;
        a.ring=dawn?f:0;
        a.cut=g.phase==Phase::Night?S(1.64f,4.27f,age):0;
        a.transform=dawn?S(4.68f,5.58f,age):0;
        if(!g.linger){
            bool choose=g.phase==Phase::Choice;
            float approach=choose?S(0,.921f,age):1;
            V closeEye={1.771f,2.69f,15.53f},closePoint={-.068f,2.59f,14.33f};
            if(choose){
                float facing=lerpAngle((target-origin).yaw(),(closePoint-closeEye).yaw(),approach);
                V center=mix(target,closePoint,approach);
                V eye=center-look(facing,blend(pitch,-.041f,approach))*blend(boom,2.31f,approach);
                c.pointAt(eye,center);
                a.veil=approach<.51f?1.f:0.f;
            }else{
                float hitTime=dawn?1.12f:1.04f;
                a.flash+=.93f*pulse(age,.78f,.98f,1.7f);
                if(age<hitTime)c.pointAt(closeEye,closePoint);
                else if(age<3.29f){
                    float j=ramp(hitTime,3.29f,age);
                    if(dawn){
                        float s=S(.01f,.75f,j);
                        V pos=mix(V{.426f,2.69f,6.15f},V{-2.19f,11.14f,3.7f},s);
                        c.pointAt(pos,{0,blend(5.3f,15.04f,s),14.57f},-.033f*j);
                        c.fov=(72.f-21.f*j)*PI/180;
                    }else{
                        V pos={-2.42f+.96f*j,2.25f+.54f*j,1.93f-5.7f*j};
                        float height=blend(11.64f,3.34f,S(1.58f,2.77f,age));
                        c.pointAt(pos,{0,height,14.4f},.047f*j);
                        c.fov=(69.f-12.f*j)*PI/180;
                    }
                }else if(age<8.93f){
                    float alpha=S(2.42f,9.81f,age);
                    float side=dawn?-1.f:1.f;
                    V pos={side*(8.41f+8.32f*alpha),9.48f+14*alpha,-2.8f-29*alpha};
                    c.pointAt(pos,{0,13.18f+2.71f*alpha,14},side*(.033f-.058f*alpha));
                    c.fov=(67.f-13*alpha)*PI/180;
                }else if(dawn){
                    float s=S(8.82f,14.9f,age);
                    V pos={1.37f-1.87f*s,2.14f+.41f*s,16.48f+.73f*s};
                    c.pointAt(pos,h.p+Y*1.19f,.017f-.025f*s);
                    c.fov=(49.f-5.f*s)*PI/180;
                }else{
                    float s=S(8.94f,15.83f,age);
                    V pos={2.71f-1.48f*s,1.66f+.61f*s,5.34f-.54f*s};
                    c.pointAt(pos,{-.19f,2.21f+.53f*s,11.34f},-.018f+.027f*s);
                    c.fov=(58.f-5.f*s)*PI/180;
                }
                a.fade=max(a.fade,max(pulse(age,3.09f,3.29f,3.57f),pulse(age,8.52f,8.93f,9.37f)));
            }
        }
    }
    if(g.shake>0){
        Rng rng(g.tick*7919);
        float w=min(1.f,g.shake/19.f)*min(1.25f,g.shake/14.f);
        c.eye.p+=randomUnit(rng)*(.049f*w);
        c.eye.m=c.eye.m*rx(rng.f(-.009f,.009f)*w)*rz(rng.f(-.012f,.012f)*w);
    }
    return a;
}
