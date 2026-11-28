#!/usr/bin/env bash
# PreToolUse hook (Bash and PowerShell tools). In this repository the humans make every commit
# and push (Decisions.md register, 2026-11-26), and nobody's uncommitted work may be destroyed.
# Blocks git commands that create commits, publish, or discard work. No jq needed.
#
# Exit 2 = block; the message on stderr is shown to the agent.

input="$(cat)"

# Only look at the command text (good enough without a JSON parser; false positives just block).
cmd="$(printf '%s' "$input" | tr '\n' ' ')"

# Allow aborting an in-progress operation (that restores state rather than creating it).
if printf '%s' "$cmd" | grep -Eq 'git[^;&|]*[[:space:]](merge|rebase|cherry-pick|revert|am)[[:space:]]+--abort'; then
  exit 0
fi

patterns=(
  'git([[:space:]]+-[cC][[:space:]]+[^[:space:]]+)*[[:space:]]+(commit|push|merge|rebase|cherry-pick|revert|am)([^a-zA-Z-]|$)'
  'gh[[:space:]]+pr[[:space:]]+merge'
  'git[^;&|]*[[:space:]]reset[[:space:]]+--hard'
  'git[^;&|]*[[:space:]]clean[[:space:]]+-[a-zA-Z]*f'
  'git[^;&|]*[[:space:]]branch[[:space:]]+-D'
  'git[^;&|]*[[:space:]](checkout|restore)[[:space:]]+\.([[:space:]]|$|")'
)

for p in "${patterns[@]}"; do
  if printf '%s' "$cmd" | grep -Eq "$p"; then
    echo "BLOCKED by .claude/hooks/block-git-writes.sh: in this repo the humans make every commit/push, and work may not be discarded (see CLAUDE.md > Git). Leave the changes in the working tree, list them, and offer a commit message instead." >&2
    exit 2
  fi
done

exit 0
