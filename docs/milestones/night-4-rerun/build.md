# What determines the two local package hashes

The [item 20 log](../night-3-report.md#20-linux-and-windows-ci-artifacts) records the
SHA-256 of a Linux executable built from `2a90592` and the archive
around it. The original task checked that the program survived
packaging. It passed again in a separate directory. Matching the
old SHA-256 across builds required two additional controls.

## The path in the executable

A fresh build in a different directory gave the following output.

```text
archive: eng 0o755 207599824 bytes
601 hashes matched, final tick and hash 600 bde7fe51b1c2f508
original and unpacked executable sha256 e2fcb5b75beb530eba0d86b6e6ad946dbdc67cb1b89f2368adf6a68fc6b4ab54
target/eng-linux-x86_64.tar.gz sha256 acf6d301ce0b7cf907e932589e8b79d85cb2da863137480d6d57c830c55a4e86
```

[The rule compiler](https://github.com/obsessixnv/auteur/blob/2a90592/crates/script/src/check.rs#L22)
embeds the absolute path of the script crate to locate TypeScript.
Comparing ELF sections of the two post-fix executables also showed
this path in `.rodata`. To isolate the effect I used a fresh
`git archive 2a90592`, the pinned compiler, the installed compiler
for game rules and cached dependencies. I rebuilt the workspace crates
with a wrapper that gave just the script crate its original build
directory. I made no edits to the archived source or executable.

Run this from the same directory as the original checkout on the same
machine. A different path, Rust compiler, linker, build flags or
ownership metadata can change the bytes. This experiment targets
the earlier, pre-timer build. The current native packages are checked
[separately](artifacts.txt).

```bash
set -euo pipefail
export ORIG_BUILD_ROOT="$PWD"
d=target/old-archive-check
test ! -e "$d"
mkdir -p "$d"
git archive 2a90592 | tar -xf - -C "$d"
cp -R node_modules "$d"
cd "$d"
cat > dir.sh <<'SH'
#!/bin/bash
set -eu
if [[ "${CARGO_PKG_NAME:-}" = script ]]; then
    export CARGO_MANIFEST_DIR="$ORIG_BUILD_ROOT/crates/script"
fi
exec "$@"
SH
chmod +x dir.sh
RUSTC_WRAPPER="$PWD/dir.sh" cargo build --locked --release -p cli --bin eng
sha256sum target/release/eng
```

## The timestamp in the tar entry

The archive stores the modification time of `eng`. Ordinary packaging
of the matching executable still gave a different hash. I used the
whole second recorded on the original local Cargo completion log,
`stat -c %Y target/night3/logs/ci-build-linux.txt`, which returned
`1797041443`. That log is ignored build output. Both archives contained
the same executable byte for byte.

```bash
tar -czf target/normal.tar.gz -C target/release eng
tar --mtime=@1797041443 -czf target/recorded.tar.gz -C target/release eng
for package in target/{normal,recorded}.tar.gz; do
    sha256sum "$package"
    tar -xOzf "$package" eng | cmp - target/release/eng
done
target/release/eng run scenes/m1_chaos.scene --ticks 600 --epoch 0 \
    --inputs scenes/m1_inputs_a.log --hashes target/hashes
diff -u scenes/m1_hashes_a.txt target/hashes
printf 'step 400\nstatus\nquit\n' | target/release/eng live \
    games/topple/game.world --rules games/topple/rules \
    --inputs games/topple/strong.log
```

```text
0ea7827f741290cb2996f00495ab58feb9f2be404db10c6cf66c2fba27f6f33a  target/release/eng
326b181d93ca22aa05824294cef16804ef9aa8de56cedfaac555710cd28fc739  target/normal.tar.gz
425fa6f15f8cb1f886d42cadfd3a0b0e32669f1f690bd1b7e2327ef02bf37ed2  target/recorded.tar.gz
601 hashes matched
outcome won 3
ok tick 400 hash 108ea1b9793880f0
```

Both published digests match with those inputs. The build remains
sensitive to its location, and the archive remains sensitive to time.
No packaging setting was changed in CI.
