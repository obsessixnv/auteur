// Poses are evaluated from the feet up. In the character frame +X is the
// right hand, -Z is forward, and the origin is the centre of the stance.
function pilV(x:number,y:number,z:number):Vec3{return {x,y,z};}
function pilSum(a:Vec3,b:Vec3){return pilV(a.x+b.x,a.y+b.y,a.z+b.z);}
function pilSub(a:Vec3,b:Vec3){return pilV(a.x-b.x,a.y-b.y,a.z-b.z);}
function pilMul(a:Vec3,s:number){return pilV(a.x*s,a.y*s,a.z*s);}
function pilDot(a:Vec3,b:Vec3){return a.x*b.x+a.y*b.y+a.z*b.z;}
function pilCross(a:Vec3,b:Vec3){return pilV(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
function pilLength(a:Vec3){return Math.hypot(a.x,a.y,a.z);}
function pilUnit(a:Vec3){return pilMul(a,1/Math.max(1e-8,pilLength(a)));}
function pilCap(x:number){return Math.max(0,Math.min(1,x));}
function pilS(a:number,b:number,x:number){
    const t=pilCap((x-a)/(b-a));
    return t*t*(3-2*t);
}
function pilBlend(a:number,b:number,t:number){return a+(b-a)*t;}
function pilLerp(a:Vec3,b:Vec3,t:number){return pilSum(a,pilMul(pilSub(b,a),t));}
function pilUnitQ(q:Quat):Quat{
    const s=1/Math.hypot(q.x,q.y,q.z,q.w);
    return {x:q.x*s,y:q.y*s,z:q.z*s,w:q.w*s};
}
function pilQ(a:Quat,b:Quat):Quat{
    const r=pilSum(pilCross(a,b),pilSum(pilMul(a,b.w),pilMul(b,a.w)));
    return {x:r.x,y:r.y,z:r.z,w:a.w*b.w-pilDot(a,b)};
}
function pilRotate(q:Quat,a:Vec3){
    const v=pilMul(pilCross(q,a),2);
    return pilSum(a,pilSum(pilMul(v,q.w),pilCross(q,v)));
}
function pilE(x=0,y=0,z=0):Quat{
    return pilQ({x:0,y:Math.sin(y*.5),z:0,w:Math.cos(y*.5)},
        pilQ({x:0,y:0,z:Math.sin(z*.5),w:Math.cos(z*.5)},
             {x:Math.sin(x*.5),y:0,z:0,w:Math.cos(x*.5)}));
}
function pilTurn(a:Quat,b:Quat,t:number):Quat{
    const d=pilDot(a,b)+a.w*b.w;
    const k=d<0?-t:t;
    return pilUnitQ({x:a.x*(1-t)+b.x*k,y:a.y*(1-t)+b.y*k,
                     z:a.z*(1-t)+b.z*k,w:a.w*(1-t)+b.w*k});
}
function pilLimit(a:Quat,b:Quat,limit:number):Quat{
    const angle=2*Math.acos(Math.min(1,Math.abs(pilDot(a,b)+a.w*b.w)));
    return angle<=limit?b:pilTurn(a,b,limit/angle);
}
function pilDown(axis:Vec3):Quat{
    const d=pilUnit(axis);
    if(d.y>.999999)return pilE(Math.PI);
    return pilUnitQ({x:-d.z,y:0,z:d.x,w:1-d.y});
}
function pilLimb(start:Vec3,end:Vec3,pole:Vec3,upper:number,lower:number){
    const v=pilSub(end,start), dir=pilUnit(v);
    const length=Math.min(upper+lower-.0001,Math.max(Math.abs(upper-lower)+.0001,pilLength(v)));
    const along=(length*length+upper*upper-lower*lower)/(2*length);
    const lift=Math.sqrt(Math.max(0,upper*upper-along*along));
    const bend=pilUnit(pilSub(pole,pilMul(dir,pilDot(pole,dir))));
    const mid=pilSum(start,pilSum(pilMul(dir,along),pilMul(bend,lift)));
    return {mid,tip:pilSum(start,pilMul(dir,length))};
}

// Distances in metres from the ankle pivot to the boot's welt and lugs.
// Rolling up onto the toe must raise the heel instead of sinking the sole.
function pilSole(pitch:number) {
    const c=Math.cos(pitch),s=Math.sin(pitch);
    return Math.max(.0915*c-.1815*s,.089*c-.204*s,.085*c-.208*s,.07*c-.211*s,
                    .0915*c+.0675*s,.089*c+.074*s,.07*c+.081*s);
}

// The stance advances in metres per two steps. The return curve matches
// ground velocity at both ends, with a much faster rise off the rear toe.
function pilStride(phase:number,side:number,speed:number,run:number) {
    const cycle=phase/(2*Math.PI)+(side>0?.5:0);
    const u=cycle-Math.floor(cycle+.5);
    const stride=Math.min(3.35,1.37+.32*speed);
    const span=.306+.031*run;
    const support=2*span/stride;
    const stance=Math.abs(u)<=.5*support;
    if(stance)return {s:-stride*u,lift:0,pitch:0,stance};
    const t=((u<0?u+1:u)-.5*support)/(1-support);
    const f=t*(1-t);
    const swing=pilBlend(-span,span,t*t*(3-2*t))-
        stride*(1-support)*f*(1-2*t)*Math.exp(-f*(2.9+3.1*t));
    const h=Math.sin(t*Math.PI);
    return {s:swing,lift:(.082+.113*run+.039*pilCap((speed-3.75)/2.35))*h*h*(1.09-.29*t),
            pitch:h*h*(-2.9+3.95*t+.48*h)*(.36+.64*run),stance};
}

function pilgrim(w:World,p:Vec3,yaw:number,time:number,phase:number,speed:number,
                 strafe:number,advance:number,action:string,t:number,hand:number,vitality:number):void{
    const v=pilV, sum=pilSum, rot=pilRotate, e=pilE, blend=pilBlend, lerp=pilLerp, smooth=pilS;
    const sin=Math.sin, cos=Math.cos, pi=Math.PI;
    const base=e(0,yaw), inv=e(0,-yaw);
    function scene(q:Vec3){return sum(p,rot(base,q));}
    function draw(id:number,x:Vec3,q:Quat){
        const body=w.body(id)!;
        const u=scene(x),r=pilUnitQ(pilQ(base,q));
        body.place(u.x,u.y,u.z);
        body.turn(r.x,r.y,r.z,r.w);
    }
    const moving=action==="idle"||action==="run";
    const light=action==="light", heavy=action==="heavy", heal=action==="heal";
    const channel=action==="channel"?1:0;
    const engage=light?smooth(0,.21,t)*(1-smooth(.565,.88,t)):
                  heavy||heal?smooth(0,.21,t)*(1-smooth(.7,1,t)):0;
    const impact=light?smooth(.14,.41,t)*(1-smooth(.48,.79,t)):
                  heavy?smooth(.37,.60,t)*(1-smooth(.7,.94,t)):0;
    const winding=light?smooth(0,.16,t)*(1-smooth(.18,.37,t)):0;
    const sweep=light?smooth(.19,.62,t):0;
    const gather=heavy?smooth(0,.34,t)*(1-smooth(.42,.60,t)):0;
    const prayer=heal?smooth(.07,.58,t)*(1-smooth(.69,1,t)):channel*.65;
    const evade=action==="evade"?smooth(0,.165,t)*(1-smooth(.635,1,t)):0;
    const air=evade*smooth(.068,.31,t)*(1-smooth(.46,.79,t));
    const hurt=action==="hurt"?smooth(0,.21,t)*(1-smooth(.23,1,t)):0;
    const low=action==="kneel"?1:action==="rise"?1-smooth(.06,.89,t):
              action==="fall"?smooth(.06,.78,t):0;
    const slump=action==="fall"?smooth(.46,.98,t):0;
    const exhausted=1-pilCap(vitality);
    const breath=sin(time*2.7+.26*sin(time*.89))*(1+.58*exhausted);
    const old=w.value("pil_pace");
    const going=old+Math.max(-.151,Math.min(.225,(moving?pilCap(speed/.82):0)-old));
    w.set("pil_pace",going);
    // Retain the course as speed falls to zero at the end of a dodge.
    const retain=(action==="evade" && t>0 && speed<.24)||going>0 && speed<.26;
    function course(key:string,want:number){
        const prev=w.value(key);
        const dir=retain?prev:moving&&old>.25?
            prev+Math.max(-.247,Math.min(.247,want-prev)):want;
        w.set(key,dir);
        return dir;
    }
    const dx=course("pil_dx",strafe), dz=course("pil_dz",-advance);
    const run=pilCap(speed/3.75)*going, sprint=pilCap((speed-3.75)/2.35)*going;
    // On a side run the feet cross on two tracks. Turn the hips into
    // the stride while the shoulders and eyes stay on the focus point.
    const prev=w.value("pil_stance")||1;
    const goal=dz>.28?-1:dz<.12?1:prev<0?-1:1;
    const side=prev+Math.max(-.273,Math.min(.273,goal-prev));
    w.set("pil_stance",side);
    const prior=w.value("pil_track");
    const bearing=Math.asin(Math.max(-1,Math.min(1,dx)))*side*going;
    const track=prior+Math.max(-.224,Math.min(.224,bearing-prior));
    w.set("pil_track",track);
    const across=cos(track), rail=sin(track);
    const along=dx*rail-dz*across;
    const beat=cos(phase*2), step=sin(phase);
    const duck=.086*run+.034*Math.abs(rail)+.032*sprint+.116*impact+.042*gather+.054*prayer+
               .324*evade-.055*air+.048*hurt;
    const y=blend(.955-duck+.004*breath-(.019+.013*run)*beat*going,.546,low);
    const sway=-.021*cos(phase)*going;
    const hips=v(sway*across-.018*hand*impact,y,sway*rail+.023*low-.039*impact);
    const waist=e(-.04*run,.097*step*going-.17*hand*impact-.513*track,-.033*cos(phase)*going);
    const twist=-.143*step*going-.13*rail+hand*(-.46*winding+.88*sweep*engage)+.17*hurt-.32*evade;
    let chest=e(-.059+.207*run*dz+.102*sprint*dz-.19*impact+.14*gather-
                  .12*prayer+(.55*dz-.214)*evade+.31*hurt-.15*low-.91*slump+.012*breath,
                  twist,-.16*run*dx-.59*evade*dx+.126*hurt+.043*cos(phase)*going);

    if(w.tick>0)chest=pilLimit(pilQ(inv,w.body(100)!.rotation),chest,.405);

    // Determine both foot targets before solving the pelvis. A longer step
    // shortens the vertical reach available to the articulated leg.
    function sole(s:number) {
        const id=s<0?110:120, name=s<0?"pil_l":"pil_r";
        const shoe=pilStride(phase,s,speed,run);
        const reach=shoe.s*going*along;
        const width=s*(.114+.018*engage+.039*hurt+.034*Math.abs(rail));
        let x=width*across+reach*rail;
        let z=width*rail-reach*across+s*.041*(1-going);
        let pitch=shoe.pitch*going, lift=shoe.lift*going;
        let turn=-s*.104-.927*track;
        if(light||heavy){
            // The forward foot lands just before the ritual impact. The
            // trailing heel rolls up as the body crosses its planted toe.
            const begin=light?.067:.401, land=light?.34:.553, end=light?.51:.672;
            const finish=1-smooth(light?.565:.71,light?.858:.99,t);
            const toe=pilCap((t-begin)/(land-begin));
            const plant=smooth(0,1,toe)*finish;
            if(s===(heavy?-1:-hand)){
                const front=(light?-.411:-.458)+.286*pilCap((t-land)/(end-land));
                z=blend(z,front,plant);
                lift+=.109*sin(pi*toe)**2;
                pitch+=.115*plant*(1-smooth(land-.025,land+.055,t));
            }else{
                const trail=pilCap((t-begin)/(end-begin));
                z+=.36*finish*Math.min(1,trail*1.65);
                pitch-=.65*finish*smooth(.11,.82,trail);
                lift+=.046*sin(pi*trail)**2;
                turn-=s*.36*plant;
            }
        }
        if(evade>0){
            const lead=Math.abs(dx)>.51?s*dx>0:s*dz>=0;
            const along=lead?.183+.26*air:-.396-.14*air;
            x=blend(x,s*.177+along*dx,evade);
            z=blend(z,s*.127*dx+along*dz,evade);
            lift=blend(lift,lead?.196*air:.05+.127*air,evade);
            pitch=blend(pitch,lead?.07:-.65,evade);
            turn=blend(turn,-s*.134-.51*dx,evade);
        }
        const rear=s>0;
        x=blend(x,s*.14,low);
        z=blend(z+(rear?.193:0)*hurt,rear?.431:-.34,low);
        pitch=blend(pitch,rear?-1.078:0,low);
        let foot=v(x,pilSole(pitch)+lift*(1-low),z);
        const want=scene(foot);
        const fixed=shoe.stance && going>.92 && moving;
        const lock=w.value(name+"_plant")!==0;
        const ax=w.value(name+"_ax"), az=w.value(name+"_az");
        const anchor=rot(inv,v(ax-p.x,foot.y,az-p.z));
        const hold=fixed && lock && Math.hypot(want.x-ax,want.z-az)<.11 &&
                   s*(anchor.x*across+anchor.z*rail)>.091;
        if(hold)foot=anchor;
        // A reversal can put the next target on the far side of the
        // stance. Pick up the boot for a shortened step on those cuts.
        if(w.tick>0 && (moving || (light||heavy) && t<.16)) {
            const boot=w.body(id+2)!;
            const prev=rot(inv,pilSub(boot.position,p));
            const delta=Math.hypot(prev.x-foot.x,prev.z-foot.z);
            const maxStep=.082+.019*speed;
            if(delta<1.6){
                const toe=rot(pilQ(inv,boot.rotation),v(0,0,-1));
                const from=Math.atan2(-toe.x,-toe.z);
                const angle=Math.atan2(sin(turn-from),cos(turn-from));
                turn=hold?from:from+Math.max(-.285,Math.min(.285,angle));
                const blendStep=Math.min(1,maxStep/Math.max(.0001,delta));
                const liftStep=moving?smooth(.012,.076,delta)*.048:0;
                const x=blend(prev.x,foot.x,blendStep), z=blend(prev.z,foot.z,blendStep);
                const push=moving?s*Math.max(0,.091-s*(x*across+z*rail)):0;
                foot=v(x+push*across,Math.max(foot.y,prev.y-.072,pilSole(pitch)+liftStep),
                       z+push*rail);
            }
        }
        const planted=fixed && (hold||!lock) && foot.y<=.09151;
        const worldFoot=scene(foot);
        w.set(name+"_plant",Number(planted));
        w.set(name+"_ax",worldFoot.x);
        w.set(name+"_az",worldFoot.z);
        const start=rot(waist,v(.098*s,-.01,0));
        const maxY=foot.y-start.y+Math.sqrt(Math.max(.04,
            .866**2-(foot.x-hips.x-start.x)**2-(foot.z-hips.z-start.z)**2));
        return {s,id,name,foot,start,maxY,shoeQ:e(pitch,turn,0)};
    }
    const legs=[sole(-1),sole(1)];
    const limit=Math.min(legs[0].maxY,legs[1].maxY);
    const soften=Math.max(0,.044-Math.abs(limit-y));
    const hip=v(hips.x,Math.min(y,limit)-soften*soften/.176,hips.z);
    const torso=(q:Vec3)=>sum(hip,rot(chest,q));
    const neck=torso(v(0,.58,0));
    const head=e(-.043-.108*exhausted-.27*prayer-.14*hurt-.21*low-.89*slump-
                 .21*evade+.015*sin(time*2.2)+.032*beat*going,
                 .21*twist+.091*sin(.93*time)*(1-going),
                 -.035*run*dx-.02*sin(.69*time)-.075*hurt-.15*dx*evade);
    draw(100,hip,chest);
    draw(101,hip,pilTurn(waist,chest,.34));
    draw(102,neck,head);
    draw(130,torso(v(0,.366,.224)),chest);

    for(const leg of legs){
        const {id,s,name,foot,shoeQ}=leg;
        const start=sum(hip,leg.start);
        const spread=(.14-.125*low)*s;
        const poleLeg=v(rail+spread*across,0,-across+spread*rail);
        const bend=pilLimb(start,foot,poleLeg,.442,.432);
        draw(id,start,pilDown(pilSub(bend.mid,start)));
        draw(id+1,bend.mid,pilDown(pilSub(foot,bend.mid)));
        draw(id+2,foot,shoeQ);


        // Counter-swing is tied to the opposite leg. The wrist follows a
        // spatial arc through the impact fraction of each ritual gesture.
        const shoulder=torso(v(.213*s,.503,0));
        const armPhase=s*step;
        const open=s>0;
        const rest=v(s*(open?.102:.096),open?-.454:-.564,open?-.205:-.073);
        const jog=v(s*(.097+.048*armPhase),-.268-.087*armPhase,-.147+.301*armPhase);
        let wrist=lerp(rest,jog,going);
        let palm=e(open?1.38:.16,open?-.32:-1.28,s*.08);
        palm=pilTurn(palm,e(open?1.31-.38*armPhase:1.04-.62*armPhase,open?-.28:-1.17,.04*s),going);
        let guard=0;
        if(light){
            if(s===hand){
                const a=s*(1.36-2.44*sweep);
                const reach=.522+.073*impact;
                wrist=lerp(wrist,v(reach*sin(a),.097-.32*sweep+.048*sin(sweep*pi),-reach*cos(a)),engage);
                palm=pilTurn(palm,e(.16,-a,s*2.83),engage);
                guard=engage;
            }else{
                wrist=lerp(wrist,v(s*.128,-.36,.218),engage);
            }
        }
        if(heavy){
            const raise=v(s*.15,.419,-.27), offer=v(-s*.12,-.004,-.572);
            wrist=lerp(wrist,lerp(v(-s*.089,-.264,-.375),raise,gather),engage);
            wrist=lerp(wrist,offer,impact);
            palm=pilTurn(palm,e(.18,s*.24,s*2.82),engage);
            guard=engage;
        }
        if(heal || channel){
            const wave=sin(time*2.1+s*.87)*channel;
            const meet=v(-s*(.115-.068*channel)+.027*wave,
                         -.326+.215*prayer+.066*wave,-.294-.119*channel);
            const close=channel?1:engage;
            wrist=lerp(wrist,meet,close);
            palm=pilTurn(palm,e(1.39+.22*wave,s*(.743-.46*channel),-s*.12),close);
            guard=close;
        }
        wrist=lerp(wrist,open?v(-.087,-.286,-.302):v(-.247,-.28,.248),evade);
        wrist=lerp(wrist,v(.22*s,-.241,.244),hurt);
        wrist=lerp(wrist,v(-s*.10,-.312,-.269),low);
        let pilArmAim=lerp(sum(shoulder,rot(chest,wrist)),
                        sum(shoulder,v(.048*s,-.56,-.119)),slump);
        if(w.tick>0){
            const before=rot(inv,pilSub(w.body(id+5)!.position,w.body(id+3)!.position));
            const wanted=pilSub(pilArmAim,shoulder);
            const limit=.12+.158*impact+.102*evade+.031*run;
            const length=pilLength(pilSub(wanted,before));
            if(length>limit)pilArmAim=sum(shoulder,lerp(before,wanted,limit/length));
        }
        const pole=rot(chest,v((.58+.91*guard)*s,-.71,1.08-.75*guard));
        const arm=pilLimb(shoulder,pilArmAim,pole,.325,.267);
        draw(id+3,shoulder,pilDown(pilSub(arm.mid,shoulder)));
        draw(id+4,arm.mid,pilDown(pilSub(arm.tip,arm.mid)));
        let glove=pilTurn(pilQ(chest,palm),e(.08,-s*.59),slump);
        if(w.tick>0)glove=pilLimit(pilQ(inv,w.body(id+5)!.rotation),glove,.435);
        draw(id+5,arm.tip,glove);
        const mark=scene(arm.tip);
        w.set(name+"x",mark.x);w.set(name+"y",mark.y);w.set(name+"z",mark.z);
        if(open){
            const centre=sum(arm.tip,rot(glove,v(0,-.074,-.105-.006*breath-.094*impact)));
            draw(131,centre,e(.24*sin(2*time),time*1.31+impact*1.7,.34*cos(1.4*time)));
        }

        // Separate coat leaves sweep around each moving thigh.
        const wind=.036*sin(2.7*time+s)+.025*sin(4.4*time+phase);
        const trail=.063+.347*run+.14*sprint+.64*evade+.183*impact;
        draw(s<0?140:141,hip,e(-trail+.093*armPhase*going-.49*low+wind,
             -s*(.23*going+.095*evade)+.14*twist,.028*s+.077*s*going-.10*dx*run-.33*dx*evade));
    }
    draw(142,hip,e(.142+.36*run+.10*step*going+.65*low+.57*evade+.28*impact,
                   .18*twist,.053*sin(time*2.4)));
    draw(143,hip,e(-.128-.38*run-.52*low-.73*evade-.22*impact+.039*sin(time*2.8),
                   .12*twist,-.07*step*going-.038*dx*run-.3*dx*evade));
    // Two independently phased strips share the same moving scarf knot.
    for(let strip=0;strip<2;strip++){
        let silkAt=torso(v(-.128,.544,.171));
        const lengths=strip?[.186,.244]:[.21,.21,.258];
        for(let i=0;i<lengths.length;i++){
            const ripple=time*(4+run)+.72*phase-1.28*i+2*strip;
            const lift=run*.65+.16*impact+.93*evade;
            const drift=v(-.63+.27*strip+.19*sin(ripple)+.10*i-.25*dx*run-.94*dx*evade,
                -.49-.26*i+lift+.18*cos(.73*ripple),.56+.21*strip+run+.21*cos(ripple)+.73*evade);
            const tangent=pilUnit(drift);
            const id=(strip?153:150)+i;
            let silk=pilQ(pilDown(tangent),e(0,.21*sin(ripple*.9)-.22*strip,0));
            if(w.tick>0)silk=pilLimit(pilQ(inv,w.body(id)!.rotation),silk,.315);
            draw(id,silkAt,silk);
            silkAt=sum(silkAt,rot(silk,v(0,-lengths[i],0)));
        }
    }
}
