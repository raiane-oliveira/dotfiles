#!/usr/bin/env bash
# Gera uma mensagem de commit (conventional commits) a partir do diff staged.
# Usado pelo custom command "C" do lazygit (config.yml).

SYSTEM_PROMPT="You write git commit messages. Given recent commits and a staged diff, output ONE commit message.
Rules:
- Conventional commits: <type>(<scope>): <description>; include scope only if directly relevant
- Describe intent and impact, not raw edits; synthesize multiple changes into one summary
- Max 75 characters, imperative mood, match the tone of recent commits
- Output ONLY the raw message: no markdown, backticks, quotes, explanations or extra whitespace
Examples:
fix(app): add password regex validation
refactor(api): simplify request handling
style: remove unused imports"

{
  echo "Recent commits (tone reference):"
  git log -n 10 --oneline --no-decorate
  echo
  echo "Staged diff:"
  git diff --cached --no-color | head -n 1500
} | claude -p \
  --model haiku \
  --tools "" \
  --strict-mcp-config \
  --settings '{"disableAllHooks": true}' \
  --disable-slash-commands \
  --no-session-persistence \
  --system-prompt "$SYSTEM_PROMPT" \
  "Write the commit message for the staged diff above." 2>/dev/null | tail -n 1
