// The selected reply has already committed when this rule runs.
function dispatch(w:World) {
  const tape=w.value("line")===1;
  const steps=w.value("station")===1;
  const duet=w.value("mix")===1;
  if(tape) return {score:0, cue:"echo", title:"AN EMPTY PLATFORM",
    line:"Only the tape arrived. Twelve is still waiting."};
  if(steps) return {score:100, cue:"steps", title:"FORTY STEPS",
    line:"The choir made it. The piano stayed on board."};
  return duet?{score:300, cue:"chorus", title:"TWO MIDNIGHTS",
    line:"Two choirs sing together, one day apart."}:
    {score:250, cue:"solo", title:"ONE VOICE",
    line:"The orchard sings. The tape falls silent."};
}
