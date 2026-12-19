// Call orchardAudio once per simulation tick. Positions are metres in the
// world. Omitting a point silences its occasional sound, e.g. after a graft.
type OrchardZone = "stair" | "court" | "press" | "walk" | "wax" | "root" | "garden" | "shrine";
type OrchardPhase = "quiet" | "fight" | "regent" | "fury" | "cut" | "keep" | "silent";

interface OrchardAcoustics {
  zone: OrchardZone;
  phase?: OrchardPhase;
  source?: Vec3;    // The live wax figure, the moving press or the shrine.
  mother?: Vec3;
  cage?: Vec3;
  branch?: Vec3;
  warning?: boolean;
}

type OrchardCue = "arrival" | "graft" | "bind" | "unlock" | "regent" | "break" |
  "cut" | "keep" | "mother" | "weep" | "creak" | "branch" | "press" | "shrine" |
  "bell" | "gate" | "fall" | "rise" | "heal" | "death";

const ilexCues = {
  branch: 3, creak: 3, weep: 3, press: 2, mother: 2, shrine: 2
} as const;

// Without a position the native mixer preserves both channels at the
// composed level. With a position it pans, attenuates and applies gain.
function orchardCue(w: World, name: OrchardCue, at?: Vec3, gain = 1): void {
  if (gain <= 0) return;
  const count = (ilexCues as Partial<Record<OrchardCue, number>>)[name];
  const variation = count ? "_" + (Math.floor(w.tick * 0.61803398875) % count + 1) : "";
  const sample = "ilex_" + name + variation;
  if (at) w.soundAt(sample, at, Math.min(1, gain));
  else w.sound(sample);
}

const ilexScore = ["", "stair", "names", "wax", "fight", "march", "fury"];
const ilexAir = ["", "wind", "vault", "spindle", "under"];
const ilexZone: Record<OrchardZone, [number, number, number, number, number]> = {
  // location, music, gain in thousandths, environment, gain in thousandths
  stair:  [1, 1, 865, 1, 845],
  court:  [2, 2, 818, 2, 820],
  press:  [3, 0,   0, 3, 870],
  walk:   [4, 1, 738, 1, 993],
  wax:    [5, 3, 720, 2, 598],
  root:   [6, 3, 844, 4, 944],
  garden: [7, 2, 935, 1, 681],
  shrine: [8, 0,   0, 2, 385]
};

// The two loop channels each have a single playhead. Ramp through quiet
// before replacing one. Changing just its level preserves the playhead.
function ilexLoop(w: World, score: boolean, requested: number, level: number, duck: boolean): void {
  const part = score ? "ilex_audio_score" : "ilex_audio_air";
  const fader = score ? "ilex_audio_strings" : "ilex_audio_room";
  const prior = w.value(part);
  const old = w.value(fader);
  const slot = prior && old && prior !== requested ? prior : requested;
  const target = slot && slot === requested ? level : 0;
  const rate = target < old ? (duck ? 166 : 61) : (score ? 29 : 38);
  const gain = Math.max(old - rate, Math.min(target, old + rate));
  const next = gain > 0 ? slot : 0;
  if (next === prior && gain === old) return;
  if (score) w.music(next ? "ilex_" + ilexScore[next] : null, gain / 1000);
  else w.ambience(next ? "ilex_" + ilexAir[next] : null, gain / 1000);
  if (prior !== next) w.set(part, next);
  if (old !== gain) w.set(fader, gain);
}

function orchardAudio(w: World, state: OrchardAcoustics): void {
  const phase = state.phase ?? "quiet";
  const zone = state.zone;
  const [place, tune, strings, space, bed] = ilexZone[zone];
  const ending = phase === "cut" || phase === "keep";
  const hush = phase === "silent";
  const conflict = phase === "fight" || phase === "regent" || phase === "fury";
  const warning = !!state.warning;
  const track = hush || ending ? 0 : phase === "regent" ? 5 : phase === "fury" ? 6 :
    phase === "fight" ? 4 : tune;
  const gain = conflict ? (phase === "fight" ? 803 : 870) : strings;
  const source = state.source;
  const location = hush || ending ? 0 : place + (source ? 10 : 0);
  let entered = w.value("ilex_audio_enter");
  if (location !== w.value("ilex_audio_zone")) {
    entered = w.tick;
    w.set("ilex_audio_enter", entered);
    w.set("ilex_audio_zone", location);
  }
  // Stagger the phrases against the lengths of both loops. The weeping
  // effigy remains a directional clue during a fight.
  const age = w.tick - entered;
  const cries = [18, 296, 682];
  const calls = [438, 2682, 5781];
  const cry = source && zone === "wax" && cries.some(t => age % 1017 >= t && age % 1017 < t + 157);
  const voice = state.mother && !conflict && calls.some(t => w.tick % 8231 >= t && w.tick % 8231 < t + 331);
  const response = warning ? .29 : voice ? .51 : cry ? .56 : 1;
  ilexLoop(w, true, track, Math.round(gain * response), warning);
  ilexLoop(w, false, hush ? 0 : space,
    Math.round(bed * (ending ? .22 : warning ? .39 : conflict ? .64 : 1)), warning);
  if (!location || warning) return;
  if (source && zone === "wax" && cries.includes(age % 1017))
    orchardCue(w, "weep", source, .97);
  if (source && zone === "press" && [36, 309, 572].includes(age % 866))
    orchardCue(w, "press", source, conflict ? .47 : .74);
  if (conflict) return;
  if (source && zone === "shrine" && [8, 554].includes(age % 1265))
    orchardCue(w, "shrine", source, .86);
  if (state.cage && [115, 789, 1877].includes(w.tick % 2543))
    orchardCue(w, "creak", state.cage, .91);
  if (state.branch && [331, 1103, 2114].includes(w.tick % 3077))
    orchardCue(w, "branch", state.branch, .91);
  if (state.mother && calls.includes(w.tick % 8231))
    orchardCue(w, "mother", state.mother);
}
