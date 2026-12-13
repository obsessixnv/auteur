# Night 5

Goal: a first version of the engine that a director can start making a
real game on. The five missions build toward one ten-minute slice.

| Mission | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| A · A character the player steers | In progress | Not started | Not started | Not started | Not started |
| B · Real assets through the gate | Not started | Not started | Not started | Not started | Not started |
| C · Looks, judged against a reference | Not started | Not started | Not started | Not started | Not started |
| D · Story tools | Not started | Not started | Not started | Not started | Not started |
| E · The slice and what surrounds it | Not started | Not started | Not started | Not started | Not started |

Started on 13 December 2026 at 22:18 Europe/Prague on `night/5`, from
`main` at `1676d37`. Work stops at 10:00 on 14 December.

## How the night works

- Rounds. Each round takes the lowest unfinished rung of every mission,
  A to E. A fresh critic process then tests that round's changes.
- A pass that meets the words of a test but not its purpose is a fail.
  Each rung records the sceptic's objection and the answer.
- No single-case passes. A behaviour passes only if it holds across at
  least 20 varied starts or input sequences chosen by seed. Each rung
  reports how many held.
- A rung that fails five times in a round is recorded and left for the
  next round. A failing test stays failing and visible.
- Each rung's full record is a file in [night-5](night-5/). This page
  links to it and keeps the table.

## Generation jobs

Limit: 40 jobs across all services. Used: 0.

| # | Rung | Provider | What | Recipe |
| --- | --- | --- | --- | --- |

## Waiting for the director

Nothing yet.

## Provisional decisions, chosen unattended

| Decision | What | Undo |
| --- | --- | --- |
| [0092](../decisions/0092-steering.md) | Live walking and two paces | Select the original trail with `trek` rules. |

## Rounds

### Round 1

**A1 in progress.** [The test](../decisions/0092-steering.md) requires
20 five-minute random runs and 20 separate steering and stop checks.
Standing still cannot earn a pass.
