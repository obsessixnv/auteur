# Decisions

Read later entries for changes to earlier ones. In particular, [0014](0014-host-sends-state.md) supersedes 0010 and [0016](0016-director-intents.md) moves every intent to the director's file. The night 3 notes distinguish the director's decisions from provisional choices.

| Decision | What it covers |
| --- | --- |
| [0001](0001-kernel-setup.md) | Run deterministic 60 Hz physics in a windowless Bevy world. |
| [0002](0002-snapshots.md) | Restore exact history by replay and use a cold fork for a fresh solver. |
| [0003](0003-m1-text-formats.md) | Read the original scenes, input logs, snapshots and tick hashes. |
| [0004](0004-world-file-format.md) | Give each authored value a stable key on one line. The format is provisional. |
| [0005](0005-live-edits.md) | Validate a complete diff before applying a live transaction. |
| [0006](0006-script-runtime.md) | Embed V8 and use libm for deterministic rule math. |
| [0007](0007-rules.md) | Compile and replace TypeScript rules together at a tick boundary. |
| [0008](0008-agent-interface.md) | Share a running session across the live and MCP command interfaces. |
| [0009](0009-judges-and-intents.md) | Measure distances, sliding, gaps and joint limits. Require evidence. |
| [0010](0010-two-peers.md) | Record the original input replay experiment, superseded by 0014. |
| [0011](0011-platform-stand-in.md) | Test rooms, lobbies and voice against a local platform stand-in. |
| [0012](0012-author-api-v2.md) | Expose body geometry, contacts, values, commands, views and outcomes to rules. |
| [0013](0013-named-inputs.md) | Log named actions per player with values and press and release edges. |
| [0014](0014-host-sends-state.md) | Let the host send state while clients predict their own bodies. |
| [0015](0015-play-mode.md) | Run the game in a window, map keys and record inputs for replay. |
| [0016](0016-director-intents.md) | Keep intents, anchors and tolerances together and require the world completion line. |
| [0017](0017-rule-guard.md) | Reject state outside rules at load and stop overdue callbacks by name. |
| [0018](0018-engine-timings.md) | Measure the one-second reload budgets inside the engine. |
| [0019](0019-review-records.md) | Compare two films and save an approval or rejection locally. |
| [0020](0020-loopback-play.md) | Run two windows over loopback and map Linux and Windows controllers. |
| [0021](0021-lag.md) | Measure 40 and 100 ms one-way delay with a fixed 60 Hz simulation. |
| [0022](0022-author-test.md) | Record a fresh author's MCP session and the guide gaps it exposed. |
| [0023](0023-models.md) | Validate static glTF looks and define capsule dimensions. |
| [0024](0024-sound.md) | Deliver named, tick-stamped sound events and play local PCM clips. |
| [0025](0025-profiling.md) | Time simulation, drawing and individual systems, and count transport bytes. |
| [0026](0026-physical-hold.md) | Drive a physical grip from the director's hold and choose solver substeps. |
| [0027](0027-decision-queue.md) | Measure alternative fixes independently and record a director's choice. |
| [0028](0028-scale.md) | Generate three sizes of moving worlds and compare complete tick traces. |
| [0029](0029-binary-state.md) | Send changed body fields relative to a confirmed snapshot at a reduced rate. |
| [0030](0030-pointer.md) | Record clicks and text, and show rule-created controls in films and play. |
| [0031](0031-second-spread.md) | Test four more games in separate processes through the author interface. |
| [0032](0032-highlights.md) | Select five seconds of contact starts and fast motion from a replay. |
| [0033](0033-angular-velocity.md) | Control angular velocity from rules while keeping judge coverage. |
| [0034](0034-walking.md) | Measure a five-step gait, including foot height, slide, stance and balance. |
| [0035](0035-shapes.md) | Rebuild local glTF geometry deterministically from shape prompts and seeds. |
| [0036](0036-ci-artifacts.md) | Build and replay the Linux and Windows programs before saving them as CI artifacts. |
| [0037](0037-motor.md) | Request torque-limited hinge goals and apply external loads in newtons. |
| [0038](0038-party.md) | Share a two-button control scheme across three co-op physics games. |
| [0039](0039-lit-materials.md) | Draw stable directional shadows and store per-body roughness alongside colour. |
| [0040](0040-author-trial.md) | Time fresh authors through verified cold wins and losses on a single revision. |
| [0041](0041-input-admission.md) | Hold a jitter reserve and preserve short controls while the player joins. |
| [0042](0042-motor-math.md) | Evaluate hinge errors with portable math and compare every loaded tick across systems. |
| [0043](0043-gait.md) | Check force-driven strides and a full stop on a measured ten-metre course. |
| [0044](0044-operators.md) | Gate game actions on a physical reach or lean from the player's figure. |
| [0045](0045-loopback.md) | Give each local guest a seat and verify every guest's final frame against the host. |
| [0046](0046-sky.md) | Give every view the same world-fixed sky and a warm key with cool fill. |
| [0047](0047-join-history.md) | Preserve short gestures during a join and start a held stick on the first usable state. |
| [0048](0048-ball-motors.md) | Apply a single torque cap to a spherical joint and measure the impulse on both ends. |
| [0049](0049-trail.md) | Require five successive turns, supported steps on four boards and the same result on shifted floors. |
| [0050](0050-courses.md) | Choose among three courses in each game, with new coordination challenges and locally synthesised cues. |
| [0051](0051-hiker.md) | Bind a continuous low-polygon suit to the thirteen physical parts using rest centres from joint anchors. |
| [0052](0052-isolate.md) | Dispose V8 at the last context and verify process exit after the final answer in both builds. |
| [0053](0053-windows-measurements.md) | Reuse the Windows native build for T4 and T5 and move the script benchmark and trace upload with them. |
| [0054](0054-half-turn.md) | Choose the same direction for either quaternion sign at a half turn. |
| [0055](0055-cues.md) | Signal gusts before they build and follow the final throw to its actual destination. |
| [0056](0056-riser.md) | Lift the rear toe before the knee travels over the step and measure both footfalls. |
| [0057](0057-impact.md) | Predict first contact when both ends of a joint are falling to prevent torn joints and false rebounds. |
| [0058](0058-rolling.md) | Cover delayed impacts and base capsule contact reuse on local travel across a fixed surface. |
| [0059](0059-recovery.md) | Start the recovery clock at impact, test against a passive fall and repeat without resetting the body. |
| [0060](0060-scripted-teams.md) | Compare teams acting on the same captions with matched reaction times and keep every replay. |
| [0061](0061-effects.md) | Draw dust and sparks from one launch per event, including after a restore or a late join. |
| [0062](0062-live-captions.md) | Count live bodies and joints and report clipped captions through both agent interfaces. |
| [0063](0063-draw-order.md) | Preserve the order of opaque draws so overlapping faces stay the same colour. |
| [0064](0064-hosted-tests.md) | Run one test per hosted worker at a time and isolate the Ubuntu library install from unrelated indexes. |
| [0065](0065-press.md) | Straighten the elbow during recovery and check every landing in an uninterrupted series of ten. |
| [0066](0066-finales.md) | Choose a longer highlight that includes the result, with timed sound and repeatable pictures. |
| [0067](0067-jubilee.md) | Measure a full tick, four animated hikers and 500 moving bodies through synchronous 1080p readback. |
| [0068](0068-readback.md) | Reuse the GPU staging buffer and two returned CPU allocations across frames. |
| [0069](0069-instances.md) | Share identical geometry and materials and preserve the order of overlapping instances. |
| [0070](0070-unseen.md) | Freeze the unseen briefs and distinguish one author per game from immediate success on the first input files. |
| [0071](0071-windows-rendering.md) | Keep both Windows rendering runs within the existing CI job budgets. |
| [0072](0072-breaks.md) | Match every deliberate break to the specific failing tests and restore the original files between runs. |
| [0073](0073-highlight-boundary.md) | Bound a highlight by the recording, hold the score for 60 more frames and retire an obsolete soundtrack. |
| [0074](0074-moving-centres.md) | Compare all 500 centres against the same stage without movers and reject a bright cover. |
| [0075](0075-contact-impulse.md) | Measure contact impulse once per substep and clear the gravity increment left over after sleep. |
| [0076](0076-carry.md) | Lift a loose box from a rack, measure both carriers and leave it free on a table. |
| [0077](0077-vacant-seats.md) | Reuse a vacant local seat with fresh queues and number inputs per connection. |
| [0078](0078-soak.md) | Run a real hour with four guest processes over loopback and compare a separate simulation from the seed. |
| [0079](0079-wake-replays.md) | Clear sleeping increments for bodies with mass or force inputs and preserve density-only replays. |
| [0080](0080-turnover-evidence.md) | Match the hour to an independent trace and show the first three changes of driver in a cutaway film. |
| [0081](0081-motion-replay.md) | Recompute movement and contact counts outside networking and require a view on every tick after startup. |
| [0082](0082-interrupted-input.md) | Release a guest's pending inputs on an interrupted socket read and reject a stale socket after rejoining. |
| [0083](0083-rack-depth.md) | Match the shoulder reach and squat to the box on its rack and test both loads across the supported depth. |
| [0084](0084-rack-replay.md) | Recreate each shifted start in text and compare all tick hashes with the in-memory delivery test. |
| [0085](0085-contact-refresh.md) | Recompute contact geometry each tick when a world requests fresh contacts and check the lowest corner of each loaded shoe. |
| [0086](0086-first-launches.md) | Count every launcher invocation in a fresh ten-brief trial, including unnamed previews and unsuccessful starts. |
| [0087](0087-review-sound.md) | Add the authors’ own cues to the review films and verify unchanged video and the decoded sound. |
| [0088](0088-complete-evidence.md) | Check MCP request order, elapsed ticks, replies and file stability through process exit, then replay each observed state. |
| [0089](0089-fanfare.md) | Test a separate Fanfare course that requires the basket to visit each low bell between rooftops. |
| [0090](0090-duet.md) | Keep the balloon low while the basket rises and count every visible part of each bell. |
| [0091](0091-flat-balance.md) | Repeat the original flat walk, torque and stance tests after small changes to the floor and starting position. |
| [0092](0092-steering.md) | Steer a free walking rig with live steps and measure motion and balance on twenty seeds. |
| [0093](0093-textured-models.md) | Check three texture maps and real dimensions, reduce a mesh and fit a collider before importing it. |
| [0094](0094-reference-judge.md) | Compare every film frame with reference art or a written proposal and keep the agent’s assessment distinct. |
| [0095](0095-story-time.md) | Seek timed views, subtitles, actor input and sound by replaying the recorded prefix. |
| [0096](0096-shared-audio.md) | Mix music, ambience and spatial cues in every window and in recorded films. |
| [0097](0097-summit.md) | Check airborne running, a real gap, a high ledge, a slope and a push while the player walks. |
| [0098](0098-light.md) | Light materials from the visible sky and compare six effects on the same view. |
| [0099](0099-dialogue.md) | Store a conversation as a branching script with translated choices and consequences in the world. |
| [0100](0100-play-notes.md) | Save an observation from a paused game with its picture and exact state for review and MCP. |
| [0101](0101-porter.md) | Fit body sizes and joints to a glTF skeleton and draw the weighted mesh on the simulated parts. |
| [0102](0102-rays.md) | Trace nearby light and shadow with hardware ray queries in Bevy's renderer. |
| [0103](0103-clips.md) | Bind model rotation tracks to the joint motors through a timeline. |
| [0104](0104-turning.md) | Predict the arc of a turning jointed assembly before it reaches a static surface. |
| [0105](0105-build.md) | Build two relocatable game folders from checked native runners and a single game. |
| [0106](0106-depot.md) | Give each item in a railway prop kit its own tested model and use one material atlas. |
| [0107](0107-detail.md) | Select a checked lower triangle count from the projected size of a rigid model. |
| [0108](0108-seated.md) | Signal remembers seated motor goals after the clip and lets a later gesture take over its own joints. |
| [0109](0109-alarms.md) | Reuse an earlier watchdog alarm and identify where a deadline expired. |
| [0110](0110-yard.md) | Compare four independent players in one freight yard with three visual treatments. |
| [0111](0111-loose.md) | Predict the approach of unjointed loads before a thin surface moves inside them. |
| [0112](0112-levels.md) | Carry named values between levels and resume a checkpoint by replaying the controls. |
| [0113](0113-two-players.md) | Route keyboard and controller actions to independent players sharing a window. |
| [0114](0114-freight.md) | Require two players to agree on each new step under a freely supported parcel. |
| [0115](0115-corner-resistance.md) | Preserve the wind replay while damping sustained rolling over a single corner. |
| [Authoring MVP](authoring-mvp.md) | Create and compare local game projects with versioned TypeScript extensions. |
| [0116](0116-source-index.md) | Rebuild a project graph with typed rule references and optional game-defined groups. |
| [0117](0117-trace.md) | Observe campaign contacts and outcomes alongside replay pictures without disturbing the simulation. |
| [0118](0118-trials.md) | Compare isolated game revisions in bounded batches on identical recordings. |
| [0119](0119-tools.md) | Publish game-defined replay checks through enabled extension manifests. |
| [0120](0120-assets.md) | Trace shared media back to each model and level before replacing it. |
| [0121](0121-film-notes.md) | Carry frame-specific feedback from an offline film comparison back to an agent. |
| [0122](0122-scene-edits.md) | Publish reversible scene moves through one checked source transaction. |
| [0123](0123-coop-steering.md) | Coordinate footsteps around a physical obstacle in a copy of Relay. |
| [0124](0124-film-writer.md) | Overlap one picture save with the next draw and propagate write failures. |
| [0125](0125-gestures.md) | Convert timestamped 2D joint observations to verified game input without a camera or provider at runtime. |
| [0126](0126-shared-textures.md) | Reuse validated worlds, decoded PNG pixels and identical texture uploads during campaign loading. |
| [0127](0127-playtest.md) | Let a player take over from a recording or start fresh using pictures, a pointer and optional keys. Verify the take independently. |
| [0128](0128-soundcheck.md) | Compare a replay's film soundtrack with the same mix minus one named sound. |
| [0129](0129-night-crossing.md) | Build and test a hinged cable car, a shared physical task with scored recovery. |
| [0130](0130-gesture-clips.md) | Try a short gesture in one player's recorded route and resume the original controls. |
| [0131](0131-local-release.md) | Build from an editable ZIP and qualify the extracted native game before local handoff. |
| [0132](0132-control-layout.md) | Find a runtime caption or control under a screen point and relate it to recorded player observations. |
| [0133](0133-gameplay-reels.md) | Cut verified gameplay into a local film and map every output frame to the recorded case and source picture. |
| [0134](0134-firefly-junction.md) | Build a co-op railway from an empty project and keep both players’ recoveries playable. |
| [0135](0135-willow-mill.md) | Catch three lanterns with a torque-limited wheel, measured braking and a recoverable miss. |
| [0136](0136-lantern-run.md) | Deliver a fourth lamp using separate drive and lift controls, with two recoverable handoffs. |
| [0137](0137-arm-capture.md) | Fit marker observations to physical shoulder and elbow targets and check the measured motion. |
| [0138](0138-camera-framing.md) | Find camera framing failures from a replay and compare two playable views of one voyage. |
| [0139](0139-rift-courier.md) | Compare a refinery rescue flight across a native package and a standalone WebGL renderer. |
| [0140](0140-lighting.md) | Set level lighting and animate surfaces from simulation time in the PBR player and films. |
| [0141](0141-breakwater.md) | Exercise a jointed crane and a falling structure under load with explicit stability checks. |
| [0142](0142-axial-links.md) | Use the transverse moment for capsule links with axial distance anchors. |
| [0143](0143-motion-limits.md) | Report the first failing tick and worst body or joint when a replay exceeds a case’s motion limits. |
| [0144](0144-window-pacing.md) | Hold the opening pose while the window starts, measure update intervals and offer balanced PBR. |
| [0145](0145-scenery-collision.md) | Keep a static prop visible while excluding it from collisions and gap measurements. |
| [0146](0146-collision-trials.md) | Investigate a motion failure by replaying the same input with one nearby static collider disabled per trial. |
| [0147](0147-opening.md) | Wait for the opening shaders, prepare soft particles and report slow gameplay separately from startup. |
| [0148](0148-surface-queries.md) | Measure the nearest solid along a segment from a rule using the physics poses at the start of the tick. |
| [0149](0149-instrumented-player.md) | Drive one running game from selected values and dynamic poses, then check every reading against a replay. |
| [0150](0150-rigid-parts.md) | Declare an exact number of connected pieces in one rigid glTF primitive. |
| [0151](0151-panorama.md) | Project a distant landscape into the sky and filter the same image for ambient light and reflections. |
| [0152](0152-offscreen-lifetime.md) | Preserve the first Linux graphics instance while concurrent offscreen views draw and exit. |
| [0153](0153-mounted-models.md) | Draw articulated visual parts from a physical parent and inspect their exact poses on a recorded frame. |
| [0154](0154-visual-spans.md) | Stretch a visual model between two moving attachments and measure each visible section. |
| [0155](0155-screen-artwork.md) | Draw transparent screen artwork from a checked PNG and inspect value-driven gauges on replay. |
| [0156](0156-window-checkpoints.md) | Let a campaign window present the checkpoint frame while one writer flushes the file. |
| [0157](0157-reaction-time.md) | Replay a response at different delays after a cue and compare with holding the previous inputs. |
| [0158](0158-spray.md) | Replay short bursts of directional spray with both opaque and translucent particles. |
| [0159](0159-save-transfer.md) | Carry progress to a separate project only after both versions earn and reopen the same checkpoint. |
| [0160](0160-lamp-depth.md) | Keep the local light grid independent of previous frames when seeking to a picture. |
| [0161](0161-fitted-heading.md) | Turn all thirteen fitted colliders about the pelvis at spawn. |
| [0162](0162-replay-diff.md) | Find the first change in player input, trace its timing and watch two runs together. |
| [0163](0163-proximity.md) | Measure current signed separation and the two surface points from an immutable pose snapshot. |
| [0164](0164-weather.md) | Draw windblown rain and ash that follow the scene clock in live play and at any film cut. |
| [0165](0165-look.md) | Record relative mouse motion, a second stick and additional controller buttons as named player actions. |
| [0166](0166-campaign-models.md) | Reuse a validated model across worlds during one campaign load. |
| [0167](0167-whole-recordings.md) | Compare a full playthrough with its standalone game and optional original state log. |
| [0168](0168-emissive-maps.md) | Prepare a masked emission image once for each pair of colour and finish maps in a batch. |
| [0169](0169-panorama-overlap.md) | Blend the rear join of a full sky across an optional angular band. |
| [0170](0170-mist.md) | Integrate windblown mist and nearby light volumes up to the nearest opaque surface. |
| [0171](0171-ready.md) | Check independent campaign meshes concurrently and reuse live textures through a scene cut. |
| [0172](0172-relief.md) | Read surface depth from the red finish channel for view-dependent parallax. |
| [0173](0173-capsule-shadows.md) | Anchor a local contact shadow to the pose of a moving body. |
| [0174](0174-prewarm.md) | Prepare texture levels for later chapters while the play window opens. |
| [0175](0175-additive.md) | Draw luminous strokes over the scene with a replayable brightness envelope. |
| [0176](0176-sampling.md) | Preserve surface detail at grazing angles in PBR mode. |
| [0177](0177-framing.md) | Check whether a moving target stays in frame and which visible meshes obstruct it. |
| [0178](0178-window-errors.md) | Return the first failed rule or drawing error after a play window closes. |
| [0179](0179-light-order.md) | Accumulate clustered lights in stable authoring order on the GPU. |
| [0180](0180-edit-lookup.md) | Resolve stable IDs once during a large nonstructural group of body edits. |
| [0181](0181-projectors.md) | Project a coloured pattern across opaque surfaces and intervening air. |
| [0182](0182-texture-working-set.md) | Make room in the shared PNG table as a campaign introduces new scenery. |
| [0183](0183-shared-preview.md) | Share identical colour images across meshes in a local editor preview. |
| [0184](0184-lens-angles.md) | Measure camera pitch and turns even when the subject stays visible. |
| [0185](0185-journey-reel.md) | Film selected ranges of a full campaign while checking the entire recording. |
| [0186](0186-additive-pipelines.md) | Prepare hidden additive materials while the game window opens. |
| [0187](0187-solid-emission.md) | Let a lit solid go dark while the surface stays visible. |
| [0188](0188-standby-mips.md) | Refill prepared texture levels during play within a 32 MiB allowance. |
| [0189](0189-ripples.md) | Disturb wet surfaces with repeatable rain strikes before lighting. |
| [0190](0190-point-shadows.md) | Shadow a carried light or a fixture with six local views. |
| [0191](0191-focus.md) | Pull focus between moving subjects while keeping the interface sharp. |
| [0192](0192-rigid-uploads.md) | Move a rigid mesh to the renderer after calculating its bounds once. |
| [0193](0193-staged-images.md) | Upload rows of later campaign textures between draws. |
| [0194](0194-additive-images.md) | Reuse masked light textures across chapter changes. |
| [0195](0195-decals.md) | Project cuts, painted patterns and luminous inlays onto opaque surfaces. |
| [0196](0196-focal-plane.md) | Measure the estimated blur of an actor or a prop at delivery resolution. |
| [0197](0197-framing-window.md) | Inspect one shot of a continuous recording while checking every state. |
| [0198](0198-triggers.md) | Read both analogue triggers as independent recorded actions. |
| [0199](0199-framing-group.md) | Check up to six subjects in one verified camera replay. |
| [0200](0200-panel-resolution.md) | Give screen lettering up to 8,388,608 source pixels per sheet. |
| [0201](0201-live-uploads.md) | Send prepared texture rows on the first frame that needs them. |
| [0202](0202-panel-reuse.md) | Reuse the last campaign panel sheet while a level still owns it. |
| [0203](0203-span-travel.md) | Move the two ends of a drawn span independently in their own local frames. |
| [0204](0204-vertex-rows.md) | Write common mesh layouts one vertex at a time during district changes. |
| [0205](0205-shared-trials.md) | Load a campaign and compile its rules once for independent input trials. |
| [0207](0207-player-mouse.md) | Turn the camera while moving and holding mouse buttons in a recorded playtest. |
| [0208](0208-software-capture.md) | Complete one picture at a time on the Windows software renderer. |
| [0209](0209-window-shaders.md) | Prepare opaque, depth and shadow variants before the player sees a hidden mesh. |
| [0210](0210-level-entry.md) | Release old history, prepare the next sheet and report both sides of a level change. |
| [0211](0211-visual-journeys.md) | Record a long visual playtest and carry its duration and state hashes through to a packaged game. |
| [0212](0212-reversible-edits.md) | Stage pure poses, value changes and camera edits with a reversible log before touching physics. |
| [0213](0213-numeric-transport.md) | Carry named values and frequent pose commands as doubles across the script boundary. |
| [0214](0214-playtime.md) | Measure time in a campaign without conflating neutral input, idle time and agent deliberation. |
| [0215](0215-windows-lighting.md) | Test compiler-optimised shaders on the Windows software lighting job with the same pixel checks. |
| [0216](0216-panel-edges.md) | Stop a magnified panel from sampling adjacent artwork while preserving gradients and fills. |
| [0217](0217-case-reel.md) | Film a saved campaign using its declared length, including the quiet stretch after the last input. |
| [0218](0218-journey-audio.md) | Let a player hear a full campaign and verify each clip against a continuous replay. |
| [0219](0219-large-imports.md) | Scale up the mesh reader for large worlds while checking the original bytes at every reference. |
| [0220](0220-journey-stills.md) | Extract lossless campaign pictures in one replay and compare every state with the original visit. |
| [0221](0221-profile-import.md) | Separate load and run timings and read large mesh inventories with bounded parallelism. |
| [0222](0222-field-of-view.md) | Let a rule change a camera's field of view with its position and aim. |
| [0223](0223-input-responses.md) | Follow button presses through a verified replay using selected state values. |
| [0224](0224-delivery-traces.md) | Verify a package with its outcome fields, inputs, events and audio while retaining every state hash. |
| [0225](0225-repeated-cues.md) | Find one-shot sounds triggered on consecutive pictures and inspect the rule state at each end. |
| [0226](0226-static-poses.md) | Skip wake and joint work for pose edits in worlds made entirely of static props with collision off. |
| [0227](0227-impact-poses.md) | Measure the distance from each part of a moving weapon to a target when a value changes. |
| [0228](0228-camera-opacity.md) | Open the camera's view through a rigid object while keeping its shadow, light and collision. |
| [0229](0229-small-release.md) | Strip symbols at link time to reduce the fixed cost of shipping a native game. |
| [0230](0230-reearn-checkpoint.md) | Re-earn a checkpoint after adding props or values and report the first change in an old observation. |
| [0231](0231-camera-grade.md) | Set exposure and saturation from recorded values and restore the exact grade on a seek. |
| [0232](0232-deforming-mesh.md) | Let 2–64 recorded pivots pose a weighted glTF mesh without changing physics. |
| [0233](0233-windows-camera-shaders.md) | Apply the lighting job's DX12 shader settings to the camera tests on Windows. |
| [0234](0234-posed-sightlines.md) | Trace camera rays through a moving garment at its recorded pose. |
| [0235](0235-launch-timing.md) | Measure game launch through the first submission after graphics preparation, including checkpoint replay and the active adapter. |
| [0236](0236-baked-occlusion.md) | Give stone grooves, cloth folds and other cavities their own diffuse visibility map. |
| [0237](0237-architecture.md) | Build metric structures in two passes and check openings, material scale and silhouettes from matched cameras. |
| [0238](0238-motion-and-combat.md) | Sweep the moving blade against posed targets, keep a planted foot fixed and commit the response on the contact tick. |
| [0239](0239-material-impacts.md) | Turn confirmed contacts into directional liquid, chips, metal sparks, drying deposits and optional spatial cues. |
| [0240](0240-camera-survey.md) | Sample posed surfaces, occlusion and UV scale at the player's camera during a native replay. |
| [0241](0241-art-direction.md) | Check the design brief against actual player images and trace findings to the asset and source line. |
| [0242](0242-motion-clips.md) | Import and retarget timed glTF poses, transfer signed travel to the controller and solve grips and planted feet. |
| [0243](0243-irradiance.md) | Bake sky visibility and one diffuse reflection into a reusable directional field for moving subjects. |
| [0244](0244-metric-swatches.md) | Specify a material in metres and bake colour, grain, roughness, metal, cavities and shallow relief together. |
| [0245](0245-matched-pictures.md) | Drag across two verified native pictures from the same camera, with optional state equality and original PNGs. |
| [0246](0246-stable-reflections.md) | Reflect the visible scene on metal and polished stone without accumulating earlier images. |
| [0247](0247-district.md) | Connect three walkable routes and measure actual treads, headroom and sightlines in the finished architecture. |
| [0248](0248-local-blood-display.md) | Choose full, reduced or hidden blood for one local player or recording while preserving sounds, inputs and state. |
| [0249](0249-receiver-local-stains.md) | Bind an impact mark to a moving rigid receiver, including across replay, removal and late join. |
| [0250](0250-aimed-light.md) | Aim narrow lights, keep the shadow maps separate and bake their diffuse reflection with the rest of the room. |
| [0251](0251-timing-distributions.md) | Report p50, p95, p99 and the slowest sampled tick separately for gameplay and synchronous picture reads. |
| [0252](0252-follow-camera.md) | Keep free movement, eye clearance and a switchable opponent lock on a replayable third-person camera. |
| [0253](0253-impact-vertex-uploads.md) | Pack projected deposits in a single pass and move complete impact meshes during extraction. |
| [0254](0254-software-reflections.md) | Use the coherent reflection pass on Microsoft Basic Render Driver. |
| [0255](0255-wardrobe.md) | Dress the combat humanoid with generated equipment and leave every state hash unchanged. |
| [0257](0257-opponent-decisions.md) | Opponents observe visible cues after a delay and coordinate attack turns. |
| [0258](0258-panel-offset.md) | Track a projected point with passive artwork and clip the displayed tile and the measured rectangle together. |
| [0259](0259-combat-instances.md) | Give each copy of a combat rig independent body references and per-opponent hit history. |
| [0260](0260-weather-shelters.md) | World-space shelters keep rain, ash and ripple effects out of covered rooms. |
| [0261](0261-belfry.md) | A bronze profile drives geometry, moving parts, contact and spatial sound. |
| [0262](0262-player-pad.md) | Playtests drive the window mapping with two sticks, analogue triggers and buttons. |
| [0263](0263-paving.md) | Lay worn flagstones and bed the edges to break up repeated highlights. |
| [0264](0264-deforming-stains.md) | Keep marks on a moving patch of weighted cloth through a bend. |
| [0265](0265-shoulder-camera.md) | Let a deliberate turn shorten the camera arm in tight quarters. |
| [0266](0266-skyline.md) | Build a layered skyline with cloud light, distant silhouettes and fitted roofs. |
| [0267](0267-clearance.md) | Bake stationary art into an immutable sight mask for headless camera queries. |
| [0268](0268-wardrobe-sway.md) | Opt-in hanging pivots let dressed cloth trail the body without changing the fight. |
| [0269](0269-policy-recordings.md) | A local Python policy reads the running game and authors an ordinary recording without a window. |
| [0270](0270-trimmed-digits.md) | `digits NAME N right` drops leading zeros and keeps each digit in its cell. |
| [0271](0271-mount-colour.md) | A mounted part takes `colour` with the same meaning as a body. |
| [0272](0272-glazing.md) | Cut and paint stained glass from one drawing and check its visibility from the quay to the chapel. |
| [0273](0273-warp-textures.md) | Use direct sky and material bindings on software DX12 and give camera tests their own Windows job. |
| [0274](0274-runtime-identity.md) | Compare the selected engine with native source inputs before starting a project. |
| [0275](0275-pitch.md) | Control the opening and target angles independently in a shoulder camera. |
| [0276](0276-sun-wheel.md) | Draw measured gauges and switch a named opponent strip from world values. |
| [0277](0277-screen-review.md) | Label the pictured revision and render a selection at the requested resolution. |
| [0278](0278-scenery.md) | Mount static art under an existing stationary body while preserving recorded play. |
| [0279](0279-architecture-cache.md) | Reuse unchanged assemblies and generated maps during architecture edits. |
| [0280](0280-timed-actions.md) | Let a fighter make a timed, interruptible action with no attack or defence. |
| [0281](0281-moving-barriers.md) | Sweep a moving or hinged box against weapons and push fighters along its path. |
| [0282](0282-combat-interception.md) | Test a free projectile against the moving surfaces of a melee exchange. |
| [0283](0283-shoulder-angle.md) | Choose the free camera shoulder in a rule |
| [0284](0284-support-shift.md) | Carry both planted feet on a shared translating surface |
| [0285](0285-assembly-inputs.md) | Rebuild only assemblies mentioning changed definitions or finishes |
| [0286](0286-runner-handle.md) | Keep the original output handle while sealing a native game |
| [0287](0287-material-queue.md) | Schedule meshes that share a material together during import |
| [0288](0288-group-scale.md) | Resize a group or named carving about its seat |
| [0289](0289-spotlight-budget.md) | Light longer routes with 64 fixed spotlights |
| [0290](0290-broken-paving.md) | Split flagstones with a shared grain and continuous support |
| [0291](0291-mineral-deposits.md) | Bake wet rings and mineral crust into stone maps |
| [0292](0292-local-mist.md) | Clip lit local mist at the lens and visible surfaces |
| [0293](0293-mesh-connectivity.md) | Count welded mesh components as triangles arrive |
| [0294](0294-mip-rounding.md) | Reuse exact sRGB rounding while filtering textures |
| [0295](0295-campaign-reads.md) | Read adjacent sets of campaign meshes together |
| [0296](0296-hidden-panels.md) | Prepare a hidden interface before the first lock |
| [0297](0297-concept-review.md) | Compare a concept with native journey pictures |
| [0298](0298-window-drawing.md) | Overlap native window drawing and input |
| [0299](0299-stone-returns.md) | Keep chipped stone dense along the break |
| [0300](0300-stain-coverage.md) | Keep a stain continuous across carved stone |
| [0301](0301-lens-clarity.md) | Bring out fine detail in a moving shot |
| [0302](0302-generator-inputs.md) | Reuse the painter after a geometry edit |
| [0303](0303-architecture-attachments.md) | Check attached ornament across rigid drawings |
| [0304](0304-splash-angle.md) | Shape a splash by its angle of arrival |
| [0305](0305-framing-clearance.md) | Keep room around a subject |
| [0306](0306-loading-window.md) | Show the cover while loading the game |
| [0307](0307-attachment-order.md) | Check the easy joints first |
| [0308](0308-fitted-paving.md) | Fit paving around irregular stones |
| [0309](0309-package-inventory.md) | Check independent files in parallel before opening a packaged game |
| [0310](0310-vertex-paint.md) | Paint the corners of a model in linear light |
| [0311](0311-heartwood.md) | Follow the grain around knots in weathered wood |
| [0312](0312-mounted-stains.md) | Choose a fixed attachment to receive contact marks |
| [0313](0313-check-traces.md) | Record only the observations a campaign check reads |
| [0314](0314-ground-fog.md) | Keep fog in the valley and clear the air above the roofs |
| [0315](0315-survey-views.md) | Survey several authored cameras in one replay |
| [0316](0316-stone-treads.md) | Wear down the leading edge of a busy stone tread |
| [0317](0317-paint-order.md) | Paint the largest tiles first and preserve the order of results |
| [0318](0318-survey-faces.md) | Find a drawing feature from a picture |
| [0319](0319-filmed-result.md) | Resolve case outcomes after the last cut |
| [0320](0320-binary-mips.md) | Filter power-of-two maps on exact texel boundaries |
| [0321](0321-combined-mist.md) | Combine local mist across adjoining drawings |
| [0322](0322-lighting-study.md) | Compare lighting on the same poses in one replay |
| [0323](0323-recess-wash.md) | Trace nearby surfaces to stain sheltered joints across material boundaries |
| [0324](0324-sky-detail.md) | Concentrate panorama detail on one distant object |
| [0325](0325-ashlar.md) | Carry a chip around the edge of a dressed stone |
| [0326](0326-one-game.md) | Keep one active game alongside reusable tooling |
