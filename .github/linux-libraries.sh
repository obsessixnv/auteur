#!/usr/bin/env bash
# The Ubuntu runner also has third-party package indexes. The three
# development libraries come from the distribution's own signed index.
set -euo pipefail

ubuntu=/etc/apt/sources.list.d/ubuntu.sources
if [[ ! -s "$ubuntu" ]]; then
    ubuntu=/etc/apt/sources.list
fi
test -s "$ubuntu"
sources=(-o "Dir::Etc::sourcelist=$ubuntu" -o "Dir::Etc::sourceparts=-")
sudo apt-get "${sources[@]}" update
sudo apt-get "${sources[@]}" install -y libwayland-dev libxkbcommon-dev libasound2-dev
