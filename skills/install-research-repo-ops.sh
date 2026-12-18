#!/usr/bin/env bash
# Install for this user only. A pre-existing skill is never overwritten.
set -eu
source_dir="$(cd "$(dirname "$0")" && pwd)/research-repo-ops"
target="$HOME/.agents/skills/research-repo-ops"
if [ -e "$target" ] || [ -L "$target" ]; then
    printf '目标已存在，未覆盖 %s\n' "$target" >&2
    exit 1
fi
for file in SKILL.md agents/openai.yaml scripts/inspect.sh; do
    test -r "$source_dir/$file" || { printf '缺少文件 %s\n' "$file" >&2; exit 1; }
done
mkdir -p "$HOME/.agents/skills"
mkdir "$target"
mkdir "$target/agents" "$target/scripts"
cp "$source_dir/SKILL.md" "$target/"
cp "$source_dir/agents/openai.yaml" "$target/agents/"
cp "$source_dir/scripts/inspect.sh" "$target/scripts/"
printf '已安装 %s\n' "$target"
