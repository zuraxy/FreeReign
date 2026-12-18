#!/usr/bin/env bash
# One-time setup for the Route DJ engine inside WSL2 Ubuntu (or any x86_64 Linux).
#
#   bash engine/scripts/setup-wsl.sh          # NVIDIA GPU (default)
#   RDJ_TORCH=cpu bash engine/scripts/setup-wsl.sh   # no GPU (testing only; very slow)
#
# No sudo needed: uv and Python are installed into your home folder, and audio I/O uses
# bundled libraries (no ffmpeg required).
set -euo pipefail

ENGINE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TORCH_BUILD="${RDJ_TORCH:-cu128}"

echo "==> Route DJ engine setup ($TORCH_BUILD) in $ENGINE_DIR"

if ! command -v uv >/dev/null 2>&1; then
  echo "==> Installing uv (Python package manager) into ~/.local/bin"
  curl -LsSf https://astral.sh/uv/install.sh | sh
  # shellcheck disable=SC1091
  source "$HOME/.local/bin/env"
fi

if [[ "$TORCH_BUILD" == "cu128" ]]; then
  if command -v nvidia-smi >/dev/null 2>&1; then
    nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
  else
    echo "!! nvidia-smi not found. Install/update the NVIDIA driver on Windows (not inside WSL), then"
    echo "!! run 'wsl --shutdown' in PowerShell and reopen Ubuntu. Continuing; doctor will re-check."
  fi
fi

cd "$ENGINE_DIR"
echo "==> Installing Python 3.11 + dependencies (first run downloads ~3-5 GB; takes a while)"
uv sync --extra heavy --extra light --extra render --extra api --extra style --extra "$TORCH_BUILD"

echo "==> Checking the setup"
uv run rdj doctor || true

cat <<'EOF'

Next steps (see engine/README.md):
  uv run rdj ingest
  uv run rdj analyze --benchmark      # ~10 tracks, prints timing + projected total
  uv run rdj analyze                  # full run; safe to stop with Ctrl+C and resume
EOF
