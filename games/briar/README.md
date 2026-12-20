# The Sable Orchard

A Grafter returns to a mountain castle where the dead bear fruit. A voice
in a tree calls her into the garden. Find the iron graft above a working
press and the stone graft in the tombs. Face Avel under the winter tree
and decide what should grow there in spring.

[Production brief](design/BRIEF.md) · [Test record](design/PLAYTEST.md) · [Controls](PLAY.md)

## From the stair to the Crown Garden

Prepare the [Auteur toolchain](../../BUILD.md), then start in the checkout.

```sh
python3 -B games/briar/assemble.py projects/orchard --draft
cd projects/orchard
./game play --fresh
```

Choose a fresh project directory for each build. Omit `--draft` to bake full
textures and denser models. For a movable build run
`./game build ../../dist/orchard --size 1280x720` and start the executable
under the resulting platform directory.

Run `./game check --case east_first` and `./game check --case west_first`
to replay the two routes, from the first step to the raised garden gate.
Each uses ordinary recorded input. The tests check hand contact with each
graft, the return through the bolted doors, the descent by lift, both
bench choices and the living player at the end.

Run `./game check --case sever` or `./game check --case crown` to play
the entire [route](design/ROUTE.md) through Avel's two phases and the
last choice. The fight and **both endings** take place on the
[garden floor](design/GARDEN.md). The same rules accept live controls
and recorded ones. `retry` loses the fight and challenges her again.
`skip_regent` and `early_crown` interrupt the scenes at different points
and check that the correct ending still plays.

## Direct a change

Each project starts with Auteur's empty template. The scene generator
assembles the castle in metres. The same dimensions drive its treads
and collision volumes. The initial pose comes from the same functions
that animate the fight. Every actor has its own articulated skeleton,
collision zones, attached equipment and authored motion.

| Change | Source |
| --- | --- |
| Stone, metal, wood, glass and ornament | [Castle](castle/) |
| Court trees, thorn training and cliffs | [Grove](grove/) |
| Memorial figures, their faces and offerings | [Effigies](effigies/) |
| Crypt roots and fruiting bodies | [Mycelium](mycelium/) |
| The Cutter's pursuit around columns | [Pursuit](hunt/) |
| The living knot, Lien and the two final gestures | [Knot](knot/) and [Cord](cord/) |
| Armour, clothing, weapons and binding | [Atelier](atelier/) |
| Choreography, damage and enemy decisions | [Duel](duel/) |
| Controls, camera, contact cues and retry | [Rules](story/) |
| Flight of the thorn and grip on the crank | [Measurements](verify.py) |
| Story routes and reproducible input | [Suite](suite.py) |
| Torn wool, embroidery and wind | [Standards](standards/) |
| Geometric layout, atmosphere and views | [Scene](compose.py) |
| Project, rules, input cases and sound | [Assembly](assemble.py) |

Edit a source here to change subsequent builds. Edit the generated
project to make a one-off experiment. To inspect the lighting quickly,
bake the environment once. Reuse its cache with a **new output path**
after moving a lamp or changing a prop.

```sh
python3 -B games/briar/compose.py target/stair-a --tree --resolution 512 \
  --cache target/stone-cache --views stair shrine porch passage stone return
python3 -B games/briar/assemble.py projects/warden --draft --stage target/stair-a
```

The views from `compose.py` show the environment. The generated project
includes the performers, gameplay, cameras and tests. The concept drawing
is never used as a model, surface or backdrop.

When only the surroundings have changed, `--attire projects/warden`
reuses the costumes from that generated project. Match the desired
texture resolution yourself. Assembly checks the joint order and rest
positions against the current pose before copying a costume. Omit
`--attire` when you change the cut, the binding or the surface art.
