#!/usr/bin/env bash
# Runs /review locally and blocks the prompt, so it never reaches the model:
# any model call would resend (and possibly re-cache) the whole conversation.
set -uo pipefail

input=$(cat)
prompt=$(jq -r '.prompt // ""' <<<"$input")
cwd=$(jq -r '.cwd // empty' <<<"$input")

trimmed="${prompt#"${prompt%%[![:space:]]*}"}"
if [[ ! "$trimmed" =~ ^/review([[:space:]]|$) ]]; then
  exit 0
fi

output=$("$HOME/.claude/scripts/nvim-review.sh" "${cwd:-$PWD}" 2>&1)
jq -n --arg reason "$output" '{decision: "block", reason: $reason}'
