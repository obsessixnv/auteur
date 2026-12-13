// GALEWATCH — each island has its own generation and reserve.
const harbours = ["cove","reef","spit"];
const keyMill = ["A","S","D"];
const keyCell = ["Z","X","C"];
const centres = [108,320,532];
const millX = [-21,-65,16];
const millY = [94,108,104];
const hints = ["H TIP > SAVE FOR CALMS","H TIP > 0 WIND NEEDS 3","H TIP > CELLS START AT 0","H TIP > COINS CARRY OVER"];
const notices = ["","TOO FEW COINS","MAX 3 MILLS","MAX 1 CELL","BUILDS REFUNDED","MILL INSTALLED","CELL INSTALLED","NOTHING TO UNDO","DAWN +2 COINS"];
const undoBox = {x:4,y:324,width:106,height:32};
const hintBox = {x:114,y:324,width:305,height:32};
const nightBox = {x:423,y:324,width:213,height:32};

function shop(i:number, cell:boolean):Bounds {
  return {x:centres[i] + (cell?1:-105),y:250,width:104,height:27};
}
function click(p:Player, box:Bounds):boolean {
  const x=p.value("pointer_x"), y=p.value("pointer_y");
  return p.held("pointer_inside") && p.held("pointer_click") &&
    x>=box.x && x<box.x+box.width && y>=box.y && y<box.y+box.height;
}
// Slides a layer to the requested screen position, retaining its authored depth.
function slide(w:World,id:number,x:number,y:number) {
  const b=w.body(id)!;
  const z=b.position.z, unit=(24-z)/960;
  b.place((x-320)*unit,(180-y)*unit,z);
}
function scenery(w:World,i:number,mills:number,cell:number,charge:number,lit:boolean,night:number,angle:number,changed:boolean) {
  const base=1000+100*i, x=centres[i];
  for(let m=0;m<mills;m++){
    const id=base+6*m, hx=x+millX[m], hy=millY[m];
    if(changed) {
      slide(w,id,hx,(hy+136)/2);
      slide(w,id+1,hx,134);
      slide(w,id+5,hx,hy);
    }
    for(let k=0;k<3;k++){
      const blade=w.body(id+2+k)!;
      const a=angle+2*Math.PI*k/3+i*.42-m*.54;
      const shape=blade.shape;
      if(shape.kind==="box"){
        const r=shape.size.x*480/(24-blade.position.z);
        slide(w,id+2+k,hx+r*Math.cos(a),hy-r*Math.sin(a));
        blade.turn(0,0,Math.sin(a/2),Math.cos(a/2));
      }
    }
  }
  if(!changed)return;
  for(let m=mills;m<3;m++){
    for(let k=0;k<6;k++)slide(w,base+m*6+k,-92,100);
  }
  slide(w,base+27,cell?x:-92,147);
  for(let k=0;k<3;k++){
    slide(w,base+28+k,cell?x+(k-1)*10:-92,147);
    slide(w,base+31+k,charge>k?x+(k-1)*10:-92,147);
  }
  const lampY=i===1?92:98;
  slide(w,base+40,lit?x+35:-92,130);
  slide(w,base+41,lit?x+55:-92,lampY);
  slide(w,base+42,lit?x+73:-92,130);
  slide(w,base+43,lit?x+55:-92,lampY);
  slide(w,base+35,lit?x:-120,180);
  slide(w,base+36,x-38+(night-1)*25,233);
}

rule("gale",w=>{
  const p=w.player(1);
  const price=w.value("price"),cost=w.value("cost"),capacity=w.value("capacity");
  const demand=w.value("demand"),grant=w.value("grant");
  const get=(k:string)=>[w.value(k+"0"),w.value(k+"1"),w.value(k+"2")];
  const mills=get("mills"),cells=get("cells"),charge=get("charge"),power=get("power");
  const built=get("newmills"),wired=get("newcells");
  let night=w.value("night"),coins=w.value("coins"),lit=w.value("lit");
  let tip=w.value("tip"),notice=w.value("notice"),until=w.value("until");
  let end=w.outcome ? w.outcome.result : "playing";
  let changed=w.tick===0;
  let message=0;
  const wind=(i:number)=>w.value("wind"+i+"_"+(night-1));

  if(end==="won"||end==="lost"){
    if(p.pressed("retry")||click(p,nightBox)){
      for(let i=0;i<3;i++){
        mills[i]=1;
        cells[i]=charge[i]=built[i]=wired[i]=0;
      }
      night=1; coins=w.value("starting"); lit=tip=notice=until=0;
      changed=true;
      end="playing";
      w.report(end);
    }
  }else{
    if(p.pressed("hint")||click(p,hintBox)){
      tip=(tip+1)%hints.length;
      until=0;
    }
    if(p.pressed("undo")||click(p,undoBox)){
      const before=coins;
      for(let i=0;i<3;i++){
        coins+=built[i]*price+wired[i]*cost;
        mills[i]-=built[i];
        cells[i]-=wired[i]*capacity;
        built[i]=wired[i]=0;
      }
      message=coins>before?4:7;
      changed=true;
    }else{
      for(let i=0;i<3;i++){
        if(p.pressed(harbours[i]+"_mill")||click(p,shop(i,false))){
          if(mills[i]>=3) message=2;
          else if(coins<price)message=1;
          else{
            coins-=price; mills[i]++; built[i]++; message=5; changed=true;
          }
        }
        if(p.pressed(harbours[i]+"_cell")||click(p,shop(i,true))){
          if(cells[i]>0)message=3;
          else if(coins<cost)message=1;
          else{
            coins-=cost; cells[i]+=capacity; wired[i]++; message=6; changed=true;
          }
        }
      }
    }
    if(p.pressed("run")||click(p,nightBox)){
      let lights=0;
      for(let i=0;i<3;i++){
        power[i]=mills[i]*wind(i)+charge[i];
        if(power[i]>=demand)lights++;
        charge[i]=Math.min(cells[i],Math.max(0,power[i]-demand));
        built[i]=wired[i]=0;
      }
      changed=true;
      lit+=lights;
      if(lights<3||night===6){
        end=lights<3?"lost":"won";
        w.report(end,lit);
      }else{
        night++; coins+=grant; message=8;
      }
    }
  }
  if(message){
    notice=message;
    until=w.tick+76;
  }
  for(let i=0;i<3;i++){
    if(end==="playing")power[i]=mills[i]*wind(i)+charge[i];
    const enough=power[i]>=demand;
    const angle=(w.value("angle"+i)-.010*wind(i))%(2*Math.PI);
    w.set("angle"+i,angle);
    scenery(w,i,mills[i],cells[i],charge[i],enough,night,angle,changed);
    if(changed){
      w.set("mills"+i,mills[i]); w.set("cells"+i,cells[i]);
      w.set("newmills"+i,built[i]); w.set("newcells"+i,wired[i]);
      w.set("charge"+i,charge[i]); w.set("power"+i,power[i]);
    }
    if(end==="playing"){
      w.button(harbours[i]+"_mill",keyMill[i]+(mills[i]<3?" MILL "+price:" MAX"),shop(i,false));
      w.button(harbours[i]+"_cell",keyCell[i]+(cells[i]===0?" CELL "+cost:" MAX"),shop(i,true));
    }else{
      w.button(harbours[i]+"_status",enough?"LIT":"DARK -"+(demand-power[i]),{x:centres[i]-104,y:250,width:208,height:27});
    }
  }
  w.set("coins",coins); w.set("night",night); w.set("lit",lit);
  w.set("tip",tip); w.set("notice",notice); w.set("until",until);
  if(end==="playing"){
    w.button("undo","U UNDO",undoBox);
    w.button("hint",w.tick<until?notices[notice]:hints[tip],hintBox);
    w.button("run","SPACE RUN NIGHT",nightBox);
  }else{
    const tally=end==="won"?"WON!  ALL 18 LIGHTS":"LOST!  "+lit+"/18 LIGHTS";
    w.button("result",tally,{x:4,y:324,width:415,height:32});
    w.button("retry","R PLAY AGAIN",nightBox);
  }
});
