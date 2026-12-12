# adapters.sh — agent profile table per contracts/installer-cli.md (research R3).
# shellcheck shell=bash
# Data functions only; sourced by install.sh.

ADAPTER_IDS="claude codex opencode gemini cursor copilot kiro"

adapter_valid() {
  local id a
  for id in "$@"; do
    for a in $ADAPTER_IDS; do
      [ "$a" = "$id" ] && continue 2
    done
    return 1
  done
  return 0
}

# Project-relative skills dir; "" means the agent has no skills location.
adapter_skills_dir_project() {
  case "$1" in
    claude)                    printf '.claude/skills' ;;
    codex|opencode|gemini|cursor) printf '.agents/skills' ;;
    copilot)                   printf '.github/skills' ;;
    kiro)                      printf '.kiro/skills' ;;
    *) return 1 ;;
  esac
}

# Instruction delivery: '<mode>|<target>' where mode ∈ block|files|none.
adapter_instruction_project() {
  case "$1" in
    claude)          printf 'block|CLAUDE.md' ;;
    codex|opencode)  printf 'block|AGENTS.md' ;;
    gemini)          printf 'block|GEMINI.md' ;;
    cursor)          printf 'files|.cursor/rules|mdc' ;;
    copilot)         printf 'files|.github/instructions|verbatim' ;;
    kiro)            printf 'files|.kiro/steering|kiro' ;;
    *)               printf 'none|' ;;
  esac
}

# Paths whose presence in a project suggests this agent (interactive detect only;
# suggestions are always user-confirmed, research R8). Space-separated.
adapter_fingerprints_project() {
  case "$1" in
    claude)   printf '.claude CLAUDE.md' ;;
    codex)    printf '.agents AGENTS.md' ;;
    opencode) printf 'opencode.json opencode.jsonc' ;;
    gemini)   printf 'GEMINI.md .gemini' ;;
    cursor)   printf '.cursor' ;;
    copilot)  printf '.github/copilot-instructions.md .github/instructions .github/skills' ;;
    kiro)     printf '.kiro' ;;
    *)        printf '' ;;
  esac
}

# Scope selector: 'project' (default) or 'user'; set by install.sh --scope.
ADAPTER_SCOPE=project

adapter_skills_dir() {
  if [ "$ADAPTER_SCOPE" = user ]; then adapter_skills_dir_user "$1"; else adapter_skills_dir_project "$1"; fi
}
adapter_instruction() {
  if [ "$ADAPTER_SCOPE" = user ]; then adapter_instruction_user "$1"; else adapter_instruction_project "$1"; fi
}
adapter_fingerprints() {
  if [ "$ADAPTER_SCOPE" = user ]; then adapter_fingerprints_user "$1"; else adapter_fingerprints_project "$1"; fi
}

# User-scope (global) tables; paths relative to $HOME. Sources: official agent
# docs verified 2026-12-11 (see docs/agent-install.md). Cursor user rules are
# settings-UI only, so cursor instruction delivery is 'none' in user scope.
adapter_skills_dir_user() {
  case "$1" in
    claude)                      printf '.claude/skills' ;;
    codex|opencode|gemini|cursor) printf '.agents/skills' ;;
    copilot)                     printf '.copilot/skills' ;;
    kiro)                        printf '.kiro/skills' ;;
    *) return 1 ;;
  esac
}

adapter_instruction_user() {
  case "$1" in
    claude)   printf 'block|.claude/CLAUDE.md' ;;
    codex)    printf 'block|.codex/AGENTS.md' ;;
    opencode) printf 'block|.config/opencode/AGENTS.md' ;;
    gemini)   printf 'block|.gemini/GEMINI.md' ;;
    copilot)  printf 'files|.copilot/instructions|verbatim' ;;
    kiro)     printf 'files|.kiro/steering|kiro' ;;
    *)        printf 'none|' ;;
  esac
}

adapter_fingerprints_user() {
  case "$1" in
    claude)   printf '.claude' ;;
    codex)    printf '.codex' ;;
    opencode) printf '.config/opencode' ;;
    gemini)   printf '.gemini' ;;
    cursor)   printf '.cursor' ;;
    copilot)  printf '.copilot' ;;
    kiro)     printf '.kiro' ;;
    *)        printf '' ;;
  esac
}
