// The second open sample is a warning. A partner can steady the bell
// while the walking crew recovers a grip. Both hands open always wins.
function lowerOrBrace(w:World, a:Player, b:Player, moving:boolean):boolean {
  const who=w.value("brace_for"), limit=w.value("brace_by");
  if (who) {
    const helper=w.player(who);
    const regrip=a.held("grab") && b.held("grab");
    const caught=helper.pressed("brace") || w.value("bracing");
    if(helper.held("grab") && regrip && caught && w.tick<=limit) {
      w.set("brace_for",0);
      w.set("bracing",0);
      w.set("catches",w.value("catches")+1);
      w.set("saved_at",w.tick);
      w.sound("bell");
      return false;
    }
    if(!helper.held("grab") || w.tick>=limit) {
      w.set("brace_for",0);
      w.set("bracing",0);
      return true;
    }
    if(helper.pressed("brace")) w.set("bracing",1);
    return false;
  }
  if(!letGo(a) && !letGo(b)) return false;
  if(a.number===b.number || !moving || a.held("grab")===b.held("grab")) return true;
  const helper=a.held("grab")?a:b;
  w.set("brace_for",helper.number);
  w.set("brace_by",w.tick+w.value("reaction"));
  w.sound("fs");
  return false;
}

function rescueHint(w:World, fallback:string):string {
  const seat=w.value("brace_for");
  if(seat) {
    const left=w.value("brace_by")-w.tick;
    if(w.value("bracing")) return "REGRIP NOW   "+left;
    return (seat===1?"AMBER   F":"RED   SHIFT")+"   BRACE   "+left;
  }
  if(w.value("catches") && w.tick-w.value("saved_at")<40) return "SAVED   KEEP WALKING";
  return fallback;
}
