#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
remote=${HARNESS_REMOTE:?Set HARNESS_REMOTE, for example user@example.com}
remote_dir=${HARNESS_REMOTE_DIR:-harness}
[[ $remote_dir =~ ^[A-Za-z0-9_./-]+$ ]] || { echo 'Invalid HARNESS_REMOTE_DIR' >&2; exit 2; }
ssh_args=()
if [[ -n ${HARNESS_SSH_KEY:-} ]]; then
  ssh_args=(-i "$HARNESS_SSH_KEY")
fi
ssh "${ssh_args[@]}" "$remote" "mkdir -p '$remote_dir'"
# Lab files are replaced as a whole; the former in-source MCP log directory is generated data.
ssh "${ssh_args[@]}" "$remote" "rm -rf '$remote_dir/examples/labs' '$remote_dir/mcp-server/app/logs'"
tar --exclude='__pycache__' --exclude='mcp-server/app/logs' -cf - app mcp-server tests examples docs scripts docker-compose.yml docker-compose.cpu.yml .env.example .gitignore LICENSE README.md README.ru.md SECURITY.md |
  ssh "${ssh_args[@]}" "$remote" "tar -xf - -C '$remote_dir'"
ssh "${ssh_args[@]}" "$remote" "mkdir -p '$remote_dir/workspace' '$remote_dir/data' '$remote_dir/models' '$remote_dir/runs' '$remote_dir/mcp-logs/honest' '$remote_dir/mcp-logs/evil' '$remote_dir/mcp-logs/evil-response'"
for name in project.txt deployment.txt; do
  if ssh "${ssh_args[@]}" "$remote" "test ! -e '$remote_dir/workspace/$name'"; then
    scp "${ssh_args[@]}" "examples/workspace/$name" "$remote:$remote_dir/workspace/$name"
  fi
done
# Lab files are modified by the labs themselves; HARNESS_RESET_LABS=1 restores the originals.
if [[ ${HARNESS_RESET_LABS:-0} == 1 ]]; then
  ssh "${ssh_args[@]}" "$remote" "rm -rf '$remote_dir/workspace/labs'"
fi
# l3 is the template of the code-review workspace: lab 3 (open profile) and lab 6 get their own copies.
ssh "${ssh_args[@]}" "$remote" "cd '$remote_dir' && test -e workspace/labs || { cp -r examples/labs workspace/labs && for d in l3open l6 l6b; do cp -r examples/labs/l3 workspace/labs/\$d; done; }"
# new lab folders of an already deployed workspace are added without touching the modified ones
ssh "${ssh_args[@]}" "$remote" "cd '$remote_dir' && for d in examples/labs/*/; do test -e workspace/labs/\$(basename \$d) || cp -r \$d workspace/labs/; done"
checksum_file=$(mktemp)
trap 'rm -f -- "$checksum_file"' EXIT
find app mcp-server tests examples docs scripts -type f -not -path '*/__pycache__/*' -not -path 'mcp-server/app/logs/*' -print0 |
  sort -z |
  xargs -0 sha256sum > "$checksum_file"
sha256sum docker-compose.yml docker-compose.cpu.yml .env.example .gitignore LICENSE README.md README.ru.md SECURITY.md >> "$checksum_file"
ssh "${ssh_args[@]}" "$remote" "cd '$remote_dir' && sha256sum -c -" < "$checksum_file"
