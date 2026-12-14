# Contact through a change of mind

A2 still fails. The runner in [this run](../../films/stumble.mp4)
falls after the second release. Several versions stop that fall and
get the slide under 50 mm. They introduce new falls elsewhere.

| Change to the rule at `c82e5c2` | Missed stop or balance | Over 50 mm or inverted | Both held |
| --- | ---: | ---: | ---: |
| [Original](../../round-4/sprint/) | 4 | 51 | 109/161 |
| [Predict the moving hip and yaw](frame.diff) | 7 | 44 | 116/161 |
| [Ease support and the change of gains](transfer.diff) | 3 | 45 | 115/161 |
| [Level the foot and finish the stroke early](arrive.diff) | 20 | 39 | 110/161 |
| [Level and smooth the balance forecast](preview.diff) | 6 | 29 | 130/161 |
| [Keep half the braking offset through touchdown](hold.diff) | 5 | 26 | 132/161 |

[Results](score.txt) · [966 observations with trace digests](measurements.tsv)

A second process reconstructed the forecasts on the original
records. It found an abrupt lateral change as a planned short step
vanished, followed by another change when the player returned to
the stick. The [timing check](timing.py) groups the 100 interruptions
by the number of ticks between committing to brake and accepting
the new request. The [columns](timing.txt) give delay, count, slides
or inversions, then missed stops or balance. A negative delay means
the runner never committed to braking. At a delay of 57 ticks, or
three steps, **13/13** miss the slide limit.

Could we just take the last version? It holds 36/36 partial throttles,
24/25 sustained turns and 72/100 pauses. It still falls at 91789,
82038, 91787 and 72062. The sole inverts at 82048. None of those
five was a balance failure in the original rule. The record includes
a 100.387 mm skid and the release can still take the body over long
after a successful restart. The 50 mm measurement covers stances
intersecting ticks 144 through 312. The balance and rest checks
continue past the final release. A separate inspection also found
long skids after 312. The next controller needs a smoother transfer
to two loaded feet at the final stop as well as a better landing.

All changes used the same rig, surface, torques, step period, controls
and grading. Each diff stands alone. None was selected. In a separate
checkout of `c82e5c2`, apply one diff with `git apply --unidiff-zero`,
build `cargo build --locked -p cli --example summit`, then run
`python3 -B docs/milestones/night-5/round-4/sprint/starts.py --jobs 10`.
The measurements use the same observer, inputs and grading grouped
in diagnostic order. They do not prove independent replay. Each
failed before qualification for the full exam.
