#!/usr/bin/env bash
set -euo pipefail

here=false
if [[ "${1:-}" == "--here" ]]; then
  here=true
  shift
fi

root=$(git -C "${1:-$PWD}" rev-parse --show-toplevel 2>/dev/null || realpath "${1:-$PWD}")

lastModified=$(
  {
    git -C "$root" diff --name-only --diff-filter=d HEAD 2>/dev/null
    git -C "$root" ls-files --others --exclude-standard 2>/dev/null
  } | (cd "$root" && xargs -r -d '\n' ls -t --) | head -n 1 || true
)

if $here; then
  cd "$root"
  exec nvim ${lastModified:+"$lastModified"}
fi

cmd="nvim"
[[ -n "$lastModified" ]] && cmd="nvim $(printf '%q' "$lastModified")"

if [[ -n "${HERDR_ENV:-}" ]]; then
  pane=$(herdr tab create --cwd "$root" --label review --focus |
    sed -E 's/.*"root_pane":\{[^}]*"pane_id":"([^"]+)".*/\1/')
  herdr pane run "$pane" "$cmd" >/dev/null
elif [[ -n "${TMUX:-}" ]]; then
  tmux new-window -c "$root" -n review "$cmd"
else
  echo "Nenhum multiplexador (herdr/tmux) detectado. Rode: cd $(printf '%q' "$root") && $cmd" >&2
  exit 1
fi

echo "Neovim aberto em $root${lastModified:+ ($lastModified)}"
