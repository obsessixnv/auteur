// Shared by the combat simulation and the visible oar. +X is on her right
// at the start of the sweep, which crosses the centre line on tick 52.
function widSweepYaw(age:number){
  const u=Math.max(0,Math.min(1,(age-41)/22))
  return 1.47*(2*u*u*(3-2*u)-1)
}
