/// <reference path="crew.ts" />
// Four stations. Hand them out clockwise. Each owner gets two buttons.
// A remote player uses P1 controls on their own keyboard or controller.
// Additional pairs on the first keyboard also work in a shared window.
const PAIRS = ["A/D", "J/L", "V/N", "< / >"];
function owner(w: World, station: number): number {
  return 1 + station % w.value("crew");
}
function action(w: World, p: number, side: string, tap = false): boolean {
  const local = w.player(1);
  const own = w.player(p);
  const alias = "p" + p + "_" + side;
  return (tap ? own.pressed(side) : own.held(side))
    || (!local.value("session_players") && p > 1 && (tap ? local.pressed(alias) : local.held(alias)));
}
function panel(w: World, name: string, text: string, x: number, y: number, width: number) {
  return w.button(name, text, {x, y, width, height: 26});
}
function finish(w: World, won: boolean, score: number) {
  w.sound(won ? "win" : "lose");
  w.report(won ? "won" : "lost", score);
}
function party(w: World, title: string, hint: string, win: string, loss: string, course: string): number {
  const home = w.player(1);
  const linked = home.value("session_players");
  const crew = linked || w.value("crew");
  const level = w.value("level");
  panel(w, "title", level + " " + title, 8, 8, 210);
  if (w.outcome) {
    for (let p = 1; p <= crew; p++) operate(w,p,false,false);
    panel(w, "ending", w.outcome.result === "won" ? win : loss, 226, 8, 406);
    panel(w, "tally", w.outcome.result.toUpperCase() + "   SCORE " + w.outcome.score, 174, 326, 292);
    return -1;
  }
  if (w.value("start") < 0) {
    const cycle = panel(w, "team", crew + " PLAYERS", 226, 8, 150);
    const ready = panel(w, "ready", "ENTER / START", 384, 8, 248);
    const size = linked || home.value("crew");
    if (size >= 2 && size <= 4) w.set("crew", size);
    else if (cycle || home.pressed("cycle")) w.set("crew", 2 + (crew - 1) % 3);
    const prev = panel(w, "prev", "<", 8, 42, 48);
    const next = panel(w, "next", ">", 584, 42, 48);
    panel(w, "course", "LEVEL " + level + "/3   " + course, 64, 42, 512);
    if (ready || home.pressed("go")) {
      w.set("start", w.tick + 1);
      w.sound("change");
    } else if (prev || next || home.pressed("left") || home.pressed("right")) {
      const back = prev || home.pressed("left");
      w.set("level", 1 + (level + (back ? 1 : 0)) % 3);
      w.sound(back ? "left" : "right");
    }
    panel(w, "help", hint, 8, 296, 624);
    panel(w, "players", linked ? "HOST PICKS LEVEL WITH A/D OR STICK" : "A/D OR STICK   LEVEL      2 3 4 OR B   TEAM", 8, 326, 624);
    return -1;
  }
  for (let p = 1; p <= crew; p++) {
    const width = Math.floor(624 / crew);
    const feedback = (action(w,p,"left") ? "<" : "") + (action(w,p,"right") ? ">" : "");
    panel(w, "seat" + p, "P" + p + " " + (feedback || (linked ? PAIRS[0] : PAIRS[p-1])),
      8 + width * (p - 1), 326, width - 2);
  }
  panel(w, "help", hint, 8, 296, 624);
  return w.tick - w.value("start");
}
