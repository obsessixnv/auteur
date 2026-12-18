# Belfry

Build an original hanging bronze bell, its timber supports, the striking wheel and a playable pull rope. A coupled pendulum rule takes a pull request and returns the shell angle and clapper strike speed. Its spatial sound is optional. Generation uses Python 3.11 or later and the existing [architecture compiler](../architecture/README.md). Playback needs only the local models, maps, WAV, fragment and generated TypeScript.

## Try a strike

From the repository root, build into a fresh folder. The first command makes the complete object and a separate studio for inspection. The second runs a recorded pull, a second replay with sound, a snapshot restore and six native viewpoints. Omit `--pictures` to use CPU geometry projection. Use the [release binary](../../BUILD.md) or set `AUTEUR_ENGINE` to its absolute path.

```sh
python3 -B scenes/belfry/make.py target/bell --jobs 3
python3 -B scenes/belfry/check.py target/bell target/bell-check --pictures
```

For the chapel view, add `--district target/district` to the build command after generating the [district](../../scenes/architecture/district.json). It copies the local gate assets into the inspection world. A lower `--resolution 128` keeps the same casting geometry and reduces the map cost. The inspection output includes `poses.tsv`, `inspection.json`, `mix/timeline.wav` and the surveys for the approach, mask, bearing, clapper, handle and cantilevers. The moving approach samples rest, impact and both directions of travel.

To pull by hand in a local window, start the studio and press **E**. Release it before the next pull.

```sh
"${AUTEUR_ENGINE:-target/release/eng}" play target/bell/scene.world --rules target/bell/review --keys target/bell/play.keys --view 1 --render pbr
```

## Install in another world

1. Copy the `belfry/` folder beside the destination world. Insert `belfry.fragment` before the final `world.complete`. Keep IDs 21000–21999, the `belfry_` value prefix and the `belfry_toll` sound name free.
2. Copy `rules/belfry.ts` into your own rules folder. Keep the inspection controls in `review/` separate. The helper registers no rule.
3. Call `belfryStep` exactly once per active tick. Pass a one-tick boolean event or a held control. The rising edge starts a stroke when the last pull has finished. The third argument enables positional sound and defaults to false.

```ts
rule("bell", w => {
    const toll = w.player(1).pressed("toll")
    const result = belfryStep(w, toll, true)
    // result.angle is pitch in radians. A positive result.strike is an
    // audible-strength clapper impact in relative radians per second.
})
```

With `belfryStep(w)` the helper reads `value.belfry_toll`. Raise that value for at least one committed tick and return it to zero before the next request. To hear that input mode, use `belfryStep(w, undefined, true)`. Rules read the previously committed value. Pass a boolean directly to react to a current-tick decision. Calling the helper twice would advance the assembly twice or request duplicate sounds. Skip the call on a paused tick.

The chapel placement uses an axle at `[0,7.72,-24.64]` with world X along its bearings. The handle sits 1.65 m to the right, 3.59 m down and 0.557 m forward in +Z at rest. The two arms extend toward −Z to enter masonry. Keep the centre clear below the bell. Its moving parts use [mounts](../../docs/decisions/0153-mounted-models.md) on a single collision-disabled anchor. The mechanism responds to the pull input and the internal strike. Supply any interaction distance or character collision policy in the host.

To place the assembly at a different axle, generate only the portable assets and controls with the Python API. The report lists each group, local bounds, source ranges, mounting instructions, the two-body coefficients and the contact point in shell space. Use one assembly per rules context.

```python
from authoring.belfry import build

if __name__ == "__main__":
    report = build("target/harbour-bell", anchor=(3, 5.2, -1.5),
                   base=23000, seed=715, resolution=1024, jobs=3)
    print(report["mechanism"]["stop"])
```

See the [design and checks](../../docs/decisions/0261-belfry.md) for tolerances, operating limits and evidence.
