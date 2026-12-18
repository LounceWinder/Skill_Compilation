#!/usr/bin/env bash
# Read local state without fetching, changing branches or refreshing the index on disk.
set -eu
export GIT_OPTIONAL_LOCKS=0
if ! root=$(git rev-parse --show-toplevel 2>/dev/null); then
    printf '%s\n' '无法读取 Git 工作树，请检查当前路径、仓库挂载和访问权限。' >&2
    exit 1
fi
cd "$root"
branch=$(git branch --show-current)
printf '工作树  %s\n当前分支  %s\n' "$root" "${branch:-分离 HEAD}"
if git rev-parse --verify --quiet HEAD >/dev/null; then
    printf '当前 HEAD  %s\n' "$(git rev-parse --short HEAD)"
else
    printf '%s\n' '当前 HEAD  尚无提交'
fi
printf '\n%s\n' '工作区状态（上游信息来自本地缓存）'
git -c core.quotePath=false status --short --branch --untracked-files=all
printf '\n%s\n' '已暂存'
git -c core.quotePath=false diff --cached --name-status
printf '\n%s\n' '未暂存'
git -c core.quotePath=false diff --name-status
printf '\n%s\n' '未跟踪'
git -c core.quotePath=false ls-files --others --exclude-standard
printf '\n%s\n' '远程名称'
git remote
