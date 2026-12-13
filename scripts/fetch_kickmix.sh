#!/bin/bash
# Fetches Qualtran's kickmix/ at the pinned commit into vendor/ (git-ignored).
set -euo pipefail
PIN=f559b12af459e7e97e6c6c382434431c03b903c9
cd "$(dirname "$0")/.."
mkdir -p vendor
if [ ! -d vendor/qualtran/.git ]; then
  git clone -q --filter=blob:none --sparse https://github.com/quantumlib/Qualtran.git vendor/qualtran
  git -C vendor/qualtran sparse-checkout set kickmix
fi
git -C vendor/qualtran fetch -q origin "$PIN"
git -C vendor/qualtran checkout -q "$PIN"
git -C vendor/qualtran log -1 --format='kickmix pinned at %H (%cd)'
