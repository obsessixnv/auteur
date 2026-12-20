# 0309 · Check independent files in parallel before opening a packaged game

20 December 2026. A package can contain thousands of textures and meshes.
Even with a [cover](0306-loading-window.md), reading them in series delays
the first window update. The complete file check still has to finish
before the game can start.

## Decision

Collect portable relative paths and check the directory structure and
name collisions first. Use the same inventory for packaging and launch.
With at least eight files totalling at least 16 MiB, start up to eight
readers including the caller, bounded by available parallelism. Smaller
games stay on the calling thread. Start large files first. Each reader
takes one job at a time, rechecks that it is a plain file, then streams
it through one 64 KiB buffer. If starting a reader fails, the remaining
readers and the caller drain the queue.

Keep the original byte order within each file. Sort the results by
relative path before reporting a read error or writing the manifest.
The file format and the requirement to check all delivered data are
unchanged.

## Evidence

A Linux package with 7,259 files and 1.30 GB of data ran in the same
private KWin display four times. Both launchers used the same files,
in the order previous, revised, revised, previous. Vulkan on an RTX 3060
at 1,280 × 720, sound and controller output disabled. All four runs
matched all 735 recorded states.

| Mean elapsed time since entry | Previous | Revised |
| --- | ---: | ---: |
| Dispatch completed | 1.818 s | 0.288 s |
| First cover update | 2.347 s | 0.757 s |
| Play available | 24.568 s | 22.669 s |

These are repeated local launches with filesystem caching. The first
update measures the window callback. Import and GPU warmup still dominate
the time to play and vary between runs.

One, two and eight readers produced the same manifest as the serial
calculation across buffer boundaries. The tests reject missing, changed
and extra files and a queued file replaced by a directory or a Unix
symlink. Both packaging tests and 107 CLI unit tests passed.
