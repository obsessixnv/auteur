# 0166. Import each shared model once per campaign

Provisional, chosen unattended.

A campaign validates every district before the first tick. Each world already reused one mesh for repeated bodies and mounts. The [package reader](../../crates/store/src/package.rs) now shares that work across the [manifest](../../crates/cli/src/levels/manifest.rs). Its key includes the world directory, the exact authored path and whether `shape fit` recentres the mesh. The first successful import supplies the geometry, material, optional reduced mesh and source fingerprint for that key. The worlds keep the resulting immutable mesh by reference.

Each world still reads its source and director settings. The reader records every file accessed for a mesh, including a buffer or map already used by an earlier model. On a hit it rechecks the full dependency list against the new package inventory. Missing files, links and invalid paths still fail. Directory aliases and changes of fit cannot override the validation of another mesh. A load takes the first validated contents at each model key for that pass. The table is private to the synchronous read and drops on success or error. Reopening a campaign checks edited files from scratch. A persistent path cache could miss an edit at the same name.

Standalone world reads also use the existing bounded [PNG decoder table](../../crates/store/src/model/surface.rs). This shares exact image contents between different meshes, including fitted and original versions. Each model retains its sampler and revision checks. Import and preparation of GPU materials remain separate operations.

## Checks

Run `cargo test --locked --release -p store --test textures --test package` and `cargo test --locked --release -p cli --bin eng levels::manifest::tests`. The [texture checks](../../crates/store/tests/textures.rs) require complete dependency inventories and rejection of a missing map on a hit. The [manifest regression](../../crates/cli/src/levels/manifest/tests.rs) checks mesh identity, different folders, an invalid late district, a one-byte recipe edit and replacing a single reference.

The six-district Vesper Keep fixture had 953 static imports across 452 glTF paths. The target was one glTF open per distinct key and at least 25% lower median time to the first `ready` message, with identical hashes. Three alternating pairs of fresh processes on Linux used the same files on a warm filesystem, at release optimisation with weather enabled. The command ran in the generated game folder with a fresh output directory for each run.

```sh
eng player scene.world --levels game.levels --rules rules --keys play.keys \
  --audio off --render state --ticks 1200 --out "$output"
```

After `ready 0`, send `tap 3 enter`, `wait 31`, `tap 3 enter`, `hold 23 w`, `hold 82 w` and `finish` on separate lines, waiting for each reply. All 143 hashes matched in every run.

| Measurement | Before | With sharing |
| --- | ---: | ---: |
| glTF files opened | 953 | 452 |
| PNG files opened | 2,871 | 1,368 |
| Median time to first rules source read | 15.137 s | 7.475 s |
| Median time to ready | 15.937 s | 8.025 s |
| Median peak resident memory | 540 MiB | 440 MiB |

A separate standalone Road check used `eng bench scene.world --ticks 1`. Its complete process fell from 8.79 s and 1,230 MiB peak to 3.03 s and 173 MiB peak, within the 350 MiB target. The command's own tick rate excludes startup.
