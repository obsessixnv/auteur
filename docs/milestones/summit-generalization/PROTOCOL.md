# New starts on the frozen Summit controller

This is a one-shot comparison of the stock Sprint fixture with the 158/161 experiment in `docs/milestones/summit-balance`. Neither arm, test count, endpoint nor seed may be selected using these results. Keep all failures, including failed stops, falls and shoe inversions. A system error or disagreement between the two replay processes invalidates the run. Resolve such issues using the same inputs.

## Population and sampling

Use the original `interruptions.actions` generator on level ground with default physics and no external push. Take the first eligible 48 interruptions from seed 164291, 16 held turns from 165291 and 16 analogue runs from 166291, increasing by one within each family. Fix the sample size before play. This is a deliberately interruption-heavy mix, close to the 100 / 25 / 36 counts of the original 161. It samples the ordinary interruption generator without the older test's screening by difficulty.

* Each recording starts at tick 0–30. Held and analogue releases occur at 330–366. Held controls add left or right at 25–180, after the start. Analogue magnitude ranges from 250 to 780.
* Interrupted recordings release forward at 120–275, resume after 5–70 ticks and release again at 420–456.
* Exclude repeats against the 276-trial extension, all 161 historical starts, the two historical 20-seed blocks per family and the 20 extra pauses used in validation. Exclude repeats within the new sample. Also reject an interrupted stream if the entire press, release and resume sequence is already present, and reject a held turn that starts steering before forward motion is requested. Apply no physical or outcome-dependent filter. Archive the resulting exact control streams in `inputs.tsv`.

## Fixed measurements

Each arm uses the original rig, timestep, geometry, controls and 190 ticks after final release. Check the original Summit observer against a separate release CLI run through the final and full trace hashes, including state zero. Every physical score is from real simulated contact. Keep full precision for all tests.

1. The primary Sprint result uses the 161-start test's two requirements. The original `more.grade` must accept balance, physical limits and stopped motion. No planted shoe may travel over 50 mm in a stance intersecting ticks 144 through 312, using the original `plant.stances`. A shoe inversion anywhere during contact invalidates the grip measurement. Missing stance data also fails.
2. Report the original `interruptions.grade` as a separate movement check including sustained travel and restart, turn direction or analogue progress. Also report the conjunction of all checks.
3. For each endpoint report wins, losses, shared passes and shared failures per family and combined. Include all individual misses. A gain in aggregate with a lost pass is a regression on that input. A claim of general improvement on this sample requires a higher pass count and zero losses for both primary and combined checks. A clean gate requires every case to pass in the candidate. A release decision still needs the old failures resolved.

The budget is 80 paired recordings, two arms and two processes per recording. Each observer and replay keeps the existing 90-second timeout. Preserve the full sample even if the first recording fails. This sample is consumed once observed. Subsequent tuning will require a new blind sample.
