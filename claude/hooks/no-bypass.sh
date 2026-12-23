#!/usr/bin/env bash
# Counts suppressions before and after the edit, so code that already had them stays editable.
set -uo pipefail

input=$(cat)
file=$(jq -r '.tool_input.file_path // ""' <<<"$input")
[[ "$file" == *.java ]] || exit 0

count() { grep -oE '@SuppressWarnings\b|@Disabled\b|NOPMD|CHECKSTYLE:OFF' | wc -l; }

if [[ "$(jq -r '.tool_name // ""' <<<"$input")" == "Write" ]]; then
  before=$(cat "$file" 2>/dev/null | count)
  after=$(jq -r '.tool_input.content // ""' <<<"$input" | count)
else
  before=$(jq -r '.tool_input.old_string // ""' <<<"$input" | count)
  after=$(jq -r '.tool_input.new_string // ""' <<<"$input" | count)
fi

if ((after > before)); then
  echo "Esta edição adiciona uma supressão (@SuppressWarnings, @Disabled, NOPMD ou CHECKSTYLE:OFF). Corrija a causa do aviso ou da falha do teste. Se for um falso positivo, pare e pergunte ao usuário." >&2
  exit 2
fi
