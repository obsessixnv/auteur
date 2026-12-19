# Wardrobe fixture

A review take of the upstream [combat study](../combat/), dressed by
[authoring/wardrobe](../../authoring/wardrobe/) or left as it was. The
simulation, drill, stage and contact readings are those of
`scenes/combat/make.py`. This fixture selects the lens and replaces the
drawings.

```sh
python3 -B scenes/wardrobe/make.py OUT --impact                       # dressed drill, wide lens
python3 -B scenes/wardrobe/make.py OUT --impact --plain               # the upstream suits
python3 -B scenes/wardrobe/make.py OUT --impact --shot shoulder:100   # the follow camera behind the warden
python3 -B scenes/wardrobe/make.py OUT --impact --shot torso:200:320 --hold
python3 -B scenes/wardrobe/make.py OUT --fragment --impact            # a dressed combat.fragment for a host scene
```

Then, in `OUT`:

```sh
$AUTEUR_ENGINE run scene.world --levels game.levels --rules rules --inputs drill.log --ticks 620 \
    --hashes take.hashes --pictures 96,236,567 --out shots --render pbr --size 1280x720
```

| Shot | Lens |
| --- | --- |
| `duel` | The wide lens of the upstream study |
| `portrait:ID[:off]` | Head and shoulders, three quarters from the sword side or the off side |
| `profile:ID[:off]` | The head from the side |
| `shoulder:ID` | The follow camera of a third-person fight, past the near shoulder |
| `hands:ID` | The right hand on its grip |
| `boots:ID` | Feet and shins |
| `torso:ID:DEGREES` | The trunk from a bearing, clockwise from the actor's front. 180 is the back |
| `stand:ID:DEGREES` | The whole figure from a bearing |
| `orbit:ID[:DEGREES]` | A full turn about the figure in 240 ticks |

`--hold` keeps both actors in their opening stance for turnarounds. A held
take has its own states. Compare it only with another held take.

The lens is a rule that reads committed poses and writes the view, in
[shots.ts](shots.ts). `retarget(folder, shot, hold)` in
[make.py](make.py) points an existing take at another lens and keeps the
original rule beside it as `study.main.ts`.

## Check

```sh
python3 -B scenes/wardrobe/check.py OUT [--full] [--pictures] [--package]
```

It writes plain, dressed and twice-dressed takes of the drill and a
dressed fragment, and stops at the first failure. The tolerances are in
the [module guide](../../authoring/wardrobe/README.md#checks). Without
`--full` it uses draft maps and takes about two minutes. `--package`
builds a native package, moves it and verifies the drill from there.
`--pictures` needs a graphics adapter. It renders the same states plain
and dressed and writes `OUT/pictures/NAME_TICK_split.png`, left half
plain and right half dressed, and `NAME_TICK_pair.png`, both whole.
