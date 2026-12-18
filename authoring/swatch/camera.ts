// A 32-step test path for a metre-scaled flat swatch, looking down -Z.
// First straddle both seams, then track the centre of one repeat and pull
// back. The last step translates the camera half a pixel at 960 x 540.
rule("look", w => {
  const tile = w.value("tile");
  const t = w.tick % 32 + 1;
  const u = Math.max(0, Math.min(1, (t - 3) / 28));
  const tilt = t < 3 ? 0 : (1 - u);
  const x = t === 1 ? 0 : tile * (0.5 + (t === 32 ? 15 * Math.tan(14 * Math.PI / 180) / 540 : 0));
  const y = t === 1 ? 0 : -0.5 * tile;
  const z = tile * (t < 3 ? 1.2 : 0.92 + 14.08 * u * u);
  w.view(50)!.look({x: x + 1.26 * tile * tilt, y: y - 0.52 * tile * tilt, z}, {x, y, z: 0}, 28);
});
