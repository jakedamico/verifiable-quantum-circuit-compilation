#!/bin/bash
# Runs once as root in the new Ubuntu 26.04 distro: user, sudo, packages.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

echo "== wsl.conf before"; cat /etc/wsl.conf 2>/dev/null || echo "(none)"

id jake >/dev/null 2>&1 || useradd -m -s /bin/bash -G sudo jake
echo "jake ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/90-jake
chmod 440 /etc/sudoers.d/90-jake

if ! grep -q "^default=jake" /etc/wsl.conf 2>/dev/null; then
  printf "\n[user]\ndefault=jake\n" >> /etc/wsl.conf
fi
grep -q "^\[boot\]" /etc/wsl.conf || printf "\n[boot]\nsystemd=true\n" >> /etc/wsl.conf
echo "== wsl.conf after"; cat /etc/wsl.conf

echo "== apt"
apt-get update -qq
apt-get install -y -qq --no-install-recommends \
  build-essential g++ gcc clang lld llvm mold ccache ninja-build cmake \
  git curl ca-certificates pkg-config unzip zip bc time file \
  python3-dev libgmp-dev libflint-dev libntl-dev \
  kissat cadical cryptominisat z3 >/dev/null
echo "== versions"
gcc --version | head -1
clang --version | head -1
mold --version
cmake --version | head -1
ninja --version
echo "march=native -> $(gcc -march=native -Q --help=target 2>/dev/null | grep -E '^\s+-march=' | tr -s ' \t' ' ')"
nproc; free -g | sed -n 2p
