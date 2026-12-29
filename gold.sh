#!/usr/bin/env bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")"
unset OPENROUTER_API_KEY
export PATH="$PWD/.local/tools/usr/bin:$PATH"
export LD_LIBRARY_PATH="$PWD/.local/tools/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
vm=bz-win11-gold
base=$PWD/.local/vms
iso=$PWD/.local/windows11.iso
mkdir -p .local
v() { VBoxManage "$@"; }
dvd() { v storageattach "$vm" --storagectl SATA --port 1 --device 0 --type dvddrive --medium "$1"; }
case ${1:-} in
  audit)
    key=$(cat collect.ps1 sample.html | sha256sum | cut -d' ' -f1)
    iso=$PWD/.local/audit-$key.iso
    if [[ ! -f $iso ]]; then
      xorriso -as mkisofs -J -V BZ_AUDIT -o "$iso.tmp" -graft-points collect.ps1=collect.ps1 sample.html=sample.html
      mv -n -- "$iso.tmp" "$iso"
    fi
    printf '%s\n' "$iso"
    ;;
  create)
    [[ ! -e $base/$vm && ! -e .local/image.json ]] || exit 1
    sha256sum -c .local/windows11.iso.sha256
    v createvm --name "$vm" --platform-architecture x86 --ostype Windows11_64 --basefolder "$base" --register
    v modifyvm "$vm" --memory 8192 --cpus 4 --vram 128 --graphicscontroller vboxsvga --ioapic on --firmware efi --tpm-type 2.0 --boot1 disk --boot2 dvd --boot3 none --boot4 none --nic1 nat --nic-type1 82540EM --cable-connected1 on --clipboard-mode disabled --drag-and-drop disabled --uart1 0x3F8 4 --uart-mode1 disconnected
    v modifynvram "$vm" inituefivarstore
    v modifynvram "$vm" enrollmssignatures
    v modifynvram "$vm" enrollorclpk
    v modifynvram "$vm" secureboot --enable
    disk=$base/$vm/system.vdi
    v createmedium disk --filename "$disk" --size 98304 --format VDI
    v storagectl "$vm" --name SATA --add sata --controller IntelAhci --portcount 2 --bootable on
    v storageattach "$vm" --storagectl SATA --port 0 --device 0 --type hdd --medium "$disk"
    dvd "$iso"
    printf '{"sha256":"%s","edition":"Professional","language":"en-US"}\n' "$(cut -d' ' -f1 .local/windows11.iso.sha256)" > .local/image.json
    v startvm "$vm" --type gui
    ;;
  seal)
    [[ -e .local/image.json ]] || exit 1
    v showvminfo "$vm" --machinereadable | grep -Fx 'VMState="poweroff"' >/dev/null
    dvd emptydrive
    v modifyvm "$vm" --cable-connected1 off
    v snapshot "$vm" take clean
    ;;
  *) echo 'usage: bash gold.sh audit|create|seal' >&2; exit 2 ;;
esac
