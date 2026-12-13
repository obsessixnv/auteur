// Grid coordinates increase right and down. Empty sea and the three iron
// moorings are impassable even if a painted piece overlaps the edge.
const deck = [
  "##.....#",
  "#...#...",
  "........",
  "..#..#..",
  "........",
  "#......#",
  "#...####"
];
const startX = [4,2,5,3];
const startY = [5,2,2,4];
const goalX = [0,4,7,1];
const goalY = [0,0,1,6];
const keys = ["","up","right","down","left"];
const dx = [0,0,1,0,-1];
const dy = [0,-1,0,1,0];
const retryBox = {x: 18, y: 318, width: 604, height: 36};

function timber(x:number,y:number) {
  return y>=0 && y<deck.length && deck[y][x]===".";
}
function seated(i:number,x:number[],y:number[]) {
  return x[i]===goalX[i] && y[i]===goalY[i];
}
function lensAt(a:number,b:number,x:number[],y:number[]) {
  for (let i=1;i<=3;i++) if (x[i]===a && y[i]===b) return i;
  return 0;
}
// A failed reachability test proves a lens cannot be saved even if the keeper
// could walk through walls and the other loose lenses disappeared.
function stranded(i:number,x:number[],y:number[]) {
  const todo=[y[i]*8+x[i]], seen:number[]=[];
  while (todo.length>0) {
    const pos=todo.pop()!;
    if (seen[pos]) continue;
    seen[pos]=1;
    const a=pos%8,b=Math.floor(pos/8);
    if (a===goalX[i] && b===goalY[i]) return false;
    for (let d=1;d<=4;d++) {
      const px=a+dx[d],py=b+dy[d],qx=a-dx[d],qy=b-dy[d];
      if (!timber(px,py) || !timber(qx,qy)) continue;
      const front=lensAt(px,py,x,y),rear=lensAt(qx,qy,x,y);
      if ((front && seated(front,x,y)) || (rear && seated(rear,x,y))) continue;
      todo.push(py*8+px);
    }
  }
  return true;
}
function pose(w:World,i:number,x:number,y:number) {
  const first=i===0?700:580+20*i;
  const root=w.body(i===0?712:first)!;
  const sx=w.value("origin_x")+x*w.value("cell")-root.position.x;
  const sy=w.value("origin_y")-y*w.value("cell")-root.position.y;
  for (let j=0;j<(i===0?19:8+i);j++) {
    const item=w.body(first+j)!;
    const p=item.position;
    item.place(p.x+sx,p.y+sy,p.z);
  }
}
function depth(w:World,id:number,z:number) {
  const item=w.body(id)!;
  const p=item.position;
  if (Math.abs(p.z-z)>.0001) item.place(p.x,p.y,z);
}
function flood(w:World,high:boolean) {
  for (let j=0;j<18;j++) depth(w,1000+j,high ? .003+(j%3)*.003 : -1.5);
  for (let j=0;j<7;j++) depth(w,1020+j,high ? .011 : -1.5);
}
function flare(w:World,i:number) {
  w.effect("sparks",{x:w.value("origin_x")+goalX[i]*w.value("cell"),
    y:w.value("origin_y")-goalY[i]*w.value("cell"),z:.16},{x:0,y:.6,z:1});
}
function panel(w:World,result:string,stuck:number) {
  let caption="";
  if (result==="won") caption="LIGHT RESTORED!  /  R OR CLICK TO PLAY AGAIN";
  else if (result==="lost") caption="HIGH TIDE! LIGHT OUT  /  R OR CLICK TO RETRY";
  else if (stuck) caption="LENS "+stuck+" STRANDED  /  R OR CLICK TO RETRY";
  if (caption) w.button("restart",caption,retryBox);
}
rule("watch",w=>{
  const p=w.player(1);
  let result=w.outcome ? w.outcome.result : "";
  let stuck=w.value("stuck");
  const over=result==="won" || result==="lost";
  const mx=p.value("pointer_x"),my=p.value("pointer_y");
  const click=p.held("pointer_inside") && p.held("pointer_click") &&
    mx>=retryBox.x && mx<retryBox.x+retryBox.width && my>=retryBox.y && my<retryBox.y+retryBox.height;
  const retry=p.pressed("retry") || ((over || stuck>0) && click);
  if (over && !retry) {
    panel(w,result,stuck);
    return;
  }
  const x:number[]=[],y:number[]=[];
  for (let i=0;i<4;i++) {
    x.push(retry?startX[i]:w.value("x"+i));
    y.push(retry?startY[i]:w.value("y"+i));
    if (retry) pose(w,i,x[i],y[i]);
  }
  let begin=retry?-1:w.value("start"), pushes=retry?0:w.value("pushes");
  let remaining=retry?0:w.value("remaining"), pushed=retry?-1:w.value("pushed");
  let dir=retry?0:w.value("dir"), queued=retry?0:w.value("queued");
  let repeat=retry?0:w.value("repeat"), bump=retry?0:w.value("bump");
  if (retry) {
    stuck=0;
    result="playing";
    w.report(result,0);
    flood(w,false);
    for(let i=0;i<5;i++) depth(w,160+i,-1.5);
    w.sound("wood");
  } else {
    // A quick tap during an animation is buffered once. A sustained key
    // repeats more slowly for the heavy glass than for an empty step.
    for(let d=1;d<=4;d++) if (p.pressed(keys[d])) queued=d;
    if (remaining===0 && (queued || w.tick>=repeat)) {
      let d=queued;
      if (!d) for(let j=1;j<=4;j++) if(p.held(keys[j])) d=j;
      queued=0;
      if (d) {
        const a=x[0]+dx[d],b=y[0]+dy[d],i=lensAt(a,b,x,y);
        const u=a+dx[d],v=b+dy[d];
        dir=d;
        if(!timber(a,b) || (i && (seated(i,x,y) || !timber(u,v) || lensAt(u,v,x,y)))) {
          remaining=6;
          bump=1;
          pushed=-1;
          repeat=w.tick+21;
          w.sound("edge");
        } else {
          if (begin<0) begin=w.tick;
          x[0]=a;
          y[0]=b;
          pushed=i || -1;
          if (i) {
            x[i]=u;
            y[i]=v;
            pushes++;
          }
          remaining=w.value(i?"heave":"walk");
          repeat=w.tick+(i?26:15);
          w.sound(i?"haul":"wood");
        }
      }
    }
  }
  if (remaining>0) {
    remaining--;
    if (bump) {
      const n=.115*Math.sin(Math.PI*remaining/6);
      pose(w,0,x[0]+dx[dir]*n,y[0]+dy[dir]*n);
      if (!remaining) bump=0;
    } else {
      const t=remaining/w.value(pushed>0?"heave":"walk");
      const f=t*t*(3-2*t);
      const hop=(pushed>0 ? .025 : .075)*Math.sin(Math.PI*t);
      pose(w,0,x[0]-dx[dir]*f,y[0]-dy[dir]*f-hop);
      if (pushed>0) {
        pose(w,pushed,x[pushed]-dx[dir]*f,y[pushed]-dy[dir]*f);
        if (!remaining) {
          if (seated(pushed,x,y)) {
            flare(w,pushed);
            w.sound("lock");
          }
          for(let j=1;j<=3;j++) {
            if (!stuck && !seated(j,x,y) && stranded(j,x,y)) {
              stuck=j;
              w.sound("horn");
            }
          }
        }
      }
      if (!remaining) pushed=-1;
    }
  }
  let locked=0;
  for (let i=1;i<=3;i++) {
    const on=i!==pushed && seated(i,x,y);
    if(on) locked++;
    depth(w,829+i,on ? .047 : -.76);
  }
  const duration=w.value("duration");
  const ticks=begin<0?duration:Math.max(0,duration-(w.tick-begin+1));
  const seconds=Math.ceil(ticks/60);
  for (let j=0;j<20;j++) depth(w,860+j,j*duration<ticks*20 ? .03 : -.6);
  if (seconds!==w.value("left") && seconds>0 && seconds<=5) w.sound("horn");
  if (locked===3 && ticks>0) {
    result="won";
    w.report(result,locked);
    for(let i=0;i<5;i++) depth(w,160+i,.01+i*.001);
    for(let j=1;j<=3;j++) flare(w,j);
    w.sound("shine");
  } else if (!ticks) {
    result="lost";
    w.report(result,locked);
    flood(w,true);
    w.sound("wash");
  }
  for(let i=0;i<4;i++) {
    w.set("x"+i,x[i]);
    w.set("y"+i,y[i]);
  }
  w.set("start",begin);
  w.set("remaining",remaining);
  w.set("dir",dir);
  w.set("queued",queued);
  w.set("repeat",repeat);
  w.set("bump",bump);
  w.set("pushed",pushed);
  w.set("pushes",pushes);
  w.set("stuck",stuck);
  w.set("locked",locked);
  w.set("left",seconds);
  panel(w,result,stuck);
});
