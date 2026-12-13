// Four seconds across the compass. A small lift reveals the needle and trail.
rule("cross", w => {
  const t = Math.min(1, (w.tick + 1) / 240);
  const a = t * t * (3 - 2 * t);
  w.view(90)!.look({x: -.052 + .115*a, y: .247 + .017*a, z: .219 - .045*a},
                   {x: .009*a, y: .009, z: .005*a});
});
