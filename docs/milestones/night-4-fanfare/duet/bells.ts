// The basket must touch the visible outline of a bell. A clapper
// counts just as much as the main bell. Neither the rope nor the
// balloon rings one. The side elevation is the playing plane.
function bellsAtBasket(w: World, count: number, x: number, y: number,
                       halfWidth: number, halfHeight: number, rope: number) {
  for (let i = 0; i < 3; i++) {
    const field = ["first", "second", "third"][i];
    const id = 200 + 10 * i;
    const ring = w.value(field);
    if (ring) {
      // Keep the entire instrument in the contact picture. Remove
      // it on the next tick, as the sparks and sound continue.
      if (ring === w.tick) {
        for (let j = 0; j < 5; j++) w.body(id + j)!.place(0, -20, 0);
      }
      continue;
    }

    let right = -Infinity, top = -Infinity, bottom = Infinity;
    let contact = false;
    for (let j = 0; j < 5; j++) {
      const part = w.body(id + j)!;
      const shape = part.shape;
      const dx = Math.abs(x - part.position.x) - halfWidth;
      const dy = Math.abs(y - part.position.y) - halfHeight;
      if (shape.kind === "box") {
        right = Math.max(right, part.position.x + shape.size.x / 2);
        top = Math.max(top, part.position.y + shape.size.y / 2);
        bottom = Math.min(bottom, part.position.y - shape.size.y / 2);
        contact ||= dx <= shape.size.x / 2 && dy <= shape.size.y / 2;
      } else if (shape.kind === "ball") {
        right = Math.max(right, part.position.x + shape.radius);
        top = Math.max(top, part.position.y + shape.radius);
        bottom = Math.min(bottom, part.position.y - shape.radius);
        contact ||= Math.max(0, dx) ** 2 + Math.max(0, dy) ** 2 <= shape.radius ** 2;
      }
    }

    const centre = w.body(id)!.position;
    if (contact) {
      count++;
      w.set(field, w.tick + 1);
      w.effect("sparks", {x: centre.x, y: centre.y, z: .7});
      w.sound("bell");
    } else if (x - halfWidth > right) {
      w.effect("sparks", {x: centre.x, y: centre.y, z: .7}, {x: 0, y: 1, z: 0});
      w.sound("snag");
      // Test each vertical limit against the whole visible instrument.
      // If neither correction alone suffices, or both stops have
      // already been reached, advise getting into position earlier.
      if (i === 2) return {count, miss: y + halfHeight < bottom ? 6 : 8};
      const tooHigh = y + rope - w.value("long_line") - halfHeight > top;
      const tooShort = w.value("min_height") - rope - halfHeight > top;
      return {count, miss: tooHigh === tooShort ? 7 : tooHigh ? 5 : 4};
    }
  }
  return {count, miss: 0};
}
