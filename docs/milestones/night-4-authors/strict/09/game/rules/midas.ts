// Midas. The low digit is the last typed letter, A = 0 ... F = 5.
// Adding a step coprime to 6^4 visits every combination over 1296 vaults.
const keys = "abcdef";
const masks = [
  "0134569abc",     // A
  "012345679b",    // B
  "023589c",       // C
  "02345679ab",    // D
  "01235789bc",    // E
  "0135789"        // F
];
const strokeKeys = "0123456789abc";
const dx = [0,0,0,-6,6,-6,6,-6,6,-6,6,-6,6];
const dy = [-9,0,9,-4.5,-4.5,4.5,4.5,-9,-9,0,0,9,9];
const keyX = [266,308,350,392,434,476,530,596];

function codeFor(vault: number): number {
  return (228 + (vault - 9) * 517) % 1296;
}
function digit(code: number, fromRight: number): number {
  return Math.floor(code / Math.pow(6, fromRight)) % 6;
}

// Reserve exact matches first. A remaining copy can fill only one other slot.
function compare(code: number, guess: number): number[] {
  let exact = 0, moved = 0;
  const bank = [0,0,0,0,0,0];
  const rest = [0,0,0,0,0,0];
  for (let i=0; i<4; ++i) {
    const a = digit(code,i), b = digit(guess,i);
    if (a === b) exact++;
    else { bank[a]++; rest[b]++; }
  }
  for (let i=0; i<6; ++i) moved += Math.min(bank[i], rest[i]);
  return [exact,moved];
}

function move(w: World, id: number, x: number, y: number): void {
  const part = w.body(id)!;
  const z = part.position.z, unit = (24-z)/960;
  part.place((x-320)*unit, (180-y)*unit, z);
}
function glyph(w: World, cell: number, letter: number): void {
  const x = cell < 24 ? 304 + (cell%4)*30 : 78 + (cell%4)*30;
  const y = cell < 24 ? 107 + 31*Math.floor(cell/4) : 169;
  const mask = letter < 0 ? "" : masks[letter];
  for (let i=0; i<13; ++i) {
    const lit = mask.indexOf(strokeKeys[i]) >= 0;
    move(w, 3000 + 13*cell + i, lit ? x+dx[i] : 920, lit ? y+dy[i] : 180);
  }
}
function cursor(w: World, row: number, length: number): void {
  move(w,2500,row < 6 ? 267 : 920,107+31*row);
  move(w,2501,row < 6 && length < 4 ? 304+30*length : 920,118+31*row);
}
function lights(w: World, row: number, exact: number, moved: number): void {
  const y = 107+31*row;
  const counts = [exact,moved];
  for (let i=0; i<2; ++i) {
    const x = 464+104*i;
    move(w,2300+row*2+i,exact < 0 ? x-31 : 915,y);
    for (let j=0; j<4; ++j)
      move(w,2400+8*row+4*i+j,counts[i] > j ? x-6+14*j : 915,y);
  }
}
function spinDial(w: World, angle: number): void {
  for (let j=0;j<3;++j) {
    const t=angle + j*2*Math.PI/3;
    for (let i=0;i<3;++i) {
      const id=2100+3*i+j;
      const r=i === 0 ? 29 : 44;
      move(w,id,123+r*Math.sin(t),169-r*Math.cos(t));
      w.body(id)!.turn(0,0,-Math.sin(t/2),Math.cos(t/2));
    }
  }
}
function door(w: World, open: boolean): void {
  for (let id=2000;id<=2112;++id) {
    if (id > 2063 && id < 2100) continue;
    const piece = w.body(id)!, p = piece.position;
    piece.place(p.x+(open ? 24 : -24),p.y,p.z);
  }
}
function shutter(w: World, answer: number): void {
  move(w,2200,answer<0 ? 910 : 123,169);
  move(w,2201,answer<0 ? 910 : 123,169);
  for (let i=0;i<4;i++) glyph(w,24+i,answer<0 ? -1 : digit(answer,3-i));
}
function pulse(w: World,key: number): void {
  for (let j=0;j<8;++j) move(w,2600+j,key===j ? keyX[j] : 950,330);
  w.set("flash",key<0 ? 0 : w.tick+7);
  w.set("pushed",key+1);
}
function again(w: World,won: boolean): boolean {
  return w.button("next",won ? "OPEN!  R - NEXT" : "LOCKED! R - NEXT",
                  {x:18,y:293,width:210,height:29});
}
function resetVault(w: World,won: boolean): void {
  if (won) door(w,false);
  else shutter(w,-1);
  for (let i=0;i<6;++i) {
    const size = i<6-w.value("left") ? 4 : 0;
    for (let j=0;j<size;++j) glyph(w,i*4+j,-1);
    lights(w,i,-1,-1);
    w.set("guess"+i,0);
    w.set("exact"+i,0);
    w.set("moved"+i,0);
  }
  w.set("vault",9 + (w.value("vault")-8)%1296);
  w.set("left",6);
  w.set("draft",0);
  w.set("length",0);
  w.set("warning",0);
  w.set("dial",-.05);
  w.set("target",0);
  w.set("result_tick",0);
  cursor(w,0,0);
  pulse(w,-1);
  w.report("playing");
}

rule("midas",w=>{
  const p=w.player(1);
  const won=w.outcome && w.outcome.result==="won";
  if (won || (w.outcome && w.outcome.result==="lost")) {
    if (p.pressed("next") || again(w,!!won)) resetVault(w,!!won);
    return;
  }
  const row=6-w.value("left");
  const code=codeFor(w.value("vault"));
  let length=w.value("length"), draft=w.value("draft");
  let warning=w.value("warning"), pressed=-1;
  let target=w.value("target");
  const px=p.value("pointer_x"), py=p.value("pointer_y");
  if (p.held("pointer_inside") && p.held("pointer_click") && py>=318 && py<342) {
    for(let i=0;i<8;i++){
      const width=i===7 ? 50 : i===6 ? 62 : 37;
      if (px>=keyX[i]-width/2 && px<keyX[i]+width/2) pressed=i;
    }
  }
  for(let i=0;i<6;i++) if(p.pressed(keys[i])) pressed=i;
  if(p.pressed("erase")) pressed=6;
  if(p.pressed("test")) pressed=7;
  if(pressed>=0) {
    warning=0;
    if(pressed<6 && length<4) {
      glyph(w,4*row+length,pressed);
      draft=draft*6+pressed;
      ++length;
      w.sound("type");
    } else if(pressed===6 && length>0) {
      --length;
      draft=Math.floor(draft/6);
      glyph(w,4*row+length,-1);
      w.sound("erase");
    } else if(pressed===7 && length===4) {
      const points=compare(code,draft);
      const solved=points[0]===4, finished=solved || row===5;
      w.set("guess"+row,draft);
      w.set("exact"+row,points[0]);
      w.set("moved"+row,points[1]);
      w.set("left",5-row);
      lights(w,row,points[0],points[1]);
      target+=Math.PI/3;
      w.set("target",target);
      length=0;
      draft=0;
      cursor(w,finished ? 6 : row+1,0);
      if(finished) {
        if(solved) {
          door(w,true);
          w.sound("open");
          w.effect("sparks",{x:-4.9,y:.55,z:.2},{x:0,y:1,z:0});
        } else {
          shutter(w,code);
          w.sound("lock");
        }
        w.set("result_tick",w.tick+1);
        w.set("warning",0);
        w.set("draft",0);
        w.set("length",0);
        pulse(w,-1);
        again(w,solved);
        w.report(solved ? "won" : "lost",solved ? 6-row : 0);
        return;
      }
      w.sound("test");
    } else {
      warning=w.tick+90;
      w.sound("alert");
    }
    if(pressed!==7 || warning>0) cursor(w,row,length);
    w.set("draft",draft);
    w.set("length",length);
    w.set("warning",warning);
    pulse(w,pressed);
  } else if (w.value("flash") && w.tick>=w.value("flash")) pulse(w,-1);
  const angle=w.value("dial");
  if(angle<target){
    const next=Math.min(angle+.05,target);
    spinDial(w,next);
    w.set("dial",next);
  }
  if(warning>w.tick) {
    if(w.button("notice",length===4 ? "ENTER TO TEST" : "NEED 4 LETTERS",
       {x:18,y:293,width:210,height:29})) w.set("warning",0);
  }
});
