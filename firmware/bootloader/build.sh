#!/usr/bin/env bash
# Build boot.scr from boot.cmd. Requires mkimage (u-boot-tools / uboot-tools).
#   Debian/Ubuntu: sudo apt install u-boot-tools
#   Fedora:        sudo dnf install uboot-tools
#   macOS:         brew install u-boot-tools
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v mkimage >/dev/null 2>&1; then
  echo "error: mkimage not found — install u-boot-tools" >&2
  exit 1
fi

mkimage -A arm64 -O linux -T script -C none -n "PS Portal Recovery" \
  -d boot.cmd boot.scr

echo "Built boot.scr ($(wc -c < boot.scr) bytes) from boot.cmd"
