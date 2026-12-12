#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin"
if command -v codex >/dev/null 2>&1; then
  exec codex "$(cat NEXT.md)"
fi
echo '未找到 Codex CLI。请在 Mac 的 Codex 应用中打开当前 Solstice 文件夹，粘贴 NEXT.md 的内容。'
if [ "$(uname -s)" = Darwin ]; then open -R "$PWD/NEXT.md"; fi
