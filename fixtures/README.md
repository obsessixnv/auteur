# Engine fixtures

These small inputs exercise the importer, simulation, controls, sound
and packaging APIs. Keep a fixture's rules, controls and expected results
together. The active game lives under [games/briar](../games/briar/).

| Input | Check |
| --- | --- |
| [Worlds and control logs](SPREAD.md) | Reachable outcomes, replay hashes, levels and shutdown |
| [Four-player scenes](PARTY.md) | Shared rigs, local input, paired reactions and recordings |
| [Moonwell](moonwell/) | Gesture records and their keyboard equivalents |
| [Scanned paving](scans/) | [Swatch conversion](../authoring/swatch/README.md) and exact baked pixel tests |

The four scanned maps are [Cobblestone Floor 001](https://polyhaven.com/a/cobblestone_floor_001)
from Poly Haven, published under [CC0](https://creativecommons.org/publicdomain/zero/1.0/).
The two `pave_*.png` files are the expected conversions.

From a [built checkout](../BUILD.md), run

```sh
ENG=target/release/eng python3 -B fixtures/spread2.py
python3 -B fixtures/test_party_replay.py
python3 -B crates/cli/tests/shutdown.py target/release/eng
```

[Reusable starters](../starters/) generate editable projects on demand.
The Linux release check also tests older projects from a pinned revision
in its temporary CI workspace.
