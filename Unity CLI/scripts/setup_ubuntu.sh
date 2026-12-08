#!/usr/bin/env bash
set -euo pipefail

# Ubuntu bootstrap for Unity Hub and Git LFS.
# Unity Editor installation still requires signing in and activating a license in Hub.

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ ! -r /etc/os-release ]]; then
  echo "This installer requires Ubuntu." >&2
  exit 1
fi
# shellcheck disable=SC1091
source /etc/os-release
if [[ "${ID:-}" != "ubuntu" ]]; then
  echo "This installer requires Ubuntu (detected ${ID:-unknown})." >&2
  exit 1
fi
if [[ "$(dpkg --print-architecture)" != "amd64" ]]; then
  echo "Unity Hub's Ubuntu repository requires amd64/x86_64." >&2
  exit 1
fi

if [[ "$(id -u)" -eq 0 ]]; then
  SUDO=()
elif command -v sudo >/dev/null 2>&1; then
  SUDO=(sudo)
else
  echo "sudo is required." >&2
  exit 1
fi

echo "Installing Git LFS and Unity Hub prerequisites..."
"${SUDO[@]}" apt-get update
"${SUDO[@]}" env DEBIAN_FRONTEND=noninteractive apt-get install -y \
  ca-certificates curl git git-lfs gnupg

echo "Adding Unity's official Ubuntu package repository..."
"${SUDO[@]}" install -d -m 0755 /etc/apt/keyrings
key_file="$(mktemp)"
trap 'rm -f "$key_file"' EXIT
curl -fsSL https://hub.unity3d.com/linux/keys/public -o "$key_file"
gpg --dearmor <"$key_file" | "${SUDO[@]}" tee /etc/apt/keyrings/unityhub.gpg >/dev/null
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/unityhub.gpg] https://hub.unity3d.com/linux/repos/deb stable main" \
  | "${SUDO[@]}" tee /etc/apt/sources.list.d/unityhub.list >/dev/null
"${SUDO[@]}" apt-get update
"${SUDO[@]}" env DEBIAN_FRONTEND=noninteractive apt-get install -y unityhub

if git -C "$REPO_ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  git -C "$REPO_ROOT" lfs install --local
  if [[ -n "$(git -C "$REPO_ROOT" remote)" ]]; then
    echo "Downloading project assets from Git LFS..."
    git -C "$REPO_ROOT" lfs pull
  fi
fi

echo "Open ${REPO_ROOT} in Unity Hub with Editor 2022.3.62f3."
