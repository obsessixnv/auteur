# Editing this game with Auteur

Read PLAY.md and the checklist in AGENTS.md first. The examples below use several different games.

## Choose a recording

For a project created by `--capture` or `import-recording`, check `imported_case` in `./game inspect --view brief`. It can name a case on a later page. Use that exact name with `--case`. This local hint requires a matching case and input digest in .auteur/recording.json. Recheck the recording after editing rules or changing engines.

`./game inspect --view brief` lists the level files, enabled extensions, rules and up to twelve recordings. The default is the first case in auteur.json. The totals cover all cases. Ticks are the sum of their recorded lengths, independent of the computer's replay speed. A null stage means a campaign from the opening. Other cases start in a single stage. The first page starts at zero. Pass `next` as `--start` until null. Use `--limit` for 1–64 rows. Run `./game inspect --case NAME` to see the recording's input file, expected outcome, required events and reasons for its checks. The unfiltered `./game inspect` includes the full extension definitions. Project MCP accepts the same fields.

To add a reusable capability use `./game extend name` then edit extensions/name/name.ts. Each extension declares an API, an integer version and exact dependency versions.

For the project MCP server use this directory's absolute game executable with argument mcp. For one live stage use world-mcp --stage NAME. The equivalent line-based command is live --stage NAME. Restart a live session after changing the list of sources. Existing source edits reload on sync. Checkpoint files, local versions and generated imports stay in .auteur. Use version control for long-term storage.

## Check the player's view against the design

Put a format 1 `art-direction.json` in the project. Describe `place`, `intent`, named `subjects` with `ids` and `purpose`, and the `views` that must sell the design. A view can be `{"tick":60,"read":"Find the bell above the gate.","focus":"bell","checks":{"bell":{"min_visible_pct":85,"min_area_pct":2,"min_edge_luma":18}}}`. Use `"render":"geometry"` for a blockout without lighting. Omit colour limits in that mode.

Run `./game art --case smoke --out ../inspection` with a fresh folder outside the project. Open its index.html and use Visibility to identify the blocker. Click a face in Colour scale or Normal scale to locate the asset and authored line. Change one thing, then run the same case again. The project MCP tool `art` accepts `case`, optional `brief`, `baseline` and `view` (`brief` or `full`). Use the full report to inspect the lens, competing lights, copies and texture allocations. Always inspect the original image and the surrounding motion before deciding whether the design works.

## Keep decorations out of the simulation

For a rigid assembly with several disconnected pieces in one glTF primitive, put the exact count in the recipe, for example `parts 5`. The default is one. Identical vertex positions join pieces. Independent motion needs separate bodies.

Use `24.collision off` for a static prop such as an instrument or a lamp that should never block motion. It keeps its ID, shape, pose, model and lighting. It has no collider, contacts or physical gap measurement. Omit the line to restore collisions. Dynamic bodies always need a collider.

## Measure ground or camera clearance

Use `const p = car.position; const road = w.raycast(p, {...p, y: p.y - 2}, [car.id])` to look two metres down while excluding the car. A hit gives `id`, `point`, `normal` and `distance` in metres. A miss returns `undefined`. All rules see the same start-of-tick colliders. Both ends count and ties use the smaller stable ID. A start inside the shape gives zero distance and a zero normal. Use distinct finite endpoints. Leave decorative bodies out of the query with `collision off`.

To reproduce a measurement use `./game raycast --case clean --at 168 --origin camera --target body:3`. The project MCP tool `raycast` takes the same fields. Endpoints accept `camera`, `look`, `x,y,z`, `body:ID` or `body:ID@x,y,z` for a point in the body's local frame. With a negative first coordinate use `--origin=-2,5,0`. Starting inside a body counts, so pass `--ignore 3,42` to look past both parts. Add `--baseline NAME` for a pinned version. The query checks the replay hash and returns the first solid or `hit: null`. Use `hit.authored` to find the original source lines. Rules can replace an ID or create one with no corresponding declaration. Use `sightline` for approximate screen framing over a range and a film for visible obstructions.

## Catch impossible motion in a winning replay

Add a `physics` object to a case in auteur.json. Choose the limits that matter for that game. The following example checks a cable and its load for 750 ticks.

```json
{
  "inputs": "takes/clean.log",
  "ticks": 750,
  "expect": "won",
  "physics": {"spin": 90, "anchor_error": 0.12}
}
```

- `speed` measures linear speed in m/s for **every** dynamic body, including debris falling off the map. A load-specific speed limit belongs in the rules or a project check.
- `spin` measures angular speed in radians per second for each dynamic body.
- `anchor_error` measures the distance in metres outside a distance joint’s allowed interval. For a hinge or spherical joint it measures how far its two anchors separate. It ignores angle limits.

Run `./game check --case clean` or `./game batch`. Measurements include the starting picture and each recorded picture. Values equal to the limit pass. A requested measurement with no samples fails. Each report gives the sample count, the peak and the first failure if there is one. Use the level, picture tick and stable subject ID to inspect a failure with `./game moment --case clean --at 330`. For an anchor error look up the joint ID in that level’s world and inspect its two bodies. No movie or model call is needed. Earlier engines without physics tracing cannot verify these cases.

To find the first breach, run `./game trace --case clean --event physics:anchor_error --radius 2 --limit 1`. Each selected picture includes measured peaks, limits and subject IDs alongside the controls. At a crossing, `motion_context` also gives the level-specific source declaration, body poses and contacts. A joint lists both endpoints. A null pose can mean a static body. Contacts describe the sampled picture and cannot establish the cause of the breach. Use `physics:spin` or `physics:speed` for the other limits. The event fires once per continuous breach, including one already present at the start of a level or retry. You can also use these events with `align`. Set the corresponding limit on both cases before comparing them.

### Try one collider at a time

If a replay exceeds a motion limit, run `./game collisions --case clean --budget 3`. The project MCP tool has the same name. Omit `--metric` for the earliest breach or select a configured `speed`, `spin` or `anchor_error`. Add `--baseline NAME` for a pinned version. The tool replays the case, verifies nearby poses, then replays the same inputs with one static collider disabled per temporary copy. It skips disabled and director-fixed colliders. Budget 1–8 trials. A shared world changes in every level that uses it.

Start with `control.physics`. A missing measurement fails a check without identifying a breach. Proximity ranks possible explanations. In each trial, compare the first changed state (`first`), the observation at the original picture (`at_breach`) and the whole run (`result`). A null `first` means all compared state hashes matched. Check the level, subject, score and other limits even if `restored_check` is true. An earlier change elsewhere can prevent a later failure. Never disable a load-bearing part solely to pass this check.

Run `./game studio ../failure.html --case clean --at 575 --radius 60 --view colliders` with the case and picture from the report. The compact 3D replay omits meshes, textures and disabled colliders. Each measurement shows the largest value in the displayed picture and its limit. A breach highlights the body or both joint endpoints in orange. Click a measurement to focus on a body with an editable position line. Click a joint measurement again to cycle through its endpoints. Use **Follow camera** to return to the recorded view. Replays are read-only.

## Drive a test by measurements

Use `./game player-mcp ../drive --keyboard --ticks 3600 --watch speed,body:2` for a text-only test with access to internal state. Choose 1–24 comma-separated value names or dynamic body IDs prefixed with `body:`. Start with `observe`. Send `hold` with keys and ticks, `tap`, `click` or `wait`. Each response gives `picture`, `stage`, `local`, `remaining`, `advanced`, `hash`, `event`, `outcome` and `readings`. Missing fields are null. Call `finish` to verify all states and readings independently. The new external directory includes a local `samples.tsv` with all values at move boundaries, the input log, an HTML table and a report marked `instrumented`. Import the verified take as a case with `import-playtest`.

Leave off `--watch` for a visual playtest. Only the screen and optional audio are available to that player. Both modes support `--case NAME --at PICTURE` to take over, `--player N` for a single seat during takeover, `--pause-at-exit`, `--mouse` and `--audio`.

## Author a recording from a policy

Use `./game drive` to write a take without a window. A local Python file decides the controls from the running game. The real engine and rules play every tick. Run it from the project directory with a policy you trust. It runs with the same permissions as your other local Python programs.

```python
# tools/walk.py · steer a walker along waypoints from its measured pose
import math
LEGS = [(-38, 33), (18.6, 33.2), (18.6, 34.9), (1.2, 21.5), (0, 18.6), (0, -9), (0, -38),
        (0, -48), (-15, -48), (-28.4, -48)]        # x, z in metres
leg = 0

def policy(state):
    global leg
    x, _, z = state["readings"]["body:100"]["position"]
    while leg < len(LEGS) and math.hypot(LEGS[leg][0]-x, LEGS[leg][1]-z) < 0.4:
        leg += 1
    if leg == len(LEGS) or state["outcome"]:
        return []                                  # release everything
    want = math.atan2(LEGS[leg][0]-x, z-LEGS[leg][1])
    error = (want-state["readings"]["heading"]+math.pi) % math.tau-math.pi
    turn = max(-60, min(60, round(1000*error)))    # the rule reads turn in milliradians per tick
    return [f"turn={turn}"] if abs(turn) > 20 else [f"turn={turn}", "fwd"]
```

```sh
./game drive --policy tools/walk.py --ticks 3700 --watch heading,body:100               # trial run, writes nothing
./game drive --policy tools/walk.py --ticks 3700 --watch heading,body:100 --out takes/walk.log
```

`policy(state)` runs before each tick. `state` has `tick`, `remaining`, `hash`, `stage`, `local`, `event`, `outcome` and `readings`. Readings hold every named value by default. With `--watch` they hold only the 1–64 values and dynamic bodies you list. A body gives `position` and `rotation`. A name the game lacks reads as null. Return the controls to hold for the next tick as a list. Use `"jump"`, `"turn=-40"` for a whole-number value or `"2:grab"` for another player. An empty list releases everything. Anything you leave out is released. Return `None` to end the recording early. For a one-tick press, return the action once and omit it on the next call.

Action names come from your rules and `play.keys`. They do not need a key binding. A name that no rule reads stops the run and lists the known actions. If a rule assembles a name while running, such as `"pick"+n`, declare `ACTIONS = ["pick1", "pick2"]` in the policy file. The file keeps its own variables between calls. It starts in the project directory, so it can read your data files. Anything it prints goes to stderr. Use `--every 10` to decide every tenth tick and hold each answer in between. A decision may take five seconds unless you change `--timeout`. An exception, a timeout or an invalid reply fails with the tick and leaves no file.

The report gives `result`, `score`, final `hash`, `ticks_per_second` and the `seconds` spent. Before writing `--out`, the launcher replays the log in a fresh engine and requires every state hash to match the driven run. The file is an ordinary recording. Add the reported `case` object to `cases` in `auteur.json` and run `./game check --case walk`. Choose a new `--out` name, or delete the old file first. The first header line records the policy digest.

The same policy file gives the same log. Seed any random numbers and avoid the clock. A recording can last 36,000 ticks. At most 12 digital controls can be held together. `name=0` releases a control. The first use of a valued control or of another player's seat restarts the engine once and repeats the earlier ticks. Two valued actions can then take any value. Each further distinct value restarts once more. See [the decision](../docs/decisions/0269-policy-recordings.md).

## Measure the window

Use `./game demo --case clean --render balanced --size 1920x1080 --pacing` to replay a take and print update intervals on exit. Use `./game play --fresh --pacing` for a live run. Full `pbr` is the default. `balanced` reduces shadow resolution and the number of ambient occlusion and reflection samples. `judge` gives a simple inspection view.

The summary covers the most recent 3,600 active intervals. `total` includes earlier intervals. Pauses for notes and time waiting for a start chord break the series. `at_tick` is the global tick at the end of the worst interval. `repeated` counts consecutive updates showing the same tick. `skipped_poses` counts intermediate simulation poses when one update had to advance several ticks. Both can occur during a successful replay. The 16.67 ms budget comes from the 60 Hz simulation. These are intervals between submissions to the window, including time spent waiting for the next update. They cannot measure when pixels reach the monitor.

The `pacing opening_intervals` line covers the entire run. `opening_ms` sums measured intervals while the window holds its initial pose for graphics setup. It excludes process startup and loading before the first pose. `worst_play_ms` keeps the longest subsequent interval, even if it falls outside the latest 3,600 samples. Use `from_tick` and `to_tick` to inspect that stretch of the recording. A repeated tick can still have a long interval. If no play interval was measured, the worst time and tick range are absent.

The `pacing play_submissions` line counts gameplay across the entire run. `play_submissions` includes the first pose after setup and each pause. `play_over_budget`, `play_repeated` and `play_skipped_poses` count only intervals within uninterrupted play. If any poses were skipped, `worst_skip_poses` gives the largest number missed in one update. `skip_from_tick` and `skip_to_tick` identify the first such gap. For example, an update from tick 40 to 45 missed poses 41 through 44. The slowest update may fall elsewhere.

When a campaign changes levels during play, `level_changes` counts changes visible between consecutive active submissions. The last 32 have individual lines. `entry_tick` is the global tick at which the visit began. `submitted_tick` is the first pose the window saw. `before_ms` measures the interval ending on that submission and `after_ms` the interval starting there. A pause or closing the window can leave `after_ms` unobserved. Two consecutive changes share an interval, so do not sum these lines to get total time. Use the [entry measurements](../docs/decisions/0210-level-entry.md) to distinguish a slow transition from a hitch later in the fight.

Read the [startup line](../docs/decisions/0235-launch-timing.md) to compare a slow first launch with a repeat on the same device. `ready_ms` runs from the engine entry point to its first submission free of the graphics hold. It includes four consecutive spans. `dispatch_ms` includes the package inventory check in a standalone game. `load_ms` includes the world, rules and any save replay. `window_ms` ends at the first pose submission. `warmup_ms` covers the remaining graphics hold. Do not add `opening_ms` again. A missing boundary reads `unobserved`. Record the adapter, driver, rendering mode, resolution and whether the shader cache had been primed. These are engine timings. Display scanout, time spent in the Python launcher and the OS starting the process fall outside the measurement.

For a project with [loading artwork](../docs/decisions/0306-loading-window.md), `pacing cover first_update_ms` runs from engine entry to the first window poll. Take a screen capture to check when the artwork becomes visible. Loading overlaps window creation, so `load_ms` also includes any window work before the session is ready. `window_ms` measures what remains until the first pose. Compare `ready_ms` directly across launches with and without a cover.

Read [gameplay percentiles](../docs/decisions/0251-timing-distributions.md) on the `pacing gameplay` line. It drops held startup intervals and stops at pauses. The `readback` line in `eng profile` measures synchronous drawing and image transfer. Use `slow_tick` to revisit the pose and its neighbours in the recording.

## Find code and content

Use `./game find grab` to discover exact keys. Follow a key with `./game dependencies action:grab`. Inspect the file and line, then follow a function or sound name. Increase `--depth` to 2 or 3 for nearby links. Check `truncated` and use a narrower key if needed. Numeric IDs can recur in other levels. A rule refers to `body:4`, while `body:freight:4` identifies the freight instance.

In Firefly Junction, use `./game find stops` to locate the route array. Run `./game dependencies const:stops` to see which rules and functions read it, then `./game source const:stops --radius 0` to inspect the declaration and its uses. A named top-level data constant has a `const:` key. A direct arrow function has a `function:` key.

To find a screen prompt, search for fixed words with `./game find "BELL DROPPED"`. It searches dialogue and TypeScript strings, including template fragments, and returns up to three `literal_sites` per symbol. Follow the key with `source`. Matching ignores case and repeated whitespace inside a literal. For a changing step count try the text on just one side of the number. Helpers, debug strings and unused branches can also match.

Source links show possible relationships. The index follows direct calls and simple local readers. Computed arguments appear under `dynamic`. Aliases and callbacks may be missed. Reproduce the event before assigning cause. The same operations are available on the project MCP server. The index rebuilds from disk on every query.

Use `./game source sound:gong` to see the actual source for a symbol, including nearby conditions. Follow a caller with `./game source function:survey --radius 0` for its full TypeScript declaration and direct uses. Include `--baseline LABEL` for a saved revision. `--radius` selects 0–8 context lines. `--limit` selects up to 160 result lines. Pass `next` back as `--start` to continue, checking that the source digest is unchanged. Long lines are shortened at 400 characters. For a reference in an enabled TypeScript file, use `./game source rules/main.ts:12` to read line 12. Omit the line to page through the file. Direct locations default to zero context lines and indexed symbols default to two. The project MCP tool is `source`.

## Inspect a recorded scene

```sh
./game moment --case duo --at 330 --query 3
./game studio ../replay.html --case duo --at 330 --radius 60
```

The first command returns the measured pose, authored record when present, touching body IDs, camera, replay hash, control names and sound cues. An all-digit query selects an exact body ID. Other queries search model, shape, skin, deforming mesh and kind. Project MCP exposes `moment` with integer `at` and string `query`. Use `trace` to locate the picture first.

For `10.deform ribbon.gltf 11`, body 10 owns the drawing. Slots 0 and 1 of the glTF skin follow the recorded world poses of bodies 10 and 11. Use 2–64 distinct bodies. Check the actual mesh in a film. A body pose alone only locates a pivot.

To find when this strip covers a face on body 9, run `./game framing --case smoke --target body:9 --only 10:10`. The report follows the moving triangles and points to the `10.deform` line. Testing body 10 or 11 itself excludes the entire strip as part of the subject. Selecting only a subject's own drawing leaves no evidence and fails the check.

The second opens the same observation in a standalone read-only 3D replay. Scrub or step back one picture at a time. Drag to orbit and click Follow camera to return to the recorded lens in a 16∶9 frame. Radius is 0–120 pictures per side, limited to a single visit to one level. The inspector compares the recorded coordinates with the original field. Both commands replay and check against the ordinary trace. They include rule-driven poses of static objects. Cue names identify onsets. Use a film for the soundtrack, player interface and final rendering.

## Check the camera

Use `./game sightline --case swerve --at 200 --radius 120 --body 4` to check the parcel in Switchyard. Project MCP accepts the same integer fields. Coordinates run from zero to one across and down a 16∶9 picture. The result groups consecutive pictures where the center is outside the frame, blocked by a particular collider or clear. The tool uses authored box, sphere and capsule dimensions, including fitted shapes, and recorded positions and rotations. Choose a smaller radius in large levels.

Inspect a rendered picture on both sides of any obstruction. A collider can differ from a visible mesh. A clear center leaves open the possibility of a blocked face, cropped silhouette or obscuring UI. Avoid scenes that add or remove bodies at runtime.

## Separate retries

Use `./game visits --case solo --stage freight --body 4 --contact 8181 --values dropped,bump` in Switchyard. Omit the values to discover changes in binary fields, up to 12 per visit. Without the body pair this lists the stage ranges and outcomes of interest. Project MCP accepts the same names. Use `--baseline LABEL` for the older recording.

The result gives global picture ranges even if a stage repeats. Picture N is the state after input N−1. The exit picture starts the next visit. Contact samples count touching pictures. A single interval may contain hundreds. A scripted counter can lag by one tick, miss the final picture on a retry or omit contacts deliberately. Follow up with `trace --event contact:4:8181` for the changes or `motion` for the path over one visit. Check earlier events before attributing a failure to a collision.

Check `entry_camera` for unexpected movement between the first two pictures of each visit. It reports eye travel in world units, the turn in degrees, and the change in field of view in degrees. A null result means the pair could not be measured. Look at `start` and `start + 1` with `screens` to see what the player saw. This comparison excludes the cut from the preceding room.

## Find a moment

When a soundtrack repeats, use `./game trace --case duo --event sound --limit 0` to list cues without the full pictures. Add `--start` and `--end` to narrow the range. The index puts rare sounds first and lists up to 32 names. Follow with `--event sound:bell` to inspect a particular onset. Use `--values` for game variables. A rule at tick N can start audio with picture N+1, at PCM frame (N+1) × 800.

`./game trace --case duo --event input:grab --values lower_at --body 4` shows input changes and measured body poses. Use `--event input:2:grab` for one player, `--event value:lower_at` for changes, `--event contact:4` for a contact beginning or ending, or `--event sound:stamp` for a cue. You can also use `exit`, `checkpoint`, `won`, `lost` or `subtitle`. Use `--at 721 --radius 2` instead of an event for a specific moment. Bound searches with `--start`, `--end` and `--limit`. Add `--baseline LABEL` to query saved sources and their own recording.

Picture zero is the initial state. Input tick 720 leads to picture 721. Local clocks reset at level boundaries. On exit, the raw controls belong to the previous level and the pose and applied input describe the new world. Trace positions omit static bodies. An absent value or pose is null. A timeline onset has no rule decision tick. PCM frames are zero-based stereo sample pairs at 48 kHz on a film starting at zero. Physical output latency is separate.

For a null body pose, check `body_hint`. It counts missing samples in the returned pictures. On the current project, pass `body_hint.moment` to the MCP `moment` tool or run `./game moment --case NAME --at PICTURE --query ID`. The world file and authored position tell you where the prop starts. The measured position and quaternion include static props moved by rules. `screen_center` uses normalized 16∶9 coordinates from the top left and is null outside the frame. Use `sightline` to check the center ray against colliders and `screens` to see the rendered picture. Saved baselines have no `moment` shortcut.

To check whether anyone released a control between pictures 720 and 820, run `./game trace --case duo --event input --start 720 --end 820`. Check `matches` and `truncated` before treating the returned pictures as the whole sequence. Both `trace` and `screens` show `raw_state` for the step into each picture. A control pressed at tick 720 is first visible in picture 721. Its `held_since_tick` remains 720 until release, even if a nonzero axis value changes. These are recorded controls. Dialogue or a timeline can change what rules receive in `applied`. If picture 720 lists `next_input_edits`, those log lines occur after the picture. Check picture 721 for the resulting state.

The last observation per case and baseline is disposable under .auteur/observations. Queries verify its digest, project files and engine. Check and compare always run fresh. Use AUTEUR_ENGINE with an absolute path to the exact trusted executable if a rebuild invalidated an older version. An older binary may lack contact and outcome columns. The possible_sources list gives leads to investigate, never proof that a particular line ran.

## Locate spatial sounds

In Clocktower, run `./game emitters --case swerve --body 8200 --sounds tick,tock --tolerance-mm 1`. The same project MCP tool uses integer `body` and `tolerance_mm`. Add `--stage freight` or `--baseline LABEL` to narrow the test. The tool measures every matching rule cue against the dynamic body's center at the time the rule ran. It reports the first failure and worst distance even when the example list is truncated. Each named sound must occur. A missing body position, plain sound or timeline cue cannot pass. Use the actual soundtrack to check audibility and balance.

## Measure a path

In Switchyard, use `./game motion --case swerve --body 4 --start 700 --end 1100 --contact 8181`. Project MCP exposes the same `motion` arguments. Select two pictures within one visit to a stage, up to 3,600 intervals apart. Add `--baseline LABEL` for that saved project's own recording. Use `moment` for static scenery.

The result gives the dynamic body's sampled center path in metres. Each axis reports net change and the greatest rise and fall between an earlier and a later sample, including their picture numbers. A reversal can disappear in the net change. The peak step is the largest straight line between consecutive pictures. It includes scripted position changes. For an optional authored contact partner, the count includes both endpoints and can contain gaps. Use `trace --event contact:4:8181` for the individual changes. A contact alone cannot establish weight transfer or grip.

For camera work, inspect `framing`. It counts pictures with the center on and off a 960×540 screen, reports the longest continuous absence, and points to the smallest visible margin and largest jump between consecutive visible centers. The top left corner is (0,0). Distances are in screen pixels. Camera cuts count. A missing pair of adjacent visible pictures gives a null peak. A body can be behind a building or a button even when its center is on screen. Check the reported pictures with `screens`, `layout` or `sightline` before adjusting the camera.

## Check branching conversations

Use `./game branches` or project MCP `branches` to count accepted replies by source level and line across up to 64 recorded cases. Missing replies come first. Use `--stage NAME`, `--cases 'win,retry*'` or `--limit 100`. The default check requires every reply to be covered. Set `--minimum 80` for an explicit percentage. No answers always fails. Outcome checks are independent. The one-based rows in `route` describe a shortest path from the opening question through the written graph. Rules, timing or a cut can interrupt it.

`./game trace --case win --event answer` gives each resulting picture. Narrow the event to `answer:pines:7` for the choice on line 7 of the conversation in pines. The source level can differ from the displayed level after a cut. Follow `reply:STAGE:NODE:TEXT_KEY` with `dependencies` to find the caption, next node and assignments. A translation can change the player's experience without changing a replay hash. Review the words and pictures after every writing pass.

## Try alternatives

Run `./game experiment ../variant` and edit the new project. It includes a saved version called base and starts with no checkpoint. From the variant run `./game batch --baseline base --jobs 2`. Restrict it with `--cases 'solo,lift-*-slip'` or omit the baseline for checks only. Each pattern must match. Reports retain both outcomes, presentation changes and the first changed state. A batch exits with status 1 if any candidate misses its expectation. Errors such as changed inputs invalidate comparison. Use `--jobs 1` for timing work.

With `./game compare base --case win`, inspect `first_presentation.layout` for the first changed control. Up to eight changed IDs have before and after records on that picture. A missing control has a null record. Check captions, bounds, player assignments and clipping. Text field contents and prompts are omitted. An older engine can return `layout_checked: false`. Use `./game layout` for a longer interval or a point on screen.

## Watch a comparison

Use `./game review base ../review-cut --case win --at 208 --radius 60` on a machine with graphics support. Choose an output folder outside the project. This renders the same inclusive window twice from the start of the take. The output keeps original frames, stereo WAVs, state hashes and review.json. If ffmpeg is installed, open comparison.mp4. The saved version is on the left and the candidate on the right. Select the Before or After stereo track in your player. The default is After. The reported first difference applies to the selected window only.

## Cut a short film from gameplay

Create `../shots.json` with the cases you want to show. Start and end are inclusive global pictures. Use your own case names and keep the ranges inside the corresponding takes.

```json
[
  {"case":"hoist","start":3235,"end":3414},
  {"case":"hoist-slip","start":766,"end":1050}
]
```

```sh
./game reel ../shots.json ../my-cut --dry-run
./game reel ../shots.json ../my-cut --size 1280x720
```

Open `../my-cut/index.html` and type a reel frame (starting at zero) or step across cuts one frame at a time. The selected frame maps exactly to a case and picture. Browser playback and seeking are approximate. Copy a trace or all-player takeover command and run it inside the same source revision. Pick a fresh recording filename each time. The last picture of the case has no next input. Choose an earlier moment if the game has already ended or a cutscene holds the controls.

Use **Copy frame reference** to share a paused position. Append the fragment to the same reel’s address. For example, `#frame=76&player=2` selects the 77th frame and player two on a reel with controls. Wait and capture stay off until selected. In a side-by-side review, **Copy picture reference** gives an absolute simulation picture such as `#tick=486`. That picture can be 48 frames into a cut starting at 438.

To try one player's part, add `--controls` to the reel export. The page and report include seat numbers and suggested keyboard actions for the input starting at the selected picture. This may include a key change just outside the cut. Only publish these hints if the controls may be shared. A key can activate multiple actions. The player can choose **Wait for these actions** and **Save a verified project**. A recorded partner continues on the original schedule. For a held key that does not register after switching windows, release and press it again.

The suggestions cover digital keyboard actions. They omit pointer positions, text and unsupported combinations. They do not identify the original physical keys. The editor generates the suggestions by replaying each included recording headlessly and checking its pictured states. This adds a replay even with `--reuse`. Without `--controls`, recutting retained footage needs no gameplay run.

Use `frames.tsv` for the exact picture map. Keep `timeline.wav` for listening comparisons. `film.mp4` uses lossy compression. Change the shot list to edit the sequence. Export to a fresh directory outside the project. Allow up to 64 shots and 36,000 pictures. Rendering requires graphics support, FFmpeg and ffprobe. Use `--keep-frames` to retain the original PNGs in output order.

To try several edits, render a longer selection once. Put only ranges covered by that selection in the second shot list. You can shorten, reorder and repeat shots across recordings.

```sh
./game reel ../long.json ../master --size 1280x720 --keep-frames
./game reel ../short.json ../cut --size 1280x720 --reuse ../master
```

The second export uses the original PNG and 800 stereo frames for each picture. It still needs FFmpeg, ffprobe and the same project, engine and resolution. It does not open a display or run gameplay. A missing picture or changed source stops the export. Choose a new output directory outside both the game and master. Reuse an export again by keeping its frames as well. Allow several GB of space for a few minutes of HD pictures. The default export discards temporary pictures as it goes. Use `--dry-run` only for planning fresh renders. Add `--keep-frames` to both commands when estimating and exporting a retained master. Longer batches avoid replaying the opening every 300 pictures.

When cutting an imported playtest, choose the original resolution to compare pictures. **Next view** and **Previous view** step through the pictures returned to the participant. These can be far apart. Check whether each PNG matches and whether the engine changed. A repeated shot repeats its views. A change to the recording's input file disables that mapping. Choose a retained frame to see the PNG without video controls over it, then use **Resume film** to continue.

### Verify a frame before playing

From the matching source project, use the number printed beside **Frame** in the reel. The first frame is zero. A cut can jump to another recording or back in time.

```sh
./game jump ../cut --frame 0
./game jump ../cut --frame 0 --play --record ../new-route.log
```

The first command checks the reel against this build and replays to the selected picture without opening a window. The second performs those checks and hands you every player's controls. Add `--player 2` to play one part while the recording supplies the others. Choose a new log path. You can trace the last picture but there is no further recorded input to replace. Restore the original revision if files changed.

### Find the rule behind a filmed action

Use `./game jump ../cut --frame 120 --context` to check what the rules did on the preceding input. For cases with motion limits, `context.physics` also identifies the body or joint with the highest measurement on that picture, its value, units and limit. A picture with no samples for a metric has no reading for it. To find the worst picture over the whole recording, use `./game check`.

Use the zero-based frame number shown by the reel. In the Lantern Run six-shot edit, frame 99 maps to picture 401. In the full run starting at picture zero, frame 8,625 shows the last handoff.

```sh
./game jump ../lantern-cut --frame 99 --request motor:63
./game jump ../lantern-film --frame 8625 --request set:lamps
./game notes ../feedback.json --reel ../lantern-film --request set:lamps
```

`--request` includes context and filters rule commands by operation or exact operation and target. Use `context.requests.groups` for the issuing rule, definition and original order. The first eight matches are shown. A motor target is a request before physics. Use `moment` to check the movement that followed. Even without a filter, `--context` includes `decision.writes` for requested values that changed within a stage. Compare `requested` to the observed `before` and `after`. The output omits that comparison across exits and restarts. On picture zero there is no previous decision.

For paired notes, the same filter runs on both sides. Inspect `context.before.requests` and `context.after.requests`. Omit `--reel` for a paired review. Use `requests --case NAME --at PICTURE --query OP:TARGET` for longer lists and a comparison of every state in the replay prefix.

### Follow a value through a cut

A shot can show a reward earned outside the film. In the Lantern Run trailer, pin a note to frame 2159 and save the JSON. Inspect either the frame or the comment.

```sh
./game jump ../lantern-cut --frame 2159 --history lamps
./game notes ../feedback.json --reel ../lantern-cut --history lamps
```

Look at `context.history.entries`. Each entry identifies a change or an initial, restarted or transferred world with that value. `boundary` marks a world entrance. A missing value appears as null. `picture` belongs to the source recording. `frames` lists all appearances of that picture in this reel. An empty list means the edit left it out. At picture 8,625 the count changes from three to four. Inspect that picture in the full recording with `./game requests --case lantern --at 8625 --query set:lamps`.

Choose an exact game value name. The query follows the selected recording from the start to the chosen picture, regardless of shot order. It retains the latest eight observations. Check `total` and `truncated` before drawing conclusions. For a longer list, use `./game trace --case lantern --event value:lamps`. For paired comments, choose a name present on both sides. Each distinct picture on each side requires its own replay. The `--history` option implies context and collects the full prefix trace on disk.

### Show the missing shot

A reel can omit the event that explains a note. With a retained full recording, cut a reply from the same project and engine. This includes the text of the comment on the local page and in the report. Review the text before sharing either file.

```sh
./game reply ../feedback.json ../answer --reel ../lantern-cut --reuse ../lantern-film --history lamps
./game reply ../feedback.json ../arrival --reel ../lantern-cut --reuse ../lantern-film --history lamps --at 6528 --radius 180
```

Open the new index.html. **Show change** jumps to the change in the reply. The original film frame stays with the question. By default the command chooses the latest entry among the eight retained observations where the value changed after picture zero. It skips transfers with identical values. Choose a specific change with `--at` and its source picture number. The clip spans up to 240 pictures on each side, bounded by the recording start and the pin. Set `--radius` from 1 to 600. Every picture in the requested interval must be in the retained footage at the same resolution. Missing footage fails the command before publication. No renderer or AI service is needed. The local encoder uses FFmpeg.

In an edited project add `--against base` when `base` made both films. The reply shows the filmed version only. To compare it to current behavior, use `notes` below.

### Revisit a reel comment after an edit

Save the version used for filming or start an experiment from that version. In an experiment with a saved version called `base`, keep the case and recording intact while editing the game. Use the original reel and a comment saved from it.

```sh
./game notes ../feedback.json --reel ../lantern-cut --against base --history lamps
./game notes ../feedback.json --reel ../lantern-cut --against base --media ../lamp-check
```

The first command is headless. Check `revision.first_state_change` and `states_different` across the recording through the selected picture. Compare `context` with `revision.context` for the two outcomes. Inspect `revision.fields` and `revision.values` for differences at that picture. The result lists up to 16 changed values and 32 changed files. Check `value_count` and `file_count` for the totals. A changed material can preserve all simulation states.

For the second command, use a machine with a working renderer. It renders the exact picture on each revision at the reel resolution. It checks the original state, PNG digest and 800 stereo samples per channel against the reel. This works even if the reel dropped the PNGs. A rendering environment that produces a different original picture fails the check. Open the new index.html to see both pictures. **Highlight differences** displays color differences in the second view. Black marks matching areas. Click an image to pin another note and use the paired review workflow for the new export. This checks only one picture and 1/60 second of sound. Use `review` with a wider radius to judge timing or acting.

### Attach a comment to the project server

Run `./game mcp --note ../feedback.json --reel ../cut` from the directory of the game that produced a reel. For an edited copy, add `--against base` to identify the saved project that made the film. The session keeps the selected question until the server closes. Restart the server to attach a different export.

Call `director_note` with `{}` for text. Read `where_to_look` first. Use the reel frame or its time to seek in the edit. The source picture and its time count from the start of the complete recording. For a question about an earned lamp, try `{"history":"lamps"}`. Add `"request":"set:lamps"` to check requests on the selected picture. If the note comes after the award, look in the history and run `requests` on the earlier picture. Use `comparison.original_film` for the filmed game and `comparison.edited_game` for the current one. `comparison.first_rule_edits` shows the first differing line in up to three shared, enabled TypeScript sources. It samples up to 4 MiB across both versions. Check actual execution before attributing a change to any line. A visible result can have an offscreen cause. Report when the relevant picture has no frame in the edit. The original `context.reel_values` gives inclusive frame ranges where the simulation held each value, plus counts of frames outside the known history. Check pictures separately to establish visibility.

Look in `related_cases` for other recordings that share a required check with the pinned case. Each suggestion names a different set of requirements, expected outcome or exit route in the current game. This list can be absent or incomplete. Verify a recovery by running `rehearse` with both cases and a value name in `history`. Check where the value actually fell and rose again.

If the connected model should receive the original image, add `"image":true`. This requires a retained PNG up to 4 MiB. For the original stereo WAV, add `"audio":true`. The selection covers up to 60 pictures before the note and 60 starting there. It stops at shot boundaries. `media.audio_selected_sample` is the zero-based stereo sample frame where the selected picture begins. Both options default to false. Keep unapproved material local. The server does not send anything to a model on its own.

Requests in a single session can reuse the previous observations if project and engine digests match. The film and selected mapping are rechecked. To compare the actual image and sound of an edited build, run the local [media comparison](#revisit-a-reel-comment-after-an-edit).

### Send feedback from the reel

Select a frame and choose **Pin a note**. The draft stays on that frame even if you jump to another shot. **Show pinned frame** returns to the selection. With a retained master you can open the original PNG to check details under the video controls. **Save note** downloads one JSON file. Save it before closing the page and keep it outside the game.

```sh
./game notes ../feedback.json --reel ../cut --context
```

Supply the exact reel used to write the note. With `--context`, either this command or `./game jump ../cut --frame 0 --context` returns the displayed controls, sound onsets, input and rule requests when available. Check `truncated` before assuming the lists are complete. The answer includes the text, original recording, picture, state and a trace command. The comment is a request for review. It does not change the game or count as approval.

## Take a player's controls

`./game takeover --case lift-00-slip --at 700 --player 1 --record ../rescue.log` replays the prefix, opens at picture 700 and lets you control the selected player from input tick 700 onward. The other players follow the recording. Hold the controls you need as the window opens. Esc ends the new recording. Use `--for 240` to play exactly four seconds after the seek. This uses no checkpoint and refuses an existing output.

Use `--live-ticks 60` to play one second and watch the recording resume. This works with `takeover` and `jump --play`. Input T through T+59 comes from the live player. T+60 uses the whole original input at that instant, including any key already held there. Earlier events remain changed. The restored controls can now lead somewhere else.

With a live interval, playback ends at the original case length. Add `--for 240` to stop four seconds after starting. The duration includes the live interval and must fit inside the remaining case. The **Limit live control** option on supported reels uses the remaining case length, even when the edited shot ends sooner.

To take over a hold, pass `--wait-for 1:grab,1:forward` to `takeover` or `jump --play`. The opening picture stays still until every listed action is down. Use the names and numbered players in `play.keys`. Each must belong to a live player. A nonzero value counts in either direction. The first matching sample is also the first recorded live tick. Additional keys and the mouse are live too. Move the pointer off buttons if you want to compare with a keyboard-only recording.

Use `--player all` for two friends on a shared keyboard or a solo player who wants every control. For example, in a Clocktower gallery build, run `./game takeover --case hoist --at 3044 --player all --record ../roof.log`. Wait for the recorded approach to finish loading. The window opens at the chosen picture and all subsequent input is live.

## Turn a window recording into a test

For a single command, run `./game play --fresh --capture ../visit`. Play at least one tick and close the window. Wait for verification. The new folder holds take.log, take.states and an editable project with a saved base. Read the case name in the output, usually `visitor`. If that name is taken, the tool uses the first available numbered one. The new case expects the observed outcome, including an unfinished game.

Use `--capture ../visit` in place of `--record FILE` with `takeover` or `jump --play` too. A takeover from a single level keeps the level selection. Choose a new folder for each attempt. If the source changes, the game runs beyond 36,000 ticks or a state disagrees, inspect the raw files in the folder. They may include local paths. Share the verified project separately.

Record outside the project. After closing the window, use the same source and engine to replay the entire visit in a new editable copy.

```sh
./game play --fresh --record ../session.log --hashes ../session.states
./game import-recording ../session.log ../with-visitor --case visitor --hashes ../session.states
cd ../with-visitor
./game check --case visitor
./game compare base --case visitor
```

Use new, separate filenames. The state file includes the initial picture, every simulated tick, and the complete prefix after a seek or resume. It contains no rendered pictures or sound. Older engines can omit both `--hashes` arguments. The same import accepts a log from `takeover` or `jump --play`. Give `--stage NAME` for a take from an isolated level. A resumed campaign includes the input prefix through the save. Keep the whole file, including its duration header. The last key release can precede the ending by several seconds. The imported case omits comments and the local world path. Other source files copy unchanged, including any raw logs left inside the project.

Read `matched_states` in the output or .auteur/recording.json. With just the log, the tool checks two replays here and reports zero states matched against external evidence. Pass `--final-hash` with the last 16 digits printed after `hash` to check the ending, or `--hashes FILE` with the native state list to check every tick including zero. A mismatch refuses the import. These files cannot establish who played or which source they used.

The default expectation is the observed replay outcome. To preserve a bug, supply the intended result, for example `--expect won`. A different outcome leaves a failing case in the new project and exits 1. No previous case requirements are inherited. Use `import-playtest` for player MCP observations.

## Play a part with a WAV file

Use a local 16-bit PCM recording of distinct taps. In The Night Service, map the left and right channels to the two bell players.

```sh
./game taps ../duet.wav 1:fire,2:fire --case hoist --at 6618 --preview
./game taps ../duet.wav 1:fire,2:fire --case hoist --at 6618 --out ../duet
```

A mono track replaces one digital control. A stereo track replaces two. The clip begins on the specified input tick and lasts through its last sample, including silence. Every other control continues unchanged. Keep recordings outside the game source. No microphone, external service or additional package is needed.

Check each detected tap's zero-based sample and offset in the preview. Add the offset to `--at` for the input tick. The game first shows the effect on the following picture. A peak at 40 percent of full scale triggers a one-tick press. The channel must then spend four ticks below half that threshold to rearm. Adjust with `--threshold` and `--quiet`. The two channels fire independently. A loud voice, background music or channel bleed can count as a tap. Use separate tracks with a quiet background.

Use 8–96 kHz, at most 60 seconds and 24 MiB. Keep the entire clip within the selected case. Leave a gap between a tap and any hold outside the clip. Without `--preview`, inspect `comparison.after` for the alternate result and failed checks. A successful command verifies the controls. Both cases in the new project retain the original requirements. The report in .auteur/substitution.json includes the source WAV digest, tap times and measured changes. The command keeps the audio file on your machine outside the project when supplied from there.

## Game-specific tools

Use `./game tools` to discover checks supplied by enabled extensions, their replay length, thresholds and source. Run `./game tool EXTENSION.NAME` with an optional `--case NAME`. A project MCP client lists these as `game.EXTENSION.NAME`. Each check reports its sample count and relevant pictures. Missing evidence is a failure. The project manual in the engine checkout is docs/extension-tools.md.

## Test an engine build

Use `./game qualify /absolute/path/to/trusted/eng --cases 'win,fail'` to compare a second native executable on independent copies of the game. This local CLI command executes the supplied program with your account's permissions. It never accepts an executable from a project manifest or MCP request. Use only builds you trust. Both runs must pass their expectations, every state hash must agree, and recorded camera, event, caption, dialogue and sound data must match. A match covers only those takes. Test real saves, rendering, networking and timings separately before adoption.

## Verify a shipped game

Use `./game release ../handoff` for a local handoff. Choose a new folder. It builds from the extracted editable project and checks the extracted native game on all complete campaign recordings. Add `--resume` to test checkpoints or `--cases 'win,fail'` to select a subset. Check `untested` in report.json for omitted cases, including stage recordings. A gameplay mismatch exits 1 with a report on stdout. Errors exit 2. Neither produces a release.

For a longer game, try `./game release ../handoff --jobs 4 --resume-all --guide ../PLAYER.md`. Campaigns may run concurrently. Each individual save chain still runs in order. Choose one to four jobs for `release`, `verify-build` and `verify-source`. They default to one. The optional guide is a local UTF-8 Markdown file up to 64 KiB. It appears as PLAYER.md in the native ZIP and is linked from the README. Keep it outside the game if it should be excluded from the editable archive.

Players need the native ZIP, such as linux.zip. Unpack it and read the enclosed README. The separate source.zip contains all regular project files except the local .auteur, .git, node_modules and review directories at the project root. Extra hidden files block the export except the root .gitignore. Check the contents before sharing. An ordinary file can contain private material even if Git ignores it. Verify the two ZIPs and report on Linux with `sha256sum -c SHA256SUMS` from the handoff folder.

Before editing extracted source, use a trusted checkout and release report. From that checkout run `AUTEUR_ENGINE=/path/to/trusted/eng ./auteur verify-source /path/to/source /path/to/report.json`. This checks the extracted files and engine, then replays the project rules on a private copy. It never starts the ZIP's launcher or native game. Use only projects and receipts you trust. This check cannot authenticate the publisher or verify the ZIP bytes, native package or saves.

The default covers every campaign in the report. Choose a subset with `--cases 'win*'`. Check `untested` for all omitted recordings. Each replay compares its input digest, result, score, required checks and SHA-256 of every state hash in order. A replay difference exits 1. Older reports without state digests also exit 1 and list `missing_hashes`. A changed project, wrong engine or invalid selection exits 2 before replay.

Run `./game verify-build ../release-1/linux/game` on a trusted local executable. It copies only the executable and data into a fresh directory, replays full campaign cases and compares each state hash against a fresh run of the editable game. Select cases with `--cases 'win,fail'`. Add `--resume` to stop at the first saved checkpoint or level exit and verify the continuation in a second process. A stage-only recording cannot start a full package. The tool uses a temporary save. It leaves the player's progress alone. Sound, frame quality and real-time controls still need separate tests.

Some short recordings end before the first save. To verify every campaign and test restarts only on two longer routes, use their exact names.

```sh
./game release ../handoff --resume-all --resume-cases win,fail
./game verify-build ../release-1/linux/game --resume --resume-cases win,fail
```

With either command, `--cases` selects the full replays. Every replay still compares all states and save events. Use `--resume` for the first restart or `--resume-all` for every restart. By default every selected campaign must then save before the final picture. To narrow that requirement, give `--resume-cases` a comma-separated list of distinct names from the replay selection. Empty names, patterns, stage tests and excluded campaigns fail before building or replaying. Every named campaign must still reach a resumable save.

When you use `--resume-cases`, check `resume_plan.mode` (`first` or `all`) and `resume_plan.cases` in the report. The names follow replay order. In a passing report, `resume` is null for a full replay without a restart. Each requested restart has save evidence, including `resume.chain` for `--resume-all`.

For a complete playthrough of up to an hour, run `./game verify-journey ../release-1/linux/game ../take.log --expect won --hashes ../take.hashes`. Use a trusted local executable and a recording made from the campaign start with a fresh save. The command checks every tick against both replays, including quiet stretches, and reports the first disagreement. Omit `--hashes` if the original window has only a recording. The two replays then check each other. Use `--jobs 2` to run them together. Keep smaller regression cases for detailed checks, editing and releases.

## Check saves after an edit

Use `./game trace --case win --baseline start --event checkpoint` or `--event exit` to locate a save point. Run `./game checkpoint start --case win --at 248` on Switchback. Project MCP exposes `checkpoint` with `baseline`, `case` and integer `at`. Both versions must use the active engine and a full campaign. The game can change its later controls. The inputs through the selected picture must match.

The command earns an earlier save in a temporary game, checks it against its original continuation, then asks the new game to open a copy. Inspect `direct` for the actual result. A rejected save makes the command exit 1 even if replaying from scratch works. When the checkpoint event, stage, local clock and carried fields agree, `replayed` also tests a newly earned save on the revised source. Read `first` for the first changed state on the approach and compare final scores separately. These checks cover one recorded route. They never convert a player's save. Keep the matching game build for existing players.

### Recover a player's own checkpoint

When a game update rejects a real save, keep the old game and save together. Use a trusted copy of that old executable with its original `data` directory. From the **new** editable game, try

```sh
./game upgrade-save ../previous/linux/progress.save --from-build ../previous/linux/game
```

Only the CLI can run this check. If the original game was a saved version of this project, use `--baseline start` instead of `--from-build`. Add `--previous-engine /path/to/old/eng` if the saved version requires an earlier binary. The engine digest must match its lock.

The old game must earn the exact file again and reopen it. The new game plays those same inputs from the beginning with a fresh save. Every state and campaign event through the checkpoint must match, and the new game must reopen its save. A difference exits 1. Check `first` and `event_difference`. Invalid evidence exits 2. A pass cannot predict the rest of the game.

Add `--out ../recovered` to make a new editable game on success. Run `../recovered/game play` to resume. Keep `.auteur/upgrade.json` there as the [comparison record](../docs/decisions/0159-save-transfer.md). The source projects and original progress stay unchanged. Current limits are format 1, 16 MiB and 36,000 ticks. Save files include controls and can include player input text.

### Re-earn a checkpoint after adding scenery or values

Adding one prop or value can change every state hash, starting at picture zero. Keep the original game and save together. Use `upgrade-save` when every hash must match. To test whether the same inputs can earn a fresh checkpoint under the edited rules, run this separate CLI command from the revised project.

```sh
./game reearn-save ../previous/linux/progress.save --from-build ../previous/linux/game
./game reearn-save ../previous/linux/progress.save --from-build ../previous/linux/game --out ../return
```

Choose a trusted local executable. To use a saved version of this project, select `--baseline before-edit` as the previous game. Add `--previous-engine /path/to/old/eng` if that version pins another engine. The save selects the checkpoint or level exit. Completed games remain outside this command.

The first invocation previews the result. Without `--to-build`, a successful export creates an editable game, its own `.auteur/progress.save` and a report in `.auteur/reearn.json`. Run `../return/game play` with the engine that earned the new save. A packaged game can have a different identity even when it produces the same states. Keep saves private. They can contain typed player input.

Read `first` for the first changed state hash. This can coexist with a pass. Read `difference` for the first required observation that changed, including the picture and the name of any changed or missing old value. `same_checkpoint` covers the event, level, clocks and recorded inputs. A score or value change can still fail the test. A mismatch exits 1. Invalid evidence, a failed replay or a destination conflict exits 2. Neither publishes a game.

At every picture the command compares all previous named values, level, local clock, event, raw and applied input, dynamic poses, camera, subtitle, dialogue node and selection, and sound cues. It compares the result and score at the checkpoint. A saved source version also permits checking contacts, results and scores on every picture. A packaged game exposes only the final result and score. See `score_coverage` and `excluded`. New values, static poses, velocities, effects, interface controls, rendered pictures, mixed audio and later play can differ. This is evidence for one approach. Check the continuation separately.

#### Resume in a revised standalone game

When a player needs a save for a specific build, supply its trusted executable as well. Choose a new directory outside the project and both builds. Omit `--out` for a preview.

```sh
./game reearn-save ../previous/linux/progress.save \
  --from-build ../previous/linux/game --to-build ../revised/linux/game \
  --out ../player-restore
../revised/linux/game --progress ../player-restore/progress.save
```

The first command creates only `progress.save` and `reearn.json` in the new directory. Both game folders and their live slots stay unchanged. The second command plays with the new file and can replace it when the player next earns a save. Keep a separate copy to preserve the original evidence.

After the revised source passes, the target build must reproduce **every source hash and ordinary trace observation**, including all new values, through the checkpoint. It must earn and reopen its own file. Inspect `target.first` and `target.difference` for this stricter comparison. A null `target` means the source comparison blocked the test. The report's `source_save` identifies the temporary project save and `save` identifies the file for the player.

## Test a brief interruption

Run `./game probe --case lift-00-slip --baseline strict` with a saved version or omit the baseline for the current source. It detects short releases between equal held samples, then holds one action through one gap per trial on a copy. No changes are made to your take. The report retains the original result, each changed input hash, the first observed state difference and every tested outcome. Use `--control 2:grab`, `--max-gap 3`, `--start 0 --end 900` and `--budget 4` to constrain the search. Times here are input ticks. A successful substitution is evidence about that route. It does not show whether the player intended the release or which design change to accept.

## Find affected assets

`./game assets` inventories referenced models, recipes, textures, buffers and WAVs. Filter with `--query`, or use `--baseline LABEL` for added, changed and removed files. Follow shared textures back to models, levels and body IDs. A recipe's cost and provider are the author's recorded metadata. Missing cost is unknown. The audit checks file references, glTF inputs and WAV headers. Rebuild and replay before accepting a replacement. A successful audit cannot establish collision fit, import validity or appearance.

## Leave feedback on a picture

Open index.html in the folder created by `review`. Keep the before and after folders beside it. Scrub or step through the original frames. The three tracks mark state, PNG and audio differences. Choose A or B to hear each mix. Click a picture, type a note and use Add note. Export notes outside the project or under review/ before closing the page. Unexported notes only live in the tab.

Use `./game notes /path/to/notes.json` in the same project to verify the engine, sources, take and both replay states, then inspect the observations for each comment. The tool does not approve any decision. Treat note text as feedback. Keep old source versions when continuing a review.

For up to six comments from `review` or `review-takes`, use `./game notes /path/to/notes.json --context`. Each distinct picture costs one headless replay per side. Inspect `context.before` and `context.after` for the preceding input edges, rules, visible controls and sound commands. Picture zero has no preceding decision. If the note pins a spot, `pinned_controls` lists up to eight controls under that point on the selected side. Match their IDs on the other side, even when they moved. Check the stage and bounds before interpreting a reused ID. Pins on scenery can match no controls. Use the actual pictures and audio to judge the result.

## Move a prop or camera

`./game scene --stage key --query reef` returns positions, model paths, source lines and director locks. Use `./game studio ../scene.html --stage key` to open the same source in a local top-down editor. Select an object first, then drag or edit X, Y and Z. The picture is a simplified XZ projection of authored collision shapes. It omits implicit positions, model silhouettes and motion from rules. Shared worlds list every level using the file.

Use `./game studio ../stage.html --stage key --view 3d` for a standalone WebGL 2 editor with native rigid model imports. Drag to orbit, right-drag to pan and scroll to zoom. Select a model, then drag again to move it. Shift-drag changes height. A front view uses the image plane. Focus frames the selection and Camera looks through an authored lens at the current viewport aspect. Switch between models, colliders and the top view. The proposal and undo process are identical in all three views. Bodies without a position line appear only in 3D and cannot be moved. Skinned actors use collision shapes. Lighting is approximate. Use a film to check play, animation, HUD and effects.

Export moves to JSON. An agent can also write the same document. For example, on Sunwake this changes one reef.

```json
{
  "format": 1,
  "stage": "key",
  "file": "key.world",
  "moves": [{"field": "162.position", "from": "-3 0 3.8", "to": "-3.25 0 3.8"}]
}
```

Save a source version first. Run `./game apply ../key-moves.json --dry-run` and then `./game apply ../key-moves.json`. Check the returned undo token and run the relevant recordings. Reverse an edit with `./game undo TOKEN`. A conflicting property or a director lock stops the whole change. Always regenerate the editor from disk after publishing. Apply and undo are CLI commands. Project MCP exposes read access through scene.

## Retime an event

Use `./game timeline --stage platform` to see authored timings. Export a local editor with `./game storyboard ../shots.html --stage platform`. Drag a cue or change its start and end. For example, this proposal shifts a sound three ticks without changing its name.

```json
{
  "format": 1,
  "stage": "platform",
  "file": "dawn.timeline",
  "timing": [{"line": 16, "from": "sound 515 answer", "to": [518]}]
}
```

Save a source version before applying the exported JSON. Use the same apply, dry-run, undo and replay commands as for moves. The whole timeline must load, including the referenced views and translations. Timing changes apply to all levels sharing this track. Use a separate transaction for a separate file.

## Keep older builds playable

Run `./game versions` to verify every saved source tree and see the required engine SHA-256. A successful exit confirms intact copies. Look at `engine_matches` separately to see which ones the selected executable can run. This works even during an unfinished manifest edit.

Before changing engines, run `./game archive-engine ../engines`. It keeps one local copy per executable digest outside the game. Keep the compiler, dependencies and project history too. To use a trusted old build, set `AUTEUR_ENGINE` to the absolute path printed by the archive command for that invocation. Example with a saved version named original and a case named duo.

```sh
AUTEUR_ENGINE=/path/to/engines/SHA256/eng ./game compare original --case duo
```

Check the directory and digest yourself before running a binary. A matching digest identifies bytes. It does not certify their origin.

## What if I had pressed the other key?

In The Night Service, try a different lean at the first wind gust. The input tick can be anywhere inside the hold.

```sh
./game substitute 2:left 2:right --case hoist --at 4540 --out ../other-way
```

Look at `edit` for the start and duration. Under `comparison`, check `first_values`, `first_presentation`, `cues_after` and both results. Only the direction changes. The test replays the original steering and all later decisions on their original ticks. Another real player might adapt.

Run the returned `review` command from the new game folder to compare the pictures and audio. The project keeps the original case alongside the alternate, with the original requirements and a saved base. The alternate omits any player screenshots. Its checks can fail. The command succeeds when it verifies the substitution. Use `./game check --case NAME` for the gameplay verdict.

Omit `--out` for the report alone. Project MCP exposes `substitute` with `case`, `control`, `replacement` and `at`. Use two bound actions for one player. The original press needs a clear beginning, a value of one and a recorded release. If the two choices overlap or switch without a neutral tick, choose a different press.

## Would the rest of the run still work?

End a short takeover with Esc. If the verified capture is shorter than its parent recording, run the printed `simulate_rest` command inside the new project. It borrows the entire recorded attempt, then resumes the parent’s controls on the original clock. This is a simulation. A player might react differently.

To isolate a smaller change, choose two recordings starting in the same scope. In Willow Mill, borrow just the keeper’s brake from a winning attempt.

```sh
./game splice --case late --other light --player 2 --start 474 --end 485 --out ../earlier
```

The interval includes both ends. Input 485 first appears at picture 486. The pilot follows the original recording throughout. At 486 the keeper resumes the original controls, including any held keys. Omit the player to borrow all controls, including the pointer. The default interval starts at zero and ends with the shorter recording’s last input.

Check `edit.matched_other_states` for the verified common prefix starting with picture zero. If the recordings had already diverged, later borrowed inputs can play out differently. Inspect `changed_ticks`, `changed_players`, `resume_tick` and `comparison.after`. The alternate inherits the parent’s requirements. Winning a case that expects a loss will fail its test. A successful export keeps the alternate alongside both recordings and suggests a review when input files differ. Project MCP exposes `splice` without `out`. Pass `player` as a string.

## Find a choice that exposes an edit

If an edit leaves a recording unchanged, try a different decision on both revisions. For Slipstream, change the draft rule on a copy and keep the original as `base`. From the edited game run

```sh
./game challenge 1:slot0,1:slot1,1:slot2,1:slot3 --case photo --baseline base --budget 30 --out ../choices
```

Alternatively use the original project and replace `--baseline base` with `--proposal ../edit.json` for the same JSON accepted by `rehearse`. Project MCP takes the proposal object directly. Only the CLI can export. The new folder contains the report, each input log and a full comparison per trial. Trial numbers start at one.

Choose 2–8 actions bound to one player. The tool replaces one isolated press with one other action from that group and preserves its timing, duration and every other input. It skips overlapping or adjoining choices, analog values other than 1 and holds without a release. It checks the raw inputs in both replays. Use `--start` and `--end` for an inclusive range of input ticks. A press must fit completely within that range. Set the budget to 1–32 trials (default 8), in press order then the listed replacement order. Cost is two original replays plus two per trial. Choose 1–4 jobs.

Read `differences` for trial numbers, `presentation` for the first changed picture per channel and `untested` for the number of skipped alternatives beyond the budget. The before and after results still use the original route's expectations. A paired loss can reveal a meaningful score or prompt change. Compare the unmodified recording first if it already distinguishes the revisions. Identical results only describe the inputs and signals tested.

When the selected recordings and checks give identical observations, rehearsal suggests this follow-up in `next_test`. Choose actions that are meaningful alternatives. The default budget tests an early part of a long recording. To investigate a later choice in Line Twelve, use `./game trace --case midnight --event input --start 1600 --end 1700`. Use the reported input tick, not the following picture. If the original is saved as `original`, try `./game challenge 1:down,1:up,1:ok --baseline original --case midnight --start 1678 --end 1678`.

### Inspect one alternative as an editable game

On the CLI add `--keep 9` to the 30-trial Slipstream command above when using a fresh `--out ../choices` folder. Choose a trial number from that exact search. Changing the controls or range can renumber the alternatives.

```sh
cd ../choices/game
./game compare earlier --case choice-9
./game review earlier ../../turn --case choice-9 --at 645 --radius 100 --size 960x540
```

The new game and its saved version `earlier` both keep all original recordings. The extra case repeats the parent requirements with the substituted inputs. It leaves out participant observations. Both sides must reproduce their respective ordered state logs before the folder is kept. Expect a failed assertion if the changed choice misses the parent's goal. The comparison and review still work. Check `kept.compare` for the command in the new game folder.

## Respond to a cue

Use `react` when a player should act on something they see or hear. In [Saltline](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/saltline/README.md), try

```sh
./game react 1:brake --case rescue --cue panel:834 --expect ready=1 \
  --duration 155 --end 90 --step 6 --jobs 3 --out ../brakes --preview
```

This tries the brake every six ticks of delay from 0 to 90 after the warning first appears. It continues the player's last inputs until the response. For the next 155 ticks it uses only the requested controls for that player, then resumes the whole recording. The comparison keeps the last inputs through the largest requested delay plus the hold. Each pair is measured at the same picture. Other players keep their recorded inputs throughout.

- Use `--cue panel:ID`, `control:NAME`, `sound:NAME`, `subtitle:TEXT` or `value:NAME=NUMBER`. Quote subtitles with spaces. Choose a later appearance with `--occurrence 2`. A panel rectangle does not guarantee legibility. A value can be entirely internal.
- Give one to eight comma-separated `PLAYER:ACTION` controls. They replace each named seat's whole input. Use `--value 0` to release all inputs on those seats, or a signed integer for an axis. The first possible response to picture T is input T.
- `--start` defaults to zero. Test up to 32 delays with one to four jobs. `matches` lists delays where the value equals the target at the end of the hold. `first_hit` can precede a miss. `gained` and `lost` compare the response against holding the previous inputs. `result.passed` describes the full recording and its original checks. A later loss may mean the player needs a different follow-up.
- The project MCP tool `react` accepts the same timing parameters. Use the local CLI for `--out`. Add `--preview` to draw the cue and every pair of checks. It requires the native renderer. Without that flag the test works headlessly.

Open `../brakes/index.html` to select delays with the keyboard. To replay a trial as a case in a fresh copy, run

```sh
./game import-recording ../brakes/delay-6.log ../new-drive --case reaction6 \
  --hashes ../brakes/delay-6.hashes
```

For an isolated level, include `--stage` with the report's stage name. The new case checks the observed outcome. The timing target and the parent case's additional requirements stay in the reaction report.

## Find a timing window

Use `./game sweep 2:brace --case miss-00 --start 719 --end 746 --duration 2 --goal delivered --jobs 3 --out ../trials` on Relay, or choose any action from your own play.keys. The engine repeats one recording, replacing only the selected controls during each chosen interval. A trial starts on every input tick from start through end, inclusive, unless you give a larger `--step`. Use `--value 0` to release or a signed integer for an axis. The defaults are one tick at value 1, two workers and the case's normal expectation. The limit is 32 alternatives with up to four workers.

For a fixed start, omit `--end` and use `--through-duration`. For example, in Willow Mill run `./game sweep 2:grab --case late --start 474 --duration 1 --through-duration 32 --goal won --out ../holds`. The start stays at 474. Each trial changes the length of the hold. In MCP use `through_duration`. With `axis` set to `duration`, both `step` and `matches` refer to lengths in ticks. Some games reward releasing at just the right time. A longer hold can lose. Use `./game import-trial ../holds ../rescue --case rescue --at 474 --duration 12` to verify one duration and save it as a new recording.

Check original_matched before drawing conclusions. With a goal, matches count the requested result even if the case normally expects something else. Each row keeps the original test verdict, the first changed input, the number of substituted samples and the first changed state. A trial can match without changing a sample. An input may change without affecting the state. No match only excludes the settings tested.

Use `--goal won --min-score 460` to distinguish a perfect Night Service delivery from a win with a missing lamp. In MCP pass `min_score` as an integer. The score is an additional condition. Without a goal the trial must still pass the original case. A take without a reported score cannot meet a score threshold. The threshold applies to the original and the trials alike.

Open `index.html` in the export to compare all tested settings. Select a bar or use the arrow keys to see the first changed input, the first changed state and the original case verdict. Add `--history lights` to see when the lanterns lit in Willow Mill. The sweep records the initial and final value and up to eight most recent changes, including level entrances and exits. Null means the value is absent.

CLI export saves all tested logs and full report.json in a new directory outside the project. Use `--view brief` for compact terminal output. Large MCP replies use this view when shorter. It retains matches, verdicts, missing events, names of failed tools and the requested history. Use `view=full` for per-trial digests and complete measurements. The project MCP tool takes the same search parameters without the output path. Use a new case to play a successful log. Keep the original recording and its expectation intact.

To test a coordinated action, give `sweep` up to eight comma-separated controls. For example, in the Clocktower gallery project, try `./game sweep 1:forward,2:forward --case off-center --start 3421 --end 3421 --duration 115 --value 0 --then-duration 135 --then-value 1 --goal posted`. This releases both forward actions while the crew keeps moving right. It restores forward for 135 ticks, then returns to the original recording. Use both optional flags together for that second interval. In MCP pass the same comma-separated string as `control` and integers for `then_duration` and `then_value`. Each trial counts changed ticks once under `changed_samples` and separately for each action under `changed_by_control`.

To keep a result, add `--out ../sidesteps` to the sweep. Then run `./game import-trial ../sidesteps ../rescue --at 3421 --case right-first` on the same project and engine. Choose a new case name and a new destination. This local CLI command checks the proposed inputs, repeats the trial and replays the result as its own recording. A verified trial can miss its search goal. Check `matched`, the result and the score. The new project includes the original case and a fresh baseline. Read `retained` and `omitted` in the output or `.auteur/trial.json` for the parent's `expect`, `require` and `checks`. The default case expects the observed outcome and leaves out required events and tools.

For a new route to the same outcome, add `--keep-checks` to `import-trial`. It copies the motion limits, required events and tools with their reasons and runs the checks again on the new case. Without this flag the receipt lists discarded limits under `omitted`. The import refuses a different goal, a missed search target or a failed parent assertion. A sweep's minimum score appears under `search_only`. It applies during the search and verification. Only the parent's own score requirements persist in the new case. Review any extra assertions the route needs.

## Retime an existing take

After lengthening an opening, use `./game trace --case duo --baseline base --event exit` to find where control used to pass to the player. Run `./game retime base --case duo --at 660 --out ../longer-opening`. Project MCP exposes the same `retime` test without the output path. Use identical input files and case settings on both revisions.

Compare the original result, the unchanged recording on this revision and the proposed one. The tool holds the previous controls longer or shortens an unchanged hold. It refuses to delete an action, jump to a different exit or move controls when the transition time has not changed. The CLI writes a proposed take and report in a new directory. Add it as a new case with the reported tick count after checking the route and controls. Keep the old recording as a regression case.

## Compare different player choices

Find the very first change on a shared clock, extract controls and follow a value through the split. From a [Saltline](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/saltline/README.md) project, run

```sh
./game replay-diff --case overrun --other recover --values tension,range,length,hooked \
  --before 120 --after 330 --out ../decision
```

The CLI and project MCP return a compact report without `--out`. Check `decision.tick` and `first_state_change` separately. The former names the raw input tick. The picture at that tick still has the same state on both sides. Check `later_input_changes` before assigning credit for an outcome. The recordings can differ in many ways. `report_picture` records when a result was filed. `recording_ticks` includes the rest of the take.

`shared_lead_in_sounds` lists up to 16 cue names in the shared part of the window. `ticks_from_last_onset_to_input` starts on the last picture carrying that cue. View up to eight game variables over at most 900 ticks around the decision. For each variable the report shows sample counts, extrema, the first recorded difference and the two readings there. The cases must start in the same scope and have at least one differing input on the shared clock.

The CLI export needs ffmpeg, ffprobe and a working renderer. Open `index.html` in the exported folder, press D and use the arrow keys to step. Pick a sound to see the picture it started on. Each side links to the matching reel frame, where you can take control or inspect the source. Keep all files together.

Use `./game review-takes miss-00 rescue-00 ../rescue-review --at 924 --radius 240` to see two different recordings on today's source. Choose two cases starting at the same stage. The cut is limited to the shorter recording. The input shortcut jumps to the picture after the first differing input in the cut. For a comparison of code revisions on identical inputs, use `review` instead. Both support `notes` verification.

## Draw screen artwork

For a title, map, gauge, icon or custom lettering on the 2D screen, use panels. Name one still PNG per level with `world.atlas art/sheet.png` in the world. Each `ID.panel left top width height` line draws an `ID.crop` of that sheet behind the ordinary controls. Panels have no bodies or hit areas. Read [Screen artwork](../docs/game-author.md#screen-artwork) in the engine checkout for crops, digits, fills, frames and the size limits of the sheet. Check the result with `./game screens`.

## Check caption fit

Use `./game trace --case orchid --event clipped --limit 3` to see the first pictures with truncated control text. Each problem gives the control name, actual length and character capacity. Choose `--event clipped:pick2` for one button or `--event control:hint` to find every picture containing the hint. A project can expose an extension check requiring a visible hint and zero clipped pictures.

## Compare decisions at different speeds

Use `./game align --case orchid --other slow --event value:decision --values choice,played,turn,dew,sun,blooms`. This joins the first match to the first match, the second to the second, and so on. It compares levels and selected values. Timing changes and final results are reported separately. Use an event that actually identifies a decision, checkpoint or other meaningful moment. A skipped decision can shift every later pair. Look at the first discrepancy and any missing tail.

For a balance edit, use `--baseline launch` in place of `--other slow`. This requires the same case and exact input bytes. Use `compare` for every changed physics state, `align` for selected moments, and `trace` to investigate an individual picture. Agreement on the selected values says nothing about unselected values or artwork.

## Measure a balance edit

`./game parameters` lists settings published by enabled extensions. Use `./game tune deck.flare --jobs 3` for JSON or `./game panel deck.flare ../flare.html` for the local browser editor. Substitute a real parameter key from the project. Inspect scores, expected losses and affected stages. An exported patch uses the same apply and undo commands as scene moves. Keep it outside the game. Regenerate after any project or engine change. Undo also checks the entire post-edit project.

## Revise dialogue offline

Run `./game dialogue ../script.html --stage wire` in Line Twelve. Optionally add `--cases midnight` to see what the winning route misses. Follow a reply, inspect assignments, find shared captions and edit one or more strings. The preview follows the declared conversation. Gameplay can interrupt or redirect it. The recorded counts and first pictures describe the source at export.

Export the edits, then run `./game apply ../wire-words.json --dry-run` and `./game apply ../wire-words.json`. Check with `./game compare opening --case midnight` if you saved an opening baseline. A visible text change appears in `first_presentation.dialogue_text`. Use the printed token with `./game undo TOKEN` to reverse an edit. A conflicting change to a targeted phrase, unsupported glyph, duplicate reply or overlong line blocks the transaction. Re-export after changes.

## Rehearse combinations of replies

In Line Twelve, run `./game alternatives --case midnight --answers 9,10,11 --jobs 2 --out ../routes`. Project MCP exposes `alternatives` without the output directory. Numbers count accepted answers starting at one. Use `trace --event answer` to locate them. Choose up to five decisions and 32 combinations. Each needs an OK press preceded by two ticks without navigation, click or OK. The trial adds one directional input immediately before confirmation. It varies only replies sharing a written destination, then checks every accepted answer and its timing against the requested route.

A passing report means every requested route was observed. It may include wins and losses. A rule can interrupt a route even if the script lists the expected destination. Inspect `mismatch` before using its outcome. `first_state` can reflect a focus move one tick before the actual choice. The optional CLI folder contains every input log including the unchanged control.

## Read a map

Run `./game tools` to discover project overlays. Use `./game overlay EXTENSION.NAME --case TAKE --at PICTURE` or the project MCP tool `overlay` with `key`, `case` and `at`. Add `--baseline LABEL` for first differences across the same inputs. MCP also exposes `map.EXTENSION.NAME` directly. Read `history` and `previous_history` for timed changes, dialogue and sound cues. Each has a 24-row limit. Look at `truncated`. Omit the picture to see the last visit's final state. The CLI can also write an offline viewer with `--out ../map.html`. Anchors are the current stage's authored static positions. States and metrics come directly from recorded game values. See docs/extension-tools.md in the engine checkout for the manifest.

## Identify the rule that acted

Use `./game requests --case east --at 447 --query sound:gong` in the earlier Last Ferry experiment. Choose the **resulting picture**, starting at one. Use the same arguments on the `requests` MCP tool. Omit the query for all commands, or match a command name or its first argument, such as `set:safe`, `push:4` or `report`. The limit is 1–160 commands. The response counts all matches even when the displayed list is shorter.

Read `groups` to see the issuing rule, source location and ordinal of each request. Multiple rules can use the same helper. Use `source` to inspect that helper. The runtime captures the command before physics and merging. An issued push and the resulting motion are separate observations. For a stage exit the issuing stage may differ from the displayed stage. Dialogue changes, player inputs and timeline cues have separate evidence. A zero count for a named command says nothing about requests at other pictures.

This reruns the recording through the selected picture and checks every hash against the ordinary recorded run. Older engine executables without `--requests` cannot answer this query. Use an experiment for a new build, and retain the original binary for its recordings and player saves.

## Try a repair on a copy

Read the current symbol with `./game source KEY`. Copy the top-level `source` digest. Write a proposal outside the project. Use an object with `source` and an `edits` array. Each edit supplies `file` (project-relative path), `before` and `after`. For example, an edit could be `{"file":"rules/main.ts","before":"const reward = 3","after":"const reward = 5"}` if that exact line exists.

```sh
./game rehearse ../proposal.json --out ../rehearsal
```

Project MCP accepts the same **object** in `proposal`, plus optional `cases`, `jobs`, `history` and `checks`. The client cannot request a file or output directory over MCP. Use 1–8 literal replacements of up to 4,096 characters each. Use exact, unique, non-overlapping text from the original enabled TypeScript or dialogue string bank. All edits use the same starting source. Re-read it after any other change.

Every selected recording plays on both versions. Default to all cases or use patterns like `--cases 'east,st*'`. Select at most eight extension checks with names from `./game tools`. They run on their own declared cases. A verdict describes the test assertion. A stable case can have a different score, sound or state. Look at those fields before deciding whether a change is desirable. A previously failing recording remains visible.

To see which routes exercise a change, track a game value. For example, run `./game rehearse ../proposal.json --cases lantern,lantern-snag --history lamps`. Look at `history.cases`. Each side shows the initial and final values and up to eight latest changes with their source pictures. A missing value is null. A request to set a value to its old value produces no transition. Here `before` refers to the current project and `after` to the proposed edit. Those roles matter if a proposal restores a rule from an earlier film.

Use `--view brief` for repeated checks. The `unchanged_passing_checks` entry for each case counts measurements of mandatory tools that passed with identical reports on both versions. All changed and failed requirements remain in `before.required` and `after.required`. MCP may select the short form automatically for large replies. Request `"view":"full"` to get all observations. The CLI defaults to full. An export under `--out` always saves the complete report in `.auteur/rehearsal.json`.

Read `unselected_cases` for the total and the first 64 cases outside the paired rehearsal. The older `untested` field lists the subset with required checks. A separately requested extension check may use a recording outside the selected pairs.

Only the CLI can keep a candidate, using a new external folder. An assertion failure exits 1 but keeps the project. A replay error prevents export. In the new folder, use `./game compare base --case east` or `./game play --fresh`. The proposal and evidence are in `.auteur/proposal.json` and `.auteur/rehearsal.json`. No original saves are copied. The project still uses the normal local compiler and game runtime. Limit access to trusted clients.

To find a line you saw in play, search for a distinctive phrase with `./game find "Ada can wait"`. The search includes dialogue bank text and ignores case. For a particular recording, look at `panel_sources` beside each visible panel in `trace` or the map history. It gives the file and line for the speaker, message and ordered replies. Pass `source_key` to `source` to inspect nearby lines. Stage-specific dialogue outside the main index gives only its file and line.

## Fit a side view to arm motors

For a 162-tick performance, run `./game annotate --arm --for 162 --out ../mark`. Open the local page, select the video and mark the shoulder, elbow and wrist. Keep all three visible at 0 ms and at intervals of at most 100 ms. The page can track three colored stickers. Review incomplete poses and correct observations before exporting. Use the actual video dimensions, duration, facing direction and joint IDs when fitting.

```sh
./game arm-clip ../poses.json --stage platform --joints 63,64 \
    --size 720x960 --facing right --for 162 --out ../wave
```

This Lantern Run example exports a TypeScript motor helper and the measurements used to build it. It leaves the game untouched. See the hinge requirements and integration steps in `docs/decisions/0137-arm-capture.md` in the engine checkout. For a new rig, check the measured pose after applying the targets.

## Convert poses to controls

The annotation page also has an experimental color tracker. Choose distinct, bright markers on a plain background. Pick a color for each of up to eight joints, then scan the first 15 seconds at 30 samples per second. Inspect gaps and ambiguous matches. Add samples explicitly. Previously marked ticks are preserved. Scan results can be edited by hand or undone together. Accepted points get full confidence even if a different object of the same color was detected. Review every important movement.

To collect points by hand, run `./game annotate ../mapping.json --case orchid --out ../mark`. Use the format below. The page needs only `format` and `controls` and ignores any `frames` in the file. Open ../mark/index.html and choose a local video. Seek to each instant, select a joint and click its position. Mark both points of a control at the same time. Mark a neutral pose for release. Leave uncertain joints unmarked. Use the arrow keys to advance by game ticks. Export poses.json, then use that file with `gestures`. This offline page stores edits in memory until you export. Only the chosen coordinates, times and mappings go into the JSON.

Run `./game gestures ../poses.json --case orchid --out ../inspection` in Moonwell. The input is a local JSON file of timestamped 2D joints. Each control names a point and a reference joint. Choose exactly one direction from `above`, `below`, `left_of` and `right_of`. Coordinates are normalized. X increases to the right of the displayed image and Y increases downward. This minimal example presses a card for three ticks.

```json
{
  "format": 1,
  "controls": {"1:slot0":{"point":"wrist","above":"shoulder"}},
  "frames": [
    {"ms":0,"joints":{"wrist":[0.2,0.2,0.99],"shoulder":[0.3,0.5,0.98]}},
    {"ms":50,"joints":{"wrist":[0.2,0.6,0.99],"shoulder":[0.3,0.5,0.98]}}
  ]
}
```

A sample contains X, Y and confidence, each between zero and one. Use increasing integer milliseconds. Both joints must reach confidence 0.70. Move the point at least 0.10 beyond its reference along the chosen direction to press. Return to 0.04 or less to release. Six ticks without a reliable pair release the action.

The default replaces the entire input recording and checks every sample on a copy. To replace just one player's controls, use `./game gestures ../poses.json --case duo --player 2 --out ../passenger`. Map only that player's actions. Unmapped actions on that seat stay neutral. Other seats replay their original actions even if the new route changes. The report compares the merged take with the original. The inspector plots only the mapped poses.

For a short replacement, add `--player 2 --at 525 --for 124`. Sample time zero maps to input tick 525. The selected seat starts neutral and its original inputs resume at tick 649, including held keys. Supply only samples inside this interval. At the end of the entire case, release all controls or leave six ticks for timeout. Inspect `seat.first_changed_picture` and the required checks. A successful rescue may fail a test that deliberately exercises damage.

For Night Crossing use `{"point":"head","left_of":"hips"}` for `2:left` and `{"point":"head","right_of":"hips"}` for `2:right`. Move toward the corresponding side of the picture. Check mirroring before relying on an anatomical label.

The example alone will fail a full race or match. The importer keeps a losing take. Inspect `take.log`, `report.json` and `index.html`. Use the arrow keys to step and the bracket keys to visit presses. The exported page contains the selected joint coordinates. Review them before sharing it. The game itself needs only the input log.

### Rehearse the camera setup

Before recording a full performance, try every mapped control and return to neutral after each press. Keep both joints visible and mark them every 100 ms or sooner while holding. In the generated Moonwell folder, save the two-frame example above as `../poses.json` and run the optional check.

```sh
./game calibrate ../poses.json --case orchid
```

Expect one press of `1:slot0` lasting three input ticks. For a full rehearsal, exit 0 means every mapped control pressed and released without a timeout. Exit 1 prints the report with a problem in at least one control. Exit 2 indicates a command, file or validation error. By default calibration uses the case's tick budget and bindings. It needs no game engine and changes no inputs. Use `gestures` separately to test the outcome.

For a short replacement, rehearse the same input interval as the import. For example, use `./game calibrate ../poses.json --case duo --at 525 --for 124` before the gesture clip above. With `--for` alone the start defaults to zero. Sample times and timeout ticks are relative to the clip. The report keeps the full case length in `ticks` and lists the rehearsal length in `clip.ticks`. If `clip.resumes` is true, the recording takes over at the first tick after the clip. Controls in `clip.held` may still be down at that boundary. A timeout inside the clip or a hold on the final tick of the whole case still fails calibration.

- `frames` counts supplied observations. When several land on the same input tick, only the last counts toward the check. `coalesced` counts discarded observations.
- `peak` gives the first time in milliseconds of the largest reliable signed separation along the requested direction. A negative value points the other way. `shortfall` is the extra fraction of image width or height needed to reach the press threshold there. A peak of 0.09 is 0.01 short and produces `below_press`. Check orientation and framing. A zero shortfall says nothing about release. Use `issues` for the verdict because displayed distances may round.
- `no_confident_pair` has no peak. Check the named points and their confidence. `review` lists up to eight times with a weak pair or just one joint present. `neither` counts effective observations with both absent.
- `timeout` reports the first affected tick in `first_timeout`, with the last reliable sample and latest millisecond to refresh the hold or show a release. For `held_at_end`, show a neutral pair before the case ends. Check the press counts against your intentions. Even a passing rehearsal can miss a movement.

## Watch a fresh player

Give a separate client access only to `./game player-mcp ../attempt --ticks 2400`. Use a new output directory. Set an objective like “Finish ahead of blue in the red car.” Do not supply the winning moves. A connected client receives game pictures, so choose one you trust with those images.

The participant can call `wait` with `{"ticks":60}` to see the first second, then `click` with pixel coordinates and a duration like `{"x":366,"y":400,"ticks":60}`. A click includes hover, press and release. The picture is 960×540 with its origin at the top left. The clock stops between requests. Wait 1–600 ticks or click for 3–600. The default session is silent. Use `finish` to verify the recording before disconnecting. Only a successful verification publishes files. Leaving early discards the attempt.

The default is 120 picture replies. For a longer session, try `./game player-mcp ../voyage --mouse --ticks 24000 --moves 400`. Choose 1–600 pictures and allow space for the PNG files. A handoff needs at least two pictures because `observe` uses the first. Invalid requests and `finish` use none. A standard visit can run for up to 36,000 ticks from the opening without audio. Omit `--moves` with `--watch`.

For a full campaign, use `./game player-mcp ../expedition --journey --mouse --ticks 108000 --moves 1800`. That allows 30 minutes at 60 Hz with about one picture per second. The clock stops while the agent thinks. Allow disk space for both the temporary recording and its published copy. Hundreds of full-size PNGs can take gigabytes. The agent can finish early.

With `--journey` the limits are 216,000 ticks and 1,800 picture replies. Specify both budgets explicitly for a long visit. Add `--stream-audio` for sound through the last move. Use a standard session for `--watch`. After `finish`, take the verified inputs and hashes straight to a trusted build. Substitute the expected result for your game.

```sh
./game verify-journey ../release/linux/game ../expedition/take.log \
  --hashes ../expedition/hashes --expect won --jobs 2
```

Use [journey-stills](#export-campaign-stills) for individual PNGs or `journey-reel` to watch selected moments with sound. Choose ranges within the recorded duration. The editable regression case format still accepts up to 36,000 ticks.

For a campaign already in `auteur.json`, use `./game journey-reel --case win --cuts 0:59,140:209 --out ../review`. Replace the name and picture numbers with ones from your case. This uses the declared duration and preserves gaps, with two passes through the full take. Add `--hashes` if you have a state log from the same revision. For one stage in isolation, use `reel`.

Add `--keyboard` to the launcher to enable the project's shared keyboard. The player can `tap` with `{"keys":["s"],"ticks":60}` to choose a card once, or `hold` with `{"keys":["w","e","up","enter"],"ticks":12}` to move both players. Hold supplies the complete key set for 1–600 ticks. Repeating a hold keeps the same keys down. Tap takes 3–600 ticks and supplies a fresh press on the second tick. A wait or click releases all keys. The participant gets standard keyboard names without the game's bindings.

For two sticks and triggers, start `./game player-mcp ../trip --pad --ticks 3600`. Call `pad` with `{"lx":0,"ly":-680,"rx":310,"ry":0,"l2":0,"r2":501,"buttons":["pad_rs"],"ticks":12}` to walk while turning right, pressing the right trigger and clicking the right stick. Axes use signed thousandths with positive right and down. Both triggers take 0–1000 and round to physical pressure steps. Each move replaces the full state. Use zeroes and an empty button list to release. See [the full mapping](../docs/decisions/0262-player-pad.md).

For a game with mouse look, use `./game player-mcp ../attempt --mouse --ticks 3600`. This includes the keyboard. Use `mouse` with `{"dx":120,"dy":-8,"keys":["w"],"buttons":["left"],"ticks":12}` to hold W and the left button while moving 120 counts right and 8 up over 12 ticks. These are total counts. Use positive values for right and down. Supply both lists on every move. Buttons are `left`, `right` and `middle`. Use empty lists for a turn alone or zero displacement to hold a button. A following keyboard command or wait releases all mouse buttons. A `click` restores the absolute cursor. If a level exit cuts the move short, the reply includes the counts already applied.

Add `--pause-at-exit` for a coached run. A long move stops when a level changes or restarts, including a retry of the current room. A tap or click always completes at least three ticks. A checkpoint alone keeps the move running. Follow the returned picture number. The first picture of a new room can precede its prompts. Wait a tick to see them. Import keeps `playtest.shortened_moves` with the requested duration, elapsed ticks and picture. Leave the option off to measure how often the participant samples the unassisted game.

For a client that accepts MCP audio, use `--audio` up to 35,999 ticks including any extra playback on import. For longer visits use `--journey --stream-audio`. Every move returns a 48 kHz stereo WAV alongside the picture. The first move includes picture zero or the handoff picture. Following clips start one picture after the previous reply. The handoff observation is silent. The client can hear a bell that starts and ends between pictures. Choose a client you trust with the soundtrack.

On `finish`, Auteur plays back the inputs and checks every delivered sample against the new mix. Budget about 2.1 GB of local disk for an hour of sound including both sets of clips and the replay, plus space for pictures and the project. This streams the verification mix to disk. The client still receives one clip per move.

Open `../attempt/index.html` to step through the pictures. Play the sound that came with a picture using its audio control. The ring marks the next requested click. The report and `take.log` sit alongside the page. To replay the discovery as part of the project, create a new copy.

```sh
./game import-playtest ../attempt ../with-visitor --case visitor --expect won
cd ../with-visitor
./game demo --case visitor
```

If the participant stopped at the victory screen before the game reported an outcome, add `--after 120` to the import for two further seconds with no new actions. The pointer stays in place and held keys stay down. To release the keyboard before recording ends, call `wait` for one tick before `finish`. Inspect `observed_states` and `additional_ticks` separately. The imported game has a saved `base` so you can change the instructions or rules and compare both the original cases and this new recording. Repeating the objective with a fresh participant is a separate test.

### Test a decision halfway through a game

In Clocktower generated with `--hints`, start a separate client with the following command.

```sh
./game player-mcp ../at-dock --case visitor --at 2490 --ticks 4800 --keyboard
```

Ask it to call `observe` with `{}` once, then try to deliver the clock and finish. The player sees picture 2,490 with 2,310 ticks remaining. The next move replaces all held keys. Waiting lets go of both grips. The original visitor's move at input tick 2,490 and all later decisions are excluded. Pick a campaign case and a picture from zero through its final picture. The limit must leave at least one tick to play.

To work on a single role, use `./game player-mcp ../red --case dock --at 2490 --player 2`. This enables the keyboard for Red and lets the recording play Yellow. Controls for other seats are ignored. Only the first player can click. A single-seat session ends at the earlier of the case's final picture or the tick budget. The recorded partner follows the original timing even if the new route changes.

Open `../at-dock/index.html` to review only what the player saw. Import the run under a new case name to replay the whole approach and the player's continuation from the opening.

### Measure a recording in simulated seconds

After `finish`, run `playtime` in the original project. This local command works with a short player session, a full journey or a window recording. It streams selected values through POSIX `/dev/fd` when available and uses a temporary file elsewhere. It keeps no picture archive. Use the same game and engine that captured the session.

```sh
./game playtime --playtest ../attempt
./game playtime --playtest ../expedition --phases mode:0=menu,1=play,2=forced_wait,3=idle
./game playtime --recording ../session.log --hashes ../session.states
./game playtime --case visitor --limit 4
```

For a new game, choose a public world value with a documented meaning **before recording**. For example, each level could declare `value.mode 0` for a menu, then set `mode` to 1 when play begins. Reserve 2 for a wait the game prevents players from skipping and 3 for a game-defined idle state such as a screensaver. Supply up to 16 distinct integer codes from 0 to 65535. Labels start with a lowercase letter and can include digits and underscores, up to 32 characters. Missing values and unmapped codes count as `unclassified`. Without `--phases` every tick is unclassified.

Read `phases` and `levels` for totals at 60 ticks per second. Seconds round to three decimals. In every range the start counts and the stop is exclusive. Input N belongs to the level and phase at picture N, before the step. Its raw actions come from picture N+1. If input 29 exits a menu, tick 29 still counts toward the menu. A last picture at 30 adds no time. A restart begins a new visit. The first 12 visits appear by default, up to 100 with `--limit`. Level totals include every measured visit. Each phase's longest stretch stays within one visit.

`raw` counts ticks with any nonzero raw action across all seats and ticks with none. A constant sprint can span several visits. A stationary pointer can also keep raw coordinates nonzero. Neutral input can mean reading or watching. These measurements cannot establish attention, wall time or whether a wait was skippable. Phase names are the author's interpretation. The simulation pauses between player requests.

A playtest uses its published duration, log, hashes and source and engine digests. A window log requires its complete state file. Both check every picture from zero through the end, even when counting only a suffix with `--start N`. The default start is the reported playtest handoff or zero. Resumed window logs include the saved prefix. A project case measures its current replay and reports zero `matched_states`. State matches alone cannot establish who played or verify pictures or audio.

## Investigate a missed button press

Identify a **raw** action in the input log. Pick a game value that changes when the request starts and another that changes on success. For a character who takes time to drink, check both with the same recording.

```sh
./game input-check --playtest ../attempt --button heal --expect f0_act=8 --within 25
./game input-check --playtest ../attempt --button heal --expect heals --within 85 \
  --watch f0_act,f0_t,f0_hp,bottles,queue,freeze,pain
```

In The Last Sounding, `f0_act=8` means the drink has begun and `heals` counts completed drinks. Substitute the corresponding names from your game. You can also use `--case NAME` or `--recording ../run.log --hashes ../run.states`. The latter two files must describe the entire recording. The same replay checks and `--start` rules as `playtime` apply. Use `--player 2` for the second seat.

A press is a transition from absent to nonzero. Holding or changing the magnitude of an active raw action creates no new press. Input N leads to picture N+1. A distinct change in the named field, or a transition to the specified target, counts within 1–3,600 pictures. A fresh press ends the previous window. A level boundary stops observation before the next level's defaults can count. A change tells you what followed a press. Another event can cause it. Inspect the game or film before assigning a cause.

`counts` includes every press. `response_ticks` is a histogram of observed responses. Read `examples.other` for an expired window, a new press, a missing field, a preexisting target, a level change or a recording that ended early. Each example includes the previous, first and last values and the first change of each watched field. Add up to 23 distinct fields with `--watch`. The first six examples per group are included by default. Change that with `--limit 1` through `--limit 32`.

## Check which part of a moving weapon reached the player

Give each part a name, two local points and a radius in metres. A capsule is a line segment with round ends. Equal points make a sphere. The following example measures a two-part mace at the instant a hit counter increases. Substitute the body ID and dimensions from the game.

```sh
./game impact-check --case cut --rise hits --watch health,ba --body 213 \
  --part shaft=0,0,.413,0,0,-1.859,.524 --part head=0,0,-1.861,0,0,-2.479,.836 \
  --target x,0,z --shape 0,.23,0,0,1.608,0,0 --radius 8
```

Use a target body such as `--target body:100` to turn its local capsule with the pose. Use three values or constants like `--target x,0,z` for an upright target. An omitted shape is a point at that origin. The example includes the player's collision allowance in the two part radii, so its target has zero radius. Keep that allowance in one place.

Use `--fall health` for a decrease or `--at 1141` for an individual picture. A level reset starts a new window. `--playtest ../attempt` and `--recording ../take.log --hashes ../states` accept original campaign evidence in place of `--case`.

Read `at_m` for the signed gap. A negative number indicates overlap. `nearest` is the picture of least clearance within the sampled window, and `offset` gives its distance in ticks from the event. Missing bodies appear as unavailable. Neither the sampled capsules nor a nearby value change proves what caused the hit. Check the rules, equipment geometry, active frames and visible impact. Fast weapons can pass through a target between samples.

## Find a sound that keeps restarting

A player might describe a buzz without knowing what triggered it. Run the following in the original project after the visit. The second command follows one moving guard in *The Last Sounding*. Use your own field names.

```sh
./game cue-check --playtest ../attempt
./game cue-check --recording ../take.log --hashes ../states --sound breath --watch f5_alert,f5_cd,f5_act
./game cue-check --case rematch --min-pictures 6 --limit 4
```

By default the command lists the eight longest runs of a one-shot cue on four or more adjacent pictures. A gap or a new level visit ends a run. Repeated starts on the same picture count once toward duration. Loop updates and zero-gain spatial cues are excluded. Use `--start` to count from a particular **input** tick. A playtest defaults to the handoff. Its first counted picture follows that input.

The report groups requests by sound name. Another actor may use the same cue. Compare `first_output` and `last_output` for the endpoints. An empty list means ordinary playback. For a positioned cue the list contains `at`, x, y and z in millimetres, then gain in thousandths. Inspect `first` and `last` for watched game values. A high count warrants listening to the passage. It does not establish that the mix is wrong.

## Listen to one sound in context

Run `./game soundcheck --case east --start 165 --end 524 --sound gong --out ../warning` in Last Ferry. Choose a new folder. Open index.html and press A or B to switch between the full mix and the mix with every occurrence of gong muted. Without `--out` the command just prints measurements. Omit `--sound` for one mix. Use `--baseline LABEL` for a saved version.

Choose 1–600 pictures inclusive. Picture zero is valid. The difference counts stereo frames at 48 kHz, with 800 frames per picture. An earlier cue may still be playing even if this interval has no new onsets. The tool lists the first 64 onsets, measures the whole interval and checks the selected states. Follow up with `requests` for rule commands or `trace` for the event history. Only listening can settle whether the warning is clear.

To locate an abrupt change, inspect `full.steps` and, when requested, `without.steps`. In left, right order, `largest` gives the strongest change between consecutive samples of each channel and `picture_boundary` restricts the search to changes between pictures. Both samples must be inside the selection. To measure a specific boundary such as the start of picture 208, select `--start 207 --end 208`. The later sample supplies the absolute stereo `frame` and `picture`. Ties choose the first change. Null means no nonzero change of that kind. Compare `magnitude` with `nearby_p99`, the 99th percentile of absolute changes in that channel up to 50 ms either side, excluding this change and clipped to the selected interval. `nearby_count` gives the number compared. An intentional attack can also stand out. Listen before treating it as a defect.

Project MCP returns the same JSON. If the client accepts audio and you need to hear it, select at most 300 pictures and pass `track` as `full` or `without` to receive one additional WAV audio block. Leave it out to keep the reply small. The CLI includes that block as `audio` in JSON when you request `--track`.

## See selected replay pictures

Use `./game screens 0,326,645 --case photo --out ../selected` in Slipstream. Open the numbered PNGs and report.json in that new folder. Request 1–6 distinct picture numbers. They are drawn in increasing order. Add `--size 1920x1080` for another picture size up to 3840×2160 pixels. The default is 960×540. Add `--baseline LABEL` to draw that saved revision instead of the working files. Read `drawn` in the report to see which one you are looking at. The renderer visits each simulation state from zero through the last requested picture and verifies its hash against the recorded trace. A first query may also record the reference trace. Only the requested pictures are drawn. A graphics adapter is required.

If a pan seems to expose a strip beyond the backdrop, add `--edge left`, `--edge right` or `--edge both` to `screens` at the default size. In MCP set `edge` to the same word. Inspect `margins` on each picture. A candidate has at least 270 rows where a nearly uniform strip 2–48 pixels wide ends sharply and the widths differ by at most 8 pixels. The three counts in `thirds` run from top to bottom. See `margin_thresholds` for the RGB thresholds. Compare with another camera position. Intentional bars can match, and soft or very narrow gaps can be missed. Measuring the right edge decodes the entire image.

For project MCP, call `screens` with `{"case":"photo","pictures":"0,326,645"}`. The first block contains JSON with the source, recording and engine fingerprints, absolute and local clocks, inputs, camera, captions, sound cues, and the hash of each PNG. The remaining blocks contain the images in increasing picture order, 960×540 unless you set `size`. The CLI without `--out` includes those blocks in JSON. A client may send them to its provider. Use `trace` for a smaller text-only observation, `soundcheck` to listen, or `review` to see continuous motion.

Each number in `presentation` is the first **picture** that differs for that field. For example, `"sounds":165` means the cue sequence first changed at picture 165. When this happens, `first_sound_change` shows up to eight ordered cues on each side and a few removed and added events with their timing. An event moving from one picture to another appears on both lists. A cue change need not be audible. Replacing the audio file can change the mix while leaving every cue unchanged. Use `soundcheck` to compare actual sound.

### Export campaign stills

Inspect both sides of a level change in Switchback, or select pictures from a full recording.

```sh
./game journey-stills --case win --pictures 0,207,208,507,508,1060,1061 --out ../crossings
./game journey-stills --recording ../expedition/take.log --hashes ../expedition/hashes \
  --pictures 0,37000,37001 --size 1920x1080 --render pbr --out ../frames
```

Choose 1–64 increasing global ticks from zero through the last picture. At 60 Hz, input 507 leads to picture 508. Use a campaign case or a recording up to 216,000 ticks. The default is 1280×720 PBR. Other render modes are `balanced` and `judge`. Choose a new folder outside the game. A graphics adapter is required. No movie tools are needed.

One native replay draws only the requested pictures. It checks each picture against the campaign timeline and checks the final state. Add `--hashes` to compare **every** state with the original, including ticks after the last requested picture. A mismatch prevents publication. Without a reference, `matched_states` is zero.

Open `tick_000508.png` and find its entry in `report.json` under `stills` for the level, local clock, camera, state hash and SHA-256 digests of the raw RGBA and PNG. For named stills and reels compare `case_result` with `expected`. The [resolved result](../docs/decisions/0319-filmed-result.md) accounts for final value flags even when the game lets the player keep walking. Use `check` separately to evaluate a case's requirements.

### Compare lighting on a moving subject

When a lantern washes out a carving, compare the light on the wood, the nearby actor and the floor as the actor moves away. Start with a level and existing lighting records from its world file. Give each alternative a short, distinct name. In this example the level is `scene` and the lantern uses spotlight 8011.

```text
level scene
take narrower
8011.spot 1 .691 .322 39766 7 14 44 .228
8011.target -3.713 3.46 14.035
take lower
8011.target -3.713 2.71 14.23
```

```sh
./game relight --case gate --plan ../lights.plan --pictures 0,32,89,174 --size 1920x1080 --out ../lamps
```

Open `../lamps/index.html`. Use the split to inspect the two images at the same tick. Left and right move along the filmstrip. Up and down change the tick with the same take selected. Check the reflected light, the route in reverse and the effect on combat readability before editing the source drawing. The page includes the plan, original PNGs and a `pairs.json` report.

Each take starts from the original lighting. Replace individual fields on existing spotlights or local mist volumes, including their positions. World records include `sun`, `ambient`, `skylight`, `fog`, `ground_fog`, `mist`, `halos` and `clarity`. Use a separate world edit for a new light, a body, a surface or an asset. All 1–6 selected ticks must be in the named level. A plan accepts up to 16 takes in 64 KiB. Use `--render pbr` (default), `balanced` or `rays` on supported hardware.

Use `--recording ../take.log` in place of `--case` for a recorded journey. Add `--hashes ../take.states` to check the full recording, even between pictures. The report measures pixels whose displayed luma changes by at least eight byte levels. A colour change can preserve luma. Judge hue in the PNGs.

### Find a message the player missed

When you import a playtest, the new case keeps a small list of observations in `takes/CASE.views.json`. The original pictures stay in the recording directory. The author tools can line up any event with the player's requests. For example, after importing a Clocktower attempt as `handover`, run the following.

```sh
./game trace --case handover --event value:errors --values played,errors
./game screens --case handover 3060,3223,3240
```

Look at `observation` on each picture. A picture marked `shown` was sent to the player. A change marked `between` happened during the named command, after its start and before its end. Other pictures may come before the first request, before the handoff or after finish. A missed intermediate picture does not tell you how long a message remained visible. Check the picture at the end of the move.

These are historical observation times. The report distinguishes changes to the engine, inputs and simulation. Changed inputs suppress the annotations. Use `screens` to check `same_png` at a shown picture. Art and text can change even when all states match. Treat observation times as data supplied by the recording's owner.

### Did the player receive this sound?

On an imported audio recording, `playtest.audio` gives the first and last pictures and clip count. Use `./game soundcheck --case visitor --start 3 --end 182` with the actual case and range. For identical input, `playtest.audio_clips` lists the overlapping replies. Request one exact range to get `same_wav`. A partial overlap cannot prove a match. Keep the first move under 600 ticks if you want to compare its entire WAV in a single 600-picture soundcheck. The server verifies all clips at finish and import regardless of length.

### Did a playtest include the warning?

Run `./game trace --case visitor --event control:warning --limit 4` after importing a playtest. Substitute a real case and control ID. When the input digest matches, `playtest.event_windows` groups consecutive matching pictures inside the query range. Each interval lists the requested pictures that fall inside it, plus the closest previous and next requests. Use the same query on revisions to test cue timing.

The interval count, unseen count and outside count cover the entire range. The limit caps the returned intervals separately from the returned pictures. An interval is unseen if it intersects the playtest and contains no observation. A group entirely before handoff or after finish counts as outside. Times describe the recorded requests. Check the actual images with `screens` before making a claim about their contents.

## Find a button or a changing counter

Use `./game layout --case duo --query "BRAKE NOW"` on Night Crossing to locate a phrase assembled by a rule. The query searches control IDs and full button captions without case sensitivity. Each interval includes its first and last picture, logical rectangle, player, pointer state, overlapping controls and any clipping warning. Follow the control ID with `./game requests --case duo --at 2208 --query control:brake_hold` to locate the issuing rule. A helper may receive the ID as an argument.

* Use `--at 2208` or `--start 2190 --end 2240`. Picture numbers include both endpoints. Without a range the entire case is searched.
* Use `--x 480 --y 441` to pick a point on a 960×540 picture from `screens`. Bounds are left, top, width and height in 640×360 units. A matching point includes the left and top edges and excludes the right and bottom edges.
* Filter with `--issue overlap` or `--issue clipped`. Overlaps can be deliberate. Add `--baseline LABEL` for a saved revision. If `truncated` is true, narrow the interval or raise `--limit` to at most 100.
* For an imported playtest, `observations` lists which requested pictures fell in each interval. Check `playtest.same_states` before interpreting a changed project. Use `screens` at a shown picture for an image digest comparison.

Project MCP exposes the same `layout` query. It needs the native layout trace, with a limit of 128 controls per picture. This report covers rule controls. Field values and prompts are omitted. Treat button text as potentially private. Check the actual image for artwork, dialogue, subtitles, occlusion and contrast.

To test whether a counter covers a moving target, use `./game layout --case perfect --body 20` in Comet Café. The check follows the center of the star in a 16:9 view. `projection.on_screen` counts pictures where the center falls inside the frame. `matched_pictures` counts those where it sits inside a matching control. Each interval gives the first projected center in 640×360 units. Use one level at a time. Review the silhouette with `screens` even if the center stays clear.

### Share feedback about one control

```sh
./game layout --case duo --at 2208 --out ../brake-screen
./game notes ../layout-2208.json
```

Open `../brake-screen/index.html` between the commands. Click a control or use the arrow keys. Click again to cycle through overlapping controls. The inspector shows the issuing rule and file range when available. Write a comment and save the JSON where the second command can find it. The CLI checks the source, engine, recording, selected control, point and state. It ignores suggested commands from the file. It reports `image_verified: false` because reading a comment does not redraw the picture.

The screenshot can contain visible player text. Review it before sharing. The note omits the screenshot. The CLI can write a local page, while project MCP returns structured data without writing an output folder.

### Follow the same comment after an edit

Save the original project with `./game save opening` before editing the game. Keep the downloaded layout note, the engine and the original recording. After an edit, run the following command with the actual filename.

```sh
./game notes ../layout-2208.json --against opening
```

The command verifies the note against the saved source, then inspects the same picture on the current game. The case definition, input log and required checks must still match. Compare `revision.changed_fields`, `current_control`, the original and revised controls at the chosen pixel, and `other_captions`. A renamed ID is missing even if the new button occupies the old rectangle. A change of level, control type or player is reported separately. A matching ID can still serve a different purpose. Check the issuing rule before drawing conclusions.

To prevent a recurrence, add an extension check for clipping, overlapping controls or coverage of a body center. See “Interface checks” in the Auteur checkout’s `docs/extension-tools.md`. To check a visual change, render both revisions again. The old note records a comment on the earlier version. Only a new playtest can show how a player reacts to the change.
