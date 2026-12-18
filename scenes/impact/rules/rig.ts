/// <reference path="../../../authoring/impact/impact.ts" />

// One contact at a time. The first two share a material and strike different
// surfaces so a cold seek must recover both a wall run and a floor stain.
rule("impact_rig", w => {
  const shot = (material: string, point: Vec3, direction: Vec3, speed: number) =>
    emitImpact(w, { material, point, direction, speed, normal: {x: 0, y: 1, z: 0} });
  switch (w.tick) {
    case 0:
      shot("flesh", {x: -0.84, y: 1.2, z: 0.21}, {x: 0.72, y: 0.05, z: -1}, 13);
      break;
    case 45:
      shot("flesh", {x: -0.9, y: 1.06, z: 0.53}, {x: 0.65, y: -1, z: -0.52}, 10);
      break;
    case 105:
      shot("steel", {x: -0.8, y: 1.1, z: 0.5}, {x: 1, y: 0.06, z: -0.35}, 9);
      break;
    case 158:
      shot("stone", {x: -0.9, y: 0.5, z: 0.7}, {x: 0.7, y: 0.15, z: -0.14}, 9);
      break;
    case 240:
      shot("water", {x: 0.89, y: 0.74, z: -0.5}, {x: -1, y: -0.2, z: 0.18}, 8);
      break;
  }
});
