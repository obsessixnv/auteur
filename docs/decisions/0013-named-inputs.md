# 0013: Named inputs per player

Status: **built** (item 3 of the director's second list). The director decided: *the input log holds, per tick and per player, named actions with held state; M1 hashes must not change.* How it is done is recorded here. Date: 2026-12-11.

## The input of a tick

An input is, for each player, a set of named actions that are held, each with a whole number as its value. Players are numbered from 1. A value is 1 unless the log gives another, and never 0: an action with value 0 is not held.

A name is lower-case letters, digits and `_`. The engine gives no meaning to any name; `jump` means what the game's rules make of it.

## The log

A line says what **changes** at a tick. What is held stays held until it is let go.

```text
# tick player changes
0 1 +right
30 1 -right +jump
31 1 -jump
31 2 +aim=110
```

So a key held for a second is two lines, not sixty (spread report, count 7). Ticks must not go back. Several lines may have the same tick.

**The first format is still read.** A line of four whole numbers, `tick x y z`, gives player 1 the actions `x`, `y` and `z` with those values for that one tick. Both formats may be in one file. The logs of M1 to M4 are unchanged.

## What reads an input

- **A body driven by the log** (`driven s` in a scene, `N.driven s` in a world file) changes its velocity each tick by the actions `x`, `y`, `z` of one player, times `s`. The player is 1 unless `player n` (`N.player n`) names another. This is how each of four players drives a body of their own without a rule.
- **A rule** asks `world.player(n)`:

  | Call | True or value |
  | --- | --- |
  | `held("jump")` | while the action is held |
  | `value("aim")` | the value it is held with; 0 if not held |
  | `pressed("jump")` | in the first tick it is held |
  | `released("jump")` | in the first tick it is no longer held |

  `world.input` stays: the actions `x`, `y`, `z` of player 1 as numbers.

`pressed` and `released` compare this tick's input with the last one. The kernel keeps the input of the last step for this. It is written into a snapshot (`last ...`, only if anything was held) and copied into a fork, so the first tick after a restore or a fork does not see a held key as pressed again.

## Why M1's hashes do not change

A line of the first format gives the same three numbers to the same code as before. Two details were kept exactly:

- A driven body is not touched in a tick in which its player holds none of `x`, `y`, `z`. Adding a zero vector is not nothing: it turns `-0` into `0` and marks the body as changed, which wakes it.
- The numbers are multiplied and added in 32-bit floats in the same order.

`cargo test -p cli --test m1` compares against the recorded hashes of M1 and passes; CI compares the three systems.

## In snapshots

A `replay` line holds the input of one tick. It is written as `x y z` when the input is nothing but those three actions of player 1, so snapshots of M1 worlds are as they were. Otherwise it is one word per held action: `replay 301 1:jump 2:x=3`.

## Rejected

- **One line per tick with everything held.** It is what the first format did; a held key cost a line per tick.
- **Values as decimals.** A decimal has more than one reading across platforms unless its text is fixed; whole numbers have one. A stick's position is a whole number of thousandths if a game wants one.
- **Text input and pointers as their own kinds.** A pointer is two actions with values (`point_x=312`). Text is not needed by any test yet.
- **`pressed` worked out by the rule.** A rule keeps no state, so it cannot know the tick before.

## Limits

- An action's value is a 32-bit whole number.
- The log is read whole when a session starts. Play mode and the network host add to it while the world runs (`InputLog::hold`).
- Nothing maps keys of a keyboard to actions except play mode's own table (decision 0015).
