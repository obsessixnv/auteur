// The campaign tests add this rule only in a temporary simulation fixture.
// Keep the hero on level ground and exercise the real contact and damage code.
rule("duel_tests",w=>{
  if(w.tick!==0)return;
  function expect(ok:boolean,label:string) {
    if(!ok)throw Error("Duel test failed at "+label);
  }
  function encounter(id:number,age=6,distance=1.35) {
    const g=beginFrame(w), h=g.hero, f=g.foes[0];
    const kind=id===0?"votary":id===1?"hound":id===2?"singer":id<=4?"beadle":"cantor";
    g.area={...g.area,ground:[[-20,-20,20,20,0,0]],enemies:[{...g.area.enemies[0],kind}]};
    g.foes=[f];g.blocks=[];
    g.s.film=0;g.s.awoken=id>=8?1:0;
    h.x=h.y=h.z=h.yaw=h.guard=0;h.mode=PARRY;h.age=age;h.aimed=-1;
    f.x=f.y=0;f.z=-distance;f.yaw=Math.PI;f.move=id;f.mode=RITE;
    f.hp=foeVital[kind];f.age=moves[id].impact;
    mark(f,h);
    return g;
  }
  const eligible=[0,1,4,5,8];
  for(let id=0;id<moves.length;id++){
    for(let age=0;age<=16;age++){
      const g=encounter(id,age);
      activeRite(g,0);
      const caught=eligible.includes(id)&&age>=3&&age<=11;
      expect(g.s.parries===Number(caught),"move "+id+" at "+age);
      expect(g.hero.hp===(caught?120:120-moves[id].power),"damage "+id+" at "+age);
      if(caught){
        expect(g.foes[0].mode===STUN&&g.foes[0].broken===(id>=5?76:65),"guard duration");
        expect(g.hero.aimed===0&&g.s.reply===42&&g.s.hush===4,"reply");
      }
    }
  }
  for(const id of eligible){
    const wall=encounter(id);
    wall.blocks=[[-1,-.72,1,-.59,-1,3]];
    activeRite(wall,0);
    expect(!wall.s.parries&&wall.hero.hp===120,"through a wall");
    const back=encounter(id);
    back.hero.yaw=Math.PI;
    activeRite(back,0);
    expect(!back.s.parries&&back.hero.hp<120,"behind the player");
    const far=encounter(id,6,moves[id].reach+.4);
    activeRite(far,0);
    expect(!far.s.parries&&far.hero.hp===120,"beyond reach");
    const tip=encounter(id,6,moves[id].reach);
    // Test the longest legal hit after the enemy's own forward step.
    expect(turnBlow(tip,0),"catch at full reach");
    tip.s.reply=0;tip.hero.combo=1;tip.hero.mode=RIPOSTE;
    for(let i=0;i<14;i++){tip.hero.age=i;returnStep(tip)}
    expect(tip.s.ripostes===1,"full reach return "+id);
  }
  const g=encounter(9,6,1.2);
  g.foes[0].age+=9;
  activeRite(g,0);
  expect(g.hero.hp===99&&!g.s.parries,"secondary ground wave");
  const winded=encounter(0);
  winded.hero.mode=STOP;winded.hero.energy=17;
  requestAction(winded,vec(0,0,0),0,true);
  expect(winded.hero.mode===STOP&&winded.hero.energy===17,"short of breath");
  const press=encounter(0);
  for(const [pressure,edge] of [[549,0],[550,1],[1000,0],[311,0],[600,0],[310,0],[550,1]]){
    press.key={...press.key,value:()=>pressure,pressed:()=>false};
    expect(Number(parryEdge(press))===edge,"left trigger "+pressure);
  }
  const lunge=encounter(8,6,6.1);
  activeRite(lunge,0);
  lunge.hero.mode=RIPOSTE;lunge.hero.combo=1;
  lunge.blocks=[[-2,-1.62,2,-1.41,-1,3]];
  for(let i=0;i<14;i++){lunge.hero.age=i;returnStep(lunge)}
  expect(lunge.hero.z>=-1.04&&!lunge.s.ripostes,"return through a wall");
});
