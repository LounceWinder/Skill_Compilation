#!/usr/bin/env bash
# Install this skill for the current user without overwriting any existing skill.
set -eu
source_dir="$(cd "$(dirname "$0")" && pwd)/experiment-visualization"
target="$HOME/.agents/skills/experiment-visualization"
if [ -e "$target" ] || [ -L "$target" ]; then
    printf '目标已存在，未覆盖 %s\n' "$target" >&2
    exit 1
fi
mkdir -p "$HOME/.agents/skills"
mkdir "$target"
for file in SKILL.md agents/openai.yaml references/lno.md scripts/lno_report.py assets/report.html; do
    mkdir -p "$target/$(dirname "$file")"
    cp "$source_dir/$file" "$target/$file"
done
printf '已安装 %s\n' "$target"
