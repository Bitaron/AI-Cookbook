#!/usr/bin/env bash
# Stop the test VM started by up.sh and delete its disk (the base image is kept).
set -euo pipefail
WORK="${1:?usage: down.sh <workdir>}"
[[ -f "$WORK/qemu.pid" ]] && kill "$(cat "$WORK/qemu.pid")" 2>/dev/null || true
rm -f "$WORK/qemu.pid" "$WORK/disk.qcow2" "$WORK/seed.iso" "$WORK/known_hosts"
