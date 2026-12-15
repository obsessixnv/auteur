// A route recorded on this platform. Only input changes. Feet still have
// to clear the flags and settle. R gives control back on a fresh approach.
function guide(p: Player, t: number): Player {
  return {...p, held: key =>
    key === "forward" ? t >= 96 && t < 706 :
    key === "left" ? t >= 105 && t < 197 :
    key === "slow" ? t >= 365 && t < 404 :
    key === "right" ? t >= 583 && t < 673 : false,
    value: () => 0};
}

rule("shift", w => {
  const stage = w.value("stage"), p = w.player(1);
  if (stage === 0) {
    w.button("film", "TWO BELLS HOME", {x: 196,y: 14,width: 248,height: 30});
    const remaining = 660 - w.tick;
    w.button("start", "START IN "+Math.ceil(remaining/60)+" S", {x: 12,y: 14,width: 172,height: 30});
    w.button("skip", "SPACE   SKIP", {x: 456,y: 14,width: 172,height: 30});
    if (remaining <= 1 || p.pressed("skip")) w.set("depart",1);
  }
  if (stage === 1 || stage === 2) {
    const solo = w.value("solo");
    if (p.pressed("partner")) w.set("solo",1-solo);
    w.button("partner", solo ? "B   SOLO" : "B   DUO", {x: 264,y: 36,width: 112,height: 23});
    // A level can take only one exit per tick. The stage rules handle R.
  }
});
