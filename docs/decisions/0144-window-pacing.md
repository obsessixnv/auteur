# 0144 · Measure window updates separately from film readback

Provisional. Full PBR remains the default game view.

A profile reads rendered pixels back into CPU memory. A window also runs the rules, mixes sound when enabled, responds to input and waits on its presentation backend. The two measurements answer different questions.

## First draw and pacing

On the Breakwater opening, the first window update consumed over 700 ms on one Linux machine. The previous clock let the second update process the maximum of five ticks immediately. A local window now supplies its first pose before starting the game clock on the next callback. The socket worker already waits for its initial preview. Input and hashes still cover every simulated tick.

Use `--pacing` on project play or demo, or `--pacing summary` on native play and a standalone game. A bounded observer records the latest 3,600 intervals as the game hands a pose to the window. It includes the opening delay, joins no samples across pauses or start prompts and uses the campaign tick through transitions. The report includes the 95th percentile, worst interval and endpoint tick, number over the 60 Hz budget, repeated ticks and intermediate poses. The observer never grants ticks. See the [guide](../../authoring/AGENT.md#measure-the-window).

A virtual X framebuffer took over 180 ms at the 95th percentile with 600 intermediate poses missed. A 120 Hz headless Gamescope session on the same GPU ran both modes below 15 ms at the 95th percentile. Keep the display backend in comparisons. Neither setup proves monitor latency.

## Rendering choice

Use `--render balanced` to retain sky lighting, shadows, fog, bloom, tone mapping, antialiasing and authored reflections. The directional shadow map uses 1,024 pixels per side in each cascade. Ambient occlusion uses four samples per pixel and reflections use four linear and two bisection steps. This can soften shadow edges and lose fine reflections. An intermediate eight-sample trial with six linear and three bisection steps missed the offscreen target in both runs. The final preset passed two local trials. See [measurements](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/breakwater/README.md#timing). Runtime material changes and cuts still use the same stage as film rendering.

The stage also skips dirtying equal body and label transforms. The offscreen profiler recycles pixel buffers like the film path. Four pre-change PNGs remained byte-identical with those two changes alone. The timings overlapped across runs, so these changes carry no independent speed claim.
