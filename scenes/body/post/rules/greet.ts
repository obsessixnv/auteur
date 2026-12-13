/// <reference path="../../helm/steer.ts" />

// Steer from the newest committed footfall. A turn in place costs one
// step. Keep shortening the last stride until the pair closes on the mark.
function approach(w: World, p: Player): Player {
  if (!p.held("stage_walk")) return p;
  const x = p.value("stage_walk_x") / 1000 - w.value("p1_x0");
  const z = p.value("stage_walk_z") / 1000 - w.value("p1_z0");
  const left = Math.hypot(x, z);
  const desired = Math.atan2(x, z) - w.value("p1_a0");
  const turn = Math.atan2(Math.sin(desired), Math.cos(desired));
  const stride = left > .008 && Math.abs(turn) < .32;
  const angle = w.value(stride ? "curve" : "angle");
  const forward = stride ? Math.min(1, left / w.value("travel")) : 0;
  const yaw = left > .008 ? cap(turn / angle, -1, 1) : 0;
  return {
    ...p,
    held: () => false,
    value: key => key === "throttle" ? -1000*forward : key === "steer" ? -1000*yaw : 0
  };
}

rule("greet", w => {
  const p = w.player(1);
  const controls = approach(w, p);

  // The head pitches about the local X hinge. Track the point from
  // the measured head centre, including the lean of the chest.
  let pitch = 0;
  if (p.held("stage_look")) {
    const target = v(p.value("stage_look_x"), p.value("stage_look_y"), p.value("stage_look_z"));
    const ray = minus(times(target,.001), w.body(11)!.position);
    const local = rotate(inv(w.body(10)!.rotation), ray);
    pitch = cap(-Math.atan2(local.y, Math.hypot(local.x, local.z)), -.43, .52);
  }
  const neck = mix(w.value("neck"), pitch, .12);
  w.set("neck", neck);
  w.motor(41, neck);

  // Blend a greeting into the normal arm swing. Ease up, bend the
  // forearm twice, then let the hand return to the jacket.
  const age = p.value("stage_gesture_age");
  const amount = p.held("stage_gesture_wave") ? ease(age / 52)*ease((158-age)/45) : 0;
  const flick = Math.sin((age-46) * 2*Math.PI/32);
  steer({
    ...w,
    player: () => controls,
    motor(joint, angle, speed) {
      if (joint === 63) angle = mix(angle, -2.20 - .08*flick, amount);
      if (joint === 64) angle = mix(angle, -1.02 - .62*flick, amount);
      w.motor(joint, angle, speed);
    }
  }, 1, 0);
});
