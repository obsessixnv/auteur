## Stop on mint

Make a timing game. Press **Space** or click the button when the red ball’s center crosses the mint pad.

Start in a built Auteur checkout, or skip this block if you’re already in a fresh empty project. The next steps replace the starter files.

```sh
./auteur new projects/mint --template empty
cd projects/mint
./game check
```

**Draw the track.** Body 2 is the rail, 3 is the pad and 4 is the ball. The camera looks at the origin.

```sh
cat > scene.world <<'WORLD'
1.view 34
1.position 0 4 8
1.target 0 0 0
2.body static
2.shape box 7.4 .32 1.1
2.position 0 -.16 0
2.colour .03 .06 .18
3.body static
3.shape box 1.2 .1 1.2
3.position 1.5 .05 0
3.colour .05 .95 .55
4.body static
4.shape ball .4
4.position -3 .5 0
4.colour 1 .18 .03
world.complete
WORLD
```

**Give Space a job.** Each second has 60 ticks. The ball repeats its trip every 240 ticks. The rule reads the pad’s actual size and position.

```sh
echo 'space stop' > play.keys
cat > rules/main.ts <<'RULE'
rule("track", w => {
  const label = w.outcome ? w.outcome.result.toUpperCase() : "STOP ON MINT  /  SPACE";
  const click = w.button("stop", label, {x:160, y:260, width:320, height:36});
  if (w.outcome) return;
  const ball = w.body(4)!, pad = w.body(3)!;
  const x = (w.tick % 240) / 40 - 3;
  ball.place(x, ball.position.y, 0);
  if (click || w.player(1).pressed("stop")) {
    const hit = pad.shape.kind === "box" && Math.abs(x - pad.position.x) <= pad.shape.size.x / 2;
    w.report(hit ? "won" : "lost");
  }
});
RULE
```

**Test two taps.** Each log presses and releases one action for player 1. Keep the starter’s no-input check.

```sh
python3 - <<'PY'
import json
from pathlib import Path
path = Path("auteur.json")
game = json.loads(path.read_text())
for name, tick, result in [("early", 120, "lost"), ("center", 180, "won")]:
    log = Path(f"takes/{name}.log")
    log.write_text(f"{tick} 1 +stop\n{tick+1} 1 -stop\n")
    game["cases"][name] = dict(inputs=str(log), ticks=200, expect=result)
path.write_text(json.dumps(game, indent=2) + "\n")
PY
./game batch --jobs 1
```

All three checks should pass. The early tap loses and the center tap wins. Run `./game play --fresh` to try it or `./game screens 120,190 --case center --out ../mint-pictures` to see the winning replay. Move the pad with `3.position` and rerun the batch to see which taps still work.
