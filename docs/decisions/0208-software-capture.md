# 0208. Bound pending copies on the Windows software renderer

Provisional, chosen unattended.

Two Windows runs ([035b472](https://github.com/obsessixnv/auteur/actions/runs/50032023079) and [d49b326](https://github.com/obsessixnv/auteur/actions/runs/50045184234)) failed to map a picture in the rain test after about 59 minutes. A third run exhausted the hour in that test. The adapter was Microsoft Basic Render Driver on DX12. Other runs on the same adapter finished in 37 to 51 minutes. The logs do not establish which pending copy failed or whether the driver was under memory pressure.

## Offscreen pictures

On that adapter, complete each readback before submitting the next settling draw. Use the same name check as the pinned wgpu-hal DX12 backend. Hardware keeps the two pending copies. Both paths still require two matching pictures and an empty pipeline queue. They share the same wait, unpacking, comparison and error handling. Report the adapter and the failing copy. Include the surface, effect, mode and tick on a rain test error. A failed mapping still fails the test immediately.

## Windows checks

The four most expensive software lighting tests together occupied about 28 minutes on a slow runner. Give those integration targets a separate job. Derive their complement from Cargo metadata so that a new integration test runs automatically. Fail if a named lighting target disappears. Keep library units, documentation tests, example builds, eligible binary targets and the rest of the workspace in the other job. CLI checks continue to run on their own. Keep the original debug profile, one test thread per job, 60 minute limit, picture sizes, seeks and pixel thresholds.

Run both commands from the repository root with the usual test prerequisites.

```sh
python -B .github/windows_libraries.py lighting
python -B .github/windows_libraries.py libraries
```

All 15 current render integration targets must occur exactly once across the jobs. The rain test must complete all three modes on the Windows software adapter. A hardware comparison can check the order of captures and pixels locally. Only the Windows jobs exercise the driver that failed.
