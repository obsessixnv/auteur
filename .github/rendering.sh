#!/usr/bin/env bash
# Keep the separate renderer checks and their adapter diagnostic on all hosts.
set -euo pipefail

cargo test --locked -p render -p cli --test render --test film --test sky -- --nocapture 2>&1 | tee rendering.txt
if grep -q SKIPPED rendering.txt; then
  echo "::warning::Rendering tests were SKIPPED on $1: no graphics adapter. Nothing was drawn or checked."
else
  grep -E "adapter:|rows of sky" rendering.txt || true
fi
