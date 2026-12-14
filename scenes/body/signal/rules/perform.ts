/// <reference path="../../helm/steer.ts" />
/// <reference path="../../clips.ts" />

rule("perform", w => {
  const actor = performing(w, w.player(1));
  actor.motor(41, 0);
  steer(actor, 1, 0);
});
