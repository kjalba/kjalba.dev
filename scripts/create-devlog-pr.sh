#!/usr/bin/env bash
set -euo pipefail

FEED_PATH="${1:-$HOME/dev-journal/DEVLOG_FEED.md}"
BRANCH_NAME="devlog/$(date +%Y-%m-%d-%H%M%S)"
POST_PATHS=()
BRANCH_CREATED=0
COMMIT_CREATED=0

cleanup() {
  local exit_code="$1"

  if [[ "$exit_code" -ne 0 && "$COMMIT_CREATED" -eq 0 && "${#POST_PATHS[@]}" -gt 0 ]]; then
    for post_path in "${POST_PATHS[@]}"; do
      if [[ -f "$post_path" ]]; then
        rm -f "$post_path"
        rmdir "$(dirname "$post_path")" 2>/dev/null || true
      fi
    done
  fi

  if [[ "$exit_code" -ne 0 && "$BRANCH_CREATED" -eq 1 && "$COMMIT_CREATED" -eq 0 ]]; then
    git switch - >/dev/null 2>&1 || true
    git branch -D "$BRANCH_NAME" >/dev/null 2>&1 || true
  fi
}

trap 'cleanup $?' EXIT

if [[ -n "$(git status --short)" ]]; then
  echo "Working tree is not clean. Commit or stash changes before creating a devlog PR."
  exit 1
fi

if ! command -v gh >/dev/null 2>&1; then
  echo "GitHub CLI (gh) is required to create a devlog PR."
  exit 1
fi

# mapfile is unavailable in macOS /bin/bash 3.2, which launchd uses for the watcher
while IFS= read -r post_path; do
  POST_PATHS+=("$post_path")
done < <(python3 ./scripts/import-devlog-feed.py --feed "$FEED_PATH")

if [[ "${POST_PATHS[0]:-}" == "No new devlog entries to import." ]]; then
  echo "${POST_PATHS[0]}"
  exit 0
fi

for post_path in "${POST_PATHS[@]}"; do
  if [[ ! -f "$post_path" ]]; then
    echo "Importer did not return a valid post path: $post_path"
    exit 1
  fi
done

if git show-ref --verify --quiet "refs/heads/$BRANCH_NAME"; then
  echo "Branch already exists: $BRANCH_NAME"
  exit 1
fi

hugo --minify

git switch -c "$BRANCH_NAME"
BRANCH_CREATED=1
git add "${POST_PATHS[@]}"
git commit -m "Add devlog entries"
COMMIT_CREATED=1
git push -u origin "$BRANCH_NAME"
gh pr create \
  --head "$BRANCH_NAME" \
  --title "Add devlog entries" \
  --body "Automated devlog import from shared feed. Each feed entry is published as a standalone post."

trap - EXIT
