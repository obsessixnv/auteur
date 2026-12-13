// Poses are indexed by die (sun, fan, leaf, flower).
// Each print is specified back to front using the numbers on the plungers.
const poses = [
  [[-29,-29,0],[27,-24,24],[29,25,34],[-27,26,-9]],
  [[30,28,21],[-25,27,-25],[-29,-25,-33],[26,-26,11]],
  [[29,-28,-14],[-27,-23,-29],[30,25,32],[-27,26,12]]
];
const orders = [1234,3412,4213];
const dies = ["sun","fan","leaf","bloom"];

function movePart(w: World, id: number, x: number, y: number, z: number) {
  const scale = (24-z)/960;
  w.body(id)!.place((x-320)*scale,(180-y)*scale,z);
}

function drawPrint(w: World, order: number, copy: number, chain: number) {
  const sequence = String(chain);
  for (let die=0; die<4; die++) {
    const rank = sequence.indexOf(String(die+1));
    const pose = poses[order-1][die];
    const a = pose[2]*Math.PI/180;
    for (let j=0; j<details[die].length; j++) {
      const part = details[die][j];
      const id = 1000 + copy*100 + die*20 + j;
      const x = 116 + 218*copy + pose[0] + part[0]*Math.cos(a) - part[1]*Math.sin(a);
      const y = 180 + pose[1] + part[0]*Math.sin(a) + part[1]*Math.cos(a);
      const twist = -(pose[2]+part[2])*Math.PI/360;
      movePart(w,id,rank<0 ? -180 : x,y,-.04 + .027*rank + .005*part[3]);
      w.body(id)!.turn(0,0,Math.sin(twist),Math.cos(twist));
    }
  }
}

function inside(x:number, y:number, box:Bounds) {
  return x>=box.x && x<box.x+box.width && y>=box.y && y<box.y+box.height;
}

function displayKeys(w: World, chain: number, over: number) {
  const seq = String(chain);
  for (let i=0; i<4; i++) {
    const used = seq.indexOf(String(i+1))>=0;
    const id=300+20*i, y=112+51*i;
    movePart(w,id+5,!used && over===i+1 ? 538 : -120,y,-.086);
    movePart(w,id+6,used ? 538 : -120,y,.11);
    movePart(w,id+7,used ? 480 : -120,y,.118);
    movePart(w,id+8,used ? 592 : -120,y+3,.123);
    movePart(w,id+9,used ? 600 : -120,y,.126);
    for(let k=0;k<4;k++) {
      movePart(w,200+4*k+i,seq.indexOf(String(i+1))===k ? 277+38*k : -120,288,-.05);
    }
  }
}

function roller(w: World, stroke: number) {
  const y=stroke>0 ? 93+(12-stroke)*15.8 : -100;
  movePart(w,140,334,y,.078);
  movePart(w,141,334,y,.084);
  movePart(w,142,334,y-1,.091);
  movePart(w,143,237,y,.095);
  movePart(w,144,431,y,.095);
}

rule("press", w => {
  const p=w.player(1);
  const x=p.value("pointer_x"), y=p.value("pointer_y");
  const pointing=p.held("pointer_inside"), click=pointing && p.held("pointer_click");
  const bar={x:16,y:315,width:608,height:32};
  const action=(click && inside(x,y,bar)) || p.pressed("advance");
  let order=w.value("order"), prints=w.value("prints"), spoils=w.value("spoils");
  let chain=w.value("chain"), layer=w.value("layer"), ready=w.value("ready");
  let stroke=Math.max(0,w.value("stroke")-1), over=0, repeat=Math.max(0,w.value("repeat")-1);
  let rebuild=w.tick===0;
  if (ready>0) {
    if (action) {
      if (ready===1) order++;
      if (ready>=3) {
        order=1; prints=0; spoils=0;
        w.report("playing");
      }
      chain=0; layer=0; ready=0; stroke=0; repeat=0;
      w.sound("feed");
      rebuild=true;
    }
  } else {
    let choice=0;
    for (let i=0;i<4;i++) {
      if (pointing && inside(x,y,{x:457,y:92+51*i,width:162,height:41})) {
        over=i+1;
        if (click) choice=over;
      }
      if(p.pressed(dies[i])) choice=i+1;
    }
    if (action) repeat=repeat>0 ? 0 : 240;
    if (choice && String(chain).indexOf(String(choice))<0) {
      chain=chain*10+choice;
      layer++;
      repeat=0;
      stroke=12;
      w.sound(dies[choice-1]);
      if (layer===4) {
        if (chain===orders[order-1]) {
          prints++;
          ready=prints===3 ? 3 : 1;
          w.sound(ready===3 ? "won":"good");
          if (ready===3) w.report("won",prints);
        } else {
          spoils++;
          ready=spoils===2 ? 4 : 2;
          w.sound(ready===4 ? "lost":"bad");
          if (ready===4) w.report("lost",prints);
        }
      }
    }
  }
  if (rebuild) drawPrint(w,order,0,orders[order-1]);
  if (rebuild || chain!==w.value("chain")) drawPrint(w,order,1,chain);
  if (rebuild || chain!==w.value("chain") || over!==w.value("hover")) displayKeys(w,chain,over);
  if (stroke || w.value("stroke")) roller(w,stroke);

  w.set("chain",chain); w.set("prints",prints); w.set("spoils",spoils);
  w.set("order",order); w.set("layer",layer); w.set("ready",ready);
  w.set("stroke",stroke); w.set("hover",over); w.set("repeat",repeat);
  let caption="MATCH THE ORDER. CLICK STAMPS FROM BACK TO FRONT.";
  if (repeat) caption="LAST INK SITS ON TOP. TWO SPOILS END THE RUN.";
  if (ready===1) caption="MATCH! CLICK HERE FOR NEXT ORDER >";
  if (ready===2) caption="SPOILED! CHECK OVERLAPS. CLICK HERE TO RETRY >";
  if (ready===3) caption="WON! ALL THREE POSTERS PRINTED. PLAY AGAIN >";
  if (ready===4) caption="LOST! TWO SHEETS SPOILED. PLAY AGAIN >";
  w.button("feed",caption,bar);
});
