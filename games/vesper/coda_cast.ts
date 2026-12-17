// The last exchange. Only render poses and lights are written here.
function codaSet(w:World,id:number,p:Place,q:Quat){
  const piece=w.body(id)!;
  piece.place(p.x,p.y,p.z);
  piece.turn(q.x,q.y,q.z,q.w);
}
function codaLamp(w:World,id:number,p:Place){
  w.body(id)!.place(p.x,p.y,p.z);
}
function codaArms(g:Frame,n:number,bird:Place){
  const {w,hero:h}=g;
  const a=h.yaw,root=pilE(0,a);
  const hands=codaGrip(g,n);
  const carry=hands.cradle, offer=hands.spread;
  const high=offer*(1-hands.lower), relax=offer*hands.lower;
  const bow=ease((n-109)/91)-ease((n-204)/132);
  const dx=bird.x-h.x,dz=bird.z-h.z;
  const pitch=Math.atan2(bird.y-h.y-1.621,Math.hypot(dx,dz));
  const gaze=sat(wrap(headingTo(h,bird)-a),-.57,.57);
  const nod=sat(.529*pitch-.018-.063*bow-.129*carry,-.548,.462);
  const head=pilQ(root,pilE(nod,.671*gaze+.025*Math.cos(n*.043),.047*bow-.081*carry));
  w.body(102)!.turn(head.x,head.y,head.z,head.w);
  if(n<5)return;
  // Offsets and segment lengths match the pilgrim's three-link arms.
  // Stop the wrist short of the desired contact by the length of the
  // curled fingers. The bird settles on the upper rim of the vessel.
  const blend=ease((n-5)/31);
  // The left palm opens on the first beat. The right keeps the vessel
  // under the brass feet until the wing lifts, then turns it outward.
  const second=g.s.mercy?ease((n-263)/77):0;
  const chest=w.body(100)!;
  let lamp=vec(0,0,0);
  for(const s of [-1,1]){
    const id=s<0?113:123;
    const release=s<0?offer:second;
    const start=pilSum(chest.position,pilRotate(chest.rotation,pilV(.213*s,.503,0)));
    const glove=pilE(1.532+.171*carry-.593*relax,s*(.528-.357*high+.145*carry),
                     s*(-.212-.356*carry+.19*high));
    const grip=relative(h,a,hands.x+s*(.317*release-.052*relax),
                       hands.y-.12*relax,hands.depth-.047*release);
    const rest=w.body(id+2)!;
    const bend=pilRotate(root,pilV(.841*s,-.784,.839));
    const orient=(v:Vec3)=>pilQ(root,pilDown(pilRotate(pilE(0,-a),v)));
    const palm=pilV(s<0?.076:-.072,-.116,-.049);
    const wanted=pilQ(root,glove);
    const initial=pilTurn(rest.rotation,wanted,blend);
    const hold=pilRotate(wanted,palm);
    const wrist=slide(rest.position,pilSub(grip,hold),blend);
    // Keep the intended support point beneath the clockwork bird fixed.
    // Turning a palm away from a runner also changes where its wrist
    // must stop. Solve the elbow again around that same point.
    const point=pilSum(wrist,pilRotate(initial,palm));
    let pose=initial;
    const roll=pilE(0,-s*.67*blend);
    const arm=(q:Quat)=>{
      const goal=pilSub(point,pilRotate(q,palm));
      const joint=pilLimb(start,goal,bend,.325,.267);
      const fore=orient(pilSub(joint.tip,joint.mid));
      const lower=pilQ(fore,roll);
      return {joint,lower};
    };
    for(let j=0;j<3;j++)pose=pilGrip(arm(pose).lower,initial,s);
    const {joint,lower}=arm(pose);
    pose=pilGrip(lower,pose,s);
    codaSet(w,id,start,orient(pilSub(joint.mid,start)));
    codaSet(w,id+1,joint.mid,lower);
    codaSet(w,id+2,joint.tip,pose);
    const name=s<0?"pil_l":"pil_r";
    w.set(name+"x",joint.tip.x);w.set(name+"y",joint.tip.y);w.set(name+"z",joint.tip.z);
    if(s>0)lamp=pilSum(wrist,hold);
  }
  codaSet(w,131,slide(w.body(131)!.position,lamp,blend),pilE(.18*Math.sin(n*.064),a+.017*n,.13));
}

function codaVoice(g:Frame,n:number,p:Place){
  const {w,hero:h}=g, open=!!g.s.mercy;
  const t=n/60;
  const land=1-ease((n-71)/54);
  const offer=open?ease((n-220)/68):
    .667*ease((n-190)/45)*(1-ease((n-242)/66));
  const hush=open?0:ease((n-405)/18)*(1-ease((n-423)/69));
  const wing=land+offer+.291*hush;
  const note=ease((n-118)/31)*(1-ease((n-171)/36));
  const last=open?ease((n-241)/37)*(1-ease((n-308)/31)):0;
  const flap=t*29.31+.52*Math.cos(8.57*t);
  const release=ease((n-225)/106);
  const a=h.yaw;
  const side=open?-1:1;
  let yaw=a+side*(Math.PI-.836*ease(n/95))*(open?1-release:1);
  if(!open)yaw+=1.482*ease((n-291)/85)-.216*hush;
  const lift=wing*(.104+.078*Math.sin(flap));
  let climb=lift+.106*note-.165*(open?0:ease((n-248)/97))+.147*hush;
  if(open&&n>=341){
    const u=ease((n-341)/149), t=Math.max(0,(n-490)/308);
    const change=ease((n-341)/48);
    yaw=a+change*(1.412-1.42*u-3.432*t*t*(2-t));
    climb+=.417*change;
  }
  const body=overturePivot(p,climb,yaw,.091*wing*Math.cos(3.21*t));
  const glance=side*(.351*Math.sin(t*2.186)-.087);
  const head=nightingale(w,body,t,wing,note+last,flap,glance,wing);
  for(let i=0;i<3;i++){
    const power=note+last;
    const a=TAU*i/3+3.01*t;
    const stream=overtureChild(head,vec(0,-.002,-.046),.471+.66*Math.cos(a),
                                Math.PI-.785*Math.sin(a),a);
    if(power<.013)stream.p=vec(0,-96,0);
    overturePlace(w,79+i,stream);
  }
  for(let i=0;i<5;i++){
    const past=codaSong(g,Math.max(0,n-7*i));
    const r=(.063+.042*i)*(.27+.89*wing);
    const q=overtureMove(past,r*Math.sin(i+3.03*t),.069*Math.cos(t*2+i),r*Math.cos(i+3.03*t));
    const trail=overturePivot(q,t*1.72,i+t*1.421,t*1.531);
    if(!open&&n>357+i*12)trail.p=vec(0,-96,0);
    overturePlace(w,18+i,trail);
  }
  codaLamp(w,14074,relative(h,a,.521,1.827,.563));
}

function codaChorus(g:Frame,n:number,b:Place){
  // The singers leave in pairs. Vary their initial direction, rate of
  // ascent and downstroke independently to break up the spiral.
  const h=g.hero;
  for(let j=0;j<16;j++){
    const age=n-412-9*Math.floor(j/2)-5*(j%2);
    if(age<0)continue;
    const t=age/60, u=ease(t/.279), soar=ease((t-.183)/.471);
    const a=j*2.401;
    // Leave either side of the arch with folded wings. When the pilgrim
    // stands close, send the whole flight out through the other opening.
    const reverse=dist(h,b)<1.747&&Math.abs(h.z-b.z)>.778;
    const start=(reverse?h.z>b.z:j%2)?Math.PI:0;
    const phase=start+.167*Math.sin(a)+soar*(.516*Math.cos(a)+
                     t*(1.49+.257*Math.sin(a)));
    const flap=Math.sin(t*(24.5+2.724*Math.cos(a))+1.776*j);
    const radius=.124+.865*u+soar*t*(.853+.243*Math.sin(j));
    const height=.713+.213*u+soar*(1.124+(.984+.778*(.5+.5*Math.cos(a*1.19)))*t);
    const p=overtureMove(b,radius*Math.sin(phase),height+.037*flap,
                          radius*Math.cos(phase));
    const body=overturePivot(p,.076+.284/(1+t),phase-Math.PI+.5*Math.PI*soar,
                             .342*Math.sin(phase+.73));
    const id=100+3*j;
    overturePlace(g.w,id,body);
    for(const s of [-1,1]){
      const arm=overtureChild(body,vec(s*.027,.013,-.009),.004,-s*.098,
                      s*lerp(1.11,.127+.848*flap*(.773+.22*Math.sin(2.46*t+a)),u));
      overturePlace(g.w,id+(s<0?1:2),arm);
    }
  }
}

function codaBellPose(g:Frame,n:number){
  const {w,s}=g, b=codaBell(g);
  const p=codaSong(g,n);
  const open=!!s.mercy;
  const rise=ease((n-276)/136);
  const hush=ease((n-416)/76);
  const force=open?rise*(1-.37*ease((n-456)/416)):rise*(1-hush);
  const swing=.347*force*Math.cos((n-422)*.046);
  const arc=.077*Math.sin(s.clock*.041)*(1-rise)+swing;
  const q=pilE(arc);
  w.body(6000)!.turn(q.x,q.y,q.z,q.w);
  const heart=above(b,.733+.055*Math.sin(.056*n)-(open?0:5.943*hush));
  codaLamp(w,6100,heart);
  codaLamp(w,14082,relative(b,g.hero.yaw,-1.141,1.047+.47*force-8.18*(open?0:hush),-1.996));
  const dusk=relative(g.hero,g.hero.yaw,-1.827,2.268,-1.13);
  codaLamp(w,14083,slide(relative(b,g.hero.yaw,1.131,2.528,.894),dusk,
                         open?0:ease((n-493)/122)));
  codaLamp(w,14084,above(b,-5.7+(open?1:1-hush)*4.73*force));
  codaLamp(w,14085,above(b,-23+(open?26.4*ease((n-361)/142):0)));
  for(let j=0;j<5;j++){
    const k=(s.clock*1.13+241*j)%660;
    const height=(open?.48:1.04)+k*.0062-(open?0:7*ease((n-342-j*5)/119));
    const sparks=overturePivot(above(b,height),.23*Math.cos(j),j*1.134-k*.014,.149*Math.sin(j));
    overturePlace(w,87+j,sparks);
  }
  codaArms(g,n,p);
  codaVoice(g,n,p);
  if(open)codaChorus(g,n,b);
}
function codaCast(g:Frame){
  const {w,s}=g,n=s.elapsed;
  if(s.film===DAWN){codaBellPose(g,n);return}
  if(s.film!==BEGIN_BOSS&&s.film!==REVEAL){
    if(w.value("coda_glow")){
      for(let j=82;j<=85;j++)codaLamp(w,14000+j,vec(0,-96,0));
      w.set("coda_glow",0);
    }
    return;
  }
  if(!w.value("coda_glow"))w.set("coda_glow",1);
  const reveal=s.film===REVEAL, f=g.foes[0],h=g.hero;
  const raise=ease((n-66)/322), release=ease((n-207)/87);
  const flare=reveal?release*(1-ease((n-317)/191)):raise*(1-ease((n-467)/202));
  const subject=!reveal&&n>=453&&n<600;
  codaLamp(w,14082,relative(f,f.yaw,1.442,1.641+1.384*raise,2.713));
  codaLamp(w,14083,relative(f,f.yaw,-2.083,3.719,.64));
  codaLamp(w,14084,relative(f,f.yaw,.049,1.797,.341+1.628*flare));
  codaLamp(w,14085,relative(f,f.yaw,.092,-21.5+24.712*flare,-2.173));
  if(subject){
    const nod=.121+.082*ease((n-495)/72);
    const face=pilE(nod,h.yaw-.09+.104*ease((n-471)/119),-.034);
    w.body(102)!.turn(face.x,face.y,face.z,face.w);
    codaLamp(w,14082,relative(h,h.yaw,.694,.998,1.623));
    codaLamp(w,14083,relative(h,h.yaw,-.584,1.898,-.275));
  }
}
