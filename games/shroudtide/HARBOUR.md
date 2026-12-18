# Harbour Watch

[Watch 29 seconds of gameplay](../../docs/showcase/shroudtide.mp4) · [Play locally](README.md#play-the-game) · [Controls](PLAY.md)

This is a revision of the [first playable game](VISIT.md), made after watching a new player win on the first life. It keeps the original castle and both endings.

## Try baiting a guard

Approach a guard carrying an amber-banded pike near a brake. Open with a heavy cut from just inside its reach. The guard can step clear and jab during recovery. Try again from the side, back the guard against stone, or draw out the jab and punish it. Four guards have this response. The [duel tests](pike.cjs) cover an early and a delayed heavy, flanking, a cornered guard and pulling a guard with the chain.

On slopes, the diver plants a foot relative to the grade and rolls onto the toe before lifting it. The [movement check](gait.cjs) includes four turns and 1,170 stance samples. The worst mean foot slide across the ten test runs was 0.84 mm per sampled tick. Sharp changes of direction can still make the diver skid.

## What shipped

The Linux build used the game at `769bc30`. A standalone executable and an editable game produced the same **56,820 states**. Each row includes the starting state. Both winning routes also ran through a chain of nine fresh processes reopening the intermediate checkpoints.

| Recording | States | Simulated time | Result | Final state |
| --- | ---: | ---: | --- | --- |
| Sever | 25,073 | 6 min 58 s | Won, 2,291 | `b923928e91b5e287` |
| Bind | 29,017 | 8 min 04 s | Won, 2,312 | `6c45b3cf7a235b56` |
| Fall | 2,078 | 35 s | Died and recovered | `d4251aad18b606ad` |
| Shore and title | 652 | Two opening checks | In progress | Separate recordings |

A further 23,542 states on Sever and 27,300 on Bind agreed after restarts, including the repeated boundary states. The [release command](README.md#test-and-package-a-change) reproduces these checks on a newly built copy. The two winning routes are automated. The 15–30 minute first-visit goal remains open. See the [blind test](VISIT.md) for what an agent saw in the earlier revision.

## What it cost to play

One Linux window replayed Sever at 1280×720 with PBR, sound off and a 120 Hz private display on an RTX 3060 and Ryzen 7 PRO 2700. All 25,073 simulation states matched. Builds and other tests were running on the same PC. The engine reported 3.79 seconds in its opening intervals. During play it submitted 40,323 pictures, missed 91 simulation poses and spent over 16.67 ms on 1,169 intervals. The longest interval was 119 ms at the dock. The [level report](../../docs/decisions/0210-level-entry.md) measured the first interval after each change at 72, 119 and 101 ms.

A second window launched the extracted package, reached the checkpoint at tick 1,539 and matched every state through tick 2,130. Film capture runs offline and cannot demonstrate a live frame rate.

## Replay the film

The short film uses twelve ranges of `takes/sever.log` at real speed. The full 59-second capture checked all 25,073 state hashes, events and audio against an independent replay. The edit uses the game soundtrack, with short audio fades at cuts. To render the same twelve ranges directly, run this inside the generated game with a fresh destination.

```sh
{ echo '# played with Auteur: 25072 ticks'; tail -n +2 takes/sever.log; } > ../sever-visit.log
./game journey-reel --recording ../sever-visit.log --size 1280x720 --render pbr \
  --cuts 48:245,261:350,1820:1952,2242:2372,4772:4949,6054:6142,13023:13114,16532:16632,20457:20567,21149:21401,21752:21986,22521:22670 \
  --out ../harbour-watch
```

The embedded film was downsampled from 1600×900. A direct 720p render can differ in pixel detail and sound at the edits.
