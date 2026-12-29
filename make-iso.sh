#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
src=${1:?usage: bash make-iso.sh /path/to/ESD-USB}
out=.local/windows11.iso
mkdir -p .local
[[ ! -e $out ]] || { echo "$out exists" >&2; exit 1; }
export PATH="$PWD/.local/tools/usr/bin:$PATH"
export LD_LIBRARY_PATH="$PWD/.local/tools/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
paths=()
for item in boot bootmgr bootmgr.efi bootmgfw.efi efi setup.exe sources support autorun.inf; do
  [[ -e $src/$item ]] && paths+=("$item=$src/$item")
done
xorriso -as mkisofs \
  -iso-level 3 -J -joliet-long -D -relaxed-filenames -allow-lowercase -allow-multidot \
  -V BZ_WIN11 \
  -b boot/etfsboot.com -no-emul-boot -boot-load-size 8 \
  -eltorito-alt-boot -e efi/microsoft/boot/efisys.bin -no-emul-boot \
  -o "$out" -graft-points "${paths[@]}"
sha256sum "$out" > "$out.sha256"
