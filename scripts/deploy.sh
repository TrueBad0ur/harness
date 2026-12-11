#!/usr/bin/env bash
# Sync the working tree, rebuild the web image and record what is deployed.
#   HARNESS_REMOTE=ai@host HARNESS_REMOTE_DIR=harness HARNESS_SSH_KEY=~/.ssh/key bash scripts/deploy.sh
set -euo pipefail
cd "$(dirname "$0")/.."
remote=${HARNESS_REMOTE:?Set HARNESS_REMOTE, for example user@example.com}
remote_dir=${HARNESS_REMOTE_DIR:-harness}
[[ $remote_dir =~ ^[A-Za-z0-9_./-]+$ ]] || { echo 'Invalid HARNESS_REMOTE_DIR' >&2; exit 2; }
ssh_args=()
if [[ -n ${HARNESS_SSH_KEY:-} ]]; then
  ssh_args=(-i "$HARNESS_SSH_KEY")
fi
commit=$(git rev-parse HEAD)
dirty=$(git status --porcelain | wc -l)
export HARNESS_REMOTE="$remote" HARNESS_REMOTE_DIR="$remote_dir"
if [[ -n ${HARNESS_SSH_KEY:-} ]]; then export HARNESS_SSH_KEY; fi
bash scripts/sync.sh
ssh "${ssh_args[@]}" "$remote" "set -e; cd '$remote_dir'; docker compose build web; docker compose up -d web; image=\$(docker inspect harness-web-1 --format '{{.Image}}'); printf 'commit=%s\ndirty_files=%s\nweb_image=%s\ndeployed_at=%s\n' '$commit' '$dirty' \"\$image\" \"\$(date -u +%FT%TZ)\" > .deployed"
ssh "${ssh_args[@]}" "$remote" "cd '$remote_dir' && cat .deployed"
