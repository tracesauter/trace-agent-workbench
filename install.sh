#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$HOME/.local/bin"
chmod +x "$ROOT/bin/aw"
ln -sf "$ROOT/bin/aw" "$HOME/.local/bin/aw"

echo "Installed aw -> $HOME/.local/bin/aw"

case ":$PATH:" in
  *":$HOME/.local/bin:"*)
    echo "$HOME/.local/bin is already on PATH."
    ;;
  *)
    echo "Add this to ~/.zshrc or ~/.bashrc if 'aw' is not recognized:"
    echo 'export PATH="$HOME/.local/bin:$PATH"'
    ;;
esac

echo "Verify with: which aw && aw --help"
