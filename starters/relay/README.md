# Relay · rescuing a shared delivery

This optional Two Bells Home experiment tests whether either player can save a failing carry. A one-tick interruption still gets the normal grace. If someone loses their grip for longer while moving, the other player hears a warning, sees a countdown and can brace. Amber uses F. Red uses Right Shift. Keep holding your own grip. Both grips must return by the deadline.

From the repository root with a release engine and a fresh Two Bells Home project, generate a separate game.

```sh
python3 -B starters/relay/make.py projects/two-bells-home projects/relay
python3 -B starters/relay/check.py projects/relay --jobs 3
cd projects/relay
./game demo --case rescue-00
./game review-takes miss-00 rescue-00 ../relay-review --at 924 --radius 240
./game trace --case rescue-00 --event value:catches --values brace_for,brace_by,saved_at
```

Try the role of Red just before Amber slips. Have Enter and Up held when the window opens. Tap Right Shift at the warning. Amber will grab again automatically on this recording. Keep walking until zero, release Up, then Enter. Give each attempt a new output file.

```sh
./game takeover --case miss-00 --player 2 --at 560 --record takes/practice.log
```

## Measure the window

The case named miss-00 expects a drop. The sweep asks whether changing just one input can produce a delivery. Each trial keeps all other actions intact. The original, too-late, wrong-player and missing-regrip recordings must still fail their deliveries. The campaign and all six earlier lift controls must keep their results.

```sh
./game sweep 2:brace --case miss-00 --start 719 --end 746 --duration 2 --goal delivered --jobs 3 --out ../relay-trials
```

On this route the warning is triggered at input 721, sounds at picture 722 and appears in the HUD at 723. A new press between input ticks 722 and 745 inclusive rescues the load. A button already held before the warning has no new press. One sample later than the deadline fails. Other recordings can have different timing or fail for unrelated reasons.

The extension changes when the crew commits to lowering the load. It keeps the original unjointed cargo, procedural arm and foot motors, support and delivery checks. A brace has no new physical pose yet. The 24-tick setting is an experiment awaiting player feedback.
