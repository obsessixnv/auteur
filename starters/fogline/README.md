# Fogline

A tug has three channels left before home. Listen to the buoys and play each call back. A low bell on the left means **A**, a high bell on the right means **D**. The different pitches keep the puzzle playable in mono.

## Play

After [building Auteur](../../BUILD.md), run these commands from the repository root. Choose a new project folder.

```sh
python3 starters/fogline/make.py projects/fogline
cd projects/fogline
./game play --fresh --audio on
```

Press **Enter** to start. After the centered chime, tap the three notes in order at any speed. The next calls have four and five notes. **Space** replays a call and clears an unfinished answer for free. **V** shows the notes as letters as they sound and leaves them visible while you answer. See [controls and scoring](PLAY.md).

## Hear a missing clue

From the generated project, compare the first call with the same passage missing one bell. Choose a fresh output folder.

```sh
./game soundcheck --case harbor --start 0 --end 182 --sound low --out ../fogline-hear
./game layout --case captions --query score
./game batch --jobs 2
```

Open `../fogline-hear/index.html` locally. In the full mix you hear three bells on pictures 36, 58 and 80. Mute the low bell and only the middle one remains. Compare these pictures with the first three caption changes in the layout report.

The eight recordings cover four tides selected by the starting tick, visible notes, a replay mid-answer, one mistake and three mistakes. Expect six clean crossings for 300 points each, a recovery for 250 and a deliberate loss for zero.

## Let an agent play by ear

Run the following command as an MCP stdio server from the project. Give the player access to the game through this server alone. The client must accept WAV audio blocks.

```sh
./game player-mcp ../fogline-listener --keyboard --audio --ticks 1800
```

Start with a short `wait`, then `tap` Enter for 180 ticks. Each move returns the picture and the sound during that move. Bells arrive 22 pictures apart at 60 pictures per second. Answer with individual A or D taps. Allow 180 ticks on the last tap of each answer to hear the next call. Use `finish` to verify the recording.

### Try the stereo listener

[listener.py](listener.py) is a small example client that launches the server itself. It ignores the pictures and counts distinct peaks in the difference between the two channels. For each peak it taps the key for the louder side. It stops when the next passage has no bells. These thresholds are tuned to Fogline's mix.

Run this optional experiment from the generated project with a working renderer. Use fresh output folders. For a project elsewhere, set `listener` to the script's absolute path.

```sh
listener=../../starters/fogline/listener.py
for delay in 2 10 18 26
do
  python3 "$listener" --wait "$delay" ./game player-mcp "../heard-$delay" --keyboard --audio --ticks 1800
done
python3 "$listener" --reverse ./game player-mcp ../swapped --keyboard --audio --ticks 1800
```

Open each recording's `index.html` to hear the moves and check `outcome` in `report.json`. All four starts should win 300 points. The last run starts on the same tide as `heard-2` and swaps left and right inside the listener. It should miss the opening call three times and lose with zero. The recording preserves the original game sound.

## Source and test

[make.py](make.py) starts from the empty template. [art.py](art.py) draws the harbor using [Comet Café's drawing primitives](../comet/paint.py). [tones.py](tones.py) synthesizes the bells, responses and water loop. Edit the calls in [main.ts](main.ts) or the generated project's `rules/main.ts`.

From the repository root, run `python3 -B -m unittest games.fogline.test_game`. The headless test replays the eight recordings, identifies all twelve bells in one crossing by channel and pitch, compares them with the visible letters and checks the muted mix. It needs no audio device or display.
