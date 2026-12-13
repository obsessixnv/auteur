# 0074. Compare the moving pieces with the same stage behind them

**provisional, chosen unattended**

The critic covered all 500 pieces in Jubilee with an opaque white
panel. All 500 projected centres still passed the brightness test.
A bright pixel cannot establish which side of the panel was drawn.

Keep the original screen bounds, brightness, motion and contact
checks. Also draw the same stage without the 500 moving pieces at
setup. The camera, screens and lighting are fixed. The four figures
are below the moving display. At every measured tick require a colour
channel at each projected centre to rise by more than eight levels
above the value at the same pixel without the pieces. Charge those
300,000 comparisons to the timed run. Report setup separately as
in [0067](0067-jubilee.md).

[The negative control](../../scenes/body/jubilee_cover.py) substitutes
the critic's opaque screen in a temporary world and requires the first
piece to fail at tick 1. This is a check for this fixed installation,
with a dark background and separated bright pieces. A different game
with a moving camera or overlapping objects would need another test.

Undo by removing the empty-stage draw and comparison from the
[benchmark](../../crates/cli/examples/jubilee.rs). This brings back
the bright-panel false positive.
