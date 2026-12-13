// Release a support, then wait for a real floor contact. The two
// platforms have the same height. A resting load must not fire again.
rule("drop", w => {
  const keys = w.player(1);
  if (keys.pressed("left") && w.body(2)) w.remove(2);
  if (keys.pressed("right") && w.body(3)) w.remove(3);

  if (!w.value("landed") && w.touching(10,4)) {
    const {x,z} = w.body(10)!.position;
    w.effect("dust", {x,y:0.58,z});
    w.set("landed",1);
  }
  if (!w.value("hit") && w.touching(11,5)) {
    const {x,z} = w.body(11)!.position;
    w.effect("sparks", {x,y:0.58,z}, {x:0,y:1,z:0});
    w.set("hit",1);
  }
});
