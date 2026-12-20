// The first three entries are the visible hand. The rest are the draw pile.
// Every played card goes to the back. A draft inserts a new card in hand.
function draw(w:World, lane:number, reward:number) {
  const size=w.value("size"), hand=w.value("card"+lane);
  if(reward>=0) {
    for(let i=size;i>3;i--) w.set("card"+i,w.value("card"+(i-1)));
    w.set("card3",hand);
    w.set("card"+lane,reward);
    w.set("size",size+1);
  } else {
    w.set("card"+lane,w.value("card3"));
    for(let i=3;i<size-1;i++) w.set("card"+i,w.value("card"+(i+1)));
    w.set("card"+(size-1),hand);
  }
}

function face(w:World,lane:number) {
  return w.value("draft") ? lane+3 : w.value("card"+lane);
}

function yieldOf(w:World,id:number) {
  const amount=w.value("yield"+id);
  return {dew:id%3===1?0:amount,sun:id%3===0?0:amount};
}
