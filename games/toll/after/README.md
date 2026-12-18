# Through the court

The first player to review [The Last Toll](../STUDY.md) lost sight of the keeper behind the camera. We kept both agents' submissions untouched. This optional edition uses the same five Silver recordings after the study to isolate the problem.

## Where the mace goes

The original camera arm shortens to 8 cm. At that distance even a 94° lens cuts the keeper's head against the title. The revised camera has room for a 3.69 m arm and a 57° lens. Both pictures below come from the same input tick in the same engine.

| Original · cut 3338 | New camera · cut 3338 |
| --- | --- |
| [![Keeper crowded into the title](original-cut-3338.jpg)](original-cut-3338.jpg) | [![Both fighters, the overhead mace and the floor](proposed-cut-3338.jpg)](proposed-cut-3338.jpg) |

Moving the eye alone made the player disappear more often. Here are two views from exactly the same new lens. The left has the original solids. The right clears the screen-facing parts of two pillars without removing their bases, colliders or shadows.

| With stone · cut 3822 | With [camera opacity](../../../docs/decisions/0228-camera-opacity.md) · cut 3822 |
| --- | --- |
| [![Three fragments of the duel between columns](solid-cut-3822.jpg)](solid-cut-3822.jpg) | [![A raised mace above the marked red floor](proposed-cut-3822.jpg)](proposed-cut-3822.jpg) |

## Run the experiment

Start with two fresh directories. Use the [Silver prerequisites](../README.md#build-and-play-on-linux), a current engine, Python 3.11 or later and GNU patch.

```sh
python3 -B games/toll/make.py target/silver --verify
python3 -B games/toll/after/make.py target/silver target/court --verify
target/court/player/linux/game
```

[The builder](make.py) takes a private copy of the generated game, applies [six source edits](column.patch), rebuilds the column geometry, bakes the first pose and packages a fresh Linux player. It leaves the submitted source and the study's saves in place. Start a new save in this edition. The added coverage values affect state hashes. The study's gate launcher checks the original hash.

The optional [audit](check.py) runs the old camera, the new camera and the new camera with the stone kept opaque. It requires the five frozen inputs and the original states, checks all named gameplay values and sound commands, and compares camera positions and state hashes with and without the visibility bindings. The listener moves with the camera, so the stereo samples can change. Inspect `target/court/audit/results.json` and `target/court/restarts.json`.

## Five fights

| Measurement | Poses | Original | New | New with solid columns |
| --- | ---: | ---: | ---: | ---: |
| Camera arm shorter than 1 m | 17,794 | 167 | 0 | 0 |
| Eye moves over 60 cm in a tick | 17,794 | 24 | 0 | 0 |
| Player coat or hood obscured or off screen | 17,794 | 1 | 0 | 464 |
| At least one head or chest point lost | 15,744 | 387 | 31 | 412 |
| Mace end reaches the top 14% or higher during attacks | 6,075 | 1,244 | 0 | 0 |
| Attacking mace end behind scenery or outside | 6,075 | 551 | 314 | 546 |
| Same test including the player's own body | 6,075 | 574 | 333 | 565 |

A clear centre ray does not measure a complete silhouette or a player's comfort. A fading pillar can leave a visible pattern for several frames. The camera can still open to 103° during a gallery dodge. The new angle does not change hit detection. [Weapon contact](../../../docs/decisions/0227-impact-poses.md) is a separate measurement.
