#!/usr/bin/env bash
# Use Ubuntu's signed index for development libraries and any extra
# packages requested by a job. Leave third-party indexes untouched.
set -euo pipefail

ubuntu=/etc/apt/sources.list.d/ubuntu.sources
if [[ ! -s "$ubuntu" ]]; then
    ubuntu=/etc/apt/sources.list
fi
test -s "$ubuntu"
sources=(-o "Dir::Etc::sourcelist=$ubuntu" -o "Dir::Etc::sourceparts=-")
sudo apt-get "${sources[@]}" update
sudo apt-get "${sources[@]}" install -y libwayland-dev libxkbcommon-dev libasound2-dev "$@"
