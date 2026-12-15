function scenery(w:World,travel:number){
  for(let i=0;i<2;i++)w.body(20+i)!.place(33+72*i-travel,0,-4);
  w.body(22)!.place(-travel,0,-2.5);
  w.body(23)!.place(w.value("station")-travel,0,-2.5);
  // Cable splices pass behind the carriage and wrap outside the camera.
  for(let i=0;i<4;i++){
    const x=(i*6+3-travel%24+24)%24-12;
    w.body(40+i)!.place(x,2.68,-.06);
  }
  // A slow shift of viewpoint reveals the depth of the two riders.
  const pan=.36*Math.sin(travel*.049);
  w.view(9000)!.look({x:pan,y:.16*Math.sin(.11*travel),z:12},{x:0,y:0,z:0});
}

function flurry(w:World,direction:number){
  // Separate lanes at slightly different speeds. Wind moves the flakes
  // across the view in the direction the car is pushed.
  for(let i=0;i<12;i++){
    const cycle=(i*8.59+w.tick*(.128+.018*(i%5)))%22;
    const x=direction*(cycle-11);
    const y=direction ? 2.1-.39*i+.11*Math.sin(.28*cycle+i) : 20;
    w.body(50+i)!.place(x,y,-1.65);
  }
}

rule("crossing",w=>{
  if(!w.tick){
    w.music("crossing",.67);
    w.ambience("air",.39);
  }
  if(w.outcome){
    const result=w.outcome.result==="won"?"SONNENPASS   "+w.outcome.score+" / 300 PTS":
      w.value("damage")>=3?"ALL THREE LAMPS OUT":"MISSED THE PLATFORM";
    if(w.outcome.result==="won"){
      const lamps=3-w.value("damage");
      w.button("award",lamps+(lamps===1?" LAMP":" LAMPS")+" X 100 POINTS",
        {x:188,y:10,width:264,height:24});
    }
    if(w.outcome.result==="lost"&&w.value("damage")<3){
      w.button("braking","BRAKE EARLIER   HOLD S UNTIL STILL",
        {x:90,y:10,width:460,height:24});
    }
    w.button("result",result,{x:141,y:307,width:358,height:30});
    return;
  }
  const driver=w.player(1);
  if(driver.pressed("retry")){
    w.set("reset",1);
    return;
  }
  const brake=driver.held("brake");
  const run=driver.held("drive")&&!brake;
  const speed=w.value("speed"),limit=w.value("limit");
  const next=brake?Math.max(0,speed-w.value("braking")/60):
    run?Math.min(limit,speed+w.value("accel")/60):Math.max(0,speed-.2/60);
  const meters=w.value("travel")+(speed+next)/120;
  const dock=w.value("station")-meters;
  const gap=gale(meters);
  const wind=w.value("wind")*gap.pressure;
  const roll=balance(w,(next-speed)*60,wind);
  scenery(w,meters);
  w.set("travel",meters);
  w.set("speed",next);
  w.set("force",wind);
  if(meters>=1&&!w.value("departed"))w.set("departed",1);
  if(speed>0&&driver.pressed("brake"))w.sound("brake");
  const band=gap.distance<=0;
  const approaching=gap.distance>0 && gap.distance<=Math.max(.5,next*1.6);
  flurry(w,band?gap.direction:0);
  if(approaching && gap.number>w.value("warned")){
    w.set("warned",gap.number);
    w.sound("warning");
  }
  if(band && gap.number>w.value("entered")){
    w.set("entered",gap.number);
    w.sound("gust");
  }
  if(!band && w.value("entered")>w.value("cleared")){
    w.set("cleared",w.value("entered"));
    w.sound("chime");
  }

  // The cutout re-arms only after the car returns well inside the limit.
  const limitHit=Math.abs(roll)>=w.value("danger");
  const excursion=limitHit&&!w.value("tripped");
  if(excursion){
    w.body(32-w.value("damage"))!.place(0,20,0);
    w.set("struck",w.tick);
    w.set("squall",band?gap.number:0);
    w.set("tripped",1);
    w.sound("distress");
  }
  if(Math.abs(roll)<7 && w.value("tripped"))w.set("tripped",0);
  const damage=w.value("damage")+(excursion?1:0);
  if(excursion)w.set("damage",damage);
  const stopped=next<.0001;
  const inBay=stopped && Math.abs(dock)<=w.value("bay");
  const parked=inBay && Math.abs(roll)<5;
  const secure=parked?w.value("secure")+1:0;
  w.set("secure",secure);
  if(damage>=3 || dock < -w.value("bay")){
    if(damage<3)w.sound("distress");
    w.report("lost",Math.floor(meters));
  }else if(secure>=45){
    w.sound("arrival");
    w.report("won",300-100*damage);
  }

  const distance=next*next/(2*w.value("braking"));
  const atBrake=dock-distance;
  const lean=gap.direction>0?"A OR LEFT":"D OR RIGHT";
  let braking=false;
  let cue="HOLD W   DRIVE TO SONNENPASS";
  if(band)cue="GUST "+gap.number+"   HOLD W + "+lean+"   "+(9+gap.distance).toFixed(1)+" M";
  else if(approaching)cue="GUST IN "+gap.distance.toFixed(1)+" M   THEN W + "+lean;
  else if(dock<22){
    if(inBay)cue=parked?"HOLD STILL   DOCKING":"HOLD STILL   LET THE CAR SETTLE";
    else if(stopped && dock>w.value("bay"))cue=brake?"RELEASE S   HOLD W TO MOVE CLOSER":"HOLD W   MOVE CLOSER";
    else if(atBrake<.85 || brake){
      braking=!stopped;
      cue=brake?"KEEP HOLDING S":"RELEASE W   STOP WITHIN "+w.value("bay")+" M";
    }else cue="W   BRAKE IN "+atBrake.toFixed(1)+" M";
  }else if(meters>1)cue="HOLD W ONLY   RELEASE LEAN";
  const countdown=run && next===limit && atBrake>=.85 && atBrake<=3*next;
  if(countdown){
    w.button("brake_plan","BRAKE WITH S IN "+(atBrake/next).toFixed(1)+" SEC",
             {x:146,y:282,width:348,height:24});
    if(!band&&!approaching)cue="HOLD W ONLY   RELEASE LEAN";
  }else if(braking){
    // Leave the action where the driver was watching the countdown.
    const seconds=Math.ceil(10*next/w.value("braking"))/10;
    w.button("brake_hold",brake?"BRAKING   "+seconds.toFixed(1)+" SEC TO STOP":"BRAKE NOW   HOLD S",
             {x:146,y:282,width:348,height:24});
  }
  const struck=w.value("struck"),who=w.value("squall");
  if(struck && w.tick-struck<=210){
    w.button("warning",(who?"GUST "+who+"   ":"")+"TILT HIT "+w.value("danger")+" DEG   -1 LAMP",
             {x:94,y:countdown||braking?250:282,width:452,height:24});
  }else if(struck && !excursion){
    // Remember the last loss beside the lamp count after the warning expires.
    const cause=who?"GUST "+who+" TILT":"EXCESS TILT";
    w.button("lamp_loss","LAMP LOST   "+cause,{x:12,y:38,width:288,height:22});
  }
  const tilt=Math.floor(Math.abs(roll));
  w.button("lights","LAMPS "+(3-damage)+"/3",{x:12,y:10,width:124,height:24});
  w.button("distance",(inBay?"IN BAY":Math.max(0,Math.ceil(dock))+" M")+"   "+next.toFixed(1)+" M/S",
    {x:192,y:10,width:256,height:24});
  w.button("lean",tilt+" / "+w.value("danger")+" DEG",{x:470,y:10,width:158,height:24});
  w.button("crew",cue,{x:86,y:317,width:468,height:29});
});
