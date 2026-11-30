#!/usr/bin/env bash
# Boot a throwaway Ubuntu VM with QEMU/KVM (no root, no libvirt) for testing hostwright roles.
# HW_TEST_RELEASE=resolute (26.04, default) or noble (24.04).
# HW_TEST_SUDO_PASSWORD=<pw>: sudo asks for this password (tests ansible_become_password; on 26.04 that is sudo-rs).
#   tests/vm/up.sh <workdir>       SSH on localhost:2222 (user hw), guest port 8000 on localhost:18000
# Optional: HW_TEST_APT_MIRROR=http://mirrors.edge.kernel.org/ubuntu if archive.ubuntu.com is slow from your network.
# Needs: qemu-system-x86_64, qemu-img, genisoimage (or mkisofs), /dev/kvm. GPU roles can't be tested here.
set -euo pipefail
WORK="${1:?usage: up.sh <workdir>}"
mkdir -p "$WORK"
cd "$WORK"
REL="${HW_TEST_RELEASE:-resolute}"
IMG=$REL-server-cloudimg-amd64.img
if [[ ! -f $IMG ]]; then
  curl -fsSLO "https://cloud-images.ubuntu.com/$REL/current/$IMG"
  curl -fsSL "https://cloud-images.ubuntu.com/$REL/current/SHA256SUMS" | grep " \*\?$IMG\$" | sha256sum -c
fi
[[ -f id_ed25519 ]] || ssh-keygen -q -t ed25519 -N '' -f id_ed25519 -C hostwright-test
rm -f disk.qcow2 seed.iso
qemu-img create -q -f qcow2 -F qcow2 -b "$PWD/$IMG" disk.qcow2 30G
cat > user-data <<EOT
#cloud-config
users:
  - name: hw
    sudo: ALL=(ALL) $( [[ -n "${HW_TEST_SUDO_PASSWORD:-}" ]] && echo ALL || echo NOPASSWD:ALL )
$( [[ -n "${HW_TEST_SUDO_PASSWORD:-}" ]] && printf '    plain_text_passwd: "%s"\n    lock_passwd: false\n' "$HW_TEST_SUDO_PASSWORD" )
    shell: /bin/bash
    ssh_authorized_keys: ["$(cat id_ed25519.pub)"]
ssh_pwauth: false
$( [[ -n "${HW_TEST_APT_MIRROR:-}" ]] && printf 'apt:
  primary:
    - arches: [default]
      uri: %s
  security:
    - arches: [default]
      uri: %s
' "$HW_TEST_APT_MIRROR" "$HW_TEST_APT_MIRROR" )
EOT
printf 'instance-id: hw-test-%s\nlocal-hostname: hw-test\n' "$(date +%s)" > meta-data
genisoimage -quiet -output seed.iso -volid cidata -joliet -rock user-data meta-data
qemu-system-x86_64 -enable-kvm -cpu host -smp 2 -m 4096 -display none -daemonize -pidfile qemu.pid \
  -drive file=disk.qcow2,if=virtio -drive file=seed.iso,if=virtio,media=cdrom \
  -nic user,model=virtio-net-pci,hostfwd=tcp:127.0.0.1:2222-:22,hostfwd=tcp:127.0.0.1:18000-:8000 \
  -serial file:serial.log
ssh-keygen -R '[127.0.0.1]:2222' >/dev/null 2>&1 || true
for i in $(seq 1 90); do
  if ssh -q -i id_ed25519 -p 2222 -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$PWD/known_hosts" \
      -o ConnectTimeout=3 hw@127.0.0.1 'cloud-init status --wait >/dev/null 2>&1; true'; then
    echo "VM up: ssh -i $PWD/id_ed25519 -p 2222 -o UserKnownHostsFile=$PWD/known_hosts hw@127.0.0.1"
    exit 0
  fi
  sleep 3
done
echo "VM did not come up; see $PWD/serial.log" >&2
exit 1
