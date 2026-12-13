# 0081. Reconstruct the reported movement and count the views

**provisional, chosen unattended**

A second program can reproduce the correct state hashes even if the
reported number of views or the distance travelled was edited. The
round 6 critic changed 3,717 views to 3,720, raised the final contact
count to 99,999,999,999 and gave the first driver a journey of nearly
ten billion metres. The old checker accepted all three substitutions.

On the ordered loopback schedule the first four streams fill the
display buffer in three frames. The start of time caps the initial
delay. A late join takes seven frames. Check every seat against the
number of ticks since its arrival, including the three or seven
missing frames. This enforces 3,600 more views per minute on the
steady connection. Recheck these counts if the display delay changes.

Run the [independent kernel](../../crates/net/examples/soak/activity.rs)
with `--activity`. Select driven bodies by player, measure their motion
in double precision and count newly touching moving pairs without a host.
All 305 distances rounded to decimetres and 61 cumulative counts matched
the [timed log](../milestones/night-4-soak/hour.txt). Pin the digest
of this ordered activity record as well as the earlier state trace.
The pre-fix control uses its own archived activity digest only. Its full
old trace still fails the current check.

Undo by omitting the independent activity mode and supplemental
comparisons. The physical and network measurements do not depend on them.
