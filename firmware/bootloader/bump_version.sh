#!/usr/bin/env bash
# Bump the bootloader version by one, rolling over (Vita Recovery Menu style):
#   0.1.9 -> 0.2.0 -> 0.2.1 ... each field rolls at 9.
# Updates VERSION and the bl_version line in uEnv.txt. Run before each build.
set -euo pipefail
cd "$(dirname "$0")"

cur="$(tr -d ' \t\r\n' < VERSION)"
IFS='.' read -r a b c <<< "$cur"
: "${a:=0}" "${b:=0}" "${c:=0}"

c=$((c + 1))
if [ "$c" -gt 9 ]; then c=0; b=$((b + 1)); fi
if [ "$b" -gt 9 ]; then b=0; a=$((a + 1)); fi

new="${a}.${b}.${c}"
echo "$new" > VERSION
sed -i.bak "s/^bl_version=.*/bl_version=${new}/" uEnv.txt && rm -f uEnv.txt.bak

echo "Version: ${cur} -> ${new}"
