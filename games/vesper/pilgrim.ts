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
    if(a===b&&b===d&&d===f&&f===support&&(Math.abs(oldGrade)+Math.abs(oldRoll)<(held?.0001:.11))){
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
    }
    // Trace the shell of the sole in the same 28 sections as the
    // leather last. A diagonal step can snag the sloping bevel,
    // where testing just heel and toe misses the entire stair.
    function rim(depth:number,width:number,length:number,power:number){
        function edge(cross:number,z:number){
            const heel=pilCap((z+.076)/.149);
            const x=-.006*side*(1-heel), r=cross*width*(1-.23*heel);
            tread(x+r,z,depth);
            if(r>0)tread(x-r,z,depth);
        }
        edge(0,-.065-length);
        edge(0,-.065+length);
        edge(1,-.065);
        for(let i=1;i<=6;i++){
            const t=i*Math.PI/14;
            const x=Math.sin(t)**power, d=length*Math.cos(t)**power;
            edge(x,-.065-d);
            edge(x,-.065+d);
        }
    }
    rim(.089,.058,.139,.67);
    rim(.085,.063,.143,.67);
    rim(.076,.064,.145,.67);
    rim(.07,.065,.146,.67);
    if(Math.abs(pitch)>.09)rim(.042,.063,.141,.74);
    return {pitch,roll,grade,base};
}

// The return curve follows the heel up behind the runner before the
// knee comes forward. A planted toe stays on its world-space pivot.
function pilStride(phase:number,side:number,speed:number,run:number,slope:number,drive:number) {
    const stride=Math.min(3.35,1.37+.32*speed);
    const sprint=pilCap((speed-3.75)/2.35);
    const span=(.366-.041*run+.058*drive)*(1-(.134+.164*run)*slope);
    const bias=.047*drive;
    const cycle=phase/(2*Math.PI)+(side>0?.5:0)-bias/stride;
    const u=cycle-Math.floor(cycle+.5);
    const support=2*span/stride;
    const stance=Math.abs(u)<=.5*support;
    const unload=drive*(.482+.151*sprint);
    const heel=(pitch:number)=>.204*(1-Math.cos(pitch))-.089*Math.sin(pitch);
    if(stance){
        const pitch=-unload*pilS(.043,.5,u/support);
        return {s:-stride*u-bias+heel(pitch),lift:0,pitch,stance};
    }
    const t=((u<0?u+1:u)-.5*support)/(1-support);
    const f=t*(1-t), h=Math.sin(t*Math.PI);
    const swing=pilBlend(-span,span,t*t*(3-2*t))-
        stride*(1-support)*f*(1-2*t)*Math.exp(-f*(2.9+3.1*t));
    const s=swing-bias+heel(-unload)*(1-pilS(0,.15,t))-
                 (.139+.026*sprint)*drive*pilS(0,.206,t)*(1-pilS(.206,.493,t));
    const normal=(.082+.113*run+.039*sprint+.054*slope)*h*h*(1.09-.29*t);
    const kick=(.268+.103*sprint)*pilS(0,.322,t)*(1-pilS(.322,.979,t));
    const lift=pilBlend(normal,kick,drive);
    const relaxed=h*h*(-2.9+3.95*t+.48*h)*(.36+.64*run);
    const pitch=pilBlend(relaxed,-(.927+.116*sprint)*pilS(0,.233,t)*(1-pilS(.233,.65,t))+
            .139*pilS(.574,.75,t)*(1-pilS(.75,1,t)),drive)-unload*(1-pilS(0,.211,t));
    return {s,lift,pitch,stance};
}

// The outer face of the sleeve sits 68 mm from the forearm axis.
// Both gauntlets fit within 64 mm of the wrist along every normal at
// least 92 degrees from this line through the fingers. Keep the wrist
// free to roll, bending it away only as it approaches the mechanism.
function pilGrip(lower:Quat,hand:Quat,side:number){
    const outside=pilRotate(lower,pilV(side,0,0));
    const fingers=pilRotate(hand,pilV(0,-.927183855,-.374606593));
    const along=pilDot(fingers,outside);
    if(along<=-.035)return hand;
    const arm=pilRotate(lower,pilV(0,-1,0));
    const span=pilSub(fingers,pilMul(outside,along));
    const lead=Math.max(0,.35-pilDot(span,arm))*pilS(.76,.985,along);
    const tangent=pilUnit(pilSum(span,pilMul(arm,lead)));
    const wanted=pilSub(pilMul(tangent,.999387312),pilMul(outside,.035));
    const axis=pilCross(fingers,wanted);
    const turn=pilUnitQ({...axis,w:1+pilDot(fingers,wanted)});
    return pilQ(turn,hand);
}

type PilHand={wrist:Vec3,socket:Vec3,tip:Vec3};

function pilCatch(hand:PilHand){return pilLerp(hand.socket,hand.tip,.7)}

// Keep even a last-moment guard still during the brief impact hold.
// The fork has the actual travel reached on that tick.
function pilHeld(w:World):PilHand[]{
    return [-1,1].map(side=>{
        const id=side<0?114:124, fore=w.body(id)!;
        const fork=w.value(side<0?"pil_l_reed_fork":"pil_r_reed_fork");
        const brass=(y:number,z:number)=>pilSum(fore.position,pilRotate(fore.rotation,pilV(side*.096,y,z)));
        return {wrist:w.body(id+1)!.position,socket:brass(-.253,0),tip:brass(-fork-.253,.027)};
    });
}

function pilgrim(w:World,p:Vec3,yaw:number,time:number,phase:number,speed:number,
                 strafe:number,advance:number,action:string,t:number,hand:number,vitality:number,
                 floorAt?:(x:number,z:number)=>number):PilHand[]{
    const v=pilV, sum=pilSum, rot=pilRotate, e=pilE, blend=pilBlend, lerp=pilLerp, smooth=pilS;
    const sin=Math.sin, cos=Math.cos, pi=Math.PI;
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
    // Facing an offering can change heading instantly. Lead with the eyes
    // and let the hips turn underneath. Restore the same world direction
    // of travel in the temporary local frame, including a backwards dodge.
    const delta=adjacent?Math.atan2(sin(deltaYaw),cos(deltaYaw)):0;
    const rate=action==="channel"?.164:action==="evade"?.411:action==="light"?.379:.292;
    const spin=Math.max(-rate,Math.min(rate,delta));
    const remainder=delta-spin;
    if(remainder){
        const x=strafe;
        strafe=cos(remainder)*x-sin(remainder)*advance;
        advance=sin(remainder)*x+cos(remainder)*advance;
        yaw-=remainder;
    }
    const base=e(0,yaw), inv=e(0,-yaw);
    const looking=Math.max(-1,Math.min(1,remainder*1.058));
    const rise=adjacent?Math.abs(p.y-w.value("pil_origin_y"))*60/Math.max(.17,speed):0;
    const slope=blend(w.value("pil_grade"),smooth(.131,.418,rise),.37);
    w.set("pil_grade",slope);
    const seated=adjacent?w.body(100)!.position.y-w.value("pil_origin_y"):1;
    w.set("pil_origin_y",p.y);
    w.set("pil_origin_x",p.x);w.set("pil_origin_z",p.z);w.set("pil_yaw",yaw);
    const moving=action==="idle"||action==="run";
    const light=action==="light", heavy=action==="heavy", heal=action==="heal";
    const brace=action==="parry"?smooth(0,.122,t)*(1-smooth(.34,.84,t)):0;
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
    // Finish standing over the planted lead foot if a kneeling shot
    // is cut early. A movement command can take over immediately.
    const rising=action==="idle"&&speed<.13&&seated>.47?pilCap((.89-seated)/.409):0;
    const low=action==="kneel"?1:action==="rise"?1-smooth(.06,.89,t):
              action==="fall"?smooth(.06,.78,t):rising;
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
    const drive=smooth(.56,.967,-dz)*smooth(1.04,3.54,speed)*going*(1-.834*slope);
    const along=dx*rail-dz*across;
    const corner=moving?smooth(1.13,3.54,speed)*smooth(.652,.947,-dz):0;
    const beat=cos(phase*2-.21), step=sin(phase);
    const oldRest=w.value("pil_rest");
    const restWeight=adjacent?oldRest+Math.max(-.136,Math.min(.139,(moving?1-going:0)-oldRest)):
                              (moving?1-going:0);
    w.set("pil_rest",restWeight);
    const pivot=(restWeight>.25||channel>0) && Math.abs(spin)>.038;
    const plantedRight=w.value("pil_r_plant")!==0;
    const initial=w.value("pil_pivot")||(plantedRight?pi:0);
    const pivotPhase=pivot?(initial+Math.abs(spin)*(channel?2.74:3.6))%(2*pi):0;
    w.set("pil_pivot",pivotPhase);
    const shift=restWeight*(.75+.17*breath+.08*sin(time*.89));
    const lean=run*Math.max(-1,Math.min(1,(.37*spin+.63*w.value("pil_drift"))*5.67));
    const launch=drive*4*going*(1-going);
    const stridePitch=going*(.032*sin(phase*2-.74)+.016*cos(phase-.2));
    const duck=.078*run+.034*Math.abs(rail)+.022*sprint+.012*shift+.116*impact+.042*gather+.054*prayer+
               .324*evade-.055*air+.048*hurt+.057*brace;
    const y=blend(.955-duck+.006*breath-(.021+.019*run+.008*sprint)*beat*going,.546,low);
    const sway=-.032*cos(phase-.19)*going-.042*shift;
    // The impact takes a little forward speed out of the belt. The
    // shoulders carry through while the hind heel comes off the floor.
    const recoil=drive*(.021+.012*sprint)*sin(2*phase-.376);
    const hips=v(sway*across-.018*hand*impact-.024*lean,y,sway*rail+.023*low-.039*impact+recoil-.035*launch);
    const waist=e(-.06*run,.149*step*going-.17*hand*impact-.513*track-.129*shift,
                  -.049*cos(phase-.16)*going-.063*shift);
    const twist=.236*looking-.192*sin(phase-.107)*going-.13*rail+.127*shift+hand*(-.46*winding+.88*sweep*engage)+.17*hurt-.32*evade-.25*brace;
    let chest=e(-.077-.045*shift+.166*run*dz+.088*sprint*dz+stridePitch-.078*launch-.039*drive*cos(phase*2-.397)-.19*impact+.14*gather-
                  .12*prayer+(.55*dz-.214)*evade+.31*hurt-.15*low-.91*slump+.012*breath,
                  twist,.207*lean-.16*run*dx-.59*evade*dx+.126*hurt+.065*cos(phase-.24)*going-.044*shift);

    if(adjacent)chest=pilLimit(pilQ(inv,w.body(100)!.rotation),chest,
        action==="evade"?.193+.067*evade:.405);

    // Determine both foot targets before solving the pelvis. A longer step
    // shortens the vertical reach available to the articulated leg.
    function sole(s:number) {
        const id=s<0?110:120, name=s<0?"pil_l":"pil_r";
        const shoe=pilStride(phase,s,speed,run,slope,drive);
        const reach=shoe.s*going*along;
        const settle=heal||channel?1:s>0?smooth(.09,.71,restWeight):smooth(.341,.969,restWeight);
        const lane=corner*(.021*smooth(.018,.113,Math.abs(spin))+.096*smooth(.012,.116,s*spin));
        const width=s*(.106+.056*settle+.018*engage+.039*hurt+.036*Math.abs(rail)+lane);
        let x=width*across+reach*rail;
        let z=width*rail-reach*across+s*(.041*(1-going)+.091*settle);
        let pitch=shoe.pitch*going, lift=shoe.lift*going;
        let supportGesture=s<0&&(rising>0||
            action==="idle"&&oldRest<.96&&w.value("pil_l_plant")>0);
        if(s>0&&rising>0)lift+=.061*sin(pi*low)**2;
        if(pivot){
            const sweep=s*sin(pivotPhase);
            lift+=.075*Math.max(0,sweep);
            supportGesture=sweep<0;
        }
        let turn=-s*(.087+.205*settle)-.927*track;
        if(corner>0&&Math.abs(spin)>.002){
            // Forecast the support point on the curved path to keep
            // the outside leg from swinging across the other boot.
            const theta=corner*Math.max(-.425,Math.min(.425,spin*60*reach/speed));
            const half=.5*theta;
            const arc=reach*(1-half*half/6);
            const tangent=track-half-.5*spin*corner;
            x=width*cos(track-theta)+arc*sin(tangent);
            z=width*sin(track-theta)-arc*cos(tangent);
            turn+=theta;
        }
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
                // Roll through the loaded toe before the push ends.
                // This lets a heavier gesture cross an uphill step.
                const rise=.369*smooth(.28,.976,ground)*(1-smooth(0,.271,trail));
                pitch-=.69*sin(pi*trail)+rise;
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
        // A cancelled gesture should unwind the boot with the leg,
        // even while the ground under a new target changes in one tick.
        let priorPitch=pitch;
        if(adjacent){
            const toe=rot(w.body(id+2)!.rotation,v(0,0,-1));
            const sine=toe.y/cos(w.value(name+"_bank"));
            priorPitch=Math.asin(Math.max(-1,Math.min(1,sine)))-w.value(name+"_slope");
            const rate=.239+.083*evade+.061*impact;
            pitch=priorPitch+Math.max(-rate,Math.min(rate,pitch-priorPitch));
        }
        let foot=v(x,pilSole(pitch)+lift*(1-low),z);
        const want=scene(foot);
        // Accelerate over the loaded boot, even if the request to run
        // arrived while the other heel was still rising from a stop.
        const loaded=moving&&going>old&&shoe.stance&&old<.93;
        const fixed=lift<.0005 && ((shoe.stance && going>.92 && moving)||loaded||supportGesture);
        const lock=w.value(name+"_plant")!==0;
        const ax=w.value(name+"_ax"), az=w.value(name+"_az");
        const anchor=rot(inv,v(ax-p.x,foot.y,az-p.z));
        const tolerance=action==="idle"&&s<0&&supportGesture?.243:
                        (supportGesture||pitch<-.091)&&lock?.183:.121;
        const hold=adjacent && fixed && (lock||loaded||supportGesture) &&
                   Math.hypot(want.x-ax,want.z-az)<tolerance &&
                   s*(anchor.x*across+anchor.z*rail)>(pivot?.069:.091);
        if(hold){
            foot=anchor;
            if((moving&&shoe.stance||supportGesture)&&Math.min(pitch,priorPitch)<-.00001){
                const toe=v(-.006*s,-.089,-.204);
                const before=rot(pilQ(inv,w.body(id+2)!.rotation),toe);
                const after=rot(e(pitch+w.value(name+"_slope"),w.value(name+"_yaw")-yaw,
                                  w.value(name+"_bank")),toe);
                foot=v(anchor.x+before.x-after.x,anchor.y,anchor.z+before.z-after.z);
            }
        }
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
                const landing=fixed&&!lock&&travel<.089;
                if(!hold&&!landing&&(!supportGesture||travel>.011))lift=Math.max(lift,liftStep);
                let x=blend(prev.x,foot.x,blendStep), z=blend(prev.z,foot.z,blendStep);
                if(action==="evade"&&!hold){
                    // Reversing into a dodge can move the pelvis a full
                    // stride before the lifted boot is ready to change course.
                    const behind=rot(inv,v(boot.position.x-previousX,0,boot.position.z-previousZ));
                    const d=Math.hypot(x-behind.x,z-behind.z);
                    const k=Math.min(1,(.119+.123*evade)/Math.max(.0001,d));
                    x=blend(behind.x,x,k);
                    z=blend(behind.z,z,k);
                }
                const push=moving&&!hold?s*Math.max(0,.091-s*(x*across+z*rail)):0;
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
    const neck=torso(v(-.53*sway*drive,.58+.011*beat*drive,-.253*recoil));
    const head=e(-.061-.089*shift-.086*sprint-.108*exhausted-.27*prayer-.14*hurt-.21*low-.89*slump-
                 .21*evade+.015*sin(time*2.2)+.032*beat*going,
                 .17*twist+.489*looking+.11*sin(.93*time)*(1-going)-.052*shift,
                 .076*lean-.035*run*dx-.024*sin(.69*time)-.075*hurt-.15*dx*evade+.05*shift);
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
            const turn=smooth(.096,.281,Math.abs(spin));
            q=pilLimit(prior,pilTurn(prior,goal,.438+.114*impact+.187*evade+.238*turn),
                       .243+.142*turn);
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
    const hands:PilHand[]=[];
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
        // Keep the vessel arm tucked while the free fist travels in a
        // longer arc. The forearm folds as the elbow comes forward.
        const carry=s*sin(phase-.234-.03*s);
        const stroke=open?.033-(.508+.074*sprint)*carry:-.173-(.781+.092*sprint)*carry;
        const fold=stroke+(open?1.569+.127*carry:1.431-.213*carry)+.124*s*cos(phase-.273);
        const arc=v(open?.068+.061*carry:-.086-.079*carry,
                    -.314*cos(stroke)-.253*cos(fold),-.314*sin(stroke)-.253*sin(fold));
        let wrist=lerp(rest,lerp(jog,arc,drive),going);
        let palm=e(open?1.406:.241,open?-.49:-1.38,s*.118);
        palm=pilTurn(palm,e(open?1.45-.188*armPhase:1.13-.49*armPhase,
                   open?-.31-.14*armPhase:-.425-.184*armPhase,open?.11:.97-.366*armPhase),going);
        if(open)palm=pilTurn(palm,e(1.636-.068*carry,-.347-.157*carry,.079),drive);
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
        if(brace){
            // Catch the blow on the first two sections of the left
            // fork. Keep the lamp clear and the right arm ready to cut.
            wrist=lerp(wrist,open?v(.04,-.35,-.18):v(-.248,-.1,-.169),brace);
            palm=pilTurn(palm,open?e(1.37,-.41,.2):e(1.04,-.721,.743),brace);
            guard=brace;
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
            const limit=.087+.154*impact+.087*evade+.014*run+.073*brace;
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
        }
        // The elbow can move away from the ribs on the very first pose
        // after a cut. Reattach the wrist even without a previous arm.
        arm.tip=sum(arm.mid,rot(lower,v(0,-.267,0)));
        if(action==="hurt"){
            // A blow can interrupt a cross-body sweep. Move both ends
            // of the forearm around the ribs together, keeping its length
            // and resolving the upper arm from the shoulder socket.
            const joint=rot(torsoQ,pilSub(arm.mid,shoulder));
            const shaft=rot(torsoQ,pilSub(arm.tip,arm.mid));
            const x=(s*.213+joint.x)/.261, z=joint.z/.205;
            const dx=shaft.x/.261, dz=shaft.z/.205;
            const u=pilCap(-(x*dx+z*dz)/Math.max(.0001,dx*dx+dz*dz));
            const a=x+dx*u, b=z+dz*u;
            const dist=Math.hypot(a,b);
            if(dist<1&&joint.y<-.126){
                const k=1/Math.max(.05,dist)-1;
                const px=joint.x+.261*a*k, pz=joint.z+.205*b*k;
                const r=Math.min(1,.312/Math.max(.001,Math.hypot(px,pz)));
                const next=v(r*px,-Math.sqrt(Math.max(0,.325**2-r*r*(px*px+pz*pz))),r*pz);
                const shift=rot(chest,pilSub(next,joint));
                arm.mid=sum(arm.mid,shift);
                arm.tip=sum(arm.tip,shift);
                upper=pilDown(pilSub(arm.mid,shoulder));
            }
        }
        draw(id+3,shoulder,upper);
        draw(id+4,arm.mid,lower);
        // The attacking arm draws three telescoping reeds in sequence.
        // Keep the last 34 mm of each inside the preceding runner, even
        // at full reach. If interrupted, the springs still take time to close.
        const drawn=heavy?smooth(.045,.449,t)*(1-smooth(.685,.905,t)):
                    light && s===hand?smooth(.031,.305,t)*(1-smooth(.523,.809,t)):
                    s<0?.45*brace:0;
        const last=adjacent?w.value(name+"_reed"):0;
        const travel=Math.max(last-.195,Math.min(last+.192,drawn));
        const slide=.196*smooth(0,.61,travel);
        const pipe=slide+.196*smooth(.195,.805,travel);
        const fork=pipe+.196*smooth(.39,1,travel);
        w.set(name+"_reed",travel);
        w.set(name+"_reed_slide",slide);
        w.set(name+"_reed_pipe",pipe);
        w.set(name+"_reed_fork",fork);
        let glove=pilTurn(pilQ(chest,palm),e(.08,-s*.59),slump);
        glove=pilGrip(lower,glove,s);
        if(adjacent)glove=pilLimit(pilQ(inv,w.body(id+5)!.rotation),glove,.435);
        glove=pilGrip(lower,glove,s);
        draw(id+5,arm.tip,glove);
        const mark=scene(arm.tip);
        // Use the pose just solved for the hand and the long tine. Reads
        // from the world would put the light one frame behind the steel.
        const brass=(y:number,z:number)=>scene(sum(arm.mid,rot(lower,v(s*.096,y,z))));
        hands.push({wrist:mark,socket:brass(-.253,0),tip:brass(-fork-.253,.027)});
        w.set(name+"x",mark.x);w.set(name+"y",mark.y);w.set(name+"z",mark.z);
        if(open){
            // When the wrist folds in a recoil, carry the hovering light
            // just outside the lip of the brass bracer.
            let offset=rot(glove,v(0,-.074,-.105-.006*breath-.094*impact));
            const shaft=pilSub(arm.mid,arm.tip);
            const along=pilCap(pilDot(offset,shaft)/(.267**2));
            if(along>0){
                const out=pilSub(offset,pilMul(shaft,along));
                const radius=pilLength(out);
                const gap=Math.min(.042,.127+.012*along-radius);
                if(gap>0)offset=sum(offset,pilMul(pilUnit(out),gap*smooth(.035,.249,along)));
            }
            // The light has a 50 mm radius. Guide its centre around the
            // inside of the new brass box, preserving its orbit radius.
            const away=rot(lower,v(1,0,0));
            const across=pilDot(offset,away);
            if(across>.014){
                const lateral=pilSub(offset,pilMul(away,across));
                const height=Math.sqrt(pilDot(offset,offset)-.014*.014);
                const tangent=pilLength(lateral)>.0001?pilUnit(lateral):rot(lower,v(0,-1,0));
                offset=sum(pilMul(tangent,height),pilMul(away,.014));
            }
            const centre=sum(arm.tip,offset);
            const orb=e(.24*sin(2*time),time*1.31+impact*1.7,.34*cos(1.4*time));
            draw(131,centre,adjacent?pilLimit(pilQ(inv,w.body(131)!.rotation),orb,.419):orb);
        }

        // Separate coat leaves sweep around each moving thigh.
        const wind=.047*sin(2.7*time+s)+.035*sin(4.4*time+phase+.22*s);
        // On a cross step the lifted boot may pass under the far
        // coat leaf. Let that leaf rise over the returning heel.
        const other=legs[s>0?0:1].foot;
        const passage=smooth(-.147,.038,s*other.x)*smooth(.234,.476,other.z)*
                      smooth(.239,.431,other.y);
        const reach=(light||heavy)?smooth(.261,.438,foot.z):0;
        const trail=.119+.365*run+.093*sprint+.68*evade+.239*impact+
                    .214*passage+.179*reach;
        const outside=smooth(.155,.404,lateral*s);
        train(s<0?140:141,s,e(-trail+.184*s*sin(phase-.68)*going-.558*low+wind,
             -s*(.159*going+.095*evade)+.19*twist,.072*s+.165*s*going-.10*dx*run-.33*dx*evade+.34*s*outside));
    }
    const bow=.142+.36*run+.10*step*going+.65*low+.57*evade+.28*impact;
    const stole=e(Math.max(bow,lap),
                   .18*twist,.053*sin(time*2.4));
    const priorStole=adjacent?pilQ(inv,w.body(142)!.rotation):stole;
    draw(142,hip,pilLimit(priorStole,pilTurn(priorStole,stole,lap>bow?.785:.451),.288));
    const hemRise=drive*(.084+.117*sprint+.024*cos(2*phase-.31));
    train(143,0,e(-.112-.485*run-.514*low-.73*evade-.22*impact-hemRise+.055*sin(time*2.8)+.09*step*going,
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
    return hands;
}
