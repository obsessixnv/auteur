# 0027. File alternatives without choosing one

**provisional, chosen unattended**

One `queue` request submits two to eight distinct named world patches
for 1 to 600 ticks each. A request is capped at 64 KiB. Only one-line
world fields are accepted, with null for removal. Use the same parser,
director, fixed checks, inputs, rules, snapshot and judges for every
option. Changes must be synced before filing. The existing 30-tick
settling rule applies when an edit disturbs the physics. An option
that drops a judge, has no evidence, fails a check or duplicates
another patch prevents the whole filing. The engine supplies all
measurements. The agent cannot submit its own numbers.

`review/queue/<id>.json` stores the baseline, changes and judge evidence.
A repeated identical filing returns the same ID. The review page shows
the repository's queue separately from the approval of its two films.
Names and changes display as text. A same-origin click on the loopback
page can select only a pending option listed on that page. Offline the
director can use `eng choose <id> <number>`. Each writes a new file
in `review/choices/` with a one-based option number and selected
evidence. The first choice wins. The choice never edits a world or
approves a film. A later author still has to implement the choice
against the then-current world. These checks detect accidental drift,
with the same local trust boundary as review records.

Undo by detaching the queue tool and page section. The ordinary review
ID and approval evidence are independent of the queue. Keep or archive
the JSON records without a migration.
