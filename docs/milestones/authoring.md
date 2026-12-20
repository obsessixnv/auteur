# Auteur authoring work

Follow the [engine plan](../plan.md). This log records evidence and unfinished work. The initial local base was `a7e335b` on 14 December 2026.

## Handover · 20 December

- [0326](../decisions/0326-one-game.md) keeps The Sable Orchard in `games/`, project generators in `starters/` and test assets in `fixtures/`. Historical compatibility runs in a disposable Linux workspace.

- [0325](../decisions/0325-ashlar.md) adds `ashlar` for a close stone visible from several sides. Check the six bearings, winding and shared edges on the exported mesh.

- [0324](../decisions/0324-sky-detail.md) adds a perspective PNG to a distant panorama. One bearing feeds the visible sky, reflections and indirect light. Test a translated camera and a turn behind the viewer.

- [0323](../decisions/0323-recess-wash.md) adds an optional `recess` wash to architecture assemblies. It measures the shelter around a vertex against every material in that assembly and stores the tint in the glTF. The nine-assembly castle study kept all 735 opening states. Check the radius on broad faces and leave independently moving parts in separate assemblies.

- [0322](../decisions/0322-lighting-study.md) adds `./game relight` for one level and up to 16 lighting takes. The [author guide](../../authoring/AGENT.md#compare-lighting-on-a-moving-subject) includes a sample plan. Six pictures with 12 alternatives each matched the 735 original state hashes. The comparison page worked at 390 and 1,440 pixels wide.

- [0321](../decisions/0321-combined-mist.md) permits 32 local mist volumes across the assembled scene. Each drawing still accepts up to 16. The GPU check saw all 32 banks. A native test combined two complete groups and rejected a 33rd entry.

- [0320](../decisions/0320-binary-mips.md) filters power-of-two materials directly on texel boundaries. The median CPU filter time ratio was 0.69 over three trials on those shapes. Six full-size pictures of the Graft Stair and the complete 735-tick trace matched byte for byte.

- [0319](../decisions/0319-filmed-result.md) keeps `end` as the native status and adds `case_result` for named stills and reels. Even a cut ending before the choice can now report the outcome of the full case. The castle proof matched all 14,346 states, the sound log and six frame hashes.

- [0318](../decisions/0318-survey-faces.md) adds `eng survey --faces on` and `python3 -m authoring.architecture pick`. Two camera angles found the same slate triangle breaking through a vault. Both showed the correct entrance stone after repair. Keep the report beside its original model files. Step three finds the sample in a pixel’s cell. Step one gives exact coordinates within the sample budget.

- [0317](../decisions/0317-paint-order.md) keeps changes to the inspection exports out of the texture and assembly caches. Parallel painters take large tiles first. A ten-material study produced identical files in both orders.

- [0316](../decisions/0316-stone-treads.md) gives flagstone courses an optional `scour` depth. It wears the front edge along existing traffic paths. A 900-drawing sweep passed. The sixteen castle treads lost up to 7.52 mm without moving the deck or changing triangle count.

- [0315](../decisions/0315-survey-views.md) adds `eng survey --views 3,8,4`. The castle check measured six angles in 41.7 seconds. Individual captures took 130.2 seconds in total. Every PNG, visibility file and state log matched. Architecture comparisons and the castle inspector now group their camera requests.

- [0314](../decisions/0314-ground-fog.md) separates still ground fog from the moving mist and the distant skyline. Set the base in metres and the thickness of the taper above it. PBR and Balanced matched on all eight measured red levels. With the new field absent, six 1080p game frames matched the prior renderer exactly.

- [0313](../decisions/0313-check-traces.md) selects the values a check and its required tools read. The 31 campaign reports matched the full runs apart from elapsed time. The long retry case wrote 2.8 MB of trace data, down from 372.6 MB. The older engine still passed the interface check using its original trace.

- [0312](../decisions/0312-mounted-stains.md) lets a joint route direct contacts to one fixed mount. A plate can share a moving joint with cloth. Update the generated stain table when the route changes. PBR and Balanced placed the moving spot within 0.01 pixels of the expected displacement on this machine.

- [0311](../decisions/0311-heartwood.md) adds `heartwood` for boards with weathered grain. Point V along the board. The 72 architecture checks included wear, wrapping at a branch and cache reuse.

- [0310](../decisions/0310-vertex-paint.md) carries optional linear glTF vertex paint through reduction, shading, static light, ray hits and the editor. An assembly can now stain selected materials at a particular height without duplicating texture maps.

- [0309](../decisions/0309-package-inventory.md) shortens the wait for the cover on large packages. The first window update averaged 0.76 s across two launches, down from 2.35 s on the same 7,259 files. All four runs matched the 735 recorded states. Both packaging tests and 107 CLI tests passed.

- [0308](../decisions/0308-fitted-paving.md) adds `irregular` to flagstone courses. Joint width stays in metres, split pieces share their chart and the walking surface stays continuous. Budget by inspecting the assembly report.

- [0307](../decisions/0307-attachment-order.md) shares the attachment budget across candidate pairs. Search 256 tree nodes, then resume unresolved pairs from their saved branches. The 2,478-source portal stays inside the original limit.

- [0306](../decisions/0306-loading-window.md) adds an optional project PNG and window title. Keep the same play window during background import and warmup. Check the first capture and `ready_ms` separately. The first loader poll alone cannot show when the picture was visible.

- [0305](../decisions/0305-framing-clearance.md) lets a CLI or MCP caller require up to fifteen clear samples around each target in each picture. A corner pushed off screen and a corner behind a pier both count against the limit. The Crown Garden salute now clears all 2,190 samples against the selected meshes.

- [0304](../decisions/0304-splash-angle.md) gives direct hits a compact wet core, grazing hits a longer streak and both a broken rim of droplets. Checked 96 seeds, all ten large brushes at half resolution, 162 render tests, two GPU tests and a 14,346-state crown replay.

- [0303](../decisions/0303-architecture-attachments.md) checks physical contact between authored features across rigid assemblies. The old gate failed with 27 groups. The repaired 1,292 sources connect at a tolerance of 0.15 mm. All 58 architecture checks passed.

- [0302](../decisions/0302-generator-inputs.md) separates painter and geometry code in the architecture cache. The shape edit reused the 512² painted tile, taking 0.20 s versus 10.06 s cold on one run. Five reports and all eleven output files matched. The 53 architecture tests passed.

- [0301](../decisions/0301-lens-clarity.md) adds `world.clarity` and the matching architectural light controls. The engraving test improved from 564 to 1,050 summed steps with unchanged captions. 97 store, 52 architecture and 16 graphics tests passed, including disabled modes and switching settings on the same renderer.

- [0300](../decisions/0300-stain-coverage.md) protects the broad part of a splash when many small bevels share the same receiver. The 32-polygon limit stays in force. All 160 render library tests and both GPU impact tests passed. The two garden passes matched 13,568 states.

- [0299](../decisions/0299-stone-returns.md) removes redundant cuts on the planar backs of chipped stone. The outer castle kept all 942,867 exposed and fractured triangles across 15,654 eroded solids while shedding 752,748 rear and side triangles. All 51 architecture tests passed.

- [0298](../decisions/0298-window-drawing.md) lets native windows submit one picture while the owner handles the next input. All seven window tests ran in KWin. The same 735 states reproduced in each gate run. The two overlapped runs skipped 1 and 146 poses. First interaction and heavy concurrent work still cause stalls.

- [0297](../decisions/0297-concept-review.md) compares a concept PNG with selected journey stills in the offline viewer. Check each game frame against both recorded digests. Native paired surveys still require matched cameras. Fourteen tests and two Chromium layouts passed.

- [0296](../decisions/0296-hidden-panels.md) prepares an initially hidden atlas during window opening. The first lock at tick 45 no longer caused the worst frame in either playback. Four runs matched all 735 states. A larger mip queue can use eight workers. Window pacing still needs work.

- [0295](../decisions/0295-campaign-reads.md) pairs texture sets for campaigns with at least 512 pending models. All 198 store tests passed. Four paired imports averaged 15.96 s before and 13.63 s after. The model records and retained texture bytes matched. Peak resident memory rose by about 133 MiB.

- [0294](../decisions/0294-mip-rounding.md) uses exact sRGB byte intervals and integer texture strides. The 55 material tests passed. Direct comparisons found no changed mip bytes in 1,497 input sizes. Filtering the larger samples took 4.37 s against 8.44 s previously on this machine.

- [0293](../decisions/0293-mesh-connectivity.md) replaces per-vertex adjacency lists with disjoint sets. All 1,024 connectivity comparisons passed, including unused duplicates and signed zeros. Summed validation time fell from 10.77–11.58 s to 6.55–6.75 s in a large campaign. Overall import still took about 13 s.

- [0292](../decisions/0292-local-mist.md) adds up to 16 local banks of mist. Place one behind an actor with `architecture.mist_volumes` or a drawing’s `mist_volumes` list. Inspect both approaches. Depth clips the view and increasing IDs set overlap order. PBR and Balanced passed the wall, inside, cut and slot tests. All 735 states of the gate fight matched on the completed run.

## Handover · 19 December

- [0291](../decisions/0291-mineral-deposits.md) adds `deposits` to stone and flagstone. Four tests cover channel agreement, water, atlas boundaries and invalid recipes. The five-material opening walk retained all 239 hashes.

- [0290](../decisions/0290-broken-paving.md) adds `fracture` to flagstone courses. Each break gives the stone two worn shoulders. The 27-pair test kept the original navigation and a local sweep of 162 layouts found no open edges.

- [0289](../decisions/0289-spotlight-budget.md) raises the world limit to 64 stationary cones. The two shadow caps and indirect bake budget stay fixed. All 64 pools survived the GPU test in both PBR and Balanced. The 90 store, 10 bounce and nine native lighting tests passed.

- [Architectural group scale](../decisions/0288-group-scale.md) keeps the anchor and repeat stations fixed. The native mesh checks compare every exported vertex of a nested carving. The architecture, paving, glazing, cache and navigation suites passed 42 cases.

- [0287](../decisions/0287-material-queue.md) keeps common image sets together in the large mesh queue. The east route kept 910 MiB of model pixels, down from 4,342–4,390 MiB. Compare imports with matching model revisions, then replay the same inputs to check play. Cache limits and the public asset format are unchanged.

- [Native game builds](../decisions/0286-runner-handle.md) check and seal the copied executable on the same handle. The three packaging unit tests, both integration tests, five runner checks and a relocated two-level playthrough passed on Linux. Check Windows CI for a recurrence of sharing error 32.

- [Assembly cache inputs](../decisions/0285-assembly-inputs.md) now follow group and part dependencies. A finish edit recompiled eight of 206 assemblies in Castle Ilex. All output hashes matched an independent build. The seven cache tests and 34 other architecture tests passed.

- A translating support can carry the pose solver’s foot anchors. Pass the displacement since the last pose in `style.supportDelta` and supply root velocity relative to the deck. [0284](../decisions/0284-support-shift.md) records the descending platform, restart and return test. All 15 native combat library cases passed.

- An unlocked camera can uncover a distant opponent on either side. Ease `shoulderAngle` through zero to move the arm and the aim together. Seven tests passed, including a native crossing with independent projection. See [0283](../decisions/0283-shoulder-angle.md).

- The [combat callback](../decisions/0282-combat-interception.md) now offers a capsule cast against moving fighters, guards and the supplied obstacles. A native test includes a between-picture interception, parry, exposed ribs beside a shield and a wound. All 14 combat tests passed locally.

- [Moving barriers](../decisions/0281-moving-barriers.md) exposed the missing motion of a press beam. The contact query and pose now share one goal. Thirteen combat and motion tests passed, including 1,200 moving crossings and reversed-order replay.

- [Timed actions](../decisions/0280-timed-actions.md) use the combat clock for a vulnerable hold, including a real attack and interruption during the active window. All ten combat, humanoid, roster and motion tests passed locally.

- [Architecture builds](../decisions/0279-architecture-cache.md) can use a local scratch folder during iteration. The first 801,275-triangle Castle Ilex pass produced byte-identical cold and warm outputs. Rebuild without the option for independent release evidence.

- [Scenery](../decisions/0278-scenery.md) keeps the original poses and IDs during a scenery pass. An independent native replay preserved 121 states with identical first and last pictures against direct placement.

- [Gauge tools](../decisions/0276-sun-wheel.md) matched 241 states and ten measured fill lengths at 640×360. Small lettering now retains its horizontal strokes.

- [Independent camera angles](../decisions/0275-pitch.md) keep both subjects in view for 228 locked frames in the cover test. Check moving props and limbs separately in the actual level.

- [Screen review](../decisions/0277-screen-review.md) records which revision was drawn, sorts distinct picture numbers in a single replay and accepts an explicit still size through the CLI and MCP. The default pictures and edge thresholds remain unchanged.

- [Cloth pivots](../decisions/0268-wardrobe-sway.md) kept all six contacts through 621 samples. Place actors before fitting. This fixed a 13.12 m stretch on the opening frame of the crossing and preserved the following 3,600 hashes. A failed fit and an attempted removal after a local edit both leave the input intact.

- [Wardrobe](../decisions/0255-wardrobe.md) fits two original suits to the moving fighters. The full drill rebuilt 109 identical files. Both suits closed 15 joints over 130 poses each. Relocating the native package preserved all states, values and sounds.

- [Runtime identity](../decisions/0274-runtime-identity.md) adds `eng --version` and `./game doctor`. The earlier equipment pin reports as unidentified. The current build matches a relocated source copy and flags a shader edit without switching the pin.

- [Software DX12](../decisions/0273-warp-textures.md) needs another Windows run after the mapping failure on `19ff2b0b`. The two texture modes produced 195 identical readbacks locally. Verify all nine coverage sequences in the Windows camera job.

- [Stained glass](../decisions/0272-glazing.md) adds raised lead and painted panes to both ends of the route. Two builds matched all 1,252 files, seven native views exposed the panes, and the 3,600-tick traversal kept every state. The glass uses opaque backlit artwork.

- Use [drive](../decisions/0269-policy-recordings.md) to record a route from a local Python policy. The launcher checks every state in a separate replay before writing the take. For physical keyboard, mouse or controller tests, use the player interface.

- [Stains on weighted cloth](../decisions/0264-deforming-stains.md) use the posed surface at contact. All four views of a moving sleeve matched their controls over 621 states and 71 sounds. The mark appears in close views and stays hidden at first over the shoulder. The 720p player test still exceeds 16.7 ms at p95.

- [Mounted parts can take colour](../decisions/0271-mount-colour.md) independently of a parent. The release render check changed 3,146 pixels, all with the expected tint, and recovered the original image with the colour removed.

- [Right-aligned digits](../decisions/0270-trimmed-digits.md) let a gauge drop its leading zeros while keeping units in the same position. The local release run passed 44 texture checks and three rendered panel checks, including the original padded format.

## Handover · 18 December

- [Clearance](../decisions/0267-clearance.md) lets a camera test scenery with collision disabled. The junction checks pass with either kind of wall. Compare the [scripted probes](../../authoring/clearance/README.md) with native survey frames, especially on close turns and strikes.

- [Skyline](../decisions/0266-skyline.md) adds two reproducible horizons and visible roof details. The port and mountain builds kept the gate and observatory in view across 12 native cameras. Re-bake linked lighting after changing the sky.

- [Windows software reflections](../decisions/0254-software-reflections.md) use the coherent pass for both settings after two more failed mappings. Hardware adapters retain both. Local Vulkan passed the cuts and exact coverages. Check the latest Windows results before assuming recovery.

- [Shoulder framing](../decisions/0265-shoulder-camera.md) lets a right-stick turn reveal a second subject in a shallow junction. The lock and chest separation held for the remaining 80 ticks of the test. The full-length view remains the default.

- [Wet paving](../decisions/0263-paving.md) adds an optional traffic and wetness treatment to the district. Four fixed crops of the court went from 866 thin highlights to 81. The drain rails, supports and 621 gameplay states matched the control.

- [The chapel bell](../decisions/0261-belfry.md) connects a pulled rope, wheel, moving casting and swinging clapper. Five local tests passed. The native run matched 481 states, including 447 from a restore before contact. The first toll sounded on picture 38. See the [authoring helper](../../authoring/belfry/README.md) and [fixture](../../scenes/belfry/make.py).

- [Weather shelters](../decisions/0260-weather-shelters.md) let authors keep visible rain outdoors while walking into a dry room. The local release run passed 18 lighting tests, the live edit test and all four native rendering tests for shelters, weather and ripples. The district needed nine boxes including the foot of the stair.

- [Gamepad playtests](../decisions/0262-player-pad.md) are available through both `eng player` and `./game player-mcp --pad`. The 17 Rust mapping and protocol tests, seven Python telemetry checks and a native picture, sound and replay import passed. The first district drive exposed a turn that the camera could not follow at the foot of the stairs.

- [Enemy decisions](../decisions/0257-opponent-decisions.md) add two roles to the public combat controller. Eight local roster, camera and tactics tests passed. Changing an attack behind cover kept the defender identical for 114 monitored pictures. Run the [shield duel and paired pursuit](../../scenes/tactics/README.md) to check timing with a different weapon.

- [Panel offsets](../decisions/0258-panel-offset.md) let a lock mark follow a fighter through camera turns. Four clipped corners and a half-unit move matched the expected in-bounds pixels. The projected waist stayed within 0.000021 logical pixels per axis of the independent check.

- [District geometry](../decisions/0247-district.md) connects three routes with 113 physical treads. The 3,600-step native walk checked all ten sightlines. Of 4,149 floor comparisons on the detailed version, the largest difference was 8 mm.

- [Combat instances](../decisions/0259-combat-instances.md) fixed a missing per-opponent strike record at tick 274 when a third actor joined a duel. The three-actor loadout then ran 620 steps.

- [Following camera](../decisions/0252-follow-camera.md) kept the player and both opponents inside the frame through 505 locked ticks and three switches. In the separate 1,320-step descent, the camera went down to the crypt with the fighter and returned by the stair. The largest eye step was 0.179 m.

- [Rigid surface marks](../decisions/0249-receiver-local-stains.md) followed a rotating blade and helmet. A clean overlapping helmet stayed clean. The Linux probe restored 74 states and all four comparison PNGs. The script prelude revision has changed. Retain the earlier executable for older saves.

- [Aimed light](../decisions/0250-aimed-light.md) held the same 621 states at the gate with seven spotlights and two moving shadows. The relocated package reproduced every state. At 1080p, draw and readback took 19.55 ms at p95 in PBR and 17.80 ms in Balanced. Both are over the 16.7 ms target.

- [Stain and spray uploads](../decisions/0253-impact-vertex-uploads.md) cut p95 draw and readback time for 64 launches from 20.51 to 13.97 ms on the repeat. Six PNGs and all 241 states matched. The virtual window still exceeded its 60 Hz target.

- [Stable reflections](../decisions/0246-stable-reflections.md) remove the sampled flicker on a solid panel without a previous frame. Both profiles filled all 2,304 test pixels and cleared them when the panel moved. The current view limits which objects can appear in the reflection.

- [Authored performance](../decisions/0242-motion-clips.md) took the same blade from a miss to a leather hit at tick 112 by changing footwork. A 60 Hz editing copy returned from Blender preserved the hit, its 34 damage and its time within the tick. The largest measured tip difference was 0.000834 mm across 211 pictures.

- [Local blood settings](../decisions/0248-local-blood-display.md) apply to display, captures and packaged games. The same 171 states produced identical stereo audio and camera records in all three modes. Reduced kept 14 of the 1,671 affected airborne pixels in the renderer check.

- [Frame timing](../decisions/0251-timing-distributions.md) puts the slowest gameplay interval and the slowest readback on the replay timeline. A short 1080p court run missed the 16.7 ms p95 gameplay target. The floor-only control reached 18.4 ms on the same virtual display. The connected route still needs its full-minute test.

- [Metric surfaces](../decisions/0244-metric-swatches.md) follow material scale and use on the object. A repeat matched 77 baked PNGs and 66 native panel images. Five additional pairs on an assembled drive gear matched the cameras and all 242 recorded states. Look closely at the leather handle and the grain beside a fastener.

- [Matched pictures](../decisions/0245-matched-pictures.md) compares any two native survey folders. Every sampled pixel matched the original PNGs across nine architectural pairs and six lighting pairs. A changed lens and an exchanged PNG were rejected.

- [Architectural detail](../decisions/0237-architecture.md) took the same drawing from blockout to fitted stone, ironwork and weathering at the gate. A second drawing used the same tools for an alpine observatory. Nine 1080p camera comparisons and the clearance probes passed. The copper gear revealed grain from the screen reflection pass. Its control uses sky reflections alone.

- [Indirect lighting](../decisions/0243-irradiance.md) carries colour from a sunlit wall onto actors as they move. The combined court took 5.72 seconds to bake on eight CPU workers. A relocated Linux package carried the exact baked grid and reproduced all 621 states. Check for light leaking through walls that are thinner than a cell.

- [Posed combat](../decisions/0238-motion-and-combat.md) follows the actual weapon during the swing. Six contacts in the [native study](../../scenes/combat/README.md) landed within 0.0655 mm of the measured edge. A fresh package matched 621 states and the restore at the parry recovered 441. Automated exchanges test motion and timing. A player's judgement on handling is still open.

- [Material impacts](../decisions/0239-material-impacts.md) follow the first static receiver, leave wet marks and decay on recorded time. The 720p PBR gate profile reached 11.19 ms at p95 with 16 launches and 20.97 ms with 64. The heavier case exceeds the frame budget. The [authoring helper](../../authoring/impact/README.md) includes optional generated audio and material overrides.

- [Art direction](../decisions/0241-art-direction.md) caught a blocked route marker, a small UV chart, a repeated accent and a competing lamp. All four cleared on repair. In Keeper, the boss's mask had 2.13 colour texels per pixel at the lower decile while the clothing fell below one. The offline viewer pairs the measurements with the original PNGs.

- The [camera survey](../decisions/0240-camera-survey.md) records the first opaque surface and all projected subjects at each sample. It located both ends and the centre of a moving ribbon across two poses. Keeper retained all five control PNGs and 18,621 states.

- [Baked occlusion](../decisions/0236-baked-occlusion.md) shades small recesses while retaining the original response to direct light. The unchanged Keeper recording retained 18,621 states and five matched PBR frames. The [high-detail programme](../action-engine.md) tracks the new engine target.

- [Launch timing](../decisions/0235-launch-timing.md) measures the journey from engine startup to the first submission after graphics preparation. The same Drowned Noon package took 11.44 seconds on an empty private shader cache and 4.34 seconds on the next launch. Both runs reached the same tick-180 state. Use `--pacing summary` on a standalone build to see the active driver and the four costs.

- [Framing](../decisions/0234-posed-sightlines.md) now measures a moving garment at each recorded pose. The pennant obscured the centre of a target behind it for 1,424 of 1,441 pictures. Removing the artwork cleared all 21,615 rays.

- [Weighted meshes](../decisions/0232-deforming-mesh.md) can follow 2 to 64 recorded poses. [Tern](../../scenes/pennant/README.md) runs its cloth rules with and without the artwork. All 1,441 poses and hashes matched. A relocated Linux game reproduced all 721 PBR pictures.

- [Camera grade](../decisions/0231-camera-grade.md) shifts exposure and saturation with recorded values. Balanced and PBR delivered identical centre colours in the test. A cut back to neutral restored the entire picture byte for byte.

- [Re-earn a checkpoint](../decisions/0230-reearn-checkpoint.md) compared 289,692 old scalar readings on two distinct approaches to the gate in Silver. `--to-build` then checked all 313,833 revised readings against the native game and produced two saves for that exact executable. Separate continuations reproduced all five revised recordings. The strict check still refuses at picture zero.

- [Smaller native games](../decisions/0229-small-release.md) saved 77,096,544 bytes in the Linux build of Silver. All game data, recorded states and restarts matched.

- [The Last Toll](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/toll/STUDY.md) tested two agents against one prompt and an undisclosed follow-up. Both games kept their endings. The C++ game accepted the old checkpoint directly. The Auteur game needed the original approach replayed. A clean rebuild confirmed all 29,420 revised states and 25,300 states after restarting Silver's five routes.

- [Camera opacity](../decisions/0228-camera-opacity.md) reveals a subject behind one prop without moving the lens or switching off the prop's light, shadow or collider. [Meridian Hall](../../scenes/meridian/README.md) checks all 17 coverage levels, two neighbouring props, the framing report and a relocated native game.

- [Undertow](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/sounding/UNDERTOW.md) followed a 50,300-state visit to High Water. The harpoon tests its actual travel, guards stop repeating a breath cue, the two bells show their effects and the camera follows the raised hook. The eight original recordings passed on the new Linux build, including 32 restarts. The two winning routes still contain fast camera moves.

- [Impact checks](../decisions/0227-impact-poses.md) on the first *Last Toll* cut recording isolated three damaging contacts with a mace shaft. The head was at least 49 cm clear on those pictures.

- [Static prop edits](../decisions/0226-static-poses.md) reduced median time for a 6,200-tick replay of *The Last Sounding* from 20.54 s to 18.16 s. Both complete ending recordings retained all 64,127 states.

- [Campaign verification](../decisions/0224-delivery-traces.md) retained the same 96,542 hashes and 32 checkpoint restarts for High Water. Its rematch needed 1.50 MB of temporary trace data, down from 305.58 MB.

- A player heard a buzzer during combat. [Checking repeated sounds](../decisions/0225-repeated-cues.md) against all 50,300 states found 348 breath requests in eight bursts. The first guard was restarting pursuit every picture.

- [The Last Sounding, High Water](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/sounding/README.md#high-water-playtest) matched 96,542 states and 32 restarts on Linux, using engine revision `d34a857`. One three-worker run timed out during the rematch at tick 6,862. The isolated rematch on a second clean build and the complete two-worker run passed. We have no diagnosis for the timeout.

- A first-time player missed two drinks for [different reasons](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/sounding/VISIT.md#separating-the-two-missed-drinks). The new [input report](../decisions/0223-input-responses.md) follows button presses through queueing, interruption and inventory changes. [Journey stills](../decisions/0220-journey-stills.md) can render up to 64 requested pictures from the same recording and check the state hashes along the way.

- [Reusing immutable imports](../decisions/0221-profile-import.md) cut the median time for the headless profile from 39.308 to 4.354 seconds on the local campaign. Rules and mutable world state start fresh on each pass. [Scripted field of view](../decisions/0222-field-of-view.md) lets a game adjust framing without moving the lens through walls.

- [Selective save checks](../decisions/0131-local-release.md#select-which-recordings-must-restart) let a release check short recordings alongside routes with restarts. A Linux fixture matched all 22 states over three campaigns. The two longer recordings resumed at pictures 2 and 4. The short recording reached its first checkpoint on its last picture and still failed when a test removed that save event from the package results. Explicitly requesting a restart on the short recording also failed.

## Handover · 17 December

- The Ferryman build of [Vesper Keep](https://github.com/obsessixnv/auteur/tree/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/vesper) introduced the drowned court, a new opening there, lamp light that dies with its keeper and a trail back from the locked gate. The source and Linux package agreed over 9,687 states in six short cases, a checkpoint restore and 126,252 states across two full routes. The recordings last 16 minutes 50 seconds and 18 minutes 15 seconds including story scenes. A first-time player's route and timing are still open questions.

- [Camera measurements](../decisions/0184-lens-angles.md) covered 115,171 gameplay pictures across the full routes. The travel of the eye stayed below 0.68 m per tick and the centre of the traveller stayed visible. The 35° pitch and 9° turn budgets apply to the two recordings around the coach and the crossroads. Steeper views still occur elsewhere. The next falls use the [mesh support points](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/vesper/host_contact.py) and the actual stair heights. Both full journeys retained their events, scores and final hashes after this pose change. Intermediate poses changed.

- [Campaign reels](../decisions/0185-journey-reel.md) made a six-district cut of the first ending from 5,655 selected frames at 1920 × 1080 and 60 Hz. The source recording was checked through its ending. The reel precedes the latest route hints and keeper poses. The local authoring suite passed 325 tests in 2,034 s.

- [Opening shader preparation](../decisions/0186-additive-pipelines.md) moved a pipeline compilation out of the first camera change. One warm Linux PBR pair reduced that frame from 80.85 to 15.94 ms. The opening hold grew from 2.19 to 2.40 s. Chapter changes still need separate measurements. [Emission control](../decisions/0187-solid-emission.md) lets a lamp lose its light while its porcelain remains visible.

- The [texture importer](../decisions/0182-texture-working-set.md) used 793 MiB at peak in a six-district load that previously used 1,660 MiB. This measures a CPU import.

- [Stable light order](../decisions/0179-light-order.md) stopped a stationary view changing by a few colour values between draws. The [window test](../decisions/0181-projectors.md) checks both moving surfaces and haze. The first composition with six illuminated panes had too much haze, so the final version uses half as much. The camera, stained glass and player stay in the same scene.

- Both complete input logs in [Vesper Keep](https://github.com/obsessixnv/auteur/tree/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/vesper/journeys) replayed through the updated portraits, window lighting, interface and silver trails. The two endings won at ticks 60,577 and 65,673, with 15,687 and 15,565 points respectively. All 126,252 hashes matched the run before the last lighting and effects adjustment. This is replay evidence. A new player's response to the route and combat still needs checking.

- The original cast, camera and level changes in the first Procession package passed four short cases and a checkpoint restore. Both native campaigns agreed with the Linux package and their reference logs over 60,578 and 65,674 states. One separate verification process stopped on SIGTERM without a report before the repeat passed. A later four-keeper costume change preserved all campaign events, including sound cues. After updating the chancel and belfry, the [stable ID lookup](../decisions/0180-edit-lookup.md) preserved all 126,252 state hashes on those new assets. Every time here comes from recorded controls. Human pacing and comfort still need review.

- The [framing check](../decisions/0177-framing.md) matched the camera and state for 601 ticks of `overtaken`. It cast 8,475 rays across 565 gameplay views. The two campaign runs compared 126,252 state hashes and cast 1,727,565 rays. The recording path checks current views against the current meshes. Use a project trace to compare a lens with an earlier one.

- On the return route, a street light, stonework and other foreground objects crossed the traveller's chest in 461 gameplay frames. Shortening the boom alone left 605 frames out of view. Lowering the lens on retraction recovered those frames. The keep route then exposed a 5.75 m step during death. Applying the rise before the travel limit removed the accumulated offset. The two final replays kept a clear centre and a visible target in 55,138 and 60,033 gameplay frames respectively. The largest adjacent camera steps were 0.661 m and 0.680 m rounded up. Both full logs matched every reference state, including the cutscenes. These measurements cover the two recorded paths and the selected scenery.

- [Luminous strokes](../decisions/0175-additive.md) retained the changing background in PBR and balanced. The red level rose from 0 to 112 while blue moved from 144 to 145. A solid surface in front still hid the stroke. Seeking away from a half-gain view and back reproduced it exactly. All six levels with the new trails reproduced both recorded victories, 15,687 points for return and 15,565 for keep.

- Two Windows debug jobs reached the 60-minute job limit in the render tests after the CLI suite finished. [Run 49933304505](https://github.com/obsessixnv/auteur/actions/runs/49933304505) reached the renderer after 50 minutes and [run 49936034079](https://github.com/obsessixnv/auteur/actions/runs/49936034079) after 50 minutes as well. Split the Windows debug tests into the CLI package and its complement in the workspace. The same 60-minute job limit, serial Rust tests, 250 ms rule deadline, debug profile, scale checks and release packages remain in force. [Run 49946699546](https://github.com/obsessixnv/auteur/actions/runs/49946699546) passed all seven jobs. The Windows CLI job took 29 minutes and the libraries took 44.

- [Opening texture preparation](../decisions/0174-prewarm.md) covered all 23 later texture chains on the six-chapter movement fixture, using 18.77 MiB of filtered pixels. With sky preparation, the median worst interval fell from 170 ms to 77 ms over two matched 1080p trials against the 0171 baseline. Every trial matched all 1,081 states. A 60 Hz compositor trial still skipped 45 poses. Two sky-only starts under high I/O pressure stopped at tick zero with a successful child exit code. An explicit throwing rule reproduced the incorrect status in a one-cube scene.

- The [Vesper Keep camera](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/vesper/view.ts) now uses the [authored clearance](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/vesper/clearance.py) around bridge furniture, reveals and wall returns. A comparison of the 60,578 return snapshots before and after the staging pass found the same 22,998,514 tracked gameplay values and the same 2,981 frames with sound. In active play, 75 camera steps over one metre fell to zero. The largest step fell from 4.77 m to 0.66 m. A separate offline triangle probe at the centre of the frame found 515 blocked views in the old cut and zero in the new cut. The probe aimed at the traveller’s chest found 460 blocked views in 55,138 playable frames before and zero after. This is coverage of a recording. Free camera movement still needs playtesting.

- [Contact shadows](../decisions/0173-capsule-shadows.md) followed a rotating foot and disappeared when it lifted. The native camera test changed 5,528 pixels on the floor in PBR and balanced, zero with occlusion off and zero in judge mode. The Vesper Keep street changed 38,797 pixels in a 1280 × 720 contact comparison. Alternating the effect over 224 pairs on an RTX 3060 moved the 95th percentile from 15.39 to 15.50 ms. This measures a fixed view with readback. The six campaign areas still reproduced every state of the 60,577-tick return recording.

- [Campaign loading and live texture reuse](../decisions/0171-ready.md) reduced median time to the first player command from 7.913 s to 2.878 s. On three alternating 1080p trials the combined time to request a picture at each of five transitions fell from 3.151 s to 0.755 s. All state hashes agreed. Three frames differed by one red level at the same pixel in the original build itself. A separate diagnostic variant hit the 250 ms rule guard at Road tick 14 under I/O pressure. Both issues remain open.

## Handover · 16 December

- [Surface relief](../decisions/0172-relief.md) gave the stones and joints of the bridge a different apparent depth without changing the walkway. The PBR test changed 5,623 pixels on the chosen panel and zero on an adjacent copy sharing its original textures. Both restored the original pixels when the effect was removed.

- [Low mist and halos](../decisions/0170-mist.md) use the camera's opaque depth before transparent effects and the interface. In the native camera checks, a visible light changed 2,920 pixels, a light behind the test wall changed none, and returning to a previous tick restored the original image exactly. The new lighting and the earlier version agree on all 601 states in the first Vesper Keep fight.

- [Vesper Keep](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/vesper/README.md) connects six districts, ten bells, a two-phase final encounter and two endings. In a screen-only trial, focus selected a distant idle hound after the player ran past a nearby Votary. Replaying those keys after the fix brought the first hit forward from tick 523 to 418. A project check now requires that Votary to fall by tick 600. Four short recordings matched 5,419 states in the release. Both full endings matched the extracted source, the original keyboard visitor and the relocated Linux build across 126,252 states. A slower two-death visitor reached the first ending and matched the package over a further 67,801 states. Automated play took 16m 50s to 18m 50s with scenes included. Human pacing, character motion and the clarity of the first road remain under review.

- [Sky overlap](../decisions/0169-panorama-overlap.md) removes a vertical cloud edge in the rear view. In a portrait test the strongest seam dropped from 634 to 40 summed RGB levels. Ordinary panoramas retained identical pixels.

- [Masked emission](../decisions/0168-emissive-maps.md) now shares the prepared image when the same colour and finish appear in a batch. The Vesper Keep test prepared 339.2 MiB of image data across six districts, down from 934.8 MiB. All 350 distinct images matched their original pixels.

- [Full window recordings](../decisions/0167-whole-recordings.md) can be checked against a trusted game with `verify-journey`. The two paths through Vesper Keep lasted 59,820 and 60,625 ticks. Both matched the original player and the relocated package on all 120,447 states, events, cues and scores. The first parallel verification also exposed a load limit. During a film export, several compiles and four simultaneous campaign replays one process exceeded the 250 ms rule deadline on entry to the summit at tick 52,437. The original standalone run and a second verification with the temporary copies on tmpfs both passed with the same deadline. Use sequential verification on a busy machine.

- [Campaign imports](../decisions/0166-campaign-models.md) reduced median time to the first player command from 15.94 to 8.03 seconds on six districts in Vesper Keep. Three alternating pairs matched all 143 states each. The same geometry appeared in 36 of 36 matching pictures across five district entries. The stopwatch here excludes the cost of opening a window and drawing its first frame.

- [Mouse look and a second stick](../decisions/0165-look.md) give the camera its own controls. An X11 grab doubled a physical move from 63 to 126 on the horizontal axis. A hidden, recentered X11 cursor restored the original counts with and without a held button. An isolated Vesper Keep window recorded keyboard movement, both camera axes and all three buttons. A new process replayed all 493 states exactly. The right stick and five extra buttons passed both platform decoders on 352 sampled combinations. Windows hardware remains untested.

- [Rain and ash](../decisions/0164-weather.md) now follow camera cuts and the local scene clock. The first implementation let a second camera for the controls replace the scene projection. Coverage in the upper third, an opaque wall and a return to the same tick catch that fault. The Ward and summit each retained all 266 gameplay states with weather on. Four interleaved offscreen tests at 720p on an RTX 3060 stayed within the 1.7 ms p95 increase budget. Covered walkways still need a separate shelter model.

- The rule checker now uses TypeScript's lexical bindings to distinguish a local variable from a shared name. The Vesper Keep rig originally failed on a local arm angle called `turn`. Both the road and nave recordings reproduced all 976 states with the local spelling restored. Negative tests still reject writes to the original binding and to its aliases, including across source files.

- The [normal map preparation example](../game-author.md) handles filtered linear tangent vectors before import. Rebuilding the 1,024 by 1,024 pavement map with relief 0.82 reproduced its PNG bytes. Production glTF validation remains unchanged.

- [Surface proximity](../decisions/0163-proximity.md) gives the Rust host a fresh pair of surface points on the recorded pose. A pump-like departure case still reports a contact after the separation reaches 29.5 mm. The measurement agrees with the restored world and leaves all 60 reference states intact. Local release tests passed across 555 cases. An author-facing inspection command is still open.

- [North Reach](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/northreach/README.md) puts a free walker under live controls. A two-joint pump counts three strokes from the grip height and two contacts. Three recordings charged the pump and two short presses in the fourth produced no pressure. The unpacked game and source reproduced 5,954 states. All 1,400 film pictures matched a separate simulation. The pump and walkable pier form a standalone interaction study. The truck mission remains separate.

- [Paying out the line](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/saltline/README.md#where-the-behaviour-lives) drew only 8.43 m of the 23.94 m paid out in the failed cab run. The new guide points and 30 spans account for that slack. The maximum length error across 12,439 attached frames was 4.12 mm. All 43 braking trials and 32,244 states across eleven unpacked release cases passed. This is a geometric reconstruction over the slipway. It has no rope inertia or obstacle wrapping.

- [Replay comparison](../decisions/0162-replay-diff.md) verifies the common history of two cases and lines up a film, selected values and audio around the first input difference. The Saltline comparison matched 3,154 states from the start. Both 451-frame reels matched full replays and a browser test reached the cue, decision and first tension difference. A fresh Claude Code session through MCP found the driver, warning and 36-tick delay in three calls. A prior test counted from the rule tick and was off by one. Two trials establish a working integration, with no general speed claim.

- [Watch 07](../../scenes/look/rescue/README.md) dresses two existing physical performances with a rescue suit and equipment. All 1,717 control poses kept their state hashes. The [12-second motion study](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/docs/showcase/watch-07.mp4) matched all 720 states on an independent run. The truck is parked for this shot. The worker's equipment is visual, the fingers are fixed and the underarm fabric stretches during a wave.

- [Spawn heading](../decisions/0161-fitted-heading.md) rotates a fitted character through a single pelvis setting. Four resized rigs round-tripped with matching physical states over 30 ticks each. All eight Porter import and reload tests passed.

- [Window pacing](../../authoring/AGENT.md#measure-the-window) retains whole-run play counts in constant space. During a loaded 5,000-tick recovery the last 3,600 intervals showed no misses. The full run logged eight over budget and two skipped poses between ticks 2,898 and 2,901. All 5,001 simulation states still matched. This measures submissions on the development machine. It cannot establish display timing.

- [Cab visibility](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/saltline/README.md#drive-from-the-cab) now uses distance boards, marked lips and higher-contrast wet lane paint. A recorded approach shows the four-metre gap marked 59 ticks before the truck reaches it. Every state matched the previous road in 11 comparisons. The unpacked Linux and editable releases matched all 32,244 states. Readability in live play still needs a driver.

- [Loose-line recovery](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/saltline/README.md#recover-from-a-loose-line) keeps a second screen-only driver's failed pull. A new sound and panel warn on picture 3,117. A reaction test kept the line intact at 13 sampled delays. A separate continuation, changing input at 3,153, won for 3,353 points and kept post-change tension below 7 kN.

- [Local lighting after a cut](../decisions/0160-lamp-depth.md) now uses the camera depth from the first draw. At 1080p, isolated and sequential captures of Saltline picture 493 differed in 721 pixels before the change and zero after. All state hashes matched.

- [Save transfer](../decisions/0159-save-transfer.md) uses real checkpoints and a trusted prior release or saved source. It reopened the original Saltline win on the new engine after matching all 2,307 states. The revised game with the same score diverged at picture 1 and produced no copy.

- [Reel context](../../authoring/AGENT.md#find-the-rule-behind-a-filmed-action) requests motion measurements when the selected take has physical limits. Saltline's picture 1,210 now resolves input 1,209, ambulance speed and truck spin. The [regression](../../authoring/test_jump.py) also checks picture zero before any input.

- [Saltline cab](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/saltline/README.md#drive-from-the-cab) adds a ninth recording. Seven camera changes left both vehicles, contacts, cue timing and outcome unchanged. [The test](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/saltline/test_game.py) verifies six instrument transforms on each of 884 cab pictures. Head position differed by up to 4.07 mm from the target on this drive, within the 10 mm budget.

- [Directional spray](../decisions/0158-spray.md) keeps the common eight launches per tick. The previous eight Saltline recordings matched every hash on the new engine. With spray enabled, all 21,448 observations agreed on bodies, contacts, controls, sounds and outcomes. Only hashes with active effects changed. The new script revision can reject older saves. Keep their player.

- [Reaction time](../decisions/0157-reaction-time.md) can be tested from the CLI or project MCP. In Saltline, braking on ten of sixteen sampled delays reached the hook range. Four also won when the original controls resumed. Optional native previews include a same-picture comparison with holding the previous inputs.
- [Saltline driving tests](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/saltline/README.md#test-a-drivers-reaction-time) preserve four screen-only playthroughs. The driver could pause between decisions. Timing trials now brake on the cue, wait up to 600 ms to respond and pull for a second. All 43 passed. The alternate view shows both vehicles and the cable, the tow-point distance matches the hook check, and hiding the dashboard leaves the result visible.
- [Window checkpoints](../decisions/0156-window-checkpoints.md) reduced 12 skipped poses to zero over three paired Saltline runs with a deliberate 350 ms storage delay. All six runs had identical saves and states. The delay reproduced a risk at the same tick as the earlier stall. Its original cause remains open.
- [Saltline](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/saltline/README.md) builds a two-vehicle recovery mission from the empty template. The Linux package matched 21,448 simulation states across eight recordings. The retry case also resumed at tick 750. The [full rescue](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/docs/showcase/saltline.mp4) uses 2,310 consecutive frames, all matching the packaged window run. On that run the transition into the filed result stalled for 2.89 seconds. Human steering and pacing review remain open.
- [Screen artwork](../decisions/0155-screen-artwork.md) uses a transparent PNG, conditioned panels, number strips and fill gauges. Inspect visible regions with `moment --query panel` and toggle the HUD in a camera-following browser replay. The artwork has no input handling of its own.
- [Visual spans](../decisions/0154-visual-spans.md) fit a model to two moving attachments. A rescue winch uses ten visible sections. Frame queries measure the length of each one. The game supplies cable forces and the renderer supplies the shape.
- [Mounted models](../decisions/0153-mounted-models.md) follow a body's current pose with value-driven travel, rotation and visibility. Eight vehicle wheels were verified in a live-rule drive, a native replay, a frame query, an editable preview and a scrubbed browser replay. The browser selects their parent. It has no separate editor for mount offsets.

- [Concurrent offscreen views](../decisions/0152-offscreen-lifetime.md) retain one graphics instance on Linux. A repeated renderer crash during thread exit did not recur across ten parallel runs. Devices and their validation scopes remain separate.

- [Panoramas](../decisions/0151-panorama.md) supply a moving camera and its environment lighting from one local PNG. Verified a rotated sky, an illuminated sphere, repeated cuts, packaged paths, asset usage and pinned pixels. Check the first view and cut cost when introducing a large new landscape.

- [Rigid assemblies](../decisions/0150-rigid-parts.md) support an exact `parts` count in a model recipe. The first rescue truck body and bed used 343 pieces in one model. Four rendered views matched the simpler model’s simulation. Wheel motion and the game still need a separate check on the road.

- [Instrumented play](../decisions/0149-instrumented-player.md) accepts `player-mcp --watch speed,body:2` for a feedback loop without graphics. A long keyboard handoff reproduced all 133 states and its audio. An intentionally altered reading failed import at the exact sample despite matching gameplay hashes. Visual trials remain separate.

- [Raycast on a replay](../decisions/0148-surface-queries.md#inspect-a-recorded-picture) reads a moving mount, a camera or a world point through the CLI and project MCP. At picture 574 of the original crane incident the load-to-lamp segment hit cable link 42. Excluding that link located the lamp and its source declaration. Turning off the lamp's collider produced a miss at the same pose hash.

- [Surface queries](../decisions/0148-surface-queries.md) let rules measure a slope, suspension travel or camera clearance with `world.raycast`. A typechecked four-spring test settled within 5 mm of the predicted height and matched all 181 states on restart. All seven Breakwater recordings still matched. A previous Switchback progress slot needs its original player because the rule runtime revision changed.

- [Local playback](../decisions/0147-opening.md#release-comparison) now waits for the opening shaders and prepares soft particles before the first impact. Eight paired Breakwater trials reproduced every state. The earlier windows missed 146 poses and the revised windows missed zero. Cold startup still took 4.60 s. The 60 Hz p95 remained above budget. Use `--pacing` to locate the slowest gameplay interval after graphics setup.

- [Collision trials](../decisions/0146-collision-trials.md) are available through the project CLI and MCP. A fresh replay of the failed crane drive ranked lamp 24 first out of 54 static shapes. Disabling it changed the first failing picture. Removing the deck also cleared the joint check but changed picture one and the mission result. The compact geometry export lets this check and the offline 3D replay run on yards that exceed the full preview limit. In Chromium, selecting joint 53 in the replay focused bodies 42 and 3. Stepping back to picture 574 cleared the warning and stepping forward restored it.

- [Breakwater](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/breakwater/README.md#replay-an-irregular-drive) now brakes high-energy swings and uses [noncolliding scenery](../decisions/0145-scenery-collision.md). On a failing take, removing only the lamp 24 collider reduced the largest joint error from 131 mm to 17 mm. The new yard passed 30 scheduled drives, 192 development drives and 64 previously untried drives at the original limits. The seven mission replays still matched all 6,357 states. A further 64 [full shifts](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/breakwater/README.md#carry-a-drive-through-the-deadline) passed through the 30-second deadline and one more second of motion. Varying the starting load remains open.

- [Window pacing](../decisions/0144-window-pacing.md) separates startup, repeated poses and skipped poses from simulation speed. Test with `./game demo --case clean --pacing --render balanced`. The first draw still has a visible delay. The game now holds the opening pose through it.

- [Axial capsule links](../decisions/0142-axial-links.md) passed 30 perturbed drives at twelve substeps on a copy. The relay loss changed at twelve. The new builder uses eighteen axial substeps, preserves all seven mission outcomes and passes 30 perturbed drives. The [per-case checks](../decisions/0143-motion-limits.md) report speed, spin and local anchor errors separately from the game score. A relocated Linux package matched all 6,357 states. The regression fixture runs without game assets or a renderer.

## Handover · 15 December

- [Breakwater](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/breakwater/README.md) runs 62 dynamic bodies including a jointed hoist. The Linux package matched 6,357 states. Thirty perturbed drives passed the final motion limits. [0141](../decisions/0141-breakwater.md) records runaway speeds in earlier setups. The cost of the 18-substep setup and the 18.56 ms offscreen p95 at 1080p leave frame pacing open.

- [Lighting and materials](../decisions/0140-lighting.md) now follow the level in the PBR player and films. The revised flight passes the same eight cases. Its 1080p p95 was 12.71 ms on the reference RTX 3060. The 1440p p95 missed the 16.67 ms budget at 17.39 ms.

- [Rift Courier](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/rift/README.md) starts from the empty template. The Linux package matched eight recordings and 28,352 states. A separate window test caught repeated restarts while R was held. The corrected build passed the window retest and a new 30-tick hold. The standalone WebGL comparison reproduced the same flight decisions. See [0139](../decisions/0139-rift-courier.md) for what the comparison isolates.

- Start with the [walkthrough](../../START.md) or generate [Slipstream](../../starters/deck/README.md) to try a card edit. The [project guide](../../authoring/AGENT.md) covers the CLI and agent tools. Use an up-to-date release engine for the player, command observations and audio.
- [Last Ferry](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/ferry/README.md) follows a tide change across navigation, the project map, dialogue and warning audio. [Moonwell](../../fixtures/moonwell/README.md) shows video input, [Line Twelve](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/twelve/README.md) tests dialogue changes and [Clocktower](../../starters/clocktower/README.md) exercises the wider moving load and recovery.
- On Linux, the clean archive at `17d0b78` passed 210 headless authoring and 25 rendered tests. The 24 game tests at `6e9e0fe` passed. Later changes have separate results below. See [release and film checks](#release-and-film-checks) for the benchmark timeout and separate rerun. The [hosted run](https://github.com/obsessixnv/auteur/actions/runs/49342291694) covered the starting revision. Local changes still need hosted testing on all platforms.
- Try the [new Clocktower controls](../../starters/clocktower/README.md#follow-a-new-players-route). Two earlier winning keyboard agents used the automatic walk. A subsequent agent reached the lift on foot. Test manual steering in real time. The latest full film met its mean budget, with long individual delays. Sprint foot sliding, longer co-op play, network delivery, human playtesting and matched edit trials remain open. No human acceptance is implied by a verified replay.
- [Capture a session](../../START.md#give-your-agent-a-bug-you-just-played) and open its editable copy. [Change one lean](../../starters/clocktower/README.md#change-one-lean) to test the difference between reaching an ending and preserving the consequences of a choice.
- [Try the four-key route](../../starters/clocktower/LANTERN.md#practise-one-move-with-a-recorded-partner) with a recorded partner. The new start condition requires an updated engine. Use this to test grip timing on a physical keyboard.

## Starting point

Linux release, replay checks and the Two Bells Home case set exist. The earlier hosted scale comparison lacked a macOS artifact after cancellation. Check current CI before attributing a missing artifact to a simulation change. The physics controller limits in the [Night 5 report](night-5-report.md) remain open.

## 1 · Project navigation

[Source index](../decisions/0116-source-index.md) and [walkthrough](../../START.md#follow-a-mechanic-through-the-game). Five authoring workflow tests passed on Linux, including on-disk invalidation and CLI/MCP parity. On Two Bells Home, `action:grab` lists E, Enter, the second pad and the calls in grip and freight. `value:lower_at` identifies the initial value and both rule sites. `sound:miss` links freight to audio/miss.wav. Dynamic expressions remain visible. Follow up with actual observations and per-rule attribution.

## 2 · Native observations

[Detailed journey trace](../decisions/0117-trace.md). 68 CLI unit tests passed on Linux including exact frame and hash equality with detailed observations enabled. The first concurrent run exposed a compiler folder collision. Isolating compiler work per session fixed it. Contact pairs are solver observations. They do not measure pressure or classify a handhold.

[Trace queries](../../authoring/AGENT.md#find-a-moment) passed six workflow tests including corrupt cache recovery and input edits. With the original pinned binary, the saved strict lift-00-slip changed lower_at to 680 at picture 721 and dropped the load. A fresh forgiving build stayed at 0 there and delivered. This observation used different binaries, so use the paired runs in stage 3 for controlled comparison. On the full duo route the answer sound came from dawn.timeline at pictures 515 and 540, then from decisions at 3638 and 3668. Test another timing fault and blind diagnosis separately.

## 3 · Isolated experiments

The [six-case experiment](../../START.md#replay-the-grip-experiment) ran with three workers on Linux. Only `extensions/grip/grip.ts` differed. The [comparison contract](../decisions/0118-trials.md) preserves identical input files. The strict result is on the left. The clean routes still change once. Inspect them before drawing conclusions about feel.

Engine SHA-256 `c8592634e1d6185fc2e9ecc91af51f63ca8c3d6109240a63d4c8de6979dbb2b6`. Elapsed 34.75 seconds.

| Case | First picture | Changed states | Strict | Grace | Input SHA-256 prefix |
| --- | ---: | ---: | --- | --- | --- |
| lift-00-clean | 1316 | 1 | delivered | delivered | `31f4067896c066c0` |
| lift-00-slip | 721 | 1300 | dropped | delivered | `9b0253ea21a65839` |
| lift-01-clean | 1340 | 1 | delivered | delivered | `5d0ffcc296be5c63` |
| lift-01-slip | 831 | 1190 | dropped | delivered | `4beb2087c611d228` |
| lift-19-clean | 1439 | 1 | delivered | delivered | `28d06b4657f55814` |
| lift-19-slip | 831 | 1190 | dropped | delivered | `dd1e3a6a09a0dab8` |

The isolated trials test moved a bell from decision tick 10 to 13. Both routes retained all state hashes. The first changed sound picture was 11. Changed inputs were rejected, failed current outcomes retained, and the parent source and checkpoint remained intact.

### Film and audio

On an RTX 3060 using Vulkan, `./game review strict ../grip-review --case lift-00-slip --at 875 --radius 200` produced 401 pictures per side, 675 through 1075. The first state and image differences were at 721, and the first changed stereo sample pair was 583201 at picture 729. At picture 1020 the left HUD reported dropped and the right still showed six steps. Mean offline render times were 27.2 and 28.1 ms per picture. Worst times were 3182.1 and 4122.6 ms. These are offline films and do not establish interactive performance.

`python3 -B -m unittest authoring.test_media` exercised a sample replacement on Switchback under Vulkan and verified both stereo tracks with ffprobe. The 11-picture cut had matching state and PNG hashes and first differed in sound on picture 208. The short render exceeded the 40 ms mean budget including startup.

### Manual handoff

69 CLI unit tests passed including all four input seats. On a virtual X11 display with sound disabled, take over seat 1 and then 2 at picture 718 of lift-00-slip for ten ticks. The first implementation leaked mouse coordinates into the partner's stream. After moving the switch into the engine both windows replayed with matching tick 728 hashes, `e120d67223388a96` and `3faa21b3bea6f59c`. Every raw input and hash through 718 and every later partner input matched the original. This was an unattended test of neutral live controls, not a human rescue attempt.

## 4 · Game-specific checks

The [extension guide](../extension-tools.md) covers the declarative SDK. CLI and MCP discovery, matching measurements, absent evidence, a misspelt sound, unsupported commands and extension removal passed the public command test. On a freshly generated Two Bells Home, `./game tool grip.delivery` found 1175 supported samples and 885 walking samples, zero dropped flag and miss sounds, and one finish sound. The separate native engine experiment and migration evidence are still open.

### Comparing native builds

Compared the original Linux executable (`6b61e4a4`) against the takeover build (`895f869d`) on both Switchback takes. All 3602 states, traced presentation fields and verdicts matched. Elapsed times were 0.90 / 0.93 seconds and 0.89 / 0.87 seconds during other local work. No speed claim. A negative fixture deliberately substituted the loss inputs and qualification failed while preserving the original files. This checks exact replay compatibility. Save migration and intentional physics changes still need qualification.

## 5 · Empty project

`./auteur new projects/my-original --template empty` creates a camera, empty rule and one-second no-input smoke test. No physical bodies or game assets are included. The empty-template regression passed and detected a newly authored body at the initial picture. The smoke case expects an unfinished state. Supply real outcomes as the game takes shape.

### Sunwake

[Build and play](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/sunwake/README.md). Created from an empty project using the public commands and the existing glTF writer. The five recorded routes passed the black-box workflow test. Solo and co-op scored 432. A line broke at picture 323 and reconnected at 445 on the rescue take. That take won with 421 and failed the stricter no-break tool as intended. A retry and an idle loss exercise the other outcomes. The first test incorrectly expected only three link transitions in the entire game. The two later harbors establish new links too. The regression now checks the exact level and value of all five transitions.

The duo film has 1801 pictures at 960×540 with a matching 48 kHz soundtrack. Mean offline render time on the RTX 3060 was 17.4 ms, worst 541 ms. A perfect recording wins at picture 1504. This short slice does not meet the ten-minute, acting, full character control or director review goals.

### Standalone and resume

The Sunwake Linux package matched all 11870 states across the five recordings. Run `./game verify-build ../../dist/Sunwake/linux/game --cases crossing,duo,rescue,retry --resume` from the generated project. The four continuations matched 6277 states starting at pictures 323, 326, 632 and 461 respectively. The timeout case has no checkpoint and was checked separately. Extracting the ZIP into a second directory and starting a 28-tick window on X11 with an empty executable search path and audio disabled succeeded.

`test_relocated_package` checks a Switchback victory and loss, refuses a case without a save point and detects a stale executable after changing scoring. The test originally assumed the loss route never saved. It actually reaches a checkpoint, so it now exercises that resume and uses an explicit 90-tick recording for the missing-save case.

### Testing a suspected cause

Ran `probe --baseline strict --case lift-00-slip` on the same engine as the paired runs. The search was given no action or tick. It found two one-sample releases at input 720. Restoring fire alone changed no states and still dropped the load. Restoring grab alone first changed picture 721 and delivered. No candidates were left untested within the three-tick bound. The strict clean route delivered with no candidates. The fixture and fault were known to the developer. An independent blind diagnosis exercise remains open.

## 6 · Media inspection

[Asset relationships](../decisions/0120-assets.md) resolved 525 referenced files in Two Bells Home, 42 in Sunwake and 39 in Switchback. The latter test edited a shared normal map, traced its uses across three levels, removed the texture, and rejected a nonlocal glTF input. All three source and MCP tests passed. Rigging, motion capture, retargeting and advanced editing remain open.

## 7 · Offline film review

[Film notes](../decisions/0121-film-notes.md). The 401-picture grip review opened from a file URL in Chromium. A browser check stepped to the first difference, played the saved audio, switched back, pinned picture 1020, exported a test comment and inspected the layout at 390 px. Both states verified and the dropped flags were 1 and 0. The automated media test also rejected moved coordinates, wrong frame hashes and changed sources. The browser test used local tools and a synthetic comment. No creative decision was recorded.

### Scene moves

[Source edit contract](../decisions/0122-scene-edits.md). A real Chromium session opened the Sunwake key scene, found three reefs, dragged one, undid the drag and exported a 0.25 m shift of 162.position. The CLI applied it to an experiment. Only key.world changed, the first different state was zero, and the duo route still scored 432. Undo restored the exact source bytes. The regression also exercises partial stale proposals, actor and field locks, multiline injection, invalid coordinates and unrelated comments. This covers explicit authored positions and an XZ schematic.

### Timeline changes

Opened the platform timeline in Chromium, dragged and restored a camera move, then shifted the first answer from 515 to 518. Applied that proposal to a separate project. The duo path still scored 160 with no state differences. The sound trace changed at 515 and the new cue arrived at 518. Undo restored dawn.timeline byte for byte. The regression rejects simultaneous camera cuts and injected commands. Timeline comments occupy their own lines.

### Repeat the experiment after rebuilding

With engine `895f869d`, a fresh Two Bells Home produced all six paired reports again in 37.14 seconds. Only the run times inside those reports changed. The probe again isolated grab at input 720. The film first differed at picture 721, the audio at picture 729. The Chromium review exported a note at 1020 and the CLI verified both states.

The [engine archive](../decisions/authoring-mvp.md#keeping-a-known-executable) preserved three distinct executables locally. Both original 566-file snapshots were intact and required the older build `6b61e4a4`. Selecting its archived executable reproduced the original comparison at picture 721. The new history regression covers a rebuild, replay from an archive, refused replacement of damaged bytes and a broken snapshot alongside a valid one.

### Search a timing window

[Timing trials](../../authoring/AGENT.md#find-a-timing-window) worked through both CLI and MCP. A small input test varied a two-tick hold starting at 8, 9, 10 or 11, with the other player's analog axis held at −11. Only 9 and 10 won. An initial assertion assumed every input changed a state hash. Ignored buttons have no such guarantee. The regression now checks the actual sample differences and the two state differences independently. Replaying a winning export matched its final hash. Releasing the same control restored the original loss.

### A partner rescues the load

[Relay](../../starters/relay/README.md) passed 17 recordings with the same Linux executable. The source project and its expectations remain unchanged. The two campaign scores stayed at 160. The three clean and three one-sample slip controls delivered. A six-sample gap on each of 00, 01 and 19 dropped the load. The partner rescued all three with 1175, 1219 and 1307 supported samples respectively. Wrong seat, missed deadline and never regripping each dropped the load. On route 00, a two-tick brace beginning at each tick from 719 to 746 succeeded only for 722 through 745. A real player's reaction time, the visual cue and the appeal of this mechanic still need review.

### Comparing player choices

[Two recordings](../../authoring/AGENT.md#compare-different-player-choices) on the same game, miss-00 and rescue-00. Only two samples of player two's brace input differed in the 481-picture cut. The first changed input was 738. State and audio first differed at picture 739, pixels at 740. The warning cue on both sides was at 722 and the HUD first displayed it at 723. A local Chromium test exercised both soundtracks, stepped through the input difference and exported a synthetic comment at 1020. Verifying both hashes showed one catch on the right. Two rendered tests passed, including original single-recording mode and mismatched input digest rejection.

### Interface coverage

The [interface checks](../extension-tools.md#interface-checks) detected a 16-character caption in a 14-character slot on 697 pictures of the first Moonwell win. Adjusting the margins and spacing removed it. A regression also finds a single clipped picture out of 61, identifies the button, refuses a missing button and passes after resizing. Native tests compare every earlier column and hash under all three detail modes. Tracing against the archived 6b61e4a4 and 895f869d engines still works for their supported fields. The new Linux build is 49000227.

### Compare events at different speeds

The public [event alignment](../../authoring/AGENT.md#compare-decisions-at-different-speeds) test reproduced three matching decisions with a 24-tick offset, caught two missing events despite returning only one example, and traced a rule change to the first changed resource. Invalid values, missing events and a changed baseline recording were refused. MCP discovery and the timing search also passed.

## 8 · A turn-based game

[Moonwell](../../fixtures/moonwell/README.md) started with an empty project. Its six recordings passed. Two drafts turned a six-card deck into eight cards. Keyboard, mouse, a slower route and a retry each won with 302. A failed strategy scored 210. Another grew just one flower. The keyboard and mouse agreed on all 13 decisions. The slower route had up to 576 ticks of delay and identical selected observations. Drafting a different upgrade changed decision 10. Reducing Flare from four sun to one on a copy first changed the resource at decision 11, picture 589. That strategy then lost with 207.

Every route passed the caption check. The relocated Linux package matched all 5622 states. After extracting the ZIP into a second directory, a 44-tick X11 window ran without a development toolchain on PATH and with audio off. The 1280×720 film rendered 806 frames at an average 23.9 ms, worst 845.9 ms, on the RTX 3060. This covers the small offline game and one balance change. A larger deck, a branching narrative, independent attempts and matched trials against other tools remain open.

### A game publishes a balance editor

[Panel specification](../extension-tools.md#balance-panels). Six Flare strengths and three recordings made 18 headless trials. One sun scored 207 and lost. Two through six won with scores from 300 through 304. Neither loss control changed its result or score. Chromium exported the first setting from the panel, and a separate experiment reproduced the 207. Undo restored the world bytes. The bloom cost panel exercised four settings. Tests cover stale sources, HTML escaping, locked fields, rejected options, comments, line endings, CLI and MCP parity and the actual replay hash after applying a setting. A numeric panel cannot yet draw a custom spatial overlay or test multiple changing settings together.

### 3D scene editing

[Scene edit contract](../decisions/0122-scene-edits.md). Exported Sunwake, Moonwell and Two Bells Home through the Linux native loader and opened all three offline in Chromium. Sunwake reused 15 rigid meshes across 348 bodies. The editor fit desktop and 390 px widths. Checked the authored camera, model and collision views, top view, search, horizontal drag and a 20 cm lift. Exporting a 10 cm horizontal move of reef 162 and applying it on an experiment kept the duo win at 432. Undo restored the exact source. The CLI test decodes every Switchback mesh and checks stable IDs, implicit objects, camera lens and malformed streams. Skinning, native lighting and live rule motion remain separate from this placement view.

### Inspect a recorded scene

[Spatial replay](../../authoring/AGENT.md#inspect-a-recorded-scene). The native test preserves all earlier columns and hashes and reconstructs a moved static platform from the middle of a recording. The project test compares the CLI and MCP answers with the embedded replay. Chromium stepped forward and backward in Sunwake, Moonwell and Relay. Sunwake picture 330 matched the text query for cargo 3 at (−0.9030987, 0, −0.03035925), hash `2e537a86f1bd3c56`. On Relay picture 739 the parcel touched bodies 24, 34, 124 and 134 and a bell started. These measurements do not establish grasp quality. Moonwell picture 589 showed the card change and the gold cue. Playback and backward seeking restored the same poses. The viewport shows rigid geometry and labels for cues and controls. Compare the native film for the player's actual experience.

### Answer observations

The native story test exercised a held key, a pointer answer with identical consequences, a focus move and an answer that immediately changed levels. Only three answers were recorded. The level cut retained the source line even when seeking directly to it. Earlier columns and all ten state hashes agreed. The preceding 26 project, media and game tests passed together on Linux in 164.329 seconds. Existing Linux builds of Sunwake and Moonwell matched all 11,870 and 5,622 states under the spatial build. Four Sunwake routes resumed after a save. Timeout never reaches a save point.

### Branch coverage

[Conversation queries](../../authoring/AGENT.md#check-branching-conversations). A recorded Switchback fixture covered two of four replies on the first route and all four across the set. Two replies reached the same node. An idle recording failed even at a zero percent threshold. CLI and MCP matched, a changed string invalidated the evidence, and source links reached the assigned mail value. The suggested row sequences describe the written graph. Gameplay and outcome checks still need real input recordings.

### A branching mystery

[Line Twelve](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/twelve/README.md) began with the empty template. Six routes exercised all 21 replies in 51 accepted answers, including a pointer route, a return visit and two kinds of failure. Scores were 0, 100, 250 and 300. The first pointer script clicked the wrong reply at picture 241. The new trace located the mistake. A 52-character epilogue exceeded its 49-character control. All six endings now pass the capacity check. The musical ending stops the background track and starts the chosen arrangement on the same picture. A test initially assumed the arrangement was the only cue. It now checks both in order.

The relocated package reproduced all 7,586 states and 4,000 states after resuming from the first save in each route. An X11 window reached the first question at 115 ticks from an extracted Linux ZIP with audio off and no development tools on PATH. The RTX 3060 rendered 2,081 pictures at 1280×720, mean 20.7 ms, worst 2,564.2 ms. The film and soundtrack are both 34.68 seconds. This is a short test of a branching mystery. A larger narrative, blind player review and timed comparative trials remain open.

### A changed clue with no state change

In a copy of Line Twelve, changing the log from a horn to two high bells previously produced no presentation difference in the headless comparison. Resolving both sides' strings found the first difference at picture 1,021. A native 25-picture review at 640×360 found 13 differing images starting at exactly 1,021, identical state and identical audio. A change to the Copper reply had no visible effect on the pointer route, which never visits that node.

### A dialogue editor for the director

[Workflow](../../authoring/AGENT.md#revise-dialogue-offline). The two Line Twelve exports showed 13 and 8 exercised replies. Chromium followed the ledger branch, changed a clue and a speaker shared by three questions, exported both changes, reset and searched the conversation. Widths from 320 to 1,280 px fit. Applying on an experiment correctly moved the first textual difference to the speaker at picture 80 and left game hashes unchanged. Undo restored the exact bytes. Negative tests include duplicate and stale entries, unsupported characters, conflicting undo, hidden keys, extra lines and oversized captions.

### Test combinations after coverage

[Rehearsal](../../authoring/AGENT.md#rehearse-combinations-of-replies). Varying accepted answers 9, 10 and 11 of Line Twelve gave eight verified combinations. Four scored zero, two scored 100, one scored 250 and the control scored 300. Changing only the final answer first affected selection at picture 1,870 and changed the cue from chorus to solo at 1,871. On a modified game, a new rule returned the player to the wire on the Copper choice. The tool flagged the first unexpected answer at 10 and kept the Blue control. The MCP and CLI trials agreed on the alternative final hash.

## 9 · Physical routes and recovery

[Switchyard](../../starters/switchyard/README.md) passed 11 recordings. Both campaigns scored 160 with zero bumps. The detour moved the parcel 30.8 cm sideways, with 1,176 supported and 882 walking samples. Following the prompts moved it 31.0 cm. Going straight hit the post on 74 samples and dropped the load. A smaller turn made contact on 46 samples but delivered. Disagreement and steering into the post both failed. The missed grip failed before reaching the post. The one-tick release and a partner brace both passed.

The relocated Linux build matched 8,213 states across the two campaigns plus 7,542 after resuming. The extracted ZIP reached tick 115 in X11 without development tools on PATH and with audio off. On an RTX 3060, pictures 700–1,180 averaged 30.1 ms straight and 33.2 ms steering against a 40 ms mean budget. The worst frame took 4,176.8 ms. Chromium loaded the 390-object replay at picture 910, stepped forward and back to identical poses and switched between the camera and collision views. Player review, load times and boot movement remain open.

### Measuring actual movement

The [motion query](../../authoring/AGENT.md#measure-a-path) checks what the solver produced. In a recovery prototype, a brace, an immediate forward step after reversing, one gathering step and two waiting steps all delivered. Across pictures 745–1,030 the largest backward movements were 0, 2.11, 14.24 and 16.39 cm. The third option moved back from picture 833 to 901 and retained the shorter recovery. All four had 286 samples with zero parcel contact on the post. A successful outcome and a reversed footprint alone missed the difference.

### Recording compatibility at a save

[Checkpoint rehearsal](../../authoring/AGENT.md#check-saves-after-an-edit). Switchback accepted the unchanged stamp at picture 248 and reproduced all 1,553 remaining samples including the checkpoint. Increasing the mail award changed the final score from 400 to 415. Every state through 248 still matched, yet the original save was rejected by the new revision. Replaying the same approach earned a working new save. Doubling the bell award instead changed the carried count from one to two, so the tool withheld the new-save test. A changed input at 49 and an invalid anchor both failed. The existing player save stayed byte-identical.

### A reason to step back

[Counterstep](../../starters/switchyard/README.md#counterstep) passed all 24 cases, including both players as helpers, the exact deadline, a press one tick late, a second slip, missing regrip and cancelling a booked rescue by releasing both grips. On a turn at 740, bracing left 78 contact samples from pictures 858 to 937 and the load dropped. Stepping back moved the parcel back 14.47 cm from pictures 834 to 902, with zero contacts and a delivery. Starting the turn at 828 failed both ways. Both original campaigns still scored 160.

The two 960×540 films covered pictures 623–943. Only inputs 738 and 739 differed. The first state and image differences were at 739, the first audio difference at 776. The RTX 3060 averaged 55.6 and 60.7 ms under concurrent test load. Both exceeded the 40 ms mean budget. The worst frame took 6,318.3 ms. Measure in isolation as well. No player verdict is recorded.

### An opening changes length

[Retiming](../../authoring/AGENT.md#retime-an-existing-take) was tested by holding Counterstep's opening 90 ticks longer. The exit moved from 660 to 750. The old controls never completed the yard. The proposed 3,910-tick recording completed all three exits, scored 160 and matched the original final hash. A small fixture repeated a held input across a later transition and an earlier one, preserved a second player's press and refused to discard a change. The project MCP and CLI responses matched.

### Test a camera revision

[Camera check](../../authoring/AGENT.md#check-the-camera). A Clocktower test changed only the freight camera angle. In pictures 80–320 the old view put post 8181 between the camera and the center of the dial in 23 of 241 observations, pictures 227–249. The revised shot had zero blocked or offscreen samples. A native comparison confirmed the occlusion at 238. All 91 rendered pictures differed and every state hash matched. The stereo output changed from the first audio sample. Both 960×540 films exceeded the 40 ms mean budget at 80.2 and 85.1 ms with startup included.

A separate fixture moved a static blocker and then the target. CLI and MCP agreed on four blocked, three clear and four offscreen pictures. A center ray can miss a partially hidden object. Keep inspecting the film.

### Motion and positional audio

[Emitter checks](../../authoring/AGENT.md#locate-spatial-sounds) passed via CLI and MCP for a moving courier. A changed origin exceeded 900 mm. A missing cue and one without a position failed. In Clocktower, all 21 ticks and 21 tocks were within 1 mm of the swinging dial on their decision ticks. Maximum distance was 0.692 mm at decision 1,220, scheduled for PCM frame 976,800. The default budget allows rounding on three axes.

### A retry in the same level

[Visit checks](../extension-tools.md#check-one-attempt) separated pictures 0–12 from 13–60 in a same-level restart. The first attempt failed, the second succeeded at picture 19, and selecting the last gave the same evidence as selecting the second. A third visit had zero samples and failed. Missing stage names, boolean and nonpositive visit numbers were refused.

### A diagnostic trial with a second coding agent

A Clocktower prototype won solo despite a failed lift. The drop appeared at 1,829. Post contact began at 1,856 and lasted 213 pictures through 2,068. The game counted 212 because it observes contact one decision later and retries at 2,069. The second lift delivered with zero contact. The [visit query](../../authoring/AGENT.md#separate-retries) can return this sequence directly.

Three fresh Claude Code sessions received the same question about the post and the same project over read-only MCP. The initial session reconstructed the sequence correctly in 55.1 seconds and reported difficulty finding the visit boundaries. A first summary with only ranges and contacts led a new session to attribute the failure to contact, with caveats. Including binary transitions and exact exit pictures let the third session identify the earlier drop in 9.9 seconds. Only the last two had the visits tool. Each used a single lookup. This is one debugging example with different sessions and tool sets. It establishes neither a performance ratio nor general reliability. No source was changed by those clients.

### Clocktower

[Play and inspect the replacement](../../starters/clocktower/README.md). Linux release `e88f397d61ea`, source `b3ae6314316f`. All 30 cases met their expectations. Seven lift times from 90 ticks early through 90 late delivered without contact. Solo and duo scored 160 with zero bumps. The first solo lift still dropped as intended. A scrape with 42 contact samples delivered. Steering the wrong way dropped the case after 873 contact samples. Both recovery strategies failed on a sufficiently late turn. The dial center was clear for 241 pictures. After the lowering change, the freight test produced 14 ticks and 13 tocks, all within 1 mm of the dial.

At picture 1,498, direct resume rejected the Counterstep save. First state difference at 660. Playing through on the same inputs preserved all four carried values. An independently earned checkpoint on each revision reproduced all 2,323 remaining states. The packaged Linux game reproduced 8,213 hashes across two campaigns and launched for 115 ticks from the extracted archive. Human timing and comfort remain open.

Repeating the earlier Counterstep comparison reproduced all 642 PNGs and both WAVs byte for byte. The two 321-picture captures averaged 56.7 and 42.1 ms including startup with other work running. Both missed the 40 ms target.

### Maps from project extensions

[Overlay guide](../extension-tools.md#draw-recorded-values-on-a-map). Changing Switchback's reward and cue at the first bell changed both observations at picture 208. The stamp switched from waiting to ready at 248. Both runs still won. CLI and MCP returned the same evidence. Invalid body, state, link, field, picture and input changes were rejected. A browser test switched between saved and current recordings, jumped to the changed sound, advanced and reversed by event and checked widths down to 320 px. Coordinates come from the current stage file.

Map follow-up. A campaign that revisits one stage exposed a gap in event navigation. Leaving the stage first at 4 in one version and at 8 in the other, then returning at 10, now yields markers 0, 4, 8 and 10. The comparison rejects an unequal recording duration and a source edit between the two runs. Three new cases and the original map test passed together. Browser checks switched revisions at both departures and stepped to the return and back.

### Can another agent find the broken forecast?

Three fresh Claude Code sessions saw the same early-tide project over read-only project MCP. Each received the same question about a losing recording, with a ten-call limit. In the first session the agent found the first affected picture but missed the name of the resident and the advice. A second session had additional tools including alignment and found Ada, but mistakenly put both flood times at the same pictures as before. Both sessions missed the opening line. Some requested operations were unavailable, including alignment in the first session and the parameter sweep in the second.

The third run kept the second session’s permissions. It could also discover the named map directly and read both histories. It identified the harbour master's bad advice at 18, Ada at 223, the flats at 335 versus 559 and the late gong at 447. It also found the winning five and six crossing alternatives. Its repair still focused on moving the sound source, and it conflated departure with the later loss report. These exploratory trials do not isolate the effect of any single change. Keep the actual game checks alongside the interpretation.

### Last Ferry

[Generate the game and repeat the edit](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/ferry/README.md). Linux release `e88f397d61ea`. Original evening `7822d4702ab2`, two crossings earlier `cc56b6d5f187`, revised forecast `5be2526ab6cd`. The two-worker runs passed eight cases each for the original evening (6.73 seconds) and revised forecast (7.68 seconds). The first detour test stopped after two rejected moves with crossings remaining. It now completes the last two turns. A native interface check also found the last letter of SPACE PIER missing on 120 pictures of the west route. A wider button fixed it.

Running the same east inputs across the initial tide change stranded Ada at 223, closed the flats at 335 and the quay at 447. The old warning still fired once but came from the submerged bridge. The forecast correction changed dialogue at 18 and sound and warning state at 223. The win on the earlier schedule became a loss with three aboard. The five-crossing route still wins with 425 points and the steps route wins with 400 using either keyboard or pointer. Both map comparisons passed local browser checks. Human preference remains open.

The extracted Linux game started without development tools and ran 115 ticks. Five packaged routes reproduced 5,009 state hashes and 3,894 resumed states. A 1280×720 west-route film has 845 pictures and matching 14.083 second audio. The mean was 202.0 ms including startup while other jobs were active on the same PC. This exceeds the 40 ms capture budget and does not measure live frame rate.

### Source from an observation

The [symbol query](../../authoring/AGENT.md#find-code-and-content) returned the condition at line 97 and the gong at line 98 of the early-tide extension. Tests covered complete functions and rules, reading a page boundary, edited and saved revisions, unindexed requests, and CLI and MCP agreement. A fourth fresh session with this query available correctly reconstructed Ada's fate, but still suggested moving the gong. Access to the tool alone did not establish that the agent used it.

A trace of the early gong now includes the literal `turn===3` guard beside the play call. The trace query regression passed. The fifth blind session still recommended moving the source. It had multiple possible tools and the transcript does not establish whether it saw this context. This is a reason to test attribution and a proposed repair independently.

### Film capture

[Bounded writer](../decisions/0124-film-writer.md). On the RTX 3060, four Clocktower captures at 1280×720 matched all 321 PNGs, stereo track, movie, trace and hashes. The synchronous captures averaged 50.2 and 52.5 ms. The queued captures averaged 40.1 and 45.0 ms. Both missed 40 ms. The test alternated modes between launches while other work ran. In a separate warm experiment with four 32-picture blocks per mode on a fixed shot, the average wall times including drains were 36.918 and 20.721 ms. That excludes the shared 4.57 second startup. All 257 pictures in that run matched. Ten render integration tests passed including nonconsecutive ticks and a failed final write. These measurements used a locally linked release build on the SSD.

### Rule attribution

[Rule requests](../../authoring/AGENT.md#identify-the-rule-that-acted). A test with three rules calling a common helper returned the two actual issuers at picture 10 in order. CLI and MCP agreed. A transition at 508 correctly attributed the delivery to Pines tick 507 even though Gorge had replaced it in the displayed picture. A failed transaction emitted no observations. All 11 script unit tests passed on the experimental release. Four integration cases initially could not discover the pinned TypeScript compiler from the SSD. After setting ENG_TSC to the installed compiler, all 27 rule, two package, four math and one benchmark tests passed. No version changed.

A separate fresh Claude Code session received a repair brief that explicitly pointed to the source, map and request queries. It proposed two exact replacements in 25.9 seconds. We checked them and applied them to a disposable copy. The `ferry` rule issued the early prototype's gong as command 36 for picture 447 at Y = −1,000 mm. With the proposal it played at 223 at Y = 530 mm. Respectively 448 and 224 states matched ordinary replay. The dialogue changed at 18. Rescue, warning and shortcut checks passed. All eight outcomes and scores were unchanged. The east recording still failed its original win expectation. That expectation remained visible in the experiment. The agent's explanation also misstated the earlier status of Ada and questioned a correct validation check. Neither mistake appeared in its patch. This is a guided repair example, separate from the blind diagnosis trials.

### Source rehearsal

[Repeat the forecast test](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/ferry/README.md#test-a-proposed-repair). On the same experimental binary, the two-literal repair produced three repaired extension checks, seven passing cases and one persistent failure on east. The first changed dialogue and sound observations were 18 and 223 on all eight recordings. The CLI exported a separate project with the original failing expectation intact. CLI and MCP matched on a test that deliberately broke one assertion, repaired another and left a third broken. Invalid compilation prevented export. Tests also rejected overlapping edits, stale proposals, paths outside the allowed files and MCP output requests.

A fresh Claude Code session with the rehearsal tool and no shell proposed the correct tide-relative warning and reported all three checks repaired in 64 seconds. It returned the unchanged east failure and explicitly left the misleading opening intact because it could not find the displayed sentence. Rehearsal can only test the assertions it is given. The three project checks measured the warning, rescue and shortcut. They had no test for the meaning of the advice.

Native comparison of release `e88f397d61ea` and experiment `0ed0d8f501ac` passed 24 cases. All 33,699 states matched, with equal outcomes, scores and recorded presentation fields. Last Ferry, Moonwell and Line Twelve ran their entire sets. Clocktower ran near-catch, near-counter, duo and solo. These checks cover gameplay traces and exclude pixel equality.

The combined experimental release run completed all 45 then-current project, media, map, Sunwake, Moonwell, Line Twelve and Last Ferry tests under Xvfb in 578.142 seconds. The rehearsal tests ran separately.

### Finding spoken lines

Seven targeted dialogue, map, index and forecast tests passed. Searching for “east FIRST. Ada” returned the opening message. The map linked picture 18 to `text:bay:warning` in bay.strings at line 2. A separate conversation linked the correct speaker, message and two replies after an answer.

Repeating the previous repair brief in a fresh session produced both literal edits. The tool log recorded two rehearsals. The second followed a failed phrase search, the homes map and a source query. The session took 120.85 seconds and used 18 tool calls, exceeding the requested 14. It cannot count as a within-budget success. The source of a displayed sentence was now accessible from the map, but the transcript does not identify which information prompted the model's decision.

### Gesture input

[Offline example](../decisions/0125-gestures.md). The synthetic sequence has 39 poses. Five left wrist, two knee and six right wrist raises gave 13 decisions. All 805 input ticks matched the native trace. Orchid won with 302 points and final hash `beff8e010d3fd18c`, identical to the conventional run. Changing the tenth gesture produced two blooms and a loss. All four importer tests passed, including repeated export, thresholds, missing samples, same-tick frames and independent players. Chromium also exercised a low-confidence interval, simultaneous presses and the six-tick timeout on a separate fixture at widths between 320 and 1,280 pixels. No real camera input was tested.

### Loading Clocktower

A one-tick campaign probe found eight world opens across four world files. The manifest discarded each world after collecting the package inventory and then decoded it again. It now retains the validated import. Five package tests passed, including relocation, parallel worlds and refusal of missing assets and links. On two cold process launches with the same recorded inputs, CPU time including compiler and startup was 10.175 and 10.384 seconds before, 5.831 and 6.640 seconds after. State hashes matched. Peak RSS stayed above 650 MiB. Local release experiments used identical dependencies.

### Slipstream

[Drive and change a card](../../starters/deck/README.md). Two tests covered eight races and the Nitro edit. The preview changed at 326 before racing values diverged at 645. Aligned play detected the same decisions with up to 513 ticks of timing difference. The audit covered 52 referenced files without an issue. The game used the experimental Linux release `0ed0d8f501ac`. Eight relocated game recordings matched all 7,518 states and 5,169 states after resume. The extracted build launched for 115 ticks without development tools. A 1280×720 capture of photo won 101 and averaged 25.5 ms over 981 pictures on the RTX 3060. The worst picture including startup took 1,935.3 ms. Director review is open.

### Shared pixels

[Texture lifetimes](../decisions/0126-shared-textures.md). Two one-tick Clocktower launches after sharing decodes took 2.842 and 2.891 CPU seconds, including startup. Peak RSS was 200.3 and 200.0 MiB, down from 662.4 and 662.2 MiB on the original. All hashes matched. For pictures 130–154 of solo at 960×540, peak process RSS dropped from 1,366–1,367 MiB to 900 MiB after sharing decoded pixels and 616–623 MiB after sharing uploads as well. This measures process memory. GPU memory was not measured. All five runs reproduced the same 25 PNG files, WAV, MP4 and hashes. The short capture cannot establish sustained frame rate. Five packaging, 15 texture and 65 renderer unit tests passed on local experiments. The first renderer run lacked the Sundae fixture in its isolated copy. Restoring that fixture resolved all three failures.

### Two minutes across the campaign

The initial writer experiment `0ed0d8f501ac` filmed a Clocktower performance with the full opening, three failed lifts, recovery and the bell duet. A separate headless run matched all 7,200 states and the 160-point win. Video and audio lasted 120 seconds each. At 960×540 on the RTX 3060, native capture reported 51.0 ms mean and 10,486.2 ms worst. End-to-end time with startup and FFmpeg was 460.221 seconds at low process priority under concurrent work. The sample missed the 40 ms budget. This is a scripted recording. Real play duration remains unmeasured.

### Playing from pictures

[Participant protocol](../decisions/0127-playtest.md). The native player and ordinary runner matched 981 states on Slipstream and 957 on Last Ferry. Four sampled native pictures matched ordinary films exactly. A two-button fixture exercised clicks at opposite corners, retained hover, checkpoint crossing, command rejection and independent replay through all 609 states. Six Python tests passed across player, author and extension tools, including refusal of corrupted evidence, stale source, pre-existing destinations and abandoned attempts.

A fresh Claude Code session received only the red car objective and the picture, wait, click and finish interface. It won by eight with Ice in 35.8 seconds and 11 observations, although its account counted nine. All 721 states replayed. It mistook a card cycling out for a possible heat lockout. In an isolated copy we clarified heat, card rotation and the pit upgrade. Nine recordings, including this visitor, retained outcomes and scores. A fresh participant with the same objective understood the heat penalty and permanent upgrade and again won by eight in 29 seconds. Card order and the direction of the lead were still confusing. These two sessions do not measure a preference or a win rate.

A separate fresh session saw Last Ferry's advice and rescued all four neighbours in five crossings. It stopped at picture 720 with the visible all-aboard message before the score was recorded. Import verified the 721 original states and continued for 120 ticks with no further input changes. The engine reported a win at 754 for 425 points. Keep the end of observed play separate from this continuation.

The full Cargo release `ea256cf140fd`, prior to adding the native player, matched the reference across 32 cases and 41,217 states in five games. This adds all eight Slipstream races to the previous 24-case comparison.

The exported participant review shows the exact delivered pictures in sequence and marks the next requested click. On three local recordings Chromium checked every step and the final marker, end controls and click toggle at widths from 320 to 1,380 pixels. All three native transport tests passed after adding the page.

The [optional performance take](../../starters/clocktower/README.md#record-a-two-minute-performance) now regenerates the same input bytes from Counterstep and the inherited solo recording. The Cargo release with shared textures reproduced the three retries at 2,718, 3,797 and 4,877, delivery at 6,423, win at 6,950 and final state `c4abb14127862f0e` at 7,199.

### Listening to a replay

[Soundcheck](../decisions/0128-soundcheck.md) uses the campaign film mixer without rendering. On Last Ferry's east input, muting the gong over pictures 165–524 first changed absolute stereo frame 357,602 in the late-warning draft and 178,402 in the revision. That puts the revised cue at picture 223, 112 pictures before the tide. The draft's cue arrived at 447, 112 pictures after the tide. This shows a timing change. The director still needs to judge clarity.

On Slipstream's photo input, removing turbo changed no PCM over 285–367. It changed 47,963 stereo frames over 623–975 starting at picture 645. The full WAV was identical to the earlier film's track. Chromium ran both Last Ferry comparisons and the Slipstream comparison offline, switched mixes without resetting the playhead and fit widths from 320 to 1,280 pixels. A native mixer test and six focused authoring tests passed on Linux with the experimental engine. The authoring checks include exact WAV comparisons to both versions of a film after an audio-only edit.

### Playing by keyboard

[Participant keys](../decisions/0127-playtest.md#optional-shared-keyboard). Two fresh Claude players tried private Slipstream HUD revisions using just the game pictures and keyboard tools. With only continuous holds, the first won by two after 16 observations. It described three consecutive key choices as ignored. The input log shows each adjacent hold extended the same press. With taps available, the next player won by eight with ten taps and one initial observation, including two consecutive D choices. It understood the heat limit, bend bonus and pit upgrade but could not explain the draw order. Copy changed between trials. These are exploratory observations, not a controlled comparison.

Independent replay verified 576 and 1,321 states. Chromium checked every step of both reviews at widths from 320 to 1,380 pixels. All four Linux player integration tests passed, including repeated taps, simultaneous keys assigned to two players, shared key conflicts and release while keeping the pointer stationary.

### Marking a video by hand

The [annotation page](../decisions/0125-gestures.md#local-video-annotation) accepts a local clip and exports timed joints for the same gesture importer. All five gesture tests passed. Chromium tests covered portrait and landscape video, undo, missing observations, export, seek and editing at widths from 320 to 1,280 pixels.

For an end-to-end calibration, a 12-second 640×360 synthetic WebM displayed two colored markers per observation from the Moonwell fixture. A browser test sought the 39 known times, read marker centers from decoded pixels, clicked those locations and downloaded the result. The 78 placements reproduced exactly the expected input bytes. The engine verified all 805 input ticks, all 13 decisions and the 302-point win at final hash `beff8e010d3fd18c`. This checks video coordinates, time conversion and replay. It does not measure pose detection or performance on people.

### Rehearsal cost

A [shared replay](../decisions/0118-trials.md#reusing-a-private-replay) cut the number of native simulations from eight to four on the Slipstream photo and boil cases with three project checks. On one worker the median fell from 23.232 to 7.274 seconds across three interleaved runs per version under varying load. The six reports were identical byte for byte, including both intentional regressions. Three Last Ferry routes with three checks took six native runs instead of twelve and preserved the report. Nine focused tests passed, including checks outside the selected cases and a failed detailed trace. These timings describe two local examples. The matched edit study remains open.

### Slipstream after four keyboard playtests

The first two keyboard sessions exposed the hold behavior and a confusing refill order. On the third HUD, the phrase “replaces your pick” led a new player to think the computer overrode the selected card. The fourth HUD asks the driver to play one card and names the next draw. A persistent NEW badge marks its slot. Card buttons show the actual heat change or a stall, and the pit screen shows the base Nitro rating separately from the current forecast.

The third player won by one and the fourth by eight. Each verified 1,321 states. The fourth understood the score difference, heat and permanent pit upgrade. Draw order, Blue's timing and the Nitro stall still took interpretation. This is a draft for human review.

The two deck tests passed on the revised source. The eight packaged races reproduced all 7,518 states and 5,169 states after checkpoint resumes. The extracted Linux ZIP ran for 115 ticks without development tools. The one-point change to Nitro still broke four routes and the photo-finish project check.

### From six marker colors to 13 decisions

The [optional marker scan](../decisions/0125-gestures.md#optional-color-markers) sampled a synthetic 12-second Moonwell video in Chromium. Six color picks yielded 156 joint points over 78 of the 360 sample times. The 805 input ticks matched the handwritten fixture's controls byte for byte, including all 13 presses. The verified replay won with 302 points. Five gesture tests passed.

The conflict clip exposed three ambiguous left wrist samples. A matching distractor at 1,000 ms was accepted when the original disappeared. Cancellation, preserving a previously annotated tick, undo and manual correction passed. These are calibration results. Live motion, changing light, camera timing, occlusion handling and skeleton fitting remain open.

### Full film comparison

On the RTX 3060, release `1349bbc7e803` replayed the two-minute Clocktower performance to the same final state. A byte comparison against the earlier writer build covered all 7,200 PNGs at 960×540, the WAV and the final MP4. All 7,202 files matched. Under concurrent CPU work the engine reported a 43.9 ms mean and a 2,381.1 ms worst picture. Including FFmpeg, the run took 425.426 seconds. The 40 ms mean budget remains open. This comparison checks the output of the shared-texture implementation. Load varied too much to attribute the timing difference to that change.

### Sprint restart investigation

Keep the existing controller. On the [Summit sprint](../../scenes/body/summit/sprint/rules/run.ts), a private variant bounded the new walk gain below by the previous gain minus `2/period`. It improved the official 94633 restart stance from 50.452 to 37.568 mm and stayed upright through tick 690. A later stance still moved 54.649 mm. It passed 112 of the 161 archived starts against 109 previously, introducing a fall at 81249 and a skid at 82043. For 20 fresh starts with seeds 98720–98739 it passed 12 against 11 previously. Eight still skidded. Independent verification on selected and fresh runs covered 25,193 replay states per controller. No tolerance, recording or production motion rule changed.

### Continuing a playtest

The five participant tests passed with the revised importer. A two-person hold preserved both players' inputs on the next tick in a new project with no pre-existing takes/ folder. Adding a post-finish release and updating the input digest was rejected. A separate ten-tick recording matched all five delivered PNGs against the replay film.

### Overlapping readbacks

The [two-slot renderer](../decisions/0124-film-writer.md#overlap-the-two-required-readbacks) preserved both mandatory draws. The first experiment produced identical PNGs, WAV, MP4, 7,200 hashes and 185 events across Clocktower. Mean picture time fell inside the 40 ms budget at 33.8 ms. The worst was still 11,151.5 ms. Total process time was 341.61 seconds on the RTX 3060 under varying load.

The subsequent version returns mapping errors to the caller. Paired comparisons matched 880 pictures. Median paired reductions were 15.41% on freight at 960×540, 13.25% on platform at 959×539 and 17.71% on yard at 1280×720. The yard mean was 40.757 ms. Local tests passed for all 65 renderer units, ten rendering integrations and the sky test. An isolated GPU fault probe cancelled the first, second or both mappings, interrupted polling and exercised single-slot errors. Each of six retries matched all 283,812 expected picture bytes.

### A new player's route becomes a regression test

A separate Claude session received only the Sunwake objective and the keyboard player tools. It first tried the second seat's arrow key, switched to D, then steered the tugs through all three harbors. It saw 19 pictures. Independent replay reproduced 1,516 states. The verified [newcomer input](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/sunwake/newcomer.log) now ships with the Sunwake generator. The only addition is the duration and expectation comment used by that generator.

A fresh project reached the three checkpoints at pictures 407, 817 and 1,247, won at 1,485 with 432 points and finished with hash `db54c16b85b438c2`. The Sunwake suite passed with all six routes. No steering or movement rules changed.

### Seeing selected pictures

The [screens tool](../../authoring/AGENT.md#see-selected-replay-pictures) verified all 7,200 states on the two-minute Clocktower take. Pictures 0, 659, 660, 4,877, 6,423 and 7,199 matched the earlier full film's PNGs byte for byte. Including the first reference trace, this took 74.717 seconds under load. It also returned five Slipstream and four Last Ferry pictures.

Ten native pictures matched two film segments including a camera cut. The participant test reproduced all five delivered PNGs and verified 609 states. Invalid selections were rejected. Four picture and media tests passed. A concurrent edit of the CLI interrupted an earlier combined Python run during the deck suite. Both deck tests, all three soundcheck tests and the MCP catalog test subsequently passed together.

### Repeated source questions

On Last Ferry, the [parser memo](../decisions/0116-source-index.md#reusing-a-parser-result) preserved all 96 answers across eight alternating rounds per version. The median wall time for find, source and dependencies together fell from 1,083 to 222 ms, including two cold starts per version. In a separate two-session sample, four rounds used 70% less CPU. Six traces with source references used 28% less CPU. Wall time for traces was inconclusive under load. A separate CLI process still pays the startup cost.

Five focused tests passed. Additional live MCP probes changed a rule, extension, declaration, world, index script, input and engine wrapper while preserving length and timestamp. Queries picked up each change, and a damaged trace was rebuilt.

### Marker exports in a real browser

The [optional browser test](../../fixtures/moonwell/README.md#test-the-browser-workflow) passed with Linux Chromium headless. Both 39 manual samples and 78 clean scan samples reproduced the reference input digest and the win at 302 points. The conflict test omitted the wrist in three ambiguous and four hidden samples. The shoulder remained visible. A manual correction at 900 ms survived export. A lone distractor fooled the detector at 1,000 ms. Other operating systems remain untested.

### Did either carrier release the clock?

The [input timing report](../decisions/0117-trace.md#the-decision-after-a-picture) grew out of a fresh diagnosis on a 3,091-state recording. The initial reviewer mistook a left turn at picture 2,490 for a failure to follow the request to go right. Both players turned at input tick 2,490, first visible at picture 2,491, and kept their grips from tick 1,590. A second fresh reviewer with the same brief found the turn and both uninterrupted holds. It still missed the precise physical trigger and could not locate the prompt text. These two observations motivate further work. They do not measure a general accuracy improvement.

Five CLI and MCP tests passed. Additional checks verified axis changes, same-tick cancellation and continuity across a checkpoint. Six native pictures agreed with the trace. Both keyboard and pointer participant servers refused project queries.

### Following ambiguity in a scan

The conflict clip's first three ambiguous samples led the reviewer past a false positive at 1,000 ms. The [review list](../decisions/0125-gestures.md#checking-a-scan) now includes that immediate next match. Opening the point preserved the export. Delete removed it and undo restored it.

During verification one clean scan changed the input digest. Instrumenting the decoder showed a request for 133 ms still displaying 100 ms when seeked fired. Four further stale observations across two pairs of scans also caught up on the next browser frame. After waiting for a rendering opportunity, three consecutive complete browser tests reproduced all 805 input ticks and the 302-point win. The five gesture tests passed on Linux.

### From the player's words to code

On the older Clocktower playtest revision, searching for “GO RIGHT” now returns routeHint at extensions/bypass/bypass.ts line 39. “BELL DROPPED” returns freight at rules/freight.ts line 95. Both previously returned no matches. [Literal search](../decisions/0116-source-index.md#find-a-prompt-by-its-words) passed five workflow tests including a comment, two template fragments, a top-level constant, source changes and the existing dependency graph.

### Clocktower across six keyboard sessions

The [optional prompts](../../starters/clocktower/README.md#follow-a-new-players-route) followed repeated fresh Claude sessions with the keyboard and pictures alone. One released both grips before walking. Another held both grips and walked past the dock. A third reached the bells and repeated two valid strikes while RING remained visible. A fourth cancelled both automatic walks and fell three times in the yard. These games used different drafts, move durations and observation budgets.

On the revised yard and lift, a fifth player completed the game with 156/160 in 57 observations. After the new tower cues, a sixth recovered from overshooting the dock, missed one call and finished with 159/160 in 63 observations. The latter won at picture 4,786 and replayed all 4,966 states. Both used the automatic walk after difficulty steering. Neither score measures real-time human play.

The [original failed input](../../starters/clocktower/visitor.log) held both grips from 1,590. At picture 2,715 the crew reached the forward target, two steps left of center. At 2,803 they were centered but two steps past the dock. Body 112 fell below the 0.64 m upright threshold at 2,931. The dropped flag followed at 2,932. Releasing forward at 2,730, right at 2,820 and both grips at 2,860 delivered at 3,146. In the 325-picture comparison the first state, picture and sound differences all occurred at 2,759.

The generated game passed all 34 recordings, the inherited camera, post, sound and recovery checks, and 14 native cue assertions. The [newcomer's take](../../starters/clocktower/newcomer.log) reproduced the 156-point win after the tower prompt edit. The Linux package launched on an isolated X11 display with sound disabled and no development tools on PATH. All six relocated campaign recordings reproduced 26,006 states and 22,695 after resuming from their first transition. The other 28 checks start inside a stage and run against the source project. The only source change for packaging corrected the PLAY.md cue from RING to GO.

### Release and film checks

Linux release `c5675ef1a2d2` replayed the two-minute Clocktower performance on an RTX 3060 using Vulkan. All 7,200 PNGs at 960×540, the WAV and the MP4 matched the previous release byte for byte. The mean met the 40 ms budget at 29.8 ms. The worst was 1,826.6 ms and the full process took 314.317 seconds. The sixth visitor's 82.767-second film matched all 63 of its observed pictures and finished at the recorded hash `16bd5f059c7b7a0e`. Its mean was 35.4 ms and worst was 6,311.7 ms. Both are offline measurements.

In the complete release workspace suite including ignored tests, 499 passed and the script runtime benchmark failed. The math rule exceeded the 250 ms budget at 250.074 ms. The identical test executable passed on its own with the original budget. These were concurrent workloads. No threshold changed. The subsequent release `fc1c02ee7d93` includes sparse pictures. All nine targeted audio, film and player integrations passed. The Python suite at `55a7bef` passed 68 tests on a frozen checkout with Linux engine `9311eb336fcf`.

### What project tools added to two repairs

In [two seeded trials](repair-pilots.md), fresh Claude sessions could propose the small fixes from the provided source. Even with project tools available, both sessions answered without calling them. A separate project investigation located the missing train at picture 882. An ambiguous sound summary led the other reviewer to report 165 sounds. After the summary included the changed cues, a fresh investigation located the rev and wind swap at pictures 165 and 245. All ten sound and rehearsal tests passed. The two examples give no speed estimate for real game development.

### Catch a stationary train with a project check

The [extension guide](../extension-tools.md#check-movement-during-one-visit) now includes two spatial samples per movement check. Line Twelve’s generated `dispatch.arrival` check passed for the stairs route at +15 units and rejected the empty platform at zero. In a separate replay of the seeded fault the stairs route also measured zero despite the unchanged 100-point result. Slipstream’s car moved +19.102041 along X in its second visit. The body, visit, spatial window and extension workflow tests passed. The Line Twelve ending test passed separately on Linux release `d0120c316a91`.

### Hand over the same decision to another player

A fresh Claude session used the [picture-only player](../decisions/0127-playtest.md#take-control-at-a-recorded-picture) on Clocktower with hints. Replay visitor through picture 2,490 and ask the participant to deliver the clock and get as far as possible. The player saw 33 pictures. It released forward at 2,730, right at 2,820 and both grips at 2,880. It reached the tower and won with 158 points. The engine independently reproduced all 3,889 states. One session used the earlier six-session project, with no change to steering. The approach was supplied, so this measures recovery from that decision only.

The native checkpoint and pointer handoff test passed on `d0120c316a91`. The two-seat keyboard test also reproduced the original prefix, retained both grips, rejected a falsely extended prefix and imported a named world result. In Chromium the handoff page and the manual yard page showed the requested keys at every step and fit widths from 320 to 1,380 pixels. A separate low-priority launch timed out under CPU load during the approach. The launcher now budgets a full replay for that part.

### Catch a late racing cue

In the [Slipstream repair exercise](repair-pilots.md) a sound moved one card later while the result stayed green. The [event timing check](../extension-tools.md#match-an-event-to-a-value-increase) now catches the missing wind at pictures 325 on photo and 154 on rush. Every pass chime matched. The retry recording has four overtakes, including one before the restart. The first test expected three. Inspection confirmed the earlier pass and the corrected native test passed. The extension workflow test also passed. Nine separate probes covered a missing trigger, same-level resets, visit filters and an actual miss. A private route with no Tow bonus failed as intended.

### Take either seat alongside a recording

The [participant server](../decisions/0127-playtest.md#replay-one-partner) now shares the window's seat selection. The release integration test on Linux engine `ea32baf92c57` preserved seat one's pointer click while seat two used the keyboard. It rejected a direct click from the second seat. Both public handoff tests passed, including swapping the claimed seat on an otherwise valid recording. The importer caught the changed partner in both directions. The original observation and every partner input survived in the valid imports. Recorded partners cannot react to a changed route.

### A manual approach to the lift

The seventh fresh Claude session was explicitly asked to walk manually. Earlier players could use automatic steering. With the new [yard prompt](../decisions/0123-coop-steering.md#forecast-the-end-of-a-manual-step), the player reached the lift in 15 observations. Across 940 yard pictures there was no skip, guidance, reset or clipped caption. The player crossed the flags at 1,134 and reached freight at 1,600. The final prompt implementation matched all 1,626 player state hashes and every interface trace field. The package reproduced that recording after relocation and matched 966 states from the save at 660. The standalone launch reached tick 28 on Xvfb with no development tools on PATH. The tower cue test passed separately. This trial establishes one successful manual route in paused play.

### What the player could see between two requests

The eighth participant scored 158 and could explain one early strike. The [observation trace](../../authoring/AGENT.md#find-a-message-the-player-missed) located two deductions. The game judged silence at 3,223 during a wait from 3,060 to 3,240. The next press arrived two ticks early. The second deduction occurred at 3,313 during a wait from 3,301 to 3,331. Neither judgment picture was shown. The reimport reproduced all 3,889 states. Six selected renders included the four surrounding observations and both judgments. The four shown PNGs matched the archived pictures byte for byte. The automated test covered a changed input, a corrupted observation list, a changed PNG, the supplied approach and post-play ticks.

### A check the next agent will run

A case may [require a tool with a reason](../extension-tools.md#make-a-tool-part-of-a-recordings-verdict). On a generated Slipstream copy, photo and rush required motor.sounds for separate reasons. A rehearsal with no optional tools failed both routes for the late wind. Each still scored 101 with zero changed states. The reports located pictures 325 and 154. The unbound pointer case passed. Restoring the original rule passed again. A filtered batch named the required case it skipped.

Two smaller checks verified the same binding on different replay durations through the project server, rejected missing tools and detected changed thresholds in a baseline comparison. An alternate movement recording correctly measured a stationary crate. The authored case still moved it by −4. All four targeted tests passed on Linux engine `ea32baf92c57`.

### A running score and a recorded partner

Clocktower with prompts now includes the [handover route](../../starters/clocktower/README.md#explain-a-missing-point). Replaying it with the revised score display retained all six hit times and the 158-point outcome. Duo still won with 160. Across 7,710 pictures there were no clipped controls or changes outside the hash columns of the interface traces. The hashes include the new captions. Four selected revised tower renders matched the independently generated project. The display at 2,490 matched the original player’s image. The side-by-side review worked in Chromium at six widths. The embedded length and miss checks passed in a new 36-case project. Only the handover case carries those requirements.

A ninth Claude session took seat two at 2,490 with seat one replaying dock. The participant released the second grip at 2,865, five ticks after the recorded partner. The game reached the tower at 3,146. The run deliberately ended there. Import reproduced all 3,256 states and checked the recorded partner’s raw inputs. The player found the duration of lowering difficult to estimate.

### A removed case cannot pass silently

Deleting a required case after saving a reference previously let a wildcard batch pass. A comparison now considers the union of both revisions' required cases. A matching deleted case fails. An explicitly excluded case stays visible in `untested`. The native test covered three wildcard patterns, filtering, a removed binding and a length change on the tool's unrelated default case.

### Two authors editing one scene

A test forced the second author's platform move between validation and publication of the first author's undo. The original undo was refused. Both records survived the interference, a stale write and a busy lock. Retrying the first undo kept the other author's platform position. Undoing the second move restored the exact original bytes. The scene and timeline tests also passed on the isolated copy.

### Window checks on a shared machine

A new CLI test covered muted play, the default local save, a complete muted demo and invalid options. With a virtual X11 display the Clocktower launcher reached platform tick 28 with sound off and no progress file. A new empty project played its entire 60-tick smoke demo the same way. These runs used Linux engine `ea32baf92c57`.

### What earned the other points

A tenth Claude session took over the visitor run at 2,490. The player reached the tower and scored 157. Importing the keyboard take reproduced all 4,007 states. The player correctly explained three misses but could not tell how the 160 available points were earned. The review opened and played at six Chromium widths. This exercise used paused picture-by-picture play.

The revised Clocktower hints show the gross award on the last screen. The native cue test passed. The two-player and handover cases retained scores 160 and 158. At picture 3,888 the game showed 100 for delivery, 60 for six calls and two missed points together. The required handover tool checked the new row and caption sizes. The previously packaged Clocktower-Score build predates this extra row.

### A win can still miss a target

With Night Crossing's first illustrated route the two-player run kept 300 points at wind 5 instead of 4.25. Its peak tilt increased from 7.039° to 11.250°, outside the 9° target. The tuning panel now names the failing check and picture even when the outcome and points match. Fifteen real replays covered five settings and three cases. Chromium checks at six widths verified the failed row, its explanation, exported patch and reset. Two native tests passed, including a separate example with identical 100-point wins and a reason containing markup.

### Diagnose the edge of a camera pan

The old Night Crossing camera exposed a strip at the left of picture 585. The optional edge measurement found 496 aligned rows out of 540, with widths of 12–18 pixels. The same picture had 31 after reducing the pan. Six final two-player pictures were below the candidate threshold on both sides. A separate control scan found no candidates on 41 selected pictures from other scenes. These samples do not establish an error rate. A deliberately painted sidebar also triggered the measurement.

Four PNG and measurement tests passed. Two sparse-picture tests passed, including a native CLI export compared against the annotated MCP result. The image bytes and existing metadata matched.

### Night Crossing

[Reproduce the game and lost-lamp investigation](../../starters/crossing/README.md). Built from the public empty template on Linux with engine `ea32baf92c57`. Seven cases passed on source `ccf12cdf47a0`. Solo and duo earned 300. Both one-lamp recoveries earned 200. Ignoring the wind exhausted the lamps at 81 m. Ignoring the stop overshot at 146 m. The restart recovered to 300. Regeneration after the guide update matched all 51 other project files. Music is a local 30-second loop and the ridge ambience runs for eight seconds. The source and Linux archives passed checksums. The standalone game launched with an empty PATH to tick 28.

A first screen-only Claude run saw 35 pictures and delivered both passengers with two lamps. Import reproduced all 2,551 states on the earlier project. Travel was 59 m with roll −18.293° when the second gust put out a lamp at picture 1,065. The player saw 870 and 1,170, and attributed the hazard to pylons. The revised game adds visible wind, three trolley lamps, numbered gusts, the reason for a lost lamp for 210 ticks, and explicit scoring. The width check caught 210 truncated captions on each of two routes. Widening the warning fixed both. On the revised recording, removing the distress sound from the film mix changed 53,273 stereo frames starting on picture 1,065.

A second screen-only session recognized all five gusts but braked at tick 2,262. Import reproduced all 2,533 states. With 180 extra ticks to allow settling, five 240-tick brake holds starting at 2,248 through 2,252 found a sharp boundary. The first three won with 200. The last two missed the platform. This changes only the brake channel. The original run and both sessions' picture reviews are preserved. Neither session measures how a human would perform in real time.

### A countdown that fell between pictures

A new player took over the late run at picture 1,935 and braked at tick 2,230. The player reached the platform and explained the two lamps and 200 points. Import reproduced 2,651 states. The player saw pictures 2,170 and 2,230 and did not need to see the short countdown. That win alone could not show that the countdown had helped.

A separate replay on the late player's original inputs isolated a countdown control. Its 32 pictures from 2,176 through 2,207 were all between observations. Showing it during the final gust expanded the interval to 167 pictures, including the player's requests at 2,097 and 2,172. The new trace query found both times with a one-picture result limit. Two tests passed, including a handoff, a wholly skipped prompt, and groups outside the observed period.

### Rehearse one player's gestures

Eight tests passed for pose import, including a recorded partner, a replacement that changes the outcome, horizontal and vertical thresholds, and the original Moonwell example. Browser tests marked points on a local synthetic video and checked chart labels and timing. In Night Crossing the synthetic passenger fixture replayed 130 observations, three left leans and two right leans. With the driver on the original take, all 2,620 input ticks and 2,621 states agreed. The pair won 300. These are synthetic inputs. Real motion capture, camera reliability and ergonomics still need separate evaluation.

### Rehearse camera framing

The [calibration check](../decisions/0125-gestures.md#rehearse-mapped-controls) worked with the engine unavailable. Fourteen tests passed across calibration, gesture import, recorded partners and clips. In the written Moonwell example, scaling every joint toward the image center by a factor of 0.5 left all three controls 0.01 short of the 0.10 press threshold. A factor of 0.6 preserved the original input digest `97396fea22cb` and scored 302 on Linux engine `bbff2c045734`.

A previous [synthetic marker scan](../../fixtures/moonwell/README.md#test-the-browser-workflow) with a distractor and an occlusion had seven missing wrist observations and one missing shoulder. Substituting clean observations only at 900–1000 ms resolved the timeout at tick 59. Calibration passed, but the game still stopped after 12 decisions. Restoring only the later window at 3500–3600 ms won 302 with the timeout still present. Restoring both matched the original input digest. These are controlled substitutions from a second synthetic recording. Real camera performance remains untested.

### Check the score breakdown by name

The Clocktower checker had assumed a fixed three-element result before the addition of the award row. It now checks the named measurements and requires the extra observation for sources with the new row. The 36-case run on the latest hints, source `f55a03c5fc1c`, passed the campaign, counterstep, sound, attachment and camera checks. The earlier 35-case walk source passed separately.

The extracted Clocktower-Score archives from before the extra row matched 31,521 states across eight journeys, with 26,890 resume comparisons. A packaging setup for another game reused a directory and overwrote four local run logs before the existing-output guard stopped it. Subsequent independent checks matched both original ZIP hashes, the file inventories and all 36 input hashes. The local incident record and reconstruction are separate from the surviving evidence.

### Window pacing

A virtual X11 window playing the packaged Night Crossing pair under heavy concurrent CPU load ran at 23.74 simulation ticks per second between ticks 120 and 2,460. It still finished with 300. Under lighter load an independent 720-tick run at each of 640×360, 960×540 and 1280×720 reached approximately 60 ticks per second at all three sizes. The observed window title changes per second were 35.8, 26.3 and 15.1. The 640×360 judge view measured 53.1 and also ended at hash `dc47185187979495`. Title changes are an indirect measure of window updates, not a graphics benchmark. The tests differed in background activity. One discarded trial automatically resumed a previous save. The fresh package trials used `--from 0`.

The CLI options test passed. Native judge windows on the empty demo and live Night Crossing reached tick 60 at the same hashes as their PBR equivalents.

### Check the last safe stop

Night Crossing's [ten-case release](../../starters/crossing/README.md#inspect-the-last-possible-stop) has six wins and four expected losses. On source `95a56c68a4db`, the editable and packaged runs agreed on 27,216 states and another 25,766 from checkpoint 145. The fresh Linux launch used an empty PATH, a 640×360 virtual display window and muted sound. A separate public generation test ran all ten cases, verified the two boundary input differences and replayed the passenger fixture.

In the 521-picture comparison of beyond and limit, only the brake start and release differed. Input 2,250 changed the first state and image at 2,251. The first differing PCM sample frame was 1,800,801 on that picture. The players saw different results at the station. The heavier loaded seven-case film took 96.5 ms per picture on average. The ten-case film averaged 17.3 ms under lighter load. Both at 960×540 on RTX 3060 Vulkan had a worst case over five seconds. The source change alone cannot explain the timing difference.

### A short gesture inside a full replay

[Reproduce the two-second rescue](../../starters/crossing/README.md#save-one-lamp-with-a-two-second-clip). On Night Crossing source `95a56c68a4db`, player two's synthetic clip changed exactly 124 inputs. The first state change was picture 526. The driver and later controls remained intact. The score improved from 200 to 300. The recovery requirement correctly failed with zero damage. Repeating the proposal over the perfect route left every state unchanged. Both merged input logs were identical and ended at hash `18e03456c7140680`.

Eleven tests cover the original importer, whole seats and clip boundaries. The browser check at widths 390 and 1380 verified entry, the final held tick and the return to recorded controls. This exercises the mapping and playback of synthetic coordinates. Real camera performance remains unmeasured.

### Verify editable and playable archives together

[Local release](../decisions/0131-local-release.md) passed six tests on Linux including changed source during verification, an unmet outcome, ZIP timestamps, private files, destination reuse and the previous standalone workflow. A release of Night Crossing `95a56c68a4db` with `--size 960x540 --resume` reproduced 27,216 states plus 25,766 resumed states on all ten routes. Both ZIPs and report passed `sha256sum -c SHA256SUMS`. Linux was the only release platform exercised here.

Clocktower's award build `f55a03c5fc1c` passed eight full campaigns with 31,521 states and 26,890 resume comparisons. Two preparation errors interrupted the manual verification. The live CLI changed during the first run, and the isolated copy needed its TypeScript parser and declarations to check handover. The same source and packages passed after supplying the pinned tools. Both normal and fresh standalone launches reached hash `b2c3d7afa6ebd0d0` at tick 28 with an empty PATH under Xvfb.

On engine `ea32baf92c57`, the full Rust release suite reported 498 passes and two window failures during a GPU device loss. One passing pointer test logged a graphics skip. After memory freed up, both unchanged test binaries passed all four cases, then a targeted Cargo run passed all four again without skips. The full suite was not green in one run. The separate spread test agreed on all 17 scenarios in 34 processes.

### First playable edit

A creator trial found the empty project's initial instructions too sparse to show how the files work together. New empty projects now include the optional [Stop on mint walkthrough](../../authoring/FIRST.md) in PLAY.md. The test ran the shell blocks in sequence, preserved the no-input smoke check, lost with the early tap and won with the center tap. A separate pointer trial also won at picture 181. Pictures 120 and 190 showed the ball and verdict under Xvfb. The starter scene still contains no bodies.

### Extract a release twice

An independent Switchback run checked 3,602 states and a fresh Linux launch with an empty PATH. After unpacking source.zip and changing file timestamps, a second release reproduced both ZIPs, the report and checksums byte for byte. The win-only run resumed for 1,553 states and listed the omitted cases. A third trial exposed a missing execute bit on an extracted launcher. The exporter now restores only a recognized launcher in the archive and rejects a non-executable custom one. All five release tests passed again.

### From a runtime caption to a rule

[Control layout](../decisions/0132-control-layout.md) passed 72 CLI unit tests on engine `eca786ee621f`, four layout tests and the existing trace query workflow. Tests include CLI and MCP parity, Unicode labels, text field privacy, edge-touching rectangles, hover and active state, truncation, saved revisions and changing playtest inputs. The earlier authoring snapshot at `6e3e1cd` passed 93 tests under Xvfb on engine `ea32baf92c57`.

A screen-only Claude session on the first Comet Cafe version reported a confusing 7/6. Import verified 1,148 states. The text assembled at runtime appeared for 166 pictures from 982 through 1,147. Three of the player's 35 observations landed there at 1,077, 1,087 and 1,147. All states matched. The geometry scan found neither clipping nor overlapping controls on the limit recording. This was a problem with the meaning of the counter.

On the revised Night Crossing, point (480, 441) on a 960×540 picture at 2,208 matched brake_hold. The corresponding request identified the crossing rule in rules/main.ts. A handoff at 1,935 observed BRAKE NOW at 2,220 and IN BAY at 2,475. All 2,566 states matched the playtest.

### Find a counter hiding an ingredient

A second screen-only Comet Café player understood the six-of-eight goal, scored 65 and reported items falling behind the score bar. Import reproduced 1,142 states. On source `cb37bbbb1cc8`, the perfect route's star center crossed the controls for 120 pictures and the pepper center for 105. Each crossing lasted 15 pictures. The verified [layout query](../decisions/0132-control-layout.md#test-a-projected-body-center) found every one. Five integration tests cover the query including moving static bodies, a dynamic body, an off-camera point and a missing ID.

### A stop inside the bay

[Brake feedback](../../starters/crossing/README.md#find-the-brake-prompt) fixes a misleading one-metre display at 143.9999999999974 m and removes the jump from the countdown to another row. The UI trial preserved inputs, contacts, camera, physical motion, cues and outcomes on all ten cases, plus an early-stop recovery. A screen-only player took over the late route at 1,935 and braked at 2,220 after seeing the cue. The player reached the station for 200, but did not know why one lamp was already missing at handoff.

On release source `4551c52747dc` all 27,216 states and 25,766 resume states matched. The revised film changes exactly 324 pictures from 2,208 to 2,531 on the earlier 960×540 run. The two mixes are byte-identical. The new 540p and 720p films averaged 21.0 and 22.0 ms per picture respectively on the RTX 3060. The sample checks matched at 18 and 6 pictures. Both films include the arrival bell through picture 2,668.

### Comet Café

[Generate the game or investigate the one-tick block](../../starters/comet/README.md). The empty-template trial produced a complete arcade shift with eight stars and seven peppers, local art and music recipes, keyboard play and a project extension. A helper passing a variable as a button ID could draw it but could not give a static requirement a declared symbol. The generator now names controls literally and shares only the bounds helper. Use literal IDs when declaring required control checks.

After two screen-only trials, the game distinguishes the quota from remaining orders and starts each ingredient below the counters. The 90-tick descent keeps the old landing times. No control covered a star or pepper center on the final perfect route or on the third player's recording. That player dodged every pepper, won with 60 points and found the drift hard to judge. All 1,139 states replayed.

Source `d2c68b522cb2` and engine `eca786ee621f` passed all seven routes on Linux. The ZIP comparison covered 7,777 full and 7,560 resumed states. The extracted game ran with an empty PATH under Xvfb. The 1,171-picture 720p film averaged 16.4 ms per picture with a worst of 711.6 ms. On the adjacent lid presses, the first different state, image and sound were at picture 387. The first PCM difference was frame 309,601. The integration test proved a single additional held tick at 386 changes the outcome and the shifted press at 387 loses.

### Review findings

A scratch copy with an unreadable ordinary directory demonstrated that the default Python directory walk could omit files from an apparently complete archive. Inventory now raises on scan errors. The test simulates a failed subdirectory scan with the same exception even under elevated permissions. Earlier exclusions remain in effect. A valid vertical camera now projects against the same fallback right vector as Bevy 0.20.1. Centers in front of the 0.1 m near plane are excluded. Thirteen Linux release, layout and sightline tests passed.

### Click a control and return a note

The [layout inspector](../../authoring/AGENT.md#share-feedback-about-one-control) exported three pictures from original games. Chromium exercised all thirteen controls, pointer coordinates, mobile taps, keyboard selection, overlapping hit areas, missing data and blank feedback. The inspector loaded offline. The three downloaded comments matched their project stamps, records, state hashes and issuing rules. Two of these screenshots were historical player observations and matched the original PNG digests. The CLI also rejected a shifted point, stale source, altered issuing rule and changed state. Clipboard access was unavailable in the headless test and the manual selection fallback worked.

### Verify the layout engine

The Linux release suite on engine `eca786ee621f` passed all 500 Rust tests including the ignored cases under Xvfb. No graphics skips were logged. The separate public workflow run at `cd27e22` caught an obsolete expected MCP inventory. Adding the missing `layout` entry restored the exact tool list check. Its one-seat player test lost the graphics adapter during the first run and passed in the unchanged checkout on rerun.

### Follow an object through removal

[Coverage traces](../decisions/0132-control-layout.md#removed-bodies-and-control-bounds) preserve all earlier layout columns and state hashes on the native campaign fixture. On Linux engine `f2e6920da356` the 72 CLI tests passed. Seven Python layout tests passed, including a static object removed by the rule at tick 3. Asking for its position over pictures 1–8 now fails at picture 4.

### Require a clear screen on a recorded route

Three [screen check tests](../../authoring/test_screen_checks.py) cover two required tools sharing one extra run, alternate inputs, two visits, exact edge contact, absent controls and off-camera targets. On the alternate take, three intersecting controls counted once on picture 2. A static target placed behind the camera reappeared on a retry. The missing second visit failed the same zero limit that a clean visible visit may satisfy. [Author a check](../extension-tools.md#interface-checks).

### Close the kitchen with a receipt

[Comet Café](../../starters/comet/README.md#check-the-closing-receipt) now shows stars served and peppers blocked on the result screen. The text, verdict and score on the early burn and last-safe press were inspected on the rendered pictures. Moving the result card down by 44 logical pixels did not affect the score. It passed the perfect route but failed on 94 pictures of the early loss, first at 387. An earlier crowded version also widened the counter, intersecting both neighbors in all 1,328 ending pictures.

Version `b6d783bd648d` passed seven cases and the one-tick rescue test. The two required screen measurements found no overlaps on 7,769 pictures with controls and no covered star centers in 5,817 on-screen samples. This checks centers only. Both ZIPs and the delivery report passed their checksums. The native Linux game reproduced 7,777 full and 7,560 resumed states. With an empty PATH it launched and reached hash `bfee5162aea23785` at 28, matching the editable game. The 1,171-picture film averaged 14.8 ms per picture on RTX 3060 Vulkan, with a worst of 647.4 ms. Chromium verified video playback, the lid comparison with both mixes, the receipt inspector and the 20-trial panel.

### Reopen a comment on a changed game

[Following a note](../../authoring/AGENT.md#follow-the-same-comment-after-an-edit) passed three tests including a missing control, an empty frame, a changed stage and tampered evidence. The Chromium comment on the original visitor take verified on a saved copy of the exact project with engine `eca786ee621f`. At picture 1,077 the revised counter said **1 BONUS STAR** instead of **STARS 7/6**. Its width changed from 146 to 174 logical pixels. The adjacent caption said **1 STAR LEFT** with the score. Both shifts won 90 points. The player saw only the first version.

### Remember a lamp loss across handoff

The [handoff](../../starters/crossing/README.md#what-happened-before-a-player-took-over) reminder changed 10,133 of 29,782 pictures on 11 takes. The original controls, 4,111 brake cues, body positions, cameras, contact observations, events, sounds and final hashes matched. The reminder touches the decorative wheel's upper edge on the HD picture at 1,935. The lamp centers and brake controls stayed clear.

A Claude participant using only pictures and physical keys could explain the missing lamp. It docked for 100. Import reproduced 2,556 states. Replaying all four combinations of the two lean holds during braking identified the right hold at 2,255. With it, tilt peaked at 22.61° and the next lamp went out at 2,301. Without it, tilt peaked at 16.32° and the score was 200. This conclusion applies to the recorded approach. A second participant using different wording left the lean keys alone during braking, yet scored 100 and mistook the reminder for a fresh impact. Its second loss occurred at 2,017 between observations at 2,010 and 2,040. Braking started at 2,220. All 2,591 states matched on import.

Source `4b1fdd9c2fe9` passed the generator test and ten Linux release cases, 27,216 states plus 25,766 resumed. Extracted and editable launches agreed at 28 with hash `82460a1493c53245`. Two 45.52-second films preserve the original mix. The reminder changes exactly 1,256 pictures at each resolution. All 24 independent samples matched. Mean and worst draw times on the RTX 3060 were 15.1 and 1,108.2 ms at 540p, 20.9 and 5,674.5 ms at 720p. This measurement is for offline production. Sustained interactive performance still needs testing.

### Summit balance experiment

[Replay the controller comparison](summit-balance/README.md) in a temporary scene. The candidate passes 155 of 161 starts, including 48 earlier failures, and regresses two. It passes 20 additional interruptions, versus 11 on the original. The observer and a separate CLI run matched all 38,115 recorded states for the supplementary tests. A longer hold exposed 73.84 mm of shoe travel. Keep the production controller unchanged while examining the six misses, both regressions and long-term slip.

### Play a game through sound

The [participant server](../decisions/0127-playtest.md#send-continuous-audio-with-sampled-pictures) now offers opt-in stereo. On Linux engine `bbff2c045734`, a local script received 14 WAVs through the same MCP stdio interface as a player. It used the expected phrase lengths and stereo energy to solve the harbor’s three calls, without examining the images or game state. The imported win scored 300 at tick 652. A separate process reproduced all 831 states. A soundcheck for pictures 3 through 182 reproduced the first call byte for byte. Offline Chromium played it and switched between adjacent clips. This measures delivery and a task-specific decoder. No human listening or model comprehension was tested.

All 17 display-dependent Python tests passed with a virtual X display. They include a bell tail across a handoff, exact and partial clip comparisons, changes to the game, altered PCM with an updated checksum and missing evidence at finish. The native player integration test also passed.

### Fogline

[Generate a harbor](../../starters/fogline/README.md) with a tug, two buoys, a music puzzle and optional written clues. On source `478a99e12a77`, the eight cases matched all 7,056 states between editable project and Linux distribution. This one-room game has no resume point. The headless test identified 12 notes by stereo position and by pitch in a mono downmix. Each caption appeared on the onset picture. Removing the low bell left just the high notes.

The [standalone listener](../../starters/fogline/listener.py) detected note counts and side from MCP WAV data. Starting after 2, 10, 18 and 26 ticks it matched the winning input files and scored 300 on all four tides. Swapping the channels in the client after receipt turned the same first recording into three incorrect attempts and zero points. The opening picture and clip were identical on the wire. This client is tuned to Fogline’s audio levels.

### Test discovery on Linux

The automatic headless run on a frozen checkout passed 104 tests without a display. The display-dependent group passed 17 separately. Both counts predate the Fogline module. A prior full Python run before participant audio passed 118 tests. Hosted CI remains unverified. In a release workspace run with engine `f2e6920da356`, 499 native tests passed and the script benchmark exceeded its 250 ms budget on rule `r067`. Two independent invocations of the very same benchmark binary then passed. Keep the deadline unchanged.

### Clocktower above the valley

All 46 recordings passed with `--gallery --performance` on source `c730ea5c9cb0` and engine `f2e6920da356`. The quickest detour adds 954 ticks. The load rose 1.086 m together. It rose less than 0.01 mm with only Amber and fell 1.025 m after release. The checkpoint at 3,882 reproduced 3,883 prefix states and all 893 continuation states. Generating without the branch matched all 631 original files on the same base.

A fresh screen-only Claude client took the controls at picture 3,045 and scored 158 from 34 observations. It described six successful calls and could not explain two deductions. The imported replay confirmed both strikes went unanswered, on pictures 4,116 and 4,206. The preceding picture at 3,985 still said to hold both keys. A 300-tick hold crossed the exit at 4,039. Both judgments occurred before the next observation at 4,285. The score feedback was accurate but arrived too late for that participant to act.

### Scale the recovery after a short interruption

The [revised experiment](summit-balance/README.md) scales the restart correction by lost step length. Compared with the first patch in `45ffc8d`, nine of 161 traces changed. Two earlier regressions recovered and no pass was lost. Six of those nine skidded farther within the 50 mm limit. The new tally is 157/161 with all 20 additional interruptions passing. Both smoke and all eight extended-rest replays matched 13,041 expected states. The four remaining failures include a fall. The original controller and judges stay in place.

### Gallery distribution and the first cut

The gallery release on engine `bbff2c045734` reproduced 45,599 states across all 11 campaign recordings and 38,988 states from their first saved points. The other 35 recordings exercise individual stages in the editable project. Both ZIPs and the report passed checksum verification. The extracted Linux game launched with an empty executable search path. The editable game reproduced its picture 38 hash after a failed virtual display startup was retried with a separate display.

The continuous 23-second gallery cut at 1280×720 matched all 1,380 recorded states, the original stereo PCM and three independently rendered PNGs. The RTX 3060 averaged 44.6 ms per picture under heavy competing load, above the 40 ms target. The worst frame was 7,945.5 ms. This measures offline drawing and saving. The [eight-shot edit](../../starters/clocktower/trailer.json) then joined the campaign with a separate slip. Its 1,710 output frames mapped back to the requested sources. All eight PCM digests matched their slices and picture 3,984 matched the independent native capture. The portable folder occupied about 15 MiB. Chromium verified playback, copying and all eight jump destinations. The viewer was added after the initial export.

### Compare lateral pressure and grip

The [lateral pressure experiment](summit-balance/README.md) recovered 82049 and kept every other passing start for 158/161. It reproduced 25,578 independent states across 20 additional interruptions, two smoke tests and eight longer rests. Compared with the previous candidate in `6c6d030`, the later 94633 stance travelled 44.599 mm versus 51.177 mm. However, the left shoe centre moved 92.41 mm over 30 seconds, up from 73.84 mm. A fall, braking slip and held turn still fail the original tests. This remains a separate experiment.

### Stop at the first new room

Engine `c698ad42d635` repeated the original five-second hold at 3,985 with `--pause-at-exit` and stopped after 54 ticks at picture 4,039. All 4,040 prefix states and the initial PNG matched. The first clip included 55 blocks of stereo audio. A fresh screen-only client in a different run reached the same tower transition in 18 observations, stopped there as requested and reproduced all 4,135 states. Its own final hold also shortened from 300 ticks to 54. This demonstrates that the player could see the tower in time. The participant stopped before the bells, so there is no new final score.

The native window also accepted `--player all` at 3,044. Starting twice under Xvfb with no further key presses reached gallery local tick 48 with hash `2ef3e52bf5372477`. A separate two-seat test kept the other player’s recording during single-player takeover, released both during full takeover and left a private save untouched. The full release workspace on the preceding audio build passed all 500 tests, including the benchmark which exceeded its deadline in the earlier run.

### Find a conflicting sound before combining games

The [pair check](../decisions/0120-assets.md#compare-sounds-before-joining-stages) found one conflict among 27 names. The depot's `platform.world` line 5 and the cable car's `scene.world` line 132 both declare `air` with different WAV files. After changing the cabin's cue and caller to `car_air`, the combined project agreed on all 28 names across two copies. Four tests passed for the CLI, shared assets, repeated spaces in WAV paths, inaccessible files, internal conflicts and the project MCP boundary.

### Detect a second camera cut

All three visit checks passed on Linux including CLI and MCP agreement. On an imported 11,091-state campaign, [initial camera motion](../decisions/0117-trace.md#initial-camera-motion-for-each-visit) found a 3.615841 m jump and 55.174° turn on all three freight entries. No other visit moved more than 0.00017 m on the first update. The first freight picture used an older camera behind the post. The next picture switched to the rule's new angle.

### The Night Service

[The connected route](../../starters/clocktower/README.md#ride-the-night-service) was generated again from the local Counterstep and Night Crossing projects. Its 698 source files matched the prototype (`8e6a81392612`). Sixteen focused recordings passed, including retries, a lost lamp, a missed stop and an empty car. Three and two lamps earned 460 and 360. A separate one-lamp trial earned 260. The two successful checkpoint trials each matched 6,529 prefix states and 867 states from the station onward.

The uncut 720p60 film lasts 123.25 seconds. Engine `c698ad42d635` produced 7,395 PNGs in 146.53 seconds on RTX 3060 Vulkan under shared load, about 19.8 ms per picture including startup. Encoding took another 198.58 seconds. An independent run reproduced every state hash, the full stereo mix and six sampled PNGs. The original film retains a one-frame camera jump on entering freight. Two loop changes produced abrupt sample steps without clipping. Their audibility is unconfirmed.

Two paused Claude players received only pictures and keyboard actions. One took over at picture 3,045 and earned 460. It leaned correctly before switching keys, although it thought the first command had failed. Another started at the opening, retried the yard once and the delivery twice, then won with 358. Its lamp broke at 8,273 during a forward hold from 8,035 to 8,335. The first two errors registered at 10,460 and 10,550. Import reproduced all 7,335 and 11,091 states respectively. Human play and real-time reaction windows still need review.

### Test the frozen controller on fresh inputs

[Summit on 80 fresh starts](summit-generalization/README.md) recovered 19 of the original 20 misses and retained all 60 passes. The two programs agreed on 94,870 states. All four original falls recovered, but the left stance on interruption 164294 still slid 67.216 mm. Fifteen recordings slid farther while remaining inside the limit. The strict comparison returns 1 for the remaining miss. Its complete output reproduced byte for byte. The controller stays experimental.

### Fix the freight entrance

All 49 recordings and the additional movement, sound and layout checks passed on the first Night Service build. On a regenerated copy (`c51a747566b8`), both direct and gallery entries passed the new [camera check](../decisions/0123-coop-steering.md#stage-the-first-freight-picture). The first freight update moved 0.00152 mm and turned 0.000019° on the gallery route. The camera at 1,498 was the only change among shared trace fields over 7,395 pictures. Of four fresh 720p PNGs from 1,497 to 1,500, only 1,498 changed. Both characters and the clock are visible immediately. All hashes and stereo samples matched the original.

### Isolate a lean from the swing

The first player pressed A at 4,659 and switched to Left at 4,719. Tilt peaked at 14.806° at 4,707 and was already falling when the passenger took over. Assigning every lean to either seat produced identical cabin motion across 2,729 pictures. Skipping the first lean raised the peak to 27.725° and cost a lamp. Reversing it reached 37.878°. The car arrived 17 ticks earlier and the old calls no longer finished. Moving the six taps by the same 17 ticks produced a one-lamp win.

The [lean indicator](../decisions/0129-night-crossing.md#show-the-accepted-lean-and-the-tilt-trend-separately) preserved all 14,670 measured gameplay states across the two input variants. The ten-game batch and generation test passed, including three checks on the direction and trend. A new picture-only Claude player took over both seats at 4,000. It retained every lamp, singled out the two new indicators as helpful and lost three points on bell timing. It still found the lean before the first gust unclear.

### Rehearse a shared movement

Two focused [sweep](../decisions/0118-trials.md#change-a-group-of-controls-on-the-same-ticks) tests passed on Linux including CLI, MCP, rejected combinations, exports and unchanged source. For the new `off-center` recording, releasing both forward controls for 115 ticks from 3,421 still dropped the clock. Holding them again for 135 ticks before resuming the recording changed 235 input ticks and reached the gallery at 4,010. The runner verified every raw input on both trials.

### The dock and the stands

The 358-point visitor dropped the clock at 3,693 and 5,035, both with zero post impacts. The forearms touched the stands while the load was still offset. Amber's torso fell below the upright threshold. Holding both grips longer on the second attempt still failed on the same tick. The [revised cue](../decisions/0123-coop-steering.md#finish-the-lateral-correction-before-reaching-the-dock) appeared at 3,421 and 4,694. Correcting both approaches independently reached the gallery at 4,010 and 5,310. Rejoining the original player's recording at the first successful transfer reproduced all 4,526 later states and the 358 score, saving 2,555 ticks.

Six scripted delays of 0–30 ticks after the displayed two seconds reached the gallery at 3,966 with the same 4,051 hashes. Delaying both release prompts by 30 ticks as well reached it at 4,010. Both players began the turn together. The side-by-side cut compares pictures 3,400–4,000. First input difference at 3,421, first state, image and audio differences at 3,448. Only the two forward actions changed.

### Keep a successful recovery

[Importing a trial](../decisions/0118-trials.md#keep-a-trial-as-a-recording) regenerated the coordinated movement, verified the log and matched 4,051 states under its own name, `right-first`. Both approaches are now playable in the same project. The focused test covered a stale source, altered log and report, a wrong state digest, invalid tick, name and destination, and preservation of the original project. The full Linux release workspace on engine `c698ad42d635` also passed 500 tests with no reported skips.

### Five misses on the second call

Every tower penalty across the 358 and 457 playtests was an Enter press one to six ticks early on the second call. The [WAIT and GO cues](../decisions/0123-coop-steering.md#keep-early-strikes-understandable) preserved the original gameplay, scores and sound cues over 18,538 recorded pictures. The revised text explained all five errors at the player's next observation. Changing only the timing and redundant retries recovered 360 and 460 with two and three lamps respectively. The native cue test passed. A fresh keyboard agent took over both seats at 6,619 and completed all six calls without an error, finishing with 460 in 28 observations. The player could wait a single tick to inspect the next picture.

### Review the five shots

The [35-second trailer](../../starters/clocktower/README.md#cut-a-night-service-trailer) rendered in ten chunks at 720p60 from the revised dock and lean build (`da5905a5607a`). All 2,100 frame references matched the intended shot ranges. The five individual PCM hashes and the full edited soundtrack matched the cut assembled from the original stereo master. The film predates the new bell cue. An offline browser test opened the five shots, four separate keyboard playtests, the paired approach review and chapter controls. This does not constitute a director review.

### Start the campaign in one command

The [eight starter choices](../../START.md#create-another-game) include five new public shortcuts. Slipstream, Fogline, Comet Café and Night Crossing generated 8, 8, 7 and 10 cases respectively. The Night Service produced 50 cases across six stages in a new directory containing a space. The first generation matched the staged build on all 698 files except the separate agent guide, which came from the current checkout. The new [player guide](../../starters/clocktower/NIGHT.md) replaces the inherited directions that still sent riders straight to the tower. The public starter test passed in 57.55 seconds under load, including the refusal to replace an existing project. On the earlier camera revision `1dfc67e`, all 114 headless authoring workflows passed.

### Locate an abrupt change in the soundtrack

[Soundcheck](../decisions/0128-soundcheck.md#find-a-change-at-a-cut) found steps of 1,474 and 2,101 PCM units in the left and right channels at picture 3,999 of the Night Service hoist run. At 6,619 they were 512 and 1,845. To inspect just the second boundary, run `./game soundcheck --case hoist --start 6618 --end 6619`. Its right channel went from 1,527 to −318 at absolute frame 5,295,200. Among the 1,598 other right-channel steps in those two pictures, the 99th percentile was 483. Seven tests passed, including CLI and MCP checks. Audibility and any change to the score remain open.

### Recut the revised ending

The Night Service revision `eeab59b2ef4b` passed all 50 Linux cases. The relocated Linux package replayed 15 full routes over 75,615 states and 66,372 states after save restoration. The other 35 were stage tests run separately. All archive checksums passed. With an empty PATH, the package opened and reached state `e4a37f3f7e6b24c5` at 38. The tram shortcut reached `9693a202b785382d` at 4,040.

The full film took 164.653 seconds to draw on an RTX 3060 under shared load. Three independent runs matched all 7,395 states, the entire stereo track and 16 sampled PNGs in total. The [recut](../decisions/0133-gameplay-reels.md#recut-saved-pictures-without-replay) took 46.594 seconds locally with no display. It used the full film’s verified PNGs, linked into a retained master with the film’s original map. All 2,100 picture references, states and PNG digests matched their original rows. The edited WAV matched the earlier five-shot cut byte for byte. Offline Chromium exercised every trailer shot, all five full-film chapter jumps and the paired approach review. The separate rendered test compared fresh and reused edits with two reordered takes and a repeated picture.

Five display-free reel tests passed with stricter handling of ambiguous source frames and a pinned engine. The revised reader verified all 2,100 original selections from the retained master. The earlier CLI export used the same engine for the project and the private copy.

### Isolate the last four sprint misses

The [contact study](summit-standing/README.md) found two late departures, a fast touchdown followed by a fall, and a turn with slip throughout the stance. Reproduced each archived trace and the separate standing experiment on the Linux release. All 55,582 states in the paired standing trials matched independent replays. The pressure variant cut median shoe travel from 39.622 to 33.373 mm and increased peak body drift in eleven of twelve trials. Both passed the twelve standing checks. Neither the fixture nor the experimental sprint controller changed.

### Play the revised route from the opening

An independent keyboard player on starter `b45fc50d9fe5` finished with 360 in 91 observations. The import reproduced all 7,395 states. The delivery reached the roof without a restart and all six bell calls scored. The first gust cost one lamp at picture 4,646 between observations 4,588 and 4,648.

The player mistook the second wide shot for a loop and tapped Space at 600. The [opening cue](../decisions/0123-coop-steering.md#explain-the-opening) now shows the countdown and skip key. No clipped or overlapping rule controls appeared across pictures 0–660. Inspected six native pictures around the introduction and transition. The automatic exit still fired at 660 and finished with 460. The solo skip at input 10 still entered the yard at 11 and finished with 160. The earlier player's run predates this cue.

### Open a new project from another directory

[Starter checks](../decisions/authoring-mvp.md#find-a-working-starter) passed on Linux for a relocated launcher, an unavailable engine, and both mountain games. A bare demo selects `hoist` in Night Service and `duo` in Night Crossing. A repeat of the full Night Service packaging run on the earlier starter with updated guides stopped on a 250.063 ms counterweights call at local tick 256. The guard was 250 ms. The cause remains unconfirmed. Keep the previously verified archives until a fresh candidate passes.

### Save the first lamp without changing any other control

The fifth keyboard player started leaning left at input 4,648. Eleven trials at six-tick intervals from 4,588 through 4,648 all won. Six scored 460. [Filtering for a minimum of 460](../decisions/0118-trials.md#find-a-score-within-a-timing-window) on every tick from 4,618 through 4,624 returned 4,618, 4,619 and 4,620. Starting at 4,621 left the score at 360. This tests that one recorded crossing and a 60-tick substitution, with the original input restored afterward.

The 4,620 trial advanced the start of the passenger's left hold by 28 ticks. Its first changed state was 4,621. Importing it as a new recording reproduced all 7,395 states and the 460 score. The three focused tests passed for a single action, coordinated changes and trial import. The CLI and project MCP accepted the same threshold.

The eight templates at `3b78ba5` reproduced identical inventories in separate directories and passed a default-case check plus native verification of the first campaign recording on Linux. An empty PATH reproduced an unhelpful FFmpeg failure in the Alpine build. The restricted PATH test now gives the missing Node and FFmpeg names and guide location before creating any files in the requested destination.

### Firefly Junction from an empty project

The [ninth starter](../../starters/signal/README.md) uses [a motor-driven pointer and a guided carriage](../decisions/0134-firefly-junction.md). An early toy hit the pointer and sank through the board at 169–179 despite winning. Raising the pointer and checking the carriage fixed the interference. The ten-case test passed with no unexpected contacts, clipped or overlapping controls, or control coverage of the carriage and switch centers. The late switch at 174 opens the branch at 231. The authored win occurs at 3,184.

A new keyboard agent with only screen access and the shared controls took 44 observations. After the second light it took the Sun branch at 1,518, reversed and entered Moon at 1,833. It later backed onto a missed pad and finished with 60/60 at 4,507. Imported all 4,566 original states and retained its input as `visitor`. The [release](../decisions/0131-local-release.md) matched all 30,118 states across ten cases. The Linux ZIP ran with an empty PATH to state `54fbfef36c06d7ce` at 38. A resume request correctly rejected the absence of a checkpoint. The full-run package was verified separately.

### Follow the switch order

[Top-level constant navigation](../decisions/0116-source-index.md#follow-a-rule-to-its-data) locates the Firefly route in `rules/main.ts` at line 2. `./game dependencies const:stops` identified reads at lines 5, 15, 31, 74 and 83. The CLI and project MCP agreed on the definition, reads and source excerpts. Five focused tests passed, including shorthand properties and shadowed names.

### Test the first wind warning

Across 18,486 pictures from two keyboard visitors the [first-gust countdown](../decisions/0123-coop-steering.md#forecast-the-first-gust) changed only rule controls, their layout, state and hashes. The introductory countdown changed 651 and 601 additional platform pictures in the integrated build. Replayed both inputs to 358 and 360 and checked for clipping and overlap through the new instructions. Following the first countdown alone in controlled trials recovered one lamp on each route. An offline paired review of pictures 4,526–4,766 of the 360-point run found 28 changed inputs. Both image and state first differed at 4,621. The first PCM difference occurred at 4,646.

On build `353746b63489` a new keyboard agent passed the first gust. It lost a lamp on the second at 4,878, 18.22° of tilt, within a 300-tick hold. Two missed bell calls at 6,867 and 7,047 brought the result to 358. Reimport matched all 7,232 states. A later approach still needs a cue. The scripted full run scored 460. In separate testing the Linux headless suite at `ed73432` passed 123 tests in 831.344 seconds.

### Explain the first changed instruction

[Control comparison](../decisions/0132-control-layout.md#find-a-change-between-revisions) found a route change in Firefly Junction at 938. The scalar values still matched. The next instruction was already different and the first sound difference followed at 1,499. The full impact check reported five changed layouts on the five failing routes and no changes on the other five. Eighteen focused tests passed for control comparisons, location and trial workflows. An archived engine at `e88f397d61ea` reproduced the Switchback win with zero differing states and correctly reported no layout comparison.

The [itinerary walkthrough](../../starters/signal/EDIT.md) preserves every driver tick and repairs four switch choices on the first route. All ten tests passed in 41.51 seconds on the separate alternating project, which stores the five revised takes under new names. A second generation rejected the existing destination. The unedited game’s film includes 3,320 pictures at 960×540. Offline Chromium checked the gallery, six player recordings, both paired comparisons and the trailer controls. The 21 rendered authoring tests at `4b81680` passed separately.

### Follow the second gust and the final chord

[Continuing the forecast](../decisions/0123-coop-steering.md#keep-the-timing-visible-through-all-five-gusts) showed the second gust 2.5 seconds away at picture 4,653. A controlled replay with only a right hold on 4,803–4,937 kept the third lamp and raised 358 to 458. The original held forward through 4,953 and lost the lamp at 4,878. Five crossing traces, including both losses, showed no clipped or overlapping controls.

At the tower, a 90-tick wait skipped all of call five's first GO interval. On call six, the player saw GO at 7,045 but its tap released first. Pressing at input 7,046 sounded both bells and missed by one tick. Moving only that chord one tick earlier won at 7,047 with 359. The new cue and feedback preserved physics, sound, values and scores on both recordings. A focused native cue test passed. The one-tick cue has no real-time human assessment.

### Retain a long gameplay take

The [retained export](../decisions/0133-gameplay-reels.md#retain-a-long-approach-in-one-pass) plans one native run for a 7,395-picture 720p master, eight at 4K and 25 for a normal temporary export. Six headless tests and both rendered tests passed, including a recut from two recordings. The updated Night Service game at `8c593f175c43` passed all 50 replay cases in 354.13 seconds with two jobs on Linux.

### Explain an interrupted release

[Verification diagnostics](../decisions/0131-local-release.md#locate-a-failed-verification-run) identified case `smoke`, source, stage `scene`, local picture 4 and the original native message for a real rule exception. All ten release tests passed on Linux. Tests simulated timeout and nonzero status at each of four subprocess phases. A real launch error and malformed or incomplete tails exercised the fallback. The earlier deadline incident on the counterweight case remains unexplained. No timing threshold changed.

### Step from the film to a recorded move

The [reel player](../decisions/0133-gameplay-reels.md#return-from-a-cut-to-the-controls) passed seven combined planning and footage tests. Offline Chromium matched the original Clocktower frame map at 23 positions including cuts in both directions. A separate fixture exercised 36,000 pictures, mobile width, fast stepping, clipboard refusal and missing video. The takeover CLI rejected both a terminal picture and an existing destination without changing its bytes.

### Take over from a verified film

[Jump](../decisions/0133-gameplay-reels.md#verify-a-reel-before-a-live-jump) located the original Clocktower mini reel's frame zero at `hoist` picture 77. A subsequent source edit stopped the jump. Ten tests passed for live dispatch, stale media and source, changed inputs, a falsified state, cuts and retained footage. On the Night Service master at `8c593f175c43`, a real X11 takeover at frame 4,000 with no keys held generated a fresh input log and reached picture 4,040 at `9693a202b785382d`, matching the original ride. The 21 display tests at `8889b44` passed separately.

### A note survives a cut

The [frame note](../decisions/0133-gameplay-reels.md#pin-feedback-to-one-reel-frame) stayed pinned to shot four, frame 928, after an offline Chromium reviewer selected shot five. The CLI verified the exported JSON against `hoist` picture 4,427 at `9200d1369217d908`. A 320-pixel layout, the exact 1280×720 PNG link, final picture and invalid input checks passed. Fourteen tests passed across jumps, notes, footage and reel planning.

Night Service source `8c593f175c43` exported 7,395 PNGs in one retained batch in 408.011 seconds under shared load. The five shots reused all 2,100 original selections in 47.140 seconds with no display. All PNGs matched the map. Both stereo WAVs matched their earlier exports. A fresh screen-only Claude run with time to think took 86 observations, won 460 from the opening and reimported with all 6,864 states intact. The participant had the goal of returning three lamps but did not know where they came from. This is a single run, with no human rating.

### Explicit engine selection in trace queries

[Trace provenance](../decisions/0117-trace.md#keep-an-explicit-binary-through-replay) now follows an explicitly supplied Project engine. Three tests reproduced the previous mismatch and now pass. Three existing trace, history and rule-request tests also passed. A native baseline replay using `c698ad42d635` verified a miss and a cache hit, five media pictures with a 16,044-byte WAV, and requests for picture five. This covers the trace path. Other standalone version comparisons need a separate audit.

### Willow Mill

[Willow Mill](../../starters/mill/README.md) generated from the public starter. All eight scripted tests passed in the generator test on Linux. An independent check used 66 samples of the wheel's orientation and velocity for the three catches. The short approach stopped one tick before the first transfer. The uncorrected final miss lost with 20, and reversing to the bracket won 30.

A fresh screen-only Claude participant on `4dda3381e120` won 30 in 13 observations. Reimport matched all 551 states. It learned which key applied the brake only when it had to use it. It asked where the wheel would actually stop. The test allowed time to think between moves.

### Show where the wheel will stop

The [brake forecast](../decisions/0135-willow-mill.md#forecast-a-stop-before-a-player-brakes) now appears before the first transfer. Comparing the initial display prototype with its predecessor across 6,273 picture pairs preserved the recorded physical motion and scores. The largest observed error at the three scripted brake presses was 0.134°. The integrated generator shares the motor constants and inertia with the estimate. The public starter test passed again, including all eight outcomes and three independent checks of the requested marker position within 0.012 rad of the settled rotor.

### Lantern Line

The [connected starter](../../starters/mill/README.md#ride-the-train-to-the-mill) test passed in 48.754 seconds on Linux, including all three recordings. The train banks 60 at picture 3,184. The wheel starts at 3,304. A clean run wins 90. Missing the final catch loses with 80. The retry at 6,045 keeps 60 and clears the first two catches, then wins 90. A separate checkpoint comparison on the generated campaign matched all 3,427 continuation states for the original, resumed and reconstructed saves.

### Follow the player through a full-speed replay

The [reel player](../decisions/0133-gameplay-reels.md#find-the-pictures-a-participant-actually-received) visited 86 matching Night Service observations in offline Chromium, including both sides of a three-tick interruption at the end of the opening. The desktop and 320-pixel checks covered exact PNG display, adjacent views and resuming the video. All 6,864 replay states matched the input session. The source film preceded this feature, so a separate offline page used its original frame map and report.

An integrated 960×540 export from the new Lantern Line playtest matched all 4,679 states and all 60 participant PNGs. The agent reversed at a station, reached the mill and scored 90. Its Enter tap coincided with the automatic transition. Eight focused tests passed for reel planning, observation matching and retained footage. Earlier separate suites at `8889b44` passed 137 headless and 21 display tests. These figures predate this change.

### Inspect a recorded decision without a second run

The [reel context](../decisions/0133-gameplay-reels.md#inspect-the-decision-leading-to-a-frame) identified the crossing rule and the 1.6 second gust forecast from the pinned note at trailer frame 928. For the new Lantern Line playtest it confirmed the last cue the driver saw before missing a release window. At picture 2,240 the message was KEEP HOLDING UP and the next observation at 2,450 said DOWN TO BACK UP. Eighteen tests passed for jumps, layout and note revisions, including the boundary between two levels.

### The lamps arrive at the tower

Night Service source `f31accbf7b0a` passed all 50 cases in 347.29 seconds with two jobs. The [mesh audit](../../starters/clocktower/check_lamps.py) checked 2,294 active tower pictures and found a minimum horizontal gap of 2.807 pixels at 960×540. Three lamps, two lamps and the direct route with none gave 460, 360 and 158 on the selected takes. The first tower picture precedes the first placement rule. The 7,395-picture master and 2,100-picture recut passed their frame checks and kept the earlier stereo tracks. Shot four still maps to the correct gust note. The preceding `8c593f175c43` Linux package passed 75,615 full states and 66,372 resumed states over 15 campaigns. Its standalone launcher with an empty PATH matched the opening.

The same sunset build passed 75,615 packaged states and 66,372 states from resumed saves over 15 full campaigns. The 35 stage-only cases ran separately in the source batch. Empty-PATH startup matched at 38. The crossing launcher matched at 4,040. Chromium played all five trailer shots and followed the chapter links offline.

### Acting on the driver's missed instruction

With the original guest's inputs, [Firefly Junction](../decisions/0134-firefly-junction.md#forecast-the-drivers-release) displayed its release instruction at pictures 2,412–2,448. The guest saw 2,240 and 2,450. On the new build 2,240 forecasts 3.17 seconds. Releasing at 2,430 after holding full speed left the carriage 10.2 mm from the center. Separate trials hit at 2,410 and 2,449 and missed at 2,409 and 2,450. All 1,942 countdown pictures on the six approaches identified the same tick per approach. Six independent stops from the guest's observation prefixes transferred a light within 21 mm of center.

On [Willow Mill](../decisions/0135-willow-mill.md#tell-both-players-when-to-act), fresh replays from each original approach caught all three lights with delays of 0, 6, 12, 18 and 24 ticks after green. At 30 only east succeeded. The warning now counts to green. Early releases and late brakes can still fail.

A second Claude participant on Lantern Line source `122d923280d6` saw 55 pictures and earned 90 at tick 4,679 without reversing or tapping Enter at the automatic transition. Import matched 4,736 states with engine `c698ad42d635`. The two players made different decisions and paused between inputs. These trials cannot measure a human's response in real time.

### Keep the promises made by a recording

An agent opened the standalone Lantern Line source in a folder with spaces and doubled the final brake dwell. Two routes failed. The timed loss replayed unchanged over 6,225 states. Five extra ticks of braking fell short. Six restored a score of 90 at 3,844. The default import kept the win but omitted the checkpoint, level exit, exact score and five tool checks.

[Import with the original requirements](../decisions/0118-trials.md#keep-a-cases-requirements-on-a-new-take) retained all three events and five tools, reproduced 3,870 states and passed a separate filtered batch. The last hash was `d7ad371a94fee392`. Inspect the retained and omitted fields even when a take matches a search. The other cases in the edited game still need review.

### A new agent opens a game

Six starter tests passed, including an [inspection](../decisions/authoring-mvp.md#opening-an-unfamiliar-game) from a moved project without an engine. The CLI and MCP second pages agreed. The generated checklist is 2,242 bytes. On Night Service the first page used 2,743 bytes of formatted JSON versus 37,321 for the full listing. It reported 15 campaigns among 50 recordings and 141,502 ticks. Lantern Line used 1,189 versus 6,860 bytes. These measurements describe the tool output, independent of model-specific token counts.

### Reading the wheel

A narrow [direction arrow](../decisions/0135-willow-mill.md#show-the-direction-of-rotation) around the hub left a minimum 2.52 pixel gap to the forecast glyph across 3,081 pictures where both appeared at 640×360. The arrow appeared on 3,522 pictures. Comparing the eight mill and three linked routes preserved the recorded controls, sounds, contacts, scores, events and measured physics over 22,979 pictures. Static props change the state hashes. The stage opens for one picture with no HUD. The previous false target at the crown no longer appears at that cut.

### Reopen an exported project

All 11 local release tests passed. [Source verification](../decisions/0131-local-release.md#reopen-the-editable-source) matched 16,706 states in three Lantern Line recordings, including a failed route and a retry. The native package independently matched another 7,154 resumed states. Eight Willow Mill recordings matched 6,273 states. An older Lantern Line report reproduced the win and its checks but had no state digest. The new verifier returned incomplete evidence. Tests rejected an altered file, a different engine and a duplicate recording in the report.

### A proposal with eight unchanged recordings

A Claude author used 14 project tool calls to extend drafting to four points behind. It spotted the outdated player guide. A separate CLI rehearsal of its proposal confirmed eight unchanged recordings and four passing extension checks. [Challenge](../decisions/0118-trials.md#challenge-an-edit-with-another-player-choice) found exactly one difference in 30 substitutions on the photo finish. Running against the saved baseline and running directly from the proposal gave identical trial records. The proposal run took 24.212 seconds with three jobs. The replacement press at 244 changed 415 states beginning at 566. The scores were 99 and 97. The other neighboring choice at the same tick scored 93 on both sides. A separate native replay verified the timings. Nine rehearsal tests, two challenge tests and both sweep tests passed.

### Inspect a direction cue

The [missing pose hint](../decisions/0117-trace.md#find-a-moving-static-prop) led from a null sample to the measured hub arrow in Willow Mill. Body 27 starts below the stage. At 44 its center is at (0, 2.06, 0.81) and at 245 the orientation reverses. Picture 111 shows the hidden pose during braking. Six focused tests passed. A cached trace still issued zero native calls.

The [starter walkthrough](../../START.md#give-your-agent-the-project) now asks for an intentional retry. On a new default project both duo and solo won 160. Solo retried the yard at 31 and freight at 2,069. A fresh standalone startup of each tabletop game matched the editable source at picture 38 with sound disabled and no executable search path in the packaged process.

### Would another agent find the example?

A second Claude session with the same brief and access to challenge stopped after eight unchanged races. A third fresh session received a [follow-up suggestion](../decisions/0118-trials.md#prompt-a-follow-up-when-no-change-was-observed), chose all four card slots and reported the exact changed press, earliest picture, sound change and both scores. This is a demonstration with three runs on one brief. No speed or preference claim follows. An independent native render found the first of 415 changed images at 566 and the first changed stereo sample frame at 580,001. All 13 focused tests passed after guarding against a missing check observation.

A different author tried an extra Line Twelve ending. All six original recordings stayed identical. Swapping Down for Enter at 1,678 on midnight exposed a 100-point loss versus a 225-point win. Both missed midnight's original 300-point requirement. The default budget reached only the first eight of 34 substitutions. A second proposal changed a line of dialogue at picture 221 after a different choice at 110. Every state hash still matched. The comparison reported the text change.

### From the choice to a playable copy

The [editable pair](../decisions/0118-trials.md#keep-both-sides-of-a-choice) for Slipstream trial 9 repeated the 415 differing states. The only source difference was the motor extension. The ordinary review of pictures 545–745 matched all 402 native PNGs and both stereo tracks from the independent full-length films. The tool-list test now checks the new command and excludes both local output controls from MCP. The updated MCP listing and both challenge tests passed.

### A pass can hide the next footstep

The [Summit transfer candidate](summit-transfer/README.md) passed 161 historical starts and 79 of 80 archived starts. The remaining slip on 164294 measured 57.777 mm against 50 mm. The [sealed fresh sample](summit-transfer/PROTOCOL.md) gave 46/48 passes under the original grading versus 40/48 for stock, with two losses on previously passing starts. Requiring every stance in the episode to pass gave 25/48 versus 10/48, with one loss. Of 32 excessive skids on the candidate, 31 began after tick 312. The independent replays matched 28,646 states per arm. Both protocol checks passed. The comparison reproduced the committed table and exited 1 for the misses. The candidate stays in the evidence directory. No shipping controller or reference threshold changed.

A saved Line Twelve dialogue choice from the [alternate recording tool](../decisions/0118-trials.md#keep-both-sides-of-a-choice) kept the original empty case intact. Both altered takes remained unfinished, missing two inherited requirements. The only observed difference was the text at 221. Source inspection located the line in wire.strings. The parent still passed on both versions.

### The wrist and the brake

A synthetic 30 Hz wrist track for the second seat on Lantern Line reproduced the recorded brake with zero changed samples. Moving one lift a frame later changed four sampled inputs, delayed the brake click from 3,391 to 3,393 and still scored 90. The two-tick delay was 1,600 stereo frames. A confidence dropout timed out at clip tick 114 and the run remained unfinished. [Bounded calibration](../decisions/0125-gestures.md#rehearse-a-bounded-handoff) accepted a valid 125-tick handoff at 3,429 and rejected the same held ending at the final tick of the case. All 15 focused tests passed. This used synthetic coordinates and recorded keys. Live recognition and camera accuracy remain unmeasured.

[Line Twelve's proposal generator](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/twelve/README.md#find-a-change-with-one-different-key) now reproduces both alternate routes using public source anchors. The focused test passed from a fresh game and checked that the input project stayed unchanged.

### What changed under the reviewer's pin?

Three [comparison comments](../decisions/0121-film-notes.md#trace-both-sides-of-a-pinned-comparison) on two pictures in the generated alternative returned Nitro +8 → +9 and Tow +3 → +7 at 566. At 725 the earlier rule played whoosh and passby, the proposed version rev. Seven jump tests and the two-take rendered test passed. Two pins on the same frame used exactly two native replays. A pin on a button outside the first eight controls still located its moved counterpart.

The new Night Service release reproduced byte-identical native and source ZIPs. Its updated report verified all 75,615 source states again after extraction, alongside the 66,372 resumed states tested during packaging. The 35 stage-only runs remain outside the packaged campaign check.

The [gesture example](../../starters/mill/README.md#brake-with-a-synthetic-wrist-lift) generates three lifts without reading the recording. The native CLI check replayed all three variants from a fresh starter in 41.645 seconds. It observed zero changed ticks for the steady lift, four for the late lift and 32 for the dropout. Their first differences were absent, 3,391 and 3,419 respectively.

### From the keyboard to a test case

The [native recording import](../decisions/0127-playtest.md#keep-a-keyboard-visit-as-a-regression-case) reproduced a synthetic X11 Slipstream session resumed from tick 88. It won 101 at tick 282 and ended at 340. Both fresh headless runs matched each other on 341 states and the window's final hash `cfc24ba9e952769f`. An all-player Night Service takeover from tick 4,000 repeated all 4,041 states between runs and matched the window's ending `72e0d8fb8e3f079e`. Only the last hash came from each window. Four [workflow tests](../../authoring/test_recording.py) passed, including a changed intermediate state with the correct ending, invalid durations and an editable failed expectation.

### Compiler workspace lifetime

An overnight audit found more than 10,000 compiler workspaces after short-lived game processes exited. Retiring 9,230 verified complete sets from inactive runs freed 5,040,103,424 allocated bytes on the scratch SSD. The [temporary compile path](../decisions/0007-rules.md#release-private-compiler-output) passed all five [M3 tests](../../crates/cli/tests/m3.rs), including the one-second reload check, two 601-state reference comparisons and an isolated scratch folder checked after both a successful compile and a TypeScript error.

### Window state comparison

The [optional state history](../decisions/0127-playtest.md#compare-the-played-states-to-replay) passed Linux release tests for play (5), relocation and resume (1), and the [authoring commands](../../authoring/test_player.py) with a fresh window and a one-seat takeover. The two imports matched all 5 and 9 states respectively. All 11 import and reel jump tests passed. A separate X11 test of the CLI patch held one key through Escape. All 70 states matched, and replacing that input at 51 changed 18 hashes starting at 52. This used synthetic keys. Two earlier attempts missed inputs while the renderer was opening.

### Landing after the measured sprint

The [full-episode study](summit-landing/README.md) preserved the original 50 mm limit and extended observation through the stop. The frozen transfer candidate passed 161/161 original starts and 94/161 whole runs. Of 94 failing stances, 66 occurred under moving braking. Two yaw adjustments improved whole-run passes to 96 and 95, with regressions in individual runs or other measures. All 507 archived scores matched independent checks. The four isolated reconstruction checks verified all inputs and patched rule files. The experiments remain in the report. No new controller was adopted.

### One command to share an attempt

A [window capture](../decisions/0127-playtest.md#capture-a-visit-in-one-command) on the Night Service hoist case took both seats at picture 4,000. After 38 ticks the new case matched all 4,039 states, ending at `2ddf59fe12bf8c6d`. The project already had a visitor, so the new case was visitor-2. Thirteen focused headless tests and two Xvfb window tests passed including a source edit during play, an occupied filename and a preserved save.

The direct capture now checks a fresh headless run against the live process. A repeat of the 4,038-tick Night Service attempt matched all 4,039 hashes again. All 14 focused headless tests and both Xvfb checks passed. An inconsistent final status prevents publication of the editable copy even if the state list agrees. Imported log files still use two headless runs.

### A different lean with identical timing

The [single choice test](../decisions/0118-trials.md#test-a-different-choice-on-one-revision) replayed a synthetic keyboard takeover from picture 4,450. On a request at 4,540 it found the entire left lean from input 4,524 through 4,648, replaced it with right and verified all 4,710 input ticks on both routes. Weight changed from −0.04 to +0.04 at picture 4,525. The first different cue was distress at 4,576. The independent 201-picture comparison found the first changed pixels at 4,525 and stereo sample frame 3,660,801 in picture 4,576. The player received the lamp warning on 4,577. Both takes ended before the final score. Three choice tests and the MCP session test passed.

A separate [full campaign substitution](../../starters/clocktower/README.md#change-one-lean) used the original hoist recording. Its 124-tick lean begins one tick earlier than the window trial. On Linux release `77af5b17dd5c`, every other control matched over 7,394 ticks. There were 2,871 differing states starting at 4,524. The original won 460 at 7,145. The alternate won 360 at 7,137 and missed the original berth, tower, ending and score checks.

### Support in the last step

The [support study](summit-handoff/README.md) measured boot geometry and total momentum during the last braking step. A change responding to the landing impulse preserved 159 of 161 original passes and reduced full runs from 94 to 92. In the two new failures, the intervention began a tick after departure and disturbed the next restart. Both experiments remain isolated. Forty-one selected native replays matched 24,971 observer states. Independent reconstruction verified the 24 and 161 historical inputs for the two patches.

### The bell duet from a stereo track

Generate the two [synthetic 44.1 kHz recordings](../../starters/clocktower/rhythm.py) with `python3 games/clocktower/rhythm.py /tmp/bell-tracks` using a fresh folder. In a Night Service project run `./game taps /tmp/bell-tracks/duet.wav 1:fire,2:fire --case hoist --at 6618`. Repeat with retry.wav. The [peak detector](../decisions/0125-gestures.md#use-sound-peaks-as-digital-input) replaced both fire buttons for 690 ticks. It checked all 7,394 inputs for each player on each replay. Eight taps won 460 at 7,145. The second track played the last chord early and tried again, winning 459 at 7,235. It correctly failed the original time and score requirements. Four audio tests and three key substitution tests passed, including rearming, fractional blocks, simultaneous channels, malformed input and a held control resuming after a clip. No real microphone recording was tested.

On a relocated starter the original visitor was a different 3,090-tick attempt. A later imported case appeared outside the first 12 names. Project CLI and MCP now name visitor-2 in the brief while the take matches its receipt. All nine recording tests and the starter orientation test passed. Missing or stale evidence suppressed the hint. A failed launch could retry the same empty destination, and an interrupted take retained its partial input log.

### The fourth lamp

Generate [Lantern Run](../../starters/clocktower/README.md#add-the-optional-lantern-run) with Linux engine `77af5b17dd5c`. Seven starter tests passed. The generated game `6567c062406e` passed 54/54 recordings with two workers in 358.84 seconds. The [six-case audit](../../starters/clocktower/check_lantern.py) measured 2,021 ticks from the stop to the tower with three deliveries, 2,095 with a snag. One player driving alone stayed blocked. A clean run won 560 at 9,166. The fourth lamp remained on screen in all 776 measured tower pictures at 960×540. The separate six-stage starter still generated 704 identical source files in a before and after comparison.

Fourteen independent headless Linux processes tested [both delivery saves](../decisions/0136-lantern-run.md) in a private game build with empty PATH. On the clean route the saves at 7,287 and 7,956 matched 2,129 and 1,460 states through the end. On a trip with a previous lamp loss, the corresponding anchors at 7,361 and 8,030 matched the same counts through a 460 win. Both 670-row chains earned the second save byte for byte from the first. The grip release step ignores a simultaneous skip.

One fresh Claude screen-only visit inherited the recorded tram arrival and three lamps at 6,618. The first arrow key had no effect. After the prompts appeared the player made three deliveries, reached the tower at 9,506 and won 560 at 10,033. Import matched all 10,067 states. Play paused between observations. The participant interpreted HIT and GOOD as different ratings for the same bell. Human readability and real-time difficulty remain open.

### Go straight to a stage

The [stage window](../decisions/0127-playtest.md#start-a-visit-at-a-specific-stage) matched the existing Lantern Run takeover from picture zero on all 41 states through tick 40, ending at `ea142f163f77f3c7`. A separate two-level fixture left a deliberately invalid campaign save untouched and matched all eight captured states. Two window tests initially lost their X display after rapid reuse of a display number. With distinct Xvfb displays all 11 window and recording tests passed.

### Slower short strides

The [glide experiment](summit-glide/README.md) held the old grade fixed and improved whole runs from 94 to 107 of 161 historical starts, 25 to 27 of 48 regressions and 55 to 58 of 80 archived starts. The 30-second trials exposed an exchange of one previous pass for a new one and more body drift in all three trials. An independent reproduction of pad-94629 and pad-94638 gave two passes on the original grip window and one whole pass. The latter case measured 72.994 mm in a later stance against the unchanged 50 mm limit. Keep both changes in the experiment directory. The shipped Sprint controller stays unchanged.

The CLI and MCP brief now expose the direct starts without requiring an engine or a matching recording on the current page. Thirteen focused tests passed. On Lantern Run, a one-case page found freight, gallery and lantern across seven levels and 54 recordings. Each reached tick one in a separate native check.

### Verify the saves a game actually earns

The new [restart chain](../decisions/0131-local-release.md#restart-a-package-at-every-save) passed 15 delivery and upgrade tests. Switchback reopened at three stamps and two level transitions, starting at picture 248. Removing the middle stamp from the editable project left every state hash equal. The shipped extra checkpoint now failed verification. A separate Night Crossing retry still matched all 3,421 states when the source omitted the departure checkpoints. Verification identified the first unexpected save at 145. With the original project it restarted at 145, 757 and 945 and won. Truncating a trace after the first save now fails. Two adjacent stops, reasserting digital and analogue holds and a stop on the final picture were tested separately.

### Support width at the last landing

A [paired contact study](summit-width/README.md) measured the ten steps immediately after the second boot landed. On analogue case 183001 the first boot travelled 12.85 mm with the transfer controller, 25.78 with shorter strides and 13.31 with the correction for stance width. The correction won the small comparison and brought pad-94638 from 72.99 mm to 48.86, confirmed in a fresh replay. On the extended trial 183001 it still reached 51.38 mm and failed. All three long trials showed less drift than the short-stride experiment and more than the transfer controller. Leave both patches in the report.

### The last tram input

All 50 shared routes between Night Service and the first Lantern Run kept their original inputs, expectations, outcomes, event times, scores and required checks. Twelve ending hashes changed. The hoist route retained identical audio over all 7,395 pictures. The new G prompt appeared during braking and the stop.

In two synthetic continuations the player released G on input 6,617 or pressed it on that input alone. The following picture was respectively the tower or the lantern. The [updated captions](../decisions/0136-lantern-run.md#say-when-a-choice-is-still-open) in project `f873d1d33ccd` changed just the crossing and guidance rules. Against `6567c062406e`, 946 and 3,618 compared states kept the same scores of 460 and 560 and ending hashes of `b3d94f183cff48d4` and `ca4a7555fb337051`. In each comparison 89 arrival and 65 bell labels changed. No clipping or overlaps were reported. The new copy still needs a human reading test.

The original Lantern Run release checked 101,999 states and 90,776 observations after first-save restarts in 18 campaigns. A separate chain of 11 restarts on each of the 560 and 460 routes used the identical binary, data and source and matched 8,766 and 8,840 resumed observations. Eight short campaigns in three other games passed both modes on 6,207 state rows per mode. A held retry with two other input streams passed 32 restarts. A 33rd usable stop correctly exceeded the budget.

### A wave from a local video

The [side-view arm fitter](../decisions/0137-arm-capture.md) exported a physical performance from the [Beacon fixture](arm-capture/README.md). Offline Chromium recovered 243 points at 30 Hz from a synthetic 720×960 video lasting 162 simulation ticks. The FFmpeg VP9 source produced byte-identical tracker exports twice. Browser encoding gave slightly different coordinates but the same six digital control changes. Against the 81 source samples the first tracker's maximum point error was 0.568 pixels.

The [rehearsal](../../starters/clocktower/README.md#act-out-the-opening-wave) changed just the arm helper and greeting rule. Native calls at 401 requested −2.020496 and −0.977715 radians. A [rig check](arm-capture/measurements.md) inferred the wrist from the forearm and compared all 162 samples in the chest frame. Shoulder, elbow and wrist RMS errors were 0.03688 rad, 0.01853 rad and 0.02930 m. The peak wrist error was 0.06782 m. Both feet stayed within 4.2 mm of their starting centres. The character returned to rest. A separate forward-resting rig missed the desired wrist point by 0.934 m when the fit checked just motor axes. Its rotated link anchors now prevent export.

Linux release `77af5b17dd5c` ran all 54 recordings on the captured game `7f43aca72ba4` in 323.10 seconds. Against `f873d1d33ccd`, each case had the same final hash, score, outcome and checks. The review from 335 to 525 first differed in state and pixels at 350. All 176 changed pictures kept matching audio. The live window through 550 matched all 293 overlapping pictures of the retargeted film. No human performance or depth capture was tested.

Five pairs of native traces covered all distinct opening input sequences in the 18 campaigns. All 455 audio cues and 19,933 trace rows from the yard onwards matched. The full 1280×720 film of the captured run has 9,416 pictures. The states and stereo samples matched the shorter 960×540 films at pictures 258–599 and 6,418–9,415.

The [arm annotation page](arm-capture/README.md#track-a-performance) and the original digital page each reproduced their previous exports in offline Chromium. A synthetic shutter hid the wrist at five of 81 sampled times. Both the solid and slotted board scans left a 167 ms gap from 1,833 to 2,000 ms. Inspecting the midpoint of the slotted version exposed the missing wrist at 1,917 ms. Adding one observed pose kept all 81 earlier rows and reduced the largest gap to 84 ms. The fitter skipped five incomplete samples. The solid version remained rejected.

### From a film frame to a motor or value

The [filtered request query](../decisions/0133-gameplay-reels.md#inspect-a-specific-command) used one headless replay for each inspected picture of the full Lantern Run film. At 401, command 11 of 16 came from `greet` and requested `motor 63 -2.0204956 0`. At 8,625, command 36 of 41 came from `lantern` and requested `set lamps 4`. Paired observations showed hold 23→24, passes 2→3, gate 2→0 and lamps 3→4. Body 252 moved on the tower at 8,640. Nine focused tests passed, including a late write after ten buttons, an exit, two revisions, an initial picture and standalone CLI/MCP parity.

The complete release workspace on Linux with ignored tests included passed 503 tests on the third run with engine `77af5b17dd5c`. Two earlier runs each passed 502. A rule guard timed out once in the invalid cues case and once in the math benchmark. Both passed three isolated repeats. The thresholds are unchanged. The source of those two timeouts remains open.

### A note about a shot left out of the trailer

The [six-shot edit](../../starters/clocktower/lantern-trailer.json) lasts 40 seconds. Every one of its 2,400 pictures, states and blocks of stereo samples matched the long capture. The first subtitle was visible for 92 pictures. The opening uses written dialogue. An offline Chromium test pinned a question at frame 2,159, moved forward, returned to the pin and exported it. This was an automated example, with no director decision.

The [value history](../decisions/0133-gameplay-reels.md#follow-a-value-beyond-a-cut) mapped the question to the win at picture 9,166. A replay found three lamps at 6,528 and four at 8,625. Neither transition was visible in the trailer. The full film mapped both. A nine-second reply made from the retained capture showed pictures 8,325–8,864. Its frame 300 matched state `abd2fffbe78a58db` and the same rule, input and value observations as the original handoff. Ten targeted tests passed, including repeated frames, an earlier stale hash, an omitted transfer, a disappearing key, a restart and different values in two revisions.

### Follow the same question through two revisions

The [reel note comparison](../decisions/0133-gameplay-reels.md#revisit-a-reel-note-after-editing) checked two disposable experiments using the same final-score note. Capping the award at three lamps made the first differing state 8,625. The final score at picture 9,166 fell from 560 to 460. The score requirement failed even though all four extension checks passed. The recovery route stayed unchanged through 9,490 observations. Replacing just the fourth lamp’s material preserved all 9,167 states through the note, despite a visible difference. Eleven focused tests passed on Linux.

The optional [media check](../decisions/0133-gameplay-reels.md#verify-the-picture-and-sound-of-a-pinned-moment) compared both edits at 1280×720. The capped award changed 542 of 9,167 states through picture 9,166, the image and the score. The material edit changed 3,765 pixels, confined to x 1,213–1,279 and y 44–151 of the top-right lamp. Neither changed that picture’s audio. Both preserved the original reel’s PNG and stereo block on the baseline side. Chromium showed each pair at 390 and 1,440 px, highlighted the image differences and exported a new pin from the second picture.

A separate Switchback test used a reel without retained PNGs. Replacing the bell changed only the sound at frame 1, picture 208. Two negative tests regenerated the receipt after changing the original PNG digest or flipping a bit of the left sample at that frame. Both were rejected before publishing the comparison.

### A question attached to project MCP

A [bound session](../decisions/0133-gameplay-reels.md#attach-one-note-to-project-mcp) returned the original 1280×720 PNG and 96,000 stereo sample frames from reel frames 2,099–2,218. The selected frame began at sample 48,000. Decoding the MCP blocks reproduced the matching original picture and audio from both the cut and the full capture. A fresh Claude session with text tools located `rules/lantern.ts` line 62 and picture 8,625. Its answer reversed the original and revised scores, and did not identify that the handoff was absent from the trailer. It tried to request a screenshot outside its tool allowance. Treat this as a failed explanation.

With [explicit side labels](../decisions/0133-gameplay-reels.md#name-both-sides-of-a-comparison), a second session identified the missing shot and the drop from 560 to 460. It quoted the edited line to explain the original award. A third session got both lines, both scores and the omitted shot right after [adding the original excerpt](../decisions/0133-gameplay-reels.md#repeat-a-question-in-the-same-mcp-session). It still inferred that only the pinned frame showed four lamps. The text evidence established the count at the pin, with no check of visibility at other frames. These are three individual trials with the same question.

The first two-sided query took 37.31 seconds. A history query took 3.26 seconds and a further query with requests, PNG and audio took 3.37 seconds. Each side retained 26,407,600 bytes of trace data. A smaller regression test counted two native runs on first use, none on the follow-up, one after editing the current rule and none when a same-size movie replacement invalidated the note.

### Ship the captured greeting

The Linux archive for game `7f43aca72ba4` with engine `77af5b17dd5c` reproduced all 101,999 states across 18 campaigns. Chained resumes from 106 saves matched 90,864 states and the remaining save events. The independent source export reproduced all 101,999 states. The three release checksums matched. A standalone launch with an empty executable search path matched the opening through 550 and a later start at 8,640 through 8,660. The launcher replayed the first 40 pictures from a fresh start.

A clean Linux archive at `3410db4` passed 169 headless authoring tests, 19 game tests and 25 tests using a renderer.

### Follow an award through the cut

The [reel ranges](../decisions/0133-gameplay-reels.md#distinguish-an-award-from-its-duration) for the original lamp note established a count of three on frames 1,523–1,840 and four on 1,841–2,159. That is 319 frames with four in the simulated state. The retained history could classify 1,803 of the 2,400 frames. Another 357 precede the retained entries and 240 follow the question. No screen visibility is inferred.

An audit reproduced a stale reply after changing an excluded world under review/ and a successful comparison after replacing the film during the second replay. [Private replay copies and a second file check](../decisions/0133-gameplay-reels.md#keep-a-session-reproducible-across-edits) rejected both cases. The full-size note then took 31.57 seconds on first use and 2.97 and 2.93 seconds for follow-ups. All 31 focused tests passed.

### From the comparison to a repair

A fourth fresh Claude session read the lamp note and [rehearsed](../decisions/0116-source-index.md#read-a-referenced-rule-line) a one-line repair on a copy. The candidate matched the complete original source digest. The lantern run recovered from 460 to 560. The snag, direct and missed-call recordings stayed stable. The working game kept its original files. Two local observation cache files were added. The explanation still directed the viewer to a picture missing from the cut.

Agents had repeatedly passed a bare rule path from the comparison to the source tool. With the new direct lookup, `rules/lantern.ts:62` returned the capped expression and the same query against `base` returned the addition. Six focused tests passed, including disabled sources, line 62 after a 60-line page, the saved version and the existing symbol lookup.

### A watchable answer

The [reply command](../decisions/0133-gameplay-reels.md#cut-a-reply-from-retained-footage) cut two answers using the saved original of the capped game. For the default selection the lamp count reached four at reply frame 240, picture 8,625. For the earlier change it reached three at frame 180, picture 6,528. Both moments were absent from the source trailer. All 481 and 361 state hashes, PNG digests and uncompressed stereo blocks matched the retained master. The two exports ran concurrently in 23.43 and 22.87 seconds with no renderer. Offline Chromium at 390 and 1,440 px selected each exact frame and stepped back one.

Three CLI tests passed in 12.87 seconds, including an altered state at picture 57 with a regenerated map digest, a wrong pin, an unchanged value, an existing destination, a change included in the edit and a saved version. Those small fixtures use synthetic images, native traces and native PCM.

### Which paths did the repair cover?

The fourth session incorrectly concluded that no recording combined a lost lamp with a replacement. A trace of `lantern-snag` confirmed a gust at 4,596 raised damage to one. The crew reached the berth with two lamps at 6,528 and earned a third at 8,699, then won 460 at 9,240.

Replaying its exact proposal with [value history](../decisions/0118-trials.md#trace-a-value-during-rehearsal) and four jobs took 113.14 seconds. All previously reported fields matched, including the candidate digest. Only `lantern` changed its lamp history, adding the fourth at 8,625. Both sides of `lantern-snag` showed the recovery. Fifty of the 54 cases were outside this paired selection. Two history tests passed and the 15 existing rehearsal, challenge and reply cases passed. The history test with a tool on a selected recording used four native replays for two paired cases.

### Film and source clocks

The [viewing guide](../decisions/0133-gameplay-reels.md#locate-a-moment-in-the-film) places the lamp pin at 00:35.983 in the trailer. The handoff at 02:23.750 of the complete recording is omitted. The cut is between 1,840 and 1,841, entering shot six at 00:30.683. Twenty focused tests passed, including repeated frames and shots in reverse order.

A fifth fresh Claude session used the same repair brief, located the omitted shot and the actual cut, identified the original and revised scores, and used the history option in a rehearsal. It chose three routes and skipped the combination of loss and replacement. It correctly identified this as a gap in its own run. Choosing the most revealing cases remains an open problem.

### Playing and verifying the standalone

Two headless takes on the actual packaged runtime used Space to skip the opening and start the guided walk. Choosing solo and tapping G skipped the hoist and won 160. The same opening in duo took the long route and won 560. A four-key synthetic route won 560 at picture 8,977 with ten ticks between direction changes. A separate pair of B presses during the carry restored duo but cancelled the booked hoist. A completed solo save reopened at 2,942. A fresh launch started at picture zero. The [player guide](../../starters/clocktower/PLAYER.md) describes the route. No physical keyboard rollover or human comfort was tested.

Three [parallel verification tests](../decisions/0131-local-release.md#verify-multiple-campaigns-at-once) passed, including a real two-campaign Linux release. Serial and parallel reports, both archives and the checksum list matched byte for byte. Restarts carried held inputs through both checkpoints. Concurrent failures preserved the case, phase and anchor. The 13 existing release and relocation tests passed. Five guide tests passed, including a 65,536-byte UTF-8 file, a changed guide and an unchanged editable archive.

An audit tightened the [package integrity checks](../decisions/0131-local-release.md#verify-all-package-data-and-portable-archive-names). Four tests caught changed engine and package data, linked replacements and conflicting names. The local gallery's 42 existing native and source ZIPs passed the new name check and an independent CRC scan on Linux. No files were extracted over an existing directory.

### A complete four-key recording

The [synchronized script](../../starters/clocktower/LANTERN.md#practise-the-long-route-with-four-keys) runs for 11,017 ticks. It pauses for 44 ticks at turns and holds both grips for one second after the last direction. No bumps, drops, snags or missed calls. It wins 560 at 10,824 and the final two sounds start at 10,892 and 10,922. The packaged game with the recorded wave and the editable version matched all 11,018 hashes. The stock template correctly rejected that external hash list at 350. An independent native replay on the stock project found only 310 different states, pictures 350–659. Import against its own hashes passed and the final hash on both versions was `7b7a402262ac1004`.

This tests a scripted key sequence. A human player's timing and keyboard hardware remain untested. The screen still suggests diagonal movement during some of the axial moves. The dock countdown tracks forward distance.

A clean Linux archive at `ce03fe7` passed 194 headless authoring and 25 rendered tests. The 19 game tests at `69492ad` passed. The two versions have the same game sources.

The same four-job repaired project passed all 54 recordings in 192.06 seconds. A separate paired batch took 387.63 seconds. Only the clean lantern run differed, with 791 changed states from 8,625 through 9,415. The recovery route stayed unchanged. All 54 comparisons passed the revised requirements.

The first four-worker standalone qualification on this machine timed out in `board` at 46 during the full lantern phase, 250.062 ms. The next isolated run timed out in `greet` at zero, 250.080 ms. Three further isolated runs using the original packaged runtime and recording reproduced all 181 expected hashes through 180. No deadline was changed. The cause remains open.

### Keyboard lesson and live handoff

The [offline lesson](../../starters/clocktower/LANTERN.md#watch-the-keys-alongside-the-film) uses 2,491 pictures from 1,619 through 4,109. Every still, state, held chord and all 1,992,800 stereo sample frames matched the four-key take or its retained film. Five browser sizes from 320 to 1,366 pixels passed the 14 changes and eight stops. Five generator tests passed.

Taking over from picture 1,619 in a virtual display for 400 ticks produced three checked recordings of 2,020 states each. With no player keys pressed, taking both seats removed all later scripted keys. Taking Amber retained Red’s grip at 1,978. Taking Red retained Amber’s hoist press at 1,799, release at 1,811 and grip at 1,978. This tests input ownership and recording, leaving actual co-operation with a human open.

### From a pinned note to alternate recordings

An unattended Claude trial asked to repair a lamp reward chose the clean run plus three suggested recordings and one additional case. On Lantern Run, eight of 54 cases have related requirements. Seven other projects yielded alternatives for 28 of 52 cases. Willow Mill’s `short` and `slip` name one another first. Three games shared no qualifying checks. These are counts of declared requirements.

Two trials requested 25 or 30 context lines from a tool limited to eight on each side. The MCP schema now publishes that range, the direct `rules/main.ts:12` syntax and how to page a whole file. Seven source tests passed, including live MCP calls.

### Standalone qualification with player guide

A second four-worker release with the Linux player guide passed in 9 min 17 s. All 18 campaigns reproduced 101,999 states and 90,864 resumed states from 106 chained checkpoints. Extracted source verification passed in 1 min 51 s. All three checksums matched. Compared with the previous release, the game executable, editable ZIP and every case report were identical. The unzipped game launched with an empty PATH. It matched every hash through 550 in the opening and through 8,660 from a seek to 8,640.

During a five-minute sample of the successful run, 16 waits on main threads exceeded 250 ms. Fifteen included a nearby increase in written bytes. The sample did not identify whether a rule was running. The [guard](../decisions/0017-rule-guard.md#locate-a-timeout-across-parallel-replays) now reports the first detection time and process ID on failure. Five watchdog tests passed, including repeated interruptions followed by recovery.

### Take over in the middle of a hold

On the last forward stretch from tick 3,388, one tick without a grip recovered. Two ticks without a grip led to a drop on picture 3,740. Using [a live start condition](../decisions/0133-gameplay-reels.md#wait-for-the-opening-controls-at-a-live-handoff), three virtual displays held partial inputs for two seconds before completing the chord. The opening tick stayed fixed. All three live recordings, controlling Amber, Red or both, matched every one of the first 3,479 scripted states with the pointer away from buttons.

When the pointer started on the Red prompt, the two recordings with live player one diverged from the script for all 90 live ticks. Each replayed against its own hashes. A separate pair differing only in pointer position showed changes in raw and applied input, the hover flag of `crew_b` and state hashes. The game values, clock and audio events stayed the same. Keep pointer input in the saved take.

### Five recordings in one agent response

The sixth trailer trial identified the repair and selected the recovery. The client stored the 55,070-byte reply outside the available tools. Claude repeated two routes without history and reported the recovery as arriving with two lamps. The crew had two before delivery and three afterward.

On those same five recordings and two named checks, [the shorter response](../decisions/0118-trials.md#keep-recovery-evidence-readable) took 8,177 bytes. It retained the 2→3 recovery at 8,699, the clean 3→4 award at 8,625 and the 460→560 correction. It summarized 17 pairs of unchanged passing tools. The independent full CLI result matched the original 140,425 bytes exactly. The four-worker CLI run took 119.79 seconds compared with 172.35 earlier. The MCP run took 114.60 seconds. System load varied. A controlled miniature test counted eight native runs before sharing required measurements and four after. All checks matched standalone observations.

### From the film into the game

The [takeover picker](../../starters/clocktower/LANTERN.md#pick-a-player-from-a-film) recovered the same 420 stills and 420 states as the longer four-key run. A two-shot edit showed both grips at frame 75, forward movement on the next input at frame 76, and a release at frame 350. Taking Red from frame 76 via `jump --play` yielded a verified editable attempt. All 3,413 states matched through 24 live ticks. The real page passed at widths 320, 390 and 1,440. Comet Cafe offered A for left. Line Twelve offered Enter for a response. Last Ferry’s pointer recording exposed no key suggestions.

A clean archive at `28570ce` passed 25 rendered tests. A headless test expected an exact call signature from before the optional wait argument. The updated assertion checks both omission and a selected seat with explicit actions. The 31 focused jump and rehearsal tests passed. A separate batch on engine `987a6453cb9e` reproduced every field other than timing of the 54 individual case reports from `77af5b17dd5c`.

A seventh independent Claude trial on the same brief used the file paging instructions successfully, requested a brief rehearsal with lamp history and identified the original line, missing shot and 460→560 repair. It correctly distinguished a route ending with two lamps from a recovery ending with three. It requested two tools outside that trial’s allowed list. It described the displayed labels from trace evidence without inspecting images or listening. The project files retained their hashes. This is one qualitative trial.

### Handoff timing on a virtual display

All 24 stop and seat combinations reproduced the reference keys and 65,427 states counting repeated prefixes. These tests included 1,182 ticks of live input and ended before the next change. Eighteen of the 23 starts with a wait worked on the first attempt. Five needed a repeated press. In those five, a second trial after confirming focus and waiting 1.5 seconds worked first time. The focus check and delay changed together. The minimum delay and cause remain unknown.

The revised prompt showed which key was still missing in all three roles at the last forward stretch. Releasing all partial keys restored the full prompt. Completing the chord reproduced all 3,479 states in each run. Nine lesson tests and 24 picker combinations at six browser widths passed.

The dock prompt already reads AT THE DOCK RELEASE ALL KEYS on picture 3,770. A half-second pulse at the start of the lowering exercise produced one, 23 or 26 live ticks. All three reached the gallery at 4,062. Another three runs waited for a title change before timing the release. All three held for one live tick and reached the gallery. The six recordings reproduced their own 4,131 states each. Their timings differ from the script. Follow the visible cue after the start prompt clears.

### Paused links to a decision

The seven-second co-op reel opened at frame 76 with Red selected, Enter and Up visible and both options off. Offline Chromium tests on desktop and phone widths rejected 32 malformed fragments. In a 193-picture Willow Mill comparison starting at 438, picture 486 showed the correct pair of PNGs. Playback began at 0.8 seconds in the cut. The first changed stereo sample was 456,801 on the original timeline at picture 571. Checks at four widths included 26 invalid fragments, navigating browser history, switching soundtracks and copying without clipboard access.

### Continue a short attempt

A virtual keyboard takeover on the final walk in Lantern Run left 90 ticks without Amber’s grip or forward input. Resuming the original recording left the game unfinished. Replacing just tick 3,388 or just 3,389 still earned 560. Replacing both changed the rest of the run. Returning the second tick to the original controls restored the winning input file byte for byte. Comparing the one-tick and two-tick attempts, the first different state, picture and audio block were all at 3,390.

Separate synthetic edits removed two ticks of forward motion alone, grip alone for either player, or both for Amber without pointer input. Missing movement alone still earned 560. Each missed grip pair ended unfinished. A different early release at the dock changed 290 states before both runs reached the gallery at picture 4,062 and won 560. These observations apply to the tested timings.

The Willow Mill starter reproduced the same 386 PNGs and two stereo tracks as the earlier generated project for pictures 438–630. The only input difference between 11 and 12 borrowed ticks was at 485. Both the state and image first changed at 486. A second review covered the deadline at picture 2,700.

### How short can the brake tap be?

Two four-worker sweeps over 1–32 and 33–60 ticks at 474 agreed with an independent test borrowing the keeper’s brake from the winning recording. All 60 normalized input digests and complete state log digests matched. Durations 12–60 won. The first catch completed without retrying for lengths 44–60. Those 17 lengths produced the same final hash despite different histories. Importing 12 as a new case reproduced 2,741 states and won 30. A separate exact-release fixture won only at length two among lengths one to four.

### Inspect a timing search offline

Both 60 Hz Willow Mill batches with light history reproduced all 60 earlier input and state digests. The 32-trial report shrank from 62,438 to 16,440 JSON characters in brief form. All 66 selections in the two mill plots and six rescue timings matched their source reports at five browser widths down to 320 pixels. The plot uses the full report even when the terminal gets a summary.

In Lantern Run, Amber missed grip for two ticks as the pair began the final walk. Red’s brace at input 3,413 saved the run. At 3,414 it was too late. In the exported six-trial search the catches value rose from zero to one on picture 3,414 for the last successful response. It disappeared at the gallery entrance at 4,062. The rescued recording retained the original requirements and won 560. The first changed state, image and stereo block all came at picture 3,414. A later clip showed the unassisted drop at 3,740.

Moving the two-tick grip gap later found one failure at 3,692 and 22 wins from 3,695 through 3,758 in steps of three. Testing the two intervening inputs gave a failure at 3,693 and a win at 3,694. Another 17 consecutive starts from 3,762 to 3,778 all won. A gap at the initial lift can delay the gallery by two ticks and still earn 560. A short gap alone does not determine the outcome.

### Return the controls in a running game

On Linux the one-tick Red rescue and missed brace reproduced all 4,140 input samples and 4,141 state hashes per window. Both used injected keys in isolated virtual displays. A held Right Shift produced a press on input 3,390 and a release on 3,391. With no Shift the recording kept the original failure. Two longer interventions across a level change matched independent headless references for 4,250 inputs and 4,251 states each. One restored a held direction at 4,210 even though the source press was at 4,182.

The seven-second lesson kept identical MP4, stereo audio and 420-row frame mapping after the engine update. A 768-picture edit of the failed and rescued runs reproduced every PNG and 614,400 stereo sample frames from the paired cuts. Frame 457 selects Red’s last possible brace at input 3,413. The next picture shows the first differing state.

All 54 Lantern Run cases matched the earlier engine except elapsed time. The Slipstream and Line Twelve qualification runs matched 15,104 states across 14 cases. All 27 additional checks passed. Eight chained restarts in Line Twelve reproduced 4,002 resumed observations per engine. Under concurrent packaging the earlier build timed out after 250.075 ms on midnight at global tick 913. Serial verification passed for both builds with the same limits. The cause is still open.

### Linux authoring prerequisites

The [Ubuntu release job](https://github.com/obsessixnv/auteur/actions/runs/49508306351/job/152416153024) lacked FFmpeg. Removing `ffmpeg` and `ffprobe` from the local search path reproduced all three Alpine scenery errors and three skipped film reply tests. Restoring those two commands let all six pass in 114.6 seconds. The Linux release job now requests Ubuntu’s `ffmpeg` package for the headless authoring suite.

### Windows rule compiler paths

The [Windows M3 run](https://github.com/obsessixnv/auteur/actions/runs/49508306351/job/152416152333) failed before the cleanup assertion. TypeScript interpreted a canonical temporary path as `//?/D:/...` and reported missing source files. For an extended drive or network share the compiler now receives the ordinary Windows path after checking that both spellings resolve to the same directory. The private workspace lifetime and its success and refusal test stay unchanged. Local Linux checks exercise the compiler and diagnostics. The path conversion needs the Windows runner.

### Sunwake and camera framing

[Decision 0138](../decisions/0138-camera-framing.md) describes the new projection measurements. [Watch the crossing](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/docs/showcase/sunwake.mp4) or generate the [game](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/sunwake/README.md). The film alternates the close and chart recordings at the same global picture numbers. It has 1,740 frames of native gameplay and 29 seconds of stereo audio. The [still](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/docs/showcase/sunwake.png) matches the source PNG digest for picture 85.

Across 1,801 observations the two recordings agreed on dynamic poses, contacts and sound cues. Both scored 432. From picture 180 through the win at 1,512 all three centers stayed in frame in both views. The smallest measured margin was 138.67 pixels at picture 1,065 on the close route, on the 960×540 canvas. A separate rescue replay tapped C at 184. The close view was fully open by 211, pulled out before the break at 323 and returned by 480 after reconnection at 445.

The Linux package matched 15,187 states across seven recordings. Six recordings exercised 31 chained restarts. The timeout never reaches a save point. A silent 340-tick window run reached the first checkpoint at 323. A 60-frame offscreen PBR profile at 1280×720 on an RTX 3060 averaged 7.58 ms per draw and readback. The first 360 simulation ticks ran at a median 2,220 ticks per second, down from 2,681 before the changes. Neither measurement establishes live frame pacing or handling quality.
