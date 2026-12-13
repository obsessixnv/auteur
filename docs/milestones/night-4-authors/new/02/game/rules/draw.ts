// LAST STONE. All motion on the ice is planar. Pieces 0..3 have four
// painted parts each. Only the granite rims take part in collisions.
interface Rock {
  x: number; z: number; vx: number; vz: number;
  spin: number; rot: number;
}
interface Sheet {
  drag: number; bend: number; radius: number;
  limitX: number; limitZ: number; bounce: number; impact: number;
}
function sheet(w: World): Sheet {
  const ice = w.body(2)!.shape;
  const rock = w.body(100)!.shape;
  if (ice.kind !== 'box' || rock.kind !== 'ball') throw Error('Rink shape missing');
  return {
    drag: w.value('drag'), bend: w.value('bend'), radius: rock.radius,
    limitX: ice.size.x * .5 - rock.radius, limitZ: ice.size.z * .5 - rock.radius,
    bounce: w.value('bounce'), impact: w.value('impact')
  };
}
function readRock(w: World, i: number): Rock {
  const p = w.body(100 + i * 10)!.position;
  return {x:p.x, z:p.z, vx:w.value('vx'+i), vz:w.value('vz'+i),
          spin:w.value('spin'+i), rot:w.value('rot'+i)};
}
function putRock(w: World, i: number, r: Rock) {
  const k = 100 + i * 10;
  for (let j = 0; j < 4; j++) {
    const part = w.body(k+j)!;
    const offset = j === 3 ? -.137 : 0;
    part.place(r.x + offset * Math.cos(r.rot), part.position.y, r.z - offset * Math.sin(r.rot));
    if (j >= 2) part.turn(0, Math.sin(r.rot/2), 0, Math.cos(r.rot/2));
  }
  w.set('vx'+i, r.vx);
  w.set('vz'+i, r.vz);
  w.set('spin'+i, r.spin);
  w.set('rot'+i, r.rot);
}
function shot(w: World, aim: number, power: number, curl: number): Rock {
  const a = aim * Math.PI / 180;
  const v = power * w.value('speed');
  return {x:w.value('hack'), z:0, vx:v*Math.cos(a), vz:-v*Math.sin(a), spin:curl, rot:a};
}
// Constant running friction. A spinning stone turns more sharply as it slows.
// The last fractional step travels only up to the exact stopping time.
function slide(r: Rock, board: Sheet, dt: number) {
  const speed = Math.hypot(r.vx, r.vz);
  if (!speed) return;
  const t = Math.min(dt, speed / board.drag);
  const end = Math.max(0, speed - board.drag * dt);
  const turn = r.spin * board.bend * t * (.8 - .045 * speed);
  const direction = Math.atan2(r.vz, r.vx);
  const dist = (speed + end) * .5 * t;
  r.x += dist * Math.cos(direction + turn*.5);
  r.z += dist * Math.sin(direction + turn*.5);
  r.vx = end * Math.cos(direction + turn);
  r.vz = end * Math.sin(direction + turn);
  r.rot -= r.spin * dist * .61;
  if (!end) r.spin = 0;
}
function rail(r: Rock, board: Sheet) {
  if (Math.abs(r.x) > board.limitX) {
    r.x = Math.sign(r.x) * board.limitX;
    if (r.x*r.vx > 0) r.vx *= -board.bounce;
  }
  if (Math.abs(r.z) > board.limitZ) {
    r.z = Math.sign(r.z) * board.limitZ;
    if (r.z*r.vz > 0) r.vz *= -board.bounce;
  }
}
// Equal masses exchange velocity along the line of centres, preserving
// their tangential motion. Separating a resting pair adds no energy.
function hit(a: Rock, b: Rock, board: Sheet) {
  const dx = a.x-b.x, dz = a.z-b.z;
  const gap = Math.hypot(dx,dz);
  const depth = 2*board.radius-gap;
  if (depth <= 0 || !gap) return 0;
  const nx = dx/gap, nz = dz/gap;
  a.x += nx*depth*.5;
  a.z += nz*depth*.5;
  b.x -= nx*depth*.5;
  b.z -= nz*depth*.5;
  const closing = (b.vx-a.vx)*nx+(b.vz-a.vz)*nz;
  if (closing <= 0) return 0;
  const impulse = closing * (1+board.impact)*.5;
  a.vx += nx*impulse;
  a.vz += nz*impulse;
  b.vx -= nx*impulse;
  b.vz -= nz*impulse;
  a.spin *= .55;
  b.spin *= .55;
  return closing;
}
function repeat(w: World, key: string, dir: number, interval: number) {
  const old = w.value(key);
  const age = Math.sign(old) === dir ? Math.abs(old)+1 : 1;
  w.set(key,dir*age);
  return age === 1 || (age >= 13 && (age-13)%interval === 0) ? dir : 0;
}
function arrow(w: World, start: number, x: number, y: number, z: number, angle: number) {
  for (let i=0; i<2; i++) {
    const b=w.body(start+i)!;
    if (b.shape.kind !== 'box') continue;
    const a=angle+(i === 0 ? -.66 : .66);
    const length=b.shape.size.x*.5;
    b.place(x-length*Math.cos(a), y, z-length*Math.sin(a));
    b.turn(0,-Math.sin(a/2),0,Math.cos(a/2));
  }
}
function guide(w: World, board: Sheet, aim: number, power: number, curl: number, visible: boolean) {
  const p=shot(w,aim,power,curl);
  const y=visible ? .069 : -2;
  for (let i=0; i<12; i++) {
    slide(p,board,.055);
    w.body(150+i)!.place(p.x,y,p.z);
  }
  slide(p,board,.05);
  arrow(w,165,p.x,y,p.z,Math.atan2(p.vz,p.vx));
  arrow(w,246,2.409,.04,3.7+.22*curl,curl*Math.PI/2);
  const meter=w.body(242)!;
  if (meter.shape.kind==='box') {
    w.body(243)!.place(meter.position.x+((power-45)/55-.5)*meter.shape.size.x,.008,meter.position.z);
  }
}
function hideScore(w: World, hide: boolean) {
  for (let i=221;i<=222;i++) {
    const b=w.body(i)!;
    b.place(b.position.x,hide ? (i===221 ? .055 : .07) : -2,b.position.z);
  }
}
function restart(w: World, board: Sheet) {
  const hack=w.value('hack');
  for (let i=0; i<=3; i++) {
    const x=i ? hack : w.value('rival_x');
    const z=[w.value('rival_z'),0,-1.35,1.35][i];
    putRock(w,i,{x,z,vx:0,vz:0,rot:0,spin:0});
  }
  w.set('next',1);
  w.set('moving',0);
  w.set('thrown',0);
  w.set('aim',0);
  w.set('power',70);
  w.set('curl',1);
  w.set('repeat_aim',0);
  w.set('repeat_power',0);
  w.set('best',0);
  w.set('rival',Math.round(100*Math.hypot(w.value('rival_x')-w.body(12)!.position.x,w.value('rival_z'))));
  hideScore(w,true);
  guide(w,board,0,70,1,true);
  w.report('playing');
}
function resultPanel(w: World, won: boolean) {
  w.button('result', won ? 'YOU WIN!' : 'RIVAL WINS', {x:180,y:10,width:236,height:44});
  return w.button('replay','R PLAY AGAIN',{x:445,y:306,width:180,height:44});
}
rule('draw',w=>{
  const player=w.player(1);
  const board=sheet(w);
  if (w.outcome && (w.outcome.result==='won' || w.outcome.result==='lost')) {
    if (player.pressed('retry') || resultPanel(w,w.outcome.result==='won')) restart(w,board);
    return;
  }
  let aim=w.value('aim'), power=w.value('power'), curl=w.value('curl');
  let count=w.value('thrown');
  const rocks: Rock[]=[];
  for (let i=0; i<=count; i++) rocks.push(readRock(w,i));
  if (!w.value('moving')) {
    const angleDelta = repeat(w,'repeat_aim',Number(player.held('up'))-Number(player.held('down')),5);
    const powerDelta = repeat(w,'repeat_power',Number(player.held('more'))-Number(player.held('less')),3);
    aim=Math.max(-16,Math.min(16,aim+angleDelta));
    power=Math.max(45,Math.min(100,power+powerDelta));
    if (player.pressed('curl')) curl=-curl;
    w.set('aim',aim);
    w.set('power',power);
    w.set('curl',curl);
    if (!player.pressed('throw')) {
      guide(w,board,aim,power,curl,true);
      return;
    }
    rocks.push(shot(w,aim,power,curl));
    count++;
    w.set('thrown',count);
    w.set('repeat_aim',0);
    w.set('repeat_power',0);
    hideScore(w,false);
    guide(w,board,aim,power,curl,false);
    w.sound('release');
  }

  let force=0;
  for (let h=0; h<2; h++) {
    for (const r of rocks) slide(r,board,1/120);
    for (let i=0; i<rocks.length; i++) {
      for (let j=0; j<i; j++) force=Math.max(force,hit(rocks[i],rocks[j],board));
      rail(rocks[i],board);
    }
  }
  if (force>.42) w.sound('tap');
  const centre=w.body(12)!.position;
  let best=100, rival=0;
  let moving=false;
  for (let i=0; i<=count; i++) {
    const r=rocks[i];
    putRock(w,i,r);
    const gap=Math.hypot(centre.x-r.x,centre.z-r.z);
    if (!i) rival=gap;
    else best=Math.min(best,gap);
    if (r.vx || r.vz) moving=true;
  }
  w.set('best',Math.round(100*best));
  w.set('rival',Math.round(100*rival));
  w.set('moving',Number(moving));
  if (moving) {
    w.button('sliding','SLIDING '+count+'/3',{x:445,y:306,width:180,height:44});
  } else if (count < 3) {
    const ready=shot(w,0,0,0);
    putRock(w,count+1,ready);
    w.set('next',count+1);
    guide(w,board,aim,power,curl,true);
    w.sound('ready');
  } else {
    const won=best<rival;
    resultPanel(w,won);
    w.sound(won ? 'win' : 'loss');
    w.report(won ? 'won' : 'lost',Math.round((rival-best)*100));
  }
});
