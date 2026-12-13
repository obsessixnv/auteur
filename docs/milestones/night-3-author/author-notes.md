# Skywire author test

## 1. Read the guide and choose a game

Read only `docs/game-author.md` before authoring. Created `game/rules/`. Skywire is an original two-player cooperative game. Each pilot moves one end of a luminous cable along a five-stop mast. Six gold rings appear in sequence. The cable must pass through the current ring when its timer expires. The illuminated cable is also the aiming preview. The initial ring requires both pilots to move.

The guide says keyboard input goes to player 1. It does not show how to map a key directly to player 2. I chose native `up` and `down` actions for both players in recordings and two additional player-1 actions for the second pilot on a shared keyboard. Tests will check those paths independently through recorded input. I have no window or keyboard session in this test.

The guide gives live commands and says MCP offers the same commands, without a sample handshake, tool schemas, image transport or error example. I will use MCP discovery. The guide says to keep numbers the rules need in the world and illustrates a shot radius as a TypeScript constant in its worked example. I will store gameplay settings and targets in the world, keep stable IDs in TypeScript, and derive mast dimensions from bodies.

## 2. First build, discovery and picture

Wrote `client.py`, an MCP client using Python's standard library. Created `game/game.world`, `game/play.keys` and an empty rules directory. All client commands below run from `game/`. Each new session starts exactly `python3 ../../author-server.py` with an optional log filename, and closes stdin to finish.

- `python3 ../client.py - tools` succeeded. MCP accepted protocol 2024-11-05 and listed status, step, sync, judge, fork, film, review, body and snapshot. The guide says MCP offers the same commands as live, but there is no quit tool. The MCP welcome says only step and judge advance time, yet the film schema and the actual film result show that film also advances time.
- `python3 ../client.py - status 'film={"ticks":1}'` loaded 51 bodies, no rules or intents, 0 rings, tick 0. The image came back as a local path. Film reported tick 1 and 710.8 ms for the first picture, over its 40 ms budget. The guide does not mention this budget. The cable and ring were visible, but label text was nearly black on the dark backdrop. The guide does not specify label colour or image background. I will add high-contrast backing panels and inspect a new frame.

## 3. Rules and a second picture

Added the `skywire` rule and light panels behind all labels, plus a green check for alignment and a red cross for misses. I chose 180 ticks per beat, five stops per pilot, six targets, a fixed 0.16 m vertical margin and the final pre-physics tick as the scoring deadline. Both pilots have an opportunity to change position each beat. The terminal score is the number of rings caught. There are no joints or director intents in this game.

- `python3 ../client.py - status 'film={"ticks":1}' status` succeeded. The server accepted strict TypeScript and listed rule skywire, 59 bodies, no joints and no intents. At tick 1 the frame clearly showed all labels, controls, five stops, the horizontal cable and the first ring. Film measured 685.5 ms, over 40 ms again.
- Before running a long test I separated the hidden green and red marks along z so the two signs never collide in physics. Each stroke now has a dedicated depth when hidden. The contact geometry of the cable, ring and masts is also separated. Scoring uses the actual line height between the two pins at the ring centre.

## 4. Input recordings and the first complete win

Created `duet.log` with native player 1 and player 2 events, `amber.log` and `blue.log` by keeping only the corresponding events, `keyboard.log` with the equivalent shared-keyboard actions, and `last.log` / `late.log` with the last input on ticks 179 and 180.

- `python3 ../client.py duet.log 'step={"ticks":179}' status 'body={"id":111}' 'step={"ticks":1}' status 'step={"ticks":900}' status 'body={"id":10}' 'body={"id":11}' 'body={"id":111}' 'body={"id":200}'` showed amber 2 and blue 1 at tick 179, cable centre at y 2.25, 0 rings, 1 second left. At tick 180 the score became 1 and timer reset to 3. At 1080 the result was `outcome won 6`, hash `cf3b429bcea6e743`. Both pins and the centre bead were still. The last ring's rightmost gem was at (-2.54, 1.875, 0.3).
- `python3 ../client.py duet.log 'step={"ticks":120}' 'film={"ticks":72}' status` returned a frame per tick through 192. The server reported a 16.9 ms mean and 697.0 ms worst, marked within the 40 ms budget. The guide does not say the budget label uses a mean. I inspected the MCP pictures at ticks 179 and 180. The cable threads the first ring with a green check, then the check clears as the next ring appears. The timer reset and score advanced. The score and countdown in the pictures agree with status.

## 5. Solo, boundary and incomplete-game checks

Kept the two inspected MCP pictures as `evidence/aligned.png` and `evidence/next.png`. Added `hold.log` for repeated/held/opposing inputs and `partial.log` by truncating the winning duet to the first five beats.

For each of `amber.log`, `blue.log`, `last.log`, `late.log`, `hold.log`, `partial.log`, `keyboard.log` and `-` (no log), ran `python3 ../client.py LOG 'step={"ticks":180}' status 'step={"ticks":900}' status`.

- Either single pilot or no input lost with 0 rings at tick 180. Each result held through tick 1080. The solo positions were (2, 0) and (0, 1). The shared-keyboard actions produced the same winning hash as the duet.
- Pressing at input tick 179 caught ring 1. With no further moves this lost with 1. Pressing at tick 180 was too late, losing with 0. The held and opposing inputs finished at the limits (2, -2) and lost with 0.
- **Unexpected win** for the incomplete log. The fifth position (2, -1) also produced the required height of 1.875 m at x = -3 for the sixth ring. It scored 6 with no final moves. The original duo win was valid, yet the last round allowed a shortcut. I moved the sixth target to y = -1.875 at the same x, leaving the 0.16 m margin, timing, scoring and incomplete log unchanged. The new final duet position is (-2, 1). The test still requires a loss with 5 before the game is accepted.

## 6. Retest the final challenge

Updated the final duet and keyboard events and made new solo logs by filtering this duet. Created `amber-finish.log` and `blue-finish.log`. Both play five rounds together, then only the named pilot acts.

For `duet.log`, `partial.log`, `amber-finish.log` and `blue-finish.log` ran `python3 ../client.py LOG 'step={"ticks":1079}' status 'step={"ticks":1}' status`. All had caught 5 at tick 1079 with no outcome. Only the complete duet won with 6, hash `d6cbbff39755427d`. Doing nothing or moving just one end in the last round lost with 5 in all three controls. These passing and failing plays use the same world, rules and margin.

## 7. Repeatable game checks

Wrote `verify.py`. Ran `python3 -B ../verify.py > ../evidence/checks.txt` from game/ and read the output. It exited 0 with all checks passed. The verifier checks the solo/partial logs are literal subsets of the duet, the outcome before and after each deadline, fixed period/beat count/margin, pin and cable positions, ring and feedback marks, held inputs, opposite directions, timing edges, a repeat in one step, participation at the last ring, and hashes after further ticks. The same final hash `d6cbbff39755427d` came from the segmented duet, single-step duet and the shared-keyboard actions. The guide does not say whether play.keys replaces or extends default bindings. The action replay verifies rule handling, but leaves actual key translation untested.

The guide does not explain that the status hash can stay the same as the tick advances. The idle post-loss and post-win runs here retained the same hash. The verifier therefore checks the tick, outcome and values separately. No director or judge criteria were created or changed.

## 8. Record the final frames

The first inline script to collect pictures failed before contacting MCP. Python ran in `game/` and could not import `client.py` from its parent. I saved the script as `frames.py` next to the client and ran it with the same game/ working directory as the verifier.

Ran `python3 -B ../frames.py` from game/. It succeeded, fetched three 60-tick films and checked their final states. The server marked all three within the 40 ms mean budget. Means were 30.6, 19.8 and 19.5 ms. Worst frames were 1222.2, 713.0 and 679.6 ms. These measurements do not establish an every-frame budget. I examined the four copied PNGs and confirmed the visible outcomes. The two revised early frames replace the originals.

| Picture in evidence/ | What is visible |
| --- | --- |
| [aligned.png](evidence/aligned.png) | Tick 179, cable through the gold ring, green check |
| [next.png](evidence/next.png) | Tick 180, 1 ring, next target below the cable |
| [won.png](evidence/won.png) | Tick 1080 of the duet, 6 of 6, green check |
| [lost.png](evidence/lost.png) | Tick 1080 of the partial duet, 5 of 6, red cross |

## Reproduce the final game

From `game/`, run `python3 -B ../verify.py` to repeat the checks. The summary is in [evidence/checks.txt](evidence/checks.txt). Run `python3 -B ../frames.py` to refresh the pictures. For an individual log, run `python3 ../client.py duet.log 'step={"ticks":1080}' status` with that log's filename. The full duet and keyboard recordings win 6. The partial, amber-finish and blue-finish recordings lose 5. The last recording loses 1. The amber, blue, late and hold recordings lose 0.

Each tap moves one stop. In native input logs either player uses `up` and `down`. On the shared keyboard the amber pilot uses W and S and the blue pilot uses the up and down arrows. These produce player-1 actions `up`, `down`, `blueup` and `bluedown` according to `play.keys`. The pilots have three seconds to line up the cable through each ring. A green check means it is aligned at that instant. Hold the alignment until the beat. A miss ends the game.
