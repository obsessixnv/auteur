# The Sable Orchard

A third-person action game for one player. This is the production brief.
The [playtest log](PLAYTEST.md) records what has actually run.

![Opening concept art showing the Grafter at the foot of the Graft Stair](graft-stair.png)

*Original concept art from the [production prompt](CONCEPT.md). Use the
uninterrupted player view to judge a build.*

## The premise

Each winter the keepers of Castle Ilex sew the names of the dying into
pear branches. Every spring the trees blossom in their voices. This year
a dead tree has broken the roof. It speaks with the voice of your mother.

You are the Grafter. The court took half your shears when you left.
The Regent wears the other blade. Walk up the Graft Stair, recover the
two grafts keeping the inner garden closed, then cut the root or take
the Regent's place. The branches tell you where to go before anyone
tells you what happened.

## How it should play

Aim for 15–30 minutes on a first visit. Measure a practiced run separately.
No time gates, inflated health, compulsory backtracking or counting a
replay twice. An unfamiliar player should be able to finish by reading
posture and terrain. A practiced player should be able to take risks.

| Place | Player decision | Spatial or mechanical test |
| --- | --- | --- |
| Graft Stair | Approach the Warden head-on, wait out the thrust or circle the shield on the landing. | A temple-sized arch frames a human. The sword clears each riser. A low parapet leaves the horizon open. |
| Court of Names | Inspect the sealed root, touch the grafting bench and choose a wing. | Two accessible routes return to the same recognisable court. The hanging fruit shows which graft is still missing. |
| Winter Press | Draw a Cutter away from its partner or fight on the broad end of the screw press. | Moving machinery physically blocks a swing. Oil, cut wood and iron respond differently. |
| Long Walk | Find the elevated return, unbolt the shortcut, and recover the east graft. | The player crosses the high bridge they saw from below. Looking down reveals the opening stair. |
| House of Wax | Follow the sound of the weeping effigies to identify a live graft among the dead. | Light and movement provide the same clue without sound. A discovery changes the retreat. |
| Lower Root | Cut the west graft under pressure or deal with its guards first. | A different route back opens from this side. Both orders work. |
| Crown Garden | Read the Regent's half-shears, delay a dodge through the overhead, answer a broad reaping turn. | An entrance performance hands back control safely. The phase change introduces a new rhythm. Retry from the garden without repeating a wing. |
| At the root | Decide which half of the shears to leave. | Two brief endings change the tree, sound and final pose. |

The Grafter has a measured slash, a returning cut, a slower committed blow,
a narrow thrust, a directional evade, a timed parry and held guard. Stamina
sets the cadence. The Warden plants a pavise to shut down frontal attacks.
The Cutter closes space with a low running hook. The Regent fights on a
longer beat. Keep the hands and leading foot readable before release.
Every attack earns its damage at contact with the moving edge.

The signature interaction is **grafting**. Each recovered branch can be
bound at a bench for either healing or reach against the Regent. Show the
choice in the actual shears and their inlaid buds. Test both a defensive
and an aggressive run. Keep critical cues legible without colour or sound.

## Visual direction

Study the relationship between [moonlight, ornament and pressure](https://blog.playstation.com/2014/08/13/bloodborne-on-ps4-new-combat-details/)
in Bloodborne and the [hidden routes and returning paths](https://www.bandainamcoent.com/games/dark-souls-remastered)
of Dark Souls Remastered. Design an independent floor plan, costume,
weapon silhouettes, enemies, shrine and interface. All production assets
start here. Use the engine libraries and no earlier game project.

A pale tree against slate roofs identifies the destination. A three-leaf
sprig marks grafting tools. A cut stem marks an exit opened from the far
side. Gold is warmest where a hand has rubbed it clean. Tarnish collects
under the leaves. Save vermilion for fruit, the mantle and fresh cuts.
Let the far towers fade into cold silver air. Keep the near blacks rich
enough to separate the visor, mail and wool.

### The first playable shot

Match the opening plate from **inside the game**. The first shot doubles
as a scale test for all the art that follows. Start on the positive Z side.
The stair rises north towards negative Z, with Y up. Test a shoulder lens
at human eye height, then lock, orbit both ways, sprint up the stairs,
retreat into the near arcade and walk back down. A reverse view needs the
same finish as the first impression.

| Screen area | Build | Inspect |
| --- | --- | --- |
| Left foreground | Deep timber leaves, clenched nails, forged straps and hinges, bundled shafts, pear capitals, a bracket and a suspended filigree lamp | Door thickness, worn handles, individual chain links, lamp shadow, oxidised drip path |
| Right foreground | Chipped coping, a thorn-trained espalier and a hooded gardener carved in a wayside shrine | Face under the hood, clasped fruit, stub candles, wax ropes, lifted flag corners, natural leaf clusters |
| Walkable ground | Varied coursing, broken corners, mortar bed, drainage fall, meltwater and dirty frost | Low-angle light, grazing normals, step nosings, tread wear under boots, no shining wall seams |
| Midground | Sixteen risers, inset gate mouldings, deep ribbed passage, carved bosses, coloured lancets, narrow stairs and hidden service doors | Recognise the guard, read the shield angle against the light, walk through the opening, see its reverse face |
| Distance | Staggered roof pitches, gabled buttresses, thin spires, a crossing above a glacial gorge, the white pear and its hanging fruit | Natural perspective change on a turn, soft transition into haze, broken silhouettes, no black void below the rail |
| Player | Slender riveted armour over mail, engraved gorget, pouch harness, split oxblood mantle with ivory pear stem, ring-pommel half-shears | A moving rear three-quarter view, side view of hands and hilt, close helmet and foot contact on stone |

### Material and lighting work

Build at three scales. First check the outline and human clearance with
a flat material. Next model thickness, overlapping joints and attachment
points. Then tune surface normals, roughness, edge wear, cracks and dirt
in close crops and at play distance. Use high density on reachable props,
repeatable local materials on the large walls and baked distant masses.
Align frost, water and soot with shelter and drainage. Check a neighbouring
surface for texture repetition before accepting a material.

Place a large silver key high behind the right battlement, a diffuse cool
sky and warm light from identifiable sources. An amber entrance should
pull the eye through the arch. The character needs a readable rim on
both sides of a turn. Fog builds beyond the parapet. Keep near contrast
through the transition indoors. Test indirect light and shadows on the
underside of each arch. Look for flare on metal, thin lines of light,
temporal shimmer on tile edges and loss of silhouettes in motion.

### Performance, sound and camera

- Animate blade carry, weight shift, leading foot, heel lift, recovery,
  breathing and the coat's delayed response. Check weapon clearance over
  the stair and foot slide under a stop, turn and lunge.
- Give hits a material-specific sound, impulse and visible answer. Reserve
  blood and marks for wounds. Test a clean miss, a shield deflection, a
  strike against stone and a blade cutting cloth. Include reduced blood.
- Distinguish the low wind at the parapet, cage creak, boots on wet stone,
  hall tails, wet branches and steel. Leave room in the mix before the
  Regent commits. Check the mix in stereo and the game muted.
- Stage short in-engine shots at arrival, the first graft, the Regent's
  entrance and the outcome. Use the same characters, poses and lighting.
  Check skip, input handoff, retry and first frame after a cut.
- Design an original understated interface from the knife handle, pear
  sprig and wax. Leave the floor and weapon arcs clear. Test at 720p,
  1080p and a narrow window.

## Production order

1. Build the stair and its full depth. Compare native renders at the
   opening, near shrine, midway, upper landing and reverse. Log what
   failed at each angle. Check neutral studio crops for the characters.
2. Connect one complete Warden encounter. Play with keyboard and stick,
   test lock and retreat, take damage and recover, lose and retry, win
   and continue. Review an uninterrupted recording with sound.
3. Build the Court, two branches and shortcuts. A route test must visit
   both in either order. Add encounters in context and count distinct
   player decisions, then record real traversal and fight time.
4. Stage and verify the Regent, ending choices and checkpoint return.
   Inspect unedited footage, including at least one failure. Check
   animation, visibility and input after the phase change.
5. Freeze the sources, build in another directory, compare deterministic
   runs, relocate the package and play it. Measure the live player frame
   times separately from offline footage. Provide the editable project,
   native build, controls, review film and an honest record of gaps.

Where an engine limitation blocks a shot or action, isolate it with a
small independent test, fix the shared tool and retry the exact scene.
Keep the creative work in this directory. The runtime has no knowledge
of this game's rules, characters or story.
