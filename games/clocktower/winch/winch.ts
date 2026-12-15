// Heights of the two openings, then the receiving basket, in travel order.
// Work in centimetres so that reversing a winch exactly undoes a step.
const lanternRoute=[[-140,105,-60],[-95,110,-145],[105,-140,90]];

function lanternRig(w:World,x:number,y:number,d:number,row:number[],leg:number) {
  w.body(3)!.place(x,2.44,0);
  w.body(4)!.place(x,y+.27,.25);
  const wheel=w.body(5)!;
  wheel.place(x,2.44,.36);
  wheel.turn(0,0,Math.sin(y*3),Math.cos(y*3));
  for(let i=0;i<16;++i){
    const link=y+.42+.30*i;
    w.body(10+i)!.place(x,link<2.49?link:8,.25);
  }
  // Keep the trestles fixed. The two sliding sections of each gate
  // follow their brass caps only when a delivery changes the openings.
  for(let k=0;k<2;k++){
    const gap=row[d===1?k:1-k]/100;
    for(let i=0;i<2;i++){
      const cap=100+20*(2*k+i);
      const shift=gap+(i?1:-1)*.88-w.body(cap)!.position.y;
      if(Math.abs(shift)<.0001)continue;
      for(let j=cap;j<cap+16;j++){
        const part=w.body(j)!,p=part.position;
        part.place(p.x,p.y+shift,p.z);
      }
    }
  }
  const shelf=row[2]/100;
  w.body(40)!.place(d*6,shelf-.72,.11);
  for(let i=0;i<2;i++){
    const edge=d*6+(i?1:-1)*.58;
    w.body(41+i)!.place(edge,shelf-.21,-.12);
    w.body(43+i)!.place(edge,shelf+.29,-.12);
  }
  for(let i=0;i<leg;i++)w.body(45+i)!.place((i-1)*.48,2.59,-.54);
}
