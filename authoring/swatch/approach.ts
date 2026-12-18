// Move from the whole mechanism to a hand's breadth of the handle.
rule("approach", w => {
  const keys = [
    [-1.96, 2.46, -1.34, -0.998, 1.717, -4.959, 41.5],
    [-1.43, 1.94, -4.03, -1.06, 1.8, -4.48, 37],
    [-1.29, 1.66, -3.57, -0.89, 1.62, -4.08, 36],
    [-1.232, 1.682, -3.794, -0.723, 1.546, -3.934, 29],
    [-1.087, 1.72, -3.083, -0.408, 1.453, -4.33, 34]
  ];
  const t = (w.tick % 241) / 60;
  const i = Math.min(3, Math.floor(t));
  const f = t - i;
  const get = (k: number) => keys[i][k] + (keys[i+1][k] - keys[i][k])*f*f*(3-2*f);
  const at = (k: number) => ({x: get(k), y: get(k+1), z: get(k+2)});
  w.view(2)!.look(at(0), at(3), get(6));
});
