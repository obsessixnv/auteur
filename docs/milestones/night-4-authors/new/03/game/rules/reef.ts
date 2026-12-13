// Each answer opens one tank. All three share a single guess budget.
const species = ["CRAB", "TURTLE", "OCTOPUS"];
const hints = [
  "UNSCRAMBLE THE NAMES  /  CLICK FOR A CLUE",
  "FOUND ONE!  /  CLICK FOR A CLUE",
  "NO MATCH  /  CLICK FOR A CLUE",
  "ALREADY FOUND  /  CLICK FOR A CLUE",
  "TYPE AN ANIMAL NAME FIRST",
  "RACB WALKS SIDEWAYS  /  NEXT CLUE",
  "LUTTER HAS A SHELL  /  NEXT CLUE",
  "POUCSOT HAS EIGHT ARMS  /  NEXT CLUE"
];

function openTank(w: World, i: number, open: boolean) {
  // Hide the shutter and its gold question mark together.
  for (let id = 100 + i * 10; id < 108 + i * 10; ++id) {
    const part = w.body(id)!;
    const pos = part.position;
    part.place(pos.x, pos.y + (open ? 12 : -12), pos.z);
  }
  w.set("tank" + i, open ? 1 : 0);
}

rule("reef", w => {
  const keys = w.player(1);
  let solved = w.value("solved");
  let left = w.value("left");
  let hint = w.value("hint");
  const over = w.outcome && (w.outcome.result === "won" || w.outcome.result === "lost");
  if (over) {
    const restart = w.button("again", "PLAY AGAIN  /  SPACE", {x: 142, y: 272, width: 356, height: 38}) ||
        keys.pressed("replay");
    if (restart) {
      for (let i = 0; i < species.length; ++i) {
        if (w.value("tank" + i)) openTank(w, i, false);
      }
      solved = 0;
      left = 5;
      hint = 0;
      w.report("playing");
    }
  } else {
    // Each new field name clears the last submission, including on a miss.
    const input = w.textField("answer" + (5 - left), "Click, type and hit Enter",
                              {x: 91, y: 272, width: 333, height: 38});
    const check = w.button("check", "GUESS", {x: 435, y: 272, width: 114, height: 38});
    if (check || input.submitted || keys.pressed("check")) {
      const guess = input.text.trim().toUpperCase();
      if (!guess) {
        hint = 4;
      } else {
        --left;
        const i = species.indexOf(guess);
        if (i < 0) {
          hint = 2;
        } else if (w.value("tank" + i)) {
          hint = 3;
        } else {
          ++solved;
          hint = 1;
          openTank(w, i, true);
          w.effect("sparks", { x: (i - 1) * 4.85, y: -0.5, z: 0.6 });
        }
        if (solved === 3) w.report("won", solved);
        else if (left === 0) w.report("lost", solved);
      }
    }
  }
  w.set("left", left);
  w.set("solved", solved);
  const caption = solved === 3 ? "YOU WON! ALL THREE ANIMALS FOUND" :
                  left === 0 ? "YOU LOST! NO GUESSES LEFT" : hints[hint];
  if (w.button("message", caption, {x: 45, y: 236, width: 550, height: 26}) &&
      !over && solved < 3 && left > 0) {
    // Skip open tanks. Clicking through all the clues returns to the prompt.
    let next = hint < 5 ? 0 : hint - 4;
    while (next < species.length && w.value("tank" + next)) ++next;
    hint = next < species.length ? 5 + next : 0;
  }
  w.set("hint", hint);
});
