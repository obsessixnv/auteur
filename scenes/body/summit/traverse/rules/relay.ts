/// <reference path="../../gap/rules/bank.ts" />
/// <reference path="../../ascent/rules/climb.ts" />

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
      springStride({...w,value:k=>w.value("hop_"+k),set:(k,n)=>w.set("hop_"+k,n)});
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
