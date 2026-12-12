#!/usr/bin/env bash
set -euo pipefail

# Sync all skills in this repository to local AI agent global skill directories.
# Usage:
#   ./scripts/sync-local.sh [antigravity|claude|all]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SOURCE_DIR="${REPO_ROOT}/skills"
TARGET="${1:-antigravity}"

sync_to() {
  local dest_dir="$1"
  local label="$2"
  mkdir -p "${dest_dir}"
  echo "Syncing skills to ${label} (${dest_dir})..."
  for skill_path in "${SOURCE_DIR}"/*; do
    [ -d "${skill_path}" ] || continue
    local skill_name
    skill_name="$(basename "${skill_path}")"
    rm -rf "${dest_dir:?}/${skill_name}"
    cp -R "${skill_path}" "${dest_dir}/${skill_name}"
    echo "  + ${skill_name}"
  done
}

case "${TARGET}" in
  antigravity)
    sync_to "${HOME}/.gemini/config/skills" "Antigravity"
    ;;
  claude)
    sync_to "${HOME}/.claude/skills" "Claude Code"
    ;;
  all)
    sync_to "${HOME}/.gemini/config/skills" "Antigravity"
    sync_to "${HOME}/.claude/skills" "Claude Code"
    ;;
  *)
    echo "Usage: $0 [antigravity|claude|all]" >&2
    exit 1
    ;;
esac

echo "Done."
