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
                    .0915*c+.0515*s,.089*c+.074*s,.07*c+.081*s);
}

// Sample the heel, welt, tread and outer toe where the sole meets the
// scenery. These distances are in the same local frame as the boot last.
// A slab below the edge of a bridge is not a foothold.
function pilSupport(root:Vec3, x:number,z:number, heading:number, side:number,
                    pitch:number,lift:number,oldGrade:number,oldRoll:number,held:boolean,
                    probe?: (x:number,z:number)=>number){
    const c=Math.cos(heading),s=Math.sin(heading);
    function levelAt(u:number,v:number){
        if(!probe)return 0;
        const h=probe(x+u*c+v*s,z-u*s+v*c)-root.y;
        return Math.abs(h)<.379?h:0;
    }
    const flat={pitch,roll:0,grade:0,base:pilSole(pitch)};
    if(!probe)return flat;
    const a=levelAt(-.073,-.236), b=levelAt(.073,-.236);
    const d=levelAt(-.073,.117), f=levelAt(.073,.117);
    const support=levelAt(0,0);
    if(a===b&&b===d&&d===f&&f===support&&(Math.abs(oldGrade)+Math.abs(oldRoll)<.11)){
        flat.base+=support;
        return flat;
    }
    // The leg swings freely above the ground. As it lands, turn the toe
    // up the grade and bank just enough to catch an off-centre step.
    const weight=1-pilS(.013,.145,lift);
    const toe=levelAt(0,-.196),heel=levelAt(0,.068);
    const rise=toe-heel;
    const tilt=(b+f-a-d)*.5;
    function settle(previous:number,next:number){
        return held?previous:previous+Math.max(-.128,Math.min(.128,next-previous));
    }
    const grade=settle(oldGrade,weight*Math.max(-.49,Math.min(.49,Math.atan(rise/.264))));
    const roll=settle(oldRoll,weight*Math.max(-.33,Math.min(.33,Math.atan(tilt/.146))));
    pitch+=grade;
    const cp=Math.cos(pitch),sp=Math.sin(pitch),cr=Math.cos(roll),sr=Math.sin(roll);
    let base=-1;
    function tread(u:number,v:number,depth:number){
        const y=-depth*cp-v*sp;
        const level=levelAt(u*cr-y*sr,v*cp-depth*sp)-u*sr-y*cr;
        base=Math.max(base,level);
    }
    // The heel is narrow and the toe box is rounded. Include the
    // edges of the toe cap for pivots across a stair nosing.
    for(const k of [-1,1]){
        for(let lug=0;lug<7;lug++){
            const l=k*(lug<4?.043:.0355)-.003*side;
            const y=-.173+.036*lug;
            tread(l,y-.0085,.0915);
            tread(l,y+.0085,.0915);
        }
        tread(k*.061-.004*side,-.075,.089);
        tread(k*.048-.002*side,.032,.089);
        tread(k*.041-.002*side,.059,.089);
        tread(k*.052-.005*side,-.158,.089);
        tread(k*.042-.005*side,-.185,.089);
        tread(k*.032-.005*side,-.198,.085);
        tread(k*.022-.005*side,-.206,.085);
        tread(k*.023-.002*side,.075,.085);
        tread(k*.021-.006*side,-.204,.089);
        tread(k*.021-.006*side,-.209,.076);
        tread(k*.021-.001*side,.079,.077);
    }
    tread(-.006*side,-.204,.089);
    tread(-.006*side,-.211,.078);
    tread(-.006*side,-.211,.058);
    tread(0,.074,.089);
    tread(0,.08,.085);
    tread(0,.081,.058);
    return {pitch,roll,grade,base};
}

// The stance advances in metres per two steps. The return curve matches
// ground velocity at both ends, with a much faster rise off the rear toe.
function pilStride(phase:number,side:number,speed:number,run:number,slope:number) {
    const cycle=phase/(2*Math.PI)+(side>0?.5:0);
    const u=cycle-Math.floor(cycle+.5);
    const stride=Math.min(3.35,1.37+.32*speed);
    const span=(.366-.041*run)*(1-(.134+.164*run)*slope);
    const support=2*span/stride;
    const stance=Math.abs(u)<=.5*support;
    if(stance)return {s:-stride*u,lift:0,pitch:0,stance};
    const t=((u<0?u+1:u)-.5*support)/(1-support);
    const f=t*(1-t);
    const swing=pilBlend(-span,span,t*t*(3-2*t))-
        stride*(1-support)*f*(1-2*t)*Math.exp(-f*(2.9+3.1*t));
    const h=Math.sin(t*Math.PI);
    return {s:swing,lift:(.082+.113*run+.039*pilCap((speed-3.75)/2.35)+.054*slope)*h*h*(1.09-.29*t),
            pitch:h*h*(-2.9+3.95*t+.48*h)*(.36+.64*run),stance};
}

function pilgrim(w:World,p:Vec3,yaw:number,time:number,phase:number,speed:number,
                 strafe:number,advance:number,action:string,t:number,hand:number,vitality:number,
                 floorAt?:(x:number,z:number)=>number):void{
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
    const previousX=w.value("pil_origin_x"),previousZ=w.value("pil_origin_z");
    const previousYaw=w.value("pil_yaw"), deltaYaw=yaw-previousYaw;
    const adjacent=w.tick>0 && Math.hypot(p.x-previousX,p.z-previousZ)<.43;
    const spin=adjacent?Math.atan2(sin(deltaYaw),cos(deltaYaw)):0;
    const rise=adjacent?Math.abs(p.y-w.value("pil_origin_y"))*60/Math.max(.17,speed):0;
    const slope=blend(w.value("pil_grade"),smooth(.131,.418,rise),.37);
    w.set("pil_grade",slope);
    w.set("pil_origin_y",p.y);
    w.set("pil_origin_x",p.x);w.set("pil_origin_z",p.z);w.set("pil_yaw",yaw);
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
    const beat=cos(phase*2-.21), step=sin(phase);
    const oldRest=w.value("pil_rest");
    const restWeight=adjacent?oldRest+Math.max(-.136,Math.min(.139,(moving?1-going:0)-oldRest)):
                              (moving?1-going:0);
    w.set("pil_rest",restWeight);
    const pivot=restWeight>.25 && Math.abs(spin)>.038;
    const pivotPhase=pivot?(w.value("pil_pivot")+Math.abs(spin)*3.6)%(2*pi):0;
    w.set("pil_pivot",pivotPhase);
    const shift=restWeight*(.75+.17*breath+.08*sin(time*.89));
    const stridePitch=going*(.032*sin(phase*2-.74)+.016*cos(phase-.2));
    const duck=.078*run+.034*Math.abs(rail)+.022*sprint+.012*shift+.116*impact+.042*gather+.054*prayer+
               .324*evade-.055*air+.048*hurt;
    const y=blend(.955-duck+.006*breath-(.021+.019*run+.008*sprint)*beat*going,.546,low);
    const sway=-.032*cos(phase-.19)*going-.042*shift;
    const hips=v(sway*across-.018*hand*impact,y,sway*rail+.023*low-.039*impact);
    const waist=e(-.06*run,.149*step*going-.17*hand*impact-.513*track-.129*shift,
                  -.049*cos(phase-.16)*going-.063*shift);
    const twist=-.192*sin(phase-.107)*going-.13*rail+.127*shift+hand*(-.46*winding+.88*sweep*engage)+.17*hurt-.32*evade;
    let chest=e(-.077-.045*shift+.166*run*dz+.088*sprint*dz+stridePitch-.19*impact+.14*gather-
                  .12*prayer+(.55*dz-.214)*evade+.31*hurt-.15*low-.91*slump+.012*breath,
                  twist,-.16*run*dx-.59*evade*dx+.126*hurt+.065*cos(phase-.24)*going-.044*shift);

    if(adjacent)chest=pilLimit(pilQ(inv,w.body(100)!.rotation),chest,.405);

    // Determine both foot targets before solving the pelvis. A longer step
    // shortens the vertical reach available to the articulated leg.
    function sole(s:number) {
        const id=s<0?110:120, name=s<0?"pil_l":"pil_r";
        const shoe=pilStride(phase,s,speed,run,slope);
        const reach=shoe.s*going*along;
        const settle=heal||channel?1:s>0?smooth(.09,.71,restWeight):smooth(.341,.969,restWeight);
        const width=s*(.106+.056*settle+.018*engage+.039*hurt+.036*Math.abs(rail));
        let x=width*across+reach*rail;
        let z=width*rail-reach*across+s*(.041*(1-going)+.091*settle);
        let pitch=shoe.pitch*going, lift=shoe.lift*going;
        let supportGesture=false;
        if(pivot){
            const sweep=s*sin(pivotPhase);
            lift+=.075*Math.max(0,sweep);
            supportGesture=sweep<0;
        }
        let turn=-s*(.087+.205*settle)-.927*track;
        if(light||heavy){
            // The forward foot lands just before the ritual impact. The
            // trailing heel rolls up as the body crosses its planted toe.
            const begin=light?.022:.371,land=light?10/32:32/58,end=light?16/32:38/58;
            const finish=1-smooth(light?.693:.821,light?.933:.99,t);
            const toe=pilCap((t-begin)/(land-begin));
            const plant=smooth(0,1,toe)*finish;
            if(s===(heavy?-1:-hand)){
                const front=(light?-.411:-.458)+(light?.334:.435)*pilCap((t-land)/(end-land));
                z=blend(z,front,plant);
                lift+=.105*sin(pi*toe)**2;
                pitch+=.127*plant*(1-smooth(land-.081,land-.009,t));
                supportGesture=t>=land-.006&&finish>.995;
                lift+=.063*sin(pi*finish)**2;
            }else{
                const load=light?2/32:24/58;
                const push=light?8/32:29/58;
                const collect=light?20/32:45/58;
                const trail=pilCap((t-push)/(collect-push));
                const ground=pilCap((t-load)/(push-load));
                const release=smooth(.41,1,trail);
                z+=((light?.334:.3625)*ground+.09*sin(pi*trail))*(1-release);
                pitch-=.69*sin(pi*trail);
                lift+=.079*sin(pi*trail)**2;
                supportGesture=t>=.031&&t<=push||t>=collect;
                turn-=s*.312*sin(pi*trail);
            }
        }
        if(evade>0){
            const lead=Math.abs(dx)>.51?s*dx>0:s*dz>=0;
            const along=lead?.183+.26*air:-.396-.14*air;
            x=blend(x,s*.177+along*dx,evade);
            z=blend(z,s*.127*dx+along*dz,evade);
            lift=blend(lift,lead?.196*air:.034+.127*air,evade);
            if(lead&&t>=17/28){
                const land=smooth(17/28,22/28,t);
                x=blend(x,s*.177+dx*(.285-.264*land),evade);
                z=blend(z,s*.127*dx+dz*(.285-.264*land),evade);
                lift*=1-smooth(15/28,18/28,t);
                supportGesture=t>=18/28&&t<=25/28;
            }
            pitch=blend(pitch,lead?.07:-.65,evade);
            turn=blend(turn,-s*.134-.51*dx,evade);
        }
        const rear=s>0;
        if(hurt>0){
            const response=pilCap(t*(rear?2.45:1.55));
            lift+=(rear?.081:.059)*sin(pi*response)**2;
            pitch-=(rear?.24:.101)*sin(pi*response)**2;
            supportGesture=!rear&&t<.14;
        }
        x=blend(x,s*.14,low);
        z=blend(z+(rear?.193:0)*hurt,rear?.431:-.34,low);
        pitch=blend(pitch,rear?-1.078:0,low);
        let foot=v(x,pilSole(pitch)+lift*(1-low),z);
        const want=scene(foot);
        const fixed=lift<.0005 && ((shoe.stance && going>.92 && moving)||supportGesture);
        const lock=w.value(name+"_plant")!==0;
        const ax=w.value(name+"_ax"), az=w.value(name+"_az");
        const anchor=rot(inv,v(ax-p.x,foot.y,az-p.z));
        const hold=adjacent && fixed && (lock||supportGesture) &&
                   Math.hypot(want.x-ax,want.z-az)<(supportGesture&&lock?.183:.121) &&
                   s*(anchor.x*across+anchor.z*rail)>.091;
        if(hold)foot=anchor;
        // A reversal can put the next target on the far side of the
        // stance. Pick up the boot for a shortened step on those cuts.
        if(adjacent) {
            const boot=w.body(id+2)!;
            const prev=rot(inv,pilSub(boot.position,p));
            const delta=Math.hypot(prev.x-foot.x,prev.z-foot.z);
            const maxStep=.072+.015*speed+.088*evade+.031*impact;
            if(delta<1.6){
                const from=w.value(name+"_yaw")-yaw;
                const angle=Math.atan2(sin(turn-from),cos(turn-from));
                turn=hold?from:from+Math.max(-.285,Math.min(.285,angle));
                const blendStep=Math.min(1,maxStep/Math.max(.0001,delta));
                const travel=Math.max(delta,.169*Math.abs(angle));
                const liftStep=smooth(.003,.04,travel)*(.027+.012*run)*(1-low);
                if(!hold&&(!supportGesture||travel>.011))lift=Math.max(lift,liftStep);
                const x=blend(prev.x,foot.x,blendStep), z=blend(prev.z,foot.z,blendStep);
                const push=moving?s*Math.max(0,.091-s*(x*across+z*rail)):0;
                foot=v(x+push*across,foot.y,
                       z+push*rail);
            }
        }
        const worldFoot=scene(foot);
        const terrain=pilSupport(p,worldFoot.x,worldFoot.z,yaw+turn,s,pitch,lift,
                            w.value(name+"_slope"),w.value(name+"_bank"),hold,floorAt);
        w.set(name+"_slope",terrain.grade);
        w.set(name+"_bank",terrain.roll);
        const floor=terrain.base+lift*(1-low);
        const above=adjacent?w.body(id+2)!.position.y-p.y-.077:-1;
        foot=v(foot.x,Math.max(floor,above),foot.z);
        const planted=fixed && (hold||!lock) && lift<.0005 && foot.y<=terrain.base+.00001;
        w.set(name+"_plant",Number(planted));
        w.set(name+"_yaw",yaw+turn);
        w.set(name+"_ax",worldFoot.x);
        w.set(name+"_az",worldFoot.z);
        const start=rot(waist,v(.098*s,-.01,0));
        const maxY=foot.y-start.y+Math.sqrt(Math.max(.04,
            .866**2-(foot.x-hips.x-start.x)**2-(foot.z-hips.z-start.z)**2));
        return {s,id,name,foot,start,maxY,shoeQ:e(terrain.pitch,turn,terrain.roll)};
    }
    const legs=[sole(-1),sole(1)];
    const limit=Math.min(legs[0].maxY,legs[1].maxY);
    const soften=Math.max(0,.044-Math.abs(limit-y));
    const hip=v(hips.x,Math.min(y,limit)-soften*soften/.176,hips.z);
    const torso=(q:Vec3)=>sum(hip,rot(chest,q));
    const neck=torso(v(0,.58,0));
    const head=e(-.061-.089*shift-.086*sprint-.108*exhausted-.27*prayer-.14*hurt-.21*low-.89*slump-
                 .21*evade+.015*sin(time*2.2)+.032*beat*going,
                 .17*twist+.11*sin(.93*time)*(1-going)-.052*shift,
                 -.035*run*dx-.024*sin(.69*time)-.075*hurt-.15*dx*evade+.05*shift);
    draw(100,hip,chest);
    draw(101,hip,pilTurn(waist,chest,.34));
    draw(102,neck,adjacent?pilLimit(pilQ(inv,w.body(102)!.rotation),head,.267):head);
    draw(130,torso(v(0,.366,.224)),chest);

    // The hem lags a turn. On the descent, the uphill side gathers
    // against the stair before the next tread can swallow the lining.
    function train(id:number,s:number,goal:Quat) {
        let q=goal;
        if(adjacent){
            const prior=pilQ(inv,w.body(id)!.rotation);
            q=pilLimit(prior,pilTurn(prior,goal,.438+.114*impact+.187*evade),.243);
        }
        if(floorAt){
            for(let pass=0;pass<2;pass++){
                let depth=0;
                function sample(x:number,y:number,z:number){
                    const h=scene(sum(hip,rot(q,v(x,y,z))));
                    const top=floorAt!(h.x,h.z);
                    if(Math.abs(top-p.y)<.585)depth=Math.max(depth,top+.024-h.y);
                }
                if(s===0)sample(-.026,-.565,.386);
                else {
                    sample(.064*s,-.759,.381);
                    sample(.129*s,s>0?-.801:-.766,.394);
                    sample(.216*s,-.745,.358);
                    sample(.264*s,-.745,.244);
                    sample(.348*s,-.72,.143);
                }
                if(depth<=0)break;
                q=pilQ(q,e(-Math.min(.655,.013+2.42*depth)));
            }
        }
        draw(id,hip,q);
    }
    let lap=0;
    for(const leg of legs){
        const {id,s,name,foot,shoeQ}=leg;
        const start=sum(hip,leg.start);
        const spread=(.14-.125*low)*s;
        const poleLeg=v(rail+spread*across,0,-across+spread*rail);
        const bend=pilLimb(start,foot,poleLeg,.442,.432);
        draw(id,start,pilDown(pilSub(bend.mid,start)));
        draw(id+1,bend.mid,pilDown(pilSub(foot,bend.mid)));
        draw(id+2,foot,shoeQ);
        // The narrow stole rides up over the leading knee. A bent leg
        // can lift it during a prayer even while both feet are still.
        const lateral=bend.mid.x-hip.x;
        const underCloth=1-smooth(.139,.252,Math.abs(lateral+.02));
        const forward=Math.atan2(hip.z-bend.mid.z+.096,Math.max(.037,hip.y-bend.mid.y));
        lap=Math.max(lap,(forward-.302)*underCloth);


        // Counter-swing is tied to the opposite leg. The wrist follows a
        // spatial arc through the impact fraction of each ritual gesture.
        const shoulder=torso(v(.213*s,.503,0));
        const armPhase=s*sin(phase-.19);
        const open=s>0;
        const swing=armPhase+.084*s*cos(phase*2-.46);
        const balance=sin(time*2.7+.23*s);
        const rest=v(s*(open?.093+.011*balance:.109+.014*balance),
                     open?-.381-.021*balance:-.551+.008*balance,
                     open?-.312+.014*breath:-.103-.027*balance);
        // Keep the vessel level on the faster backswing and curl the
        // empty hand slightly inboard as it rises in front of the chest.
        const pump=run*.056+.047*sprint;
        const jog=open?v(.092+.043*swing,-.309-.114*swing-.041*beat,-.239+(.123+pump)*swing):
                       v(-.076-.115*swing,-.283-.157*swing-.025*beat,-.142+(.249+pump)*swing);
        let wrist=lerp(rest,jog,going);
        let palm=e(open?1.406:.241,open?-.49:-1.38,s*.118);
        palm=pilTurn(palm,e(open?1.45-.188*armPhase:1.13-.49*armPhase,
                   open?-.31-.14*armPhase:-.425-.184*armPhase,open?.11:.97-.366*armPhase),going);
        let guard=0;
        if(light){
            if(s===hand){
                // Follow through across the breastplate, keeping the
                // elbow in front of the ribs as the hand comes back.
                const a=s*(1.36-2.44*sweep+.468*smooth(.415,.631,t));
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
        if(adjacent){
            const before=rot(inv,pilSub(w.body(id+5)!.position,w.body(id+3)!.position));
            const wanted=pilSub(pilArmAim,shoulder);
            const limit=.087+.154*impact+.087*evade+.014*run;
            const length=pilLength(pilSub(wanted,before));
            if(length>limit)pilArmAim=sum(shoulder,lerp(before,wanted,limit/length));
        }
        let pole=rot(chest,v((.58+.91*guard)*s,-.71,1.08-.75*guard));
        if(adjacent){
            // Preserve the elbow plane through abrupt changes of course.
            // A fast turn can leave the old and new poles on opposite
            // sides of the forearm even while the wrist hardly moves.
            const dir=pilUnit(pilSub(pilArmAim,shoulder));
            const plane=(q:Vec3)=>pilUnit(pilSub(q,pilMul(dir,pilDot(q,dir))));
            const previous=rot(inv,pilSub(w.body(id+4)!.position,w.body(id+3)!.position));
            const a=plane(previous),b=plane(pole);
            const reach=.274+.359*impact+.15*evade;
            const angle=Math.atan2(pilDot(dir,pilCross(a,b)),pilDot(a,b));
            if(Math.abs(angle)>reach){
                const arc=reach*Math.sign(angle);
                pole=sum(pilMul(a,cos(arc)),pilMul(pilCross(dir,a),sin(arc)));
            }
        }
        const arm=pilLimb(shoulder,pilArmAim,pole,.325,.267);
        // Carry the elbow around the chest on a crossing gesture.
        // Pulling straight back to the side would pass through the ribs.
        const torsoQ={x:-chest.x,y:-chest.y,z:-chest.z,w:chest.w};
        const elbow=rot(torsoQ,pilSub(arm.mid,shoulder));
        const wall=.056-.214*smooth(.107,.219,Math.abs(elbow.z));
        if(elbow.x*s<wall){
            const r=Math.sqrt(.325*.325-wall*wall)/Math.max(.0001,Math.hypot(elbow.y,elbow.z));
            arm.mid=sum(shoulder,rot(chest,v(s*wall,elbow.y*r,elbow.z*r)));
        }
        let upper=pilDown(pilSub(arm.mid,shoulder));
        if(adjacent){
            const rate=.239+.066*run+.277*impact+.195*evade+.139*engage;
            upper=pilLimit(pilQ(inv,w.body(id+3)!.rotation),upper,rate);
            arm.mid=sum(shoulder,rot(upper,v(0,-.325,0)));
        }
        let lower=pilDown(pilSub(arm.tip,arm.mid));
        if(adjacent){
            const rate=.289+.078*run+.288*impact+.157*evade+.141*engage;
            lower=pilLimit(pilQ(inv,w.body(id+4)!.rotation),lower,rate);
            arm.tip=sum(arm.mid,rot(lower,v(0,-.267,0)));
        }
        draw(id+3,shoulder,upper);
        draw(id+4,arm.mid,lower);
        let glove=pilTurn(pilQ(chest,palm),e(.08,-s*.59),slump);
        if(adjacent)glove=pilLimit(pilQ(inv,w.body(id+5)!.rotation),glove,.435);
        draw(id+5,arm.tip,glove);
        const mark=scene(arm.tip);
        w.set(name+"x",mark.x);w.set(name+"y",mark.y);w.set(name+"z",mark.z);
        if(open){
            const centre=sum(arm.tip,rot(glove,v(0,-.074,-.105-.006*breath-.094*impact)));
            draw(131,centre,e(.24*sin(2*time),time*1.31+impact*1.7,.34*cos(1.4*time)));
        }

        // Separate coat leaves sweep around each moving thigh.
        const wind=.047*sin(2.7*time+s)+.035*sin(4.4*time+phase+.22*s);
        const trail=.119+.365*run+.093*sprint+.68*evade+.239*impact;
        const outside=smooth(.155,.404,lateral*s);
        train(s<0?140:141,s,e(-trail+.184*s*sin(phase-.68)*going-.558*low+wind,
             -s*(.159*going+.095*evade)+.19*twist,.072*s+.165*s*going-.10*dx*run-.33*dx*evade+.34*s*outside));
    }
    const bow=.142+.36*run+.10*step*going+.65*low+.57*evade+.28*impact;
    const stole=e(Math.max(bow,lap),
                   .18*twist,.053*sin(time*2.4));
    const priorStole=adjacent?pilQ(inv,w.body(142)!.rotation):stole;
    draw(142,hip,pilLimit(priorStole,pilTurn(priorStole,stole,lap>bow?.785:.451),.288));
    train(143,0,e(-.112-.485*run-.514*low-.73*evade-.22*impact+.055*sin(time*2.8)+.09*step*going,
                   .12*twist,-.07*step*going-.038*dx*run-.3*dx*evade));
    // Integrate the gust phase. Multiplying the clock by the current
    // speed would make the cloth jump when the pilgrim starts or stops.
    const gust=w.value("pil_gust")+(.068+.029*run+.018*evade);
    const driftYaw=blend(w.value("pil_drift"),spin,.31);
    w.set("pil_gust",gust);w.set("pil_drift",driftYaw);
    for(let strip=0;strip<2;strip++){
        let silkAt=torso(v(-.128,.544,.171));
        const lengths=strip?[.125,.145,.182]:[.143,.163,.182,.209];
        let last=e();
        for(let i=0;i<lengths.length;i++){
            const ripple=gust-.947*i+2.18*strip;
            const lift=run*.427+.162*impact+.695*evade;
            const slipstream=.943*run*(.562-.438*dz);
            const drift=v(-.623+.263*strip+.197*sin(ripple)+.061*i-.386*dx*run-
                .924*dx*evade-1.93*driftYaw+.092*sin(time*.89),
                -.573-.205*i+lift+.347*cos(.76*ripple)+.071*going*sin(phase-i*.527),
                .548+.138*strip+slipstream+.169*cos(ripple)+.73*evade);
            const id=(strip?154:150)+i;
            let silk=pilQ(pilDown(drift),e(0,.282*sin(ripple*.895)-.263*strip,0));
            if(adjacent){
                const prior=pilQ(inv,w.body(id)!.rotation);
                silk=pilLimit(prior,pilTurn(prior,silk,.485-.043*i+.093*evade),.225);
            }
            if(i)silk=pilLimit(last,silk,.441);
            last=silk;
            draw(id,silkAt,silk);
            silkAt=sum(silkAt,rot(silk,v(0,-lengths[i],0)));
        }
    }
}
