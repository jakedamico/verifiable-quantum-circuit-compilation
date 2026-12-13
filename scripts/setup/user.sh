#!/bin/bash
# Runs as jake: uv, Python 3.13, the Kaggle tool and token, the repo.
set -euo pipefail
WINHOME=${WINHOME:?set WINHOME to your Windows home, e.g. /mnt/c/Users/<you>}
cd ~

if ! command -v uv >/dev/null 2>&1 && [ ! -x ~/.local/bin/uv ]; then
  curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null 2>&1
fi
export PATH="$HOME/.local/bin:$PATH"
uv --version
uv python install 3.13 >/dev/null 2>&1
uv python list --only-installed | head -3
uv tool install --force kaggle --with six >/dev/null 2>&1
kaggle --version

# The token: copied from the Windows side, never printed.
mkdir -p ~/.kaggle && chmod 700 ~/.kaggle
tr -d '\r\n\t ' < "$WINHOME/.kaggle/access_token" > ~/.kaggle/access_token
chmod 600 ~/.kaggle/access_token
echo "token bytes: $(wc -c < ~/.kaggle/access_token)"

# The repo: the working copy lives here; the Windows folder becomes a mirror.
WIN="$WINHOME/Documents/code/vqcc"
git config --global --add safe.directory "$WIN"
git config --global --add safe.directory "$WIN/.git"
git config --global init.defaultBranch main
mkdir -p ~/code
if [ ! -d ~/code/vqcc/.git ]; then
  git clone -q "$WIN" ~/code/vqcc
  cd ~/code/vqcc
  git remote rename origin mirror
  git config user.name jakedamico
  git config user.email 77427769+jakedamico@users.noreply.github.com
fi
cd ~/code/vqcc
git log --oneline | head -5
git remote -v
