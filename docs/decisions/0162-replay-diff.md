# 0162. Find where two drives split

Provisional, chosen unattended.

Two people can lose and win the same game with almost identical inputs. It helps to see the last common picture, read both sets of controls and ask how long a particular consequence took to appear. An input may be ignored or take effect much later. Several controls may change after the first difference.

## Replay contract

`replay-diff` runs both recordings from the beginning against a private copy of one game on the same engine. The campaign or isolated stage must agree. Picture zero is the initial state. The trace on picture N+1 contains the raw controls for input tick N. The report compares those controls for every shared tick and checks every state through the first different input. A mismatch before that input invalidates the comparison. Identical input prefixes ending with the shorter recording have no decision to inspect.

The tool returns both complete results, their filing pictures, recording lengths and checks. It counts changed input ticks and players, the first state change, and up to eight later changes of the paired controls. A game value can be absent on one side at a level boundary. Minima, maxima and the first difference of a selected value apply only to the clip, including both endpoints. A successful comparison can include a recording whose own checks failed.

Sound onsets are grouped by name. Rare cues come first. The lead-in ends on the decision picture. A rule running at tick 3,116 can trigger the sound on picture 3,117. The wait to input 3,153 is 36 ticks. This describes the mix timeline. It does not account for output device latency.

## Local film

The optional export builds two ordinary reels with their own takeover links. Every frame must match its full recording. One composited 60 Hz video keeps the views on the same clock. Two MP4s share the same encoded pictures, each paired with one of the original stereo tracks. This uses extra space but avoids drift from a separate browser audio clock. The local page needs H.264 playback. The command remains headless and needs no media tools without `--out`.

## Checks

Run `python3 -B -m unittest authoring.test_replay_diff` and, with the native renderer and ffmpeg, `python3 -B -m unittest authoring.test_media.RenderedEvidence.test_compare_inputs`. The [Saltline instructions](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/saltline/README.md#recover-from-a-loose-line) reproduce a real failure and a successful recovery from the same warning.
