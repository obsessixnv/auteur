/// <reference path="../../gap/rules/bank.ts" />
/// <reference path="../../ascent/rules/climb.ts" />

// The first tick has no contact history. Check the actual boxes of
// the level starting bank and the upright shoes before the first step.
function onStartingBank(w:World,id:number){
  if(w.tick)return w.touching(id,1);
  const bank=w.body(1)!,shoe=w.body(id)!;
  if(bank.shape.kind!=="box"||shoe.shape.kind!=="box")return false;
  const a=bank.shape.size,b=shoe.shape.size,d=minus(shoe.position,bank.position);
  return Math.abs(d.y-(a.y+b.y)/2)<1e-6 &&
         2*Math.abs(d.x)+b.x<=a.x && 2*Math.abs(d.z)+b.z<=a.z;
}

// Finish a jump before taking a step. Keep the same world, momentum
// and 12 joints throughout. Only the two controllers' clocks and
// their named values are separate.
rule("cross", w=>{
  const p=w.player(1);
  let entered=w.value("joined");
  if(entered<0){
    const press=w.value("hop_p1_start");
    const go=p.held("forward")||p.value("throttle")<0;
    const planted=w.touching(22,2)&&w.touching(32,2);
    if(press>=0&&w.tick-press>161&&planted&&go){
      entered=w.tick;
      w.set("joined",entered);
    }else{
      // From the landing a second broad jump reaches the riser before
      // the feet come down. Only take off with both shoes on bank one.
      const takeoff=onStartingBank(w,22)&&onStartingBank(w,32);
      springStride({...w,value:k=>w.value("hop_"+k),set:(k,n)=>w.set("hop_"+k,n)},takeoff);
      return;
    }
  }
  climbStride({
    ...w,
    tick:w.tick-entered,
    value:k=>w.value("hill_"+k),
    set:(k,n)=>w.set("hill_"+k,n)
  },[3,4,5]);
});
