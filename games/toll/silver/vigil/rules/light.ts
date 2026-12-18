function illumination(w:World,s:S){
  const hero=player(s),boss=keeper(s)
  setPose(w,370,from(hero,s.dir,-.98,1.61,.327))
  setPose(w,371,from(hero,s.dir,1.11,2.52,-.96))
  if(s.stage<4||s.stage===7){
    setPose(w,372,from(boss,s.bdir,1.58,2.91,1.053))
    setPose(w,373,from(boss,s.bdir,-1.47,2.71,-.81))
  }else{
    park(w,372);park(w,373);park(w,375)
  }
  setPose(w,376,V(-1.868,8.314,-4.76))
  const sweep=s.kind===1&&s.stage===2?s.ba:0
  const charge=s.kind===2&&s.stage===2?s.ba:0
  w.set("warning",ease(0,23,sweep)*(1-ease(62,74,sweep))*(.69+.22*Math.sin(sweep*.22)))
  w.set("ripples",ease(12,40,charge)*(1-ease(80,99,charge)))
  setPose(w,361,from(boss,s.bdir,0,-.031,1.921),facing(s.bdir))
  setPose(w,362,from(boss,s.bdir,0,-.032,2.042),facing(s.bdir))
  setPose(w,363,up(hero,-.041),facing(s.dir))
  if(s.stage<=3||s.stage===7)setPose(w,364,up(boss,-.041),facing(s.bdir))
  else park(w,364)
}
