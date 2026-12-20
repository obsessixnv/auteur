# 0229. Smaller standalone games

[The Last Toll](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/toll/STUDY.md) exposed a fixed cost on even a small game. A native game contains the engine executable with a game description appended. On Linux the release linker was keeping a full symbol table in every copy. The symbols help a developer interpret stack traces. A player does not need them to run, save or replay.

Strip symbols when Cargo links the release CLI. Keep the existing development profile with line tables. Leave other packages, optimisation, asset encoding, native game format and the reader alone. To investigate a crash, keep the exact binary and its matching data and make a separate diagnostic build. A rebuild can have a different identity. See [building](../../BUILD.md).

Two alternatives had drawbacks. Running a platform command on a finished game can truncate the embedded description. Making players install a shared executable separately would change how a game is distributed and how an old version is kept with its saves.

## Linux check

Build the CLI with and without `--config 'profile.release.package.cli.strip="none"'`. Run each on the same [revised Silver project](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/toll/README.md#silver) with PBR at 1280 × 720. Compare file sizes in bytes on the same filesystem and compare every file in the two data directories. Require at least 20% off the uncompressed game directory on this machine, identical data, and zero differences across all five recordings and all their restarts.

| File or directory | Diagnostic release | Regular release |
| --- | ---: | ---: |
| `eng` | 215,817,112 | 138,720,568 |
| `linux/game` | 215,904,120 | 138,807,576 |
| `linux/` including data, measured with `du -sb` | 264,193,620 | 187,097,076 |

The same 77,096,544 bytes came out of each, a 29.2% reduction for this game directory. All data files matched. The regular release reproduced 601 states from the M1 reference. Silver's `./game verify-build ../playable/linux/game --resume-all --jobs 2` matched all 29,420 states and all 25,300 states after restarting. Both passes through the build pipeline produced the same regular executable. Archive sizes, other platforms and a different mix of assets can give different savings.
