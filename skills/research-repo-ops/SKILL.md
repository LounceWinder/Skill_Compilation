---
name: research-repo-ops
description: >-
  用户要求检查科研仓库 Git 状态、创建实验分支、提交代码或超参、同步远程、整理历史、准备或执行合并时使用。
  支持 branch、commit、pull、push、merge。单纯阅读或修改科研代码无需启动版本管理流程。
---

# 科研仓库 Git 管理

仅做用户要求的阶段。主分支（main、master 或实际默认分支）只保留可复现的稳定结果，实验代码必须走分支。提交不自动推送，推送完成后停止。合并时机由用户决定。

## 先识别工作树与风险

在目标工作树运行 `bash "$SKILL_DIR/scripts/inspect.sh"`，其中 `SKILL_DIR` 为本技能所在目录。也可用 `git branch --show-current`、`git status --short --branch`、`git diff --name-only` 和 `git diff --cached --name-only` 核实。**只查询本地状态时到此报告**，上游状态来自缓存，不自动联网或写入。

区分原有暂存、未暂存、未跟踪及本次改动。遇到分离 HEAD、无首个提交、冲突或未完成的合并、变基、拣选，说明影响并暂停依赖这些状态的写操作。无法访问仓库时核对路径与挂载，不擅自初始化、清理、丢弃改动、取消暂存或 stash。

## 创建实验分支

- 使用 `exp/fwi-lr-schedule`、`fix/dataloader-shuffle`、`paper/seg` 这类简短的 `exp/`、`fix/`、`paper/` 名称。校验 `git check-ref-format --branch "$branch"`，核实本地和远程同名分支，已有分支不重置。
- 以下命令以核实过的 origin 为例。用远程 HEAD、分支列表和用户要求确定基点，不能确定再问。不要展示带凭据的 URL。
- 确认切换不会破坏用户工作。默认 `git switch "$base"` 后 `git pull --ff-only origin "$base"`。对比 HEAD 与 FETCH_HEAD，本地领先时先核实额外提交是否属于基点。无远程时注明采用已确认的本地基点。主分支已有实验改动且当前基点正确时直接新建分支保留改动。
- 执行 `git switch -c "$branch" "$base"`，核对并告知用户当前分支和基点哈希，再开始写代码。任一步失败不得继续依赖该步的操作。

## 提交与可复现性

- 复查工作区和暂存差异。只用 `git add -- "$file"` 暂存具体文件，混合目的使用 `git add -p -- "$file"` 分块。禁止 `git add -A`、`git add .`、宽泛目录、通配全选和 `git commit -a`。原有无关暂存内容不得混入本次提交，无法安全隔离时询问。不要用按路径提交带入未暂存内容。
- **超参单独提交**，即使与代码在同一文件也应拆开。主题用 `{type}: {简短描述}`，例如 `exp: reduce learning rate 1e-3 → 5e-4`。类型包括 exp（实验配置）、feat（功能）、fix（修复）、refactor（行为不变的重构）、data（数据处理）、docs（文档）。写明改了什么、为什么改，禁止空泛的 update、fix、WIP。
- 随机种子、数据划分、依赖或环境变更在正文说明前后差异和复现影响。大型地震数据、原始数据及权重不入库，按路径维护 `.gitignore`。已跟踪时提醒用户可用 `git rm --cached -- "$file"` 保留本地副本，仅获授权后执行。日志、检查点、图片和报告默认排除，用户明确要求时先检查大小、隐私与仓库规则。禁止提交凭据和私钥。
- 检查 `git diff --cached --name-only`、`git diff --cached --stat`、`git diff --cached --check` 与完整暂存差异，运行相关测试，注明失败或未验证项。暂存为空不提交，不绕过钩子。用 `git show -1 --format='%h %s' --name-status HEAD` 核实实际提交。

## 远程同步

- 拉取前核对当前分支和上游。只允许 `git pull --ff-only` 或指定远程及分支的快进拉取。分叉时报告双方独有提交，禁止自动 merge、rebase、强推。
- 推送前核对实际推送地址与查询目标是否一致，检查所有待发布提交。用 `git ls-remote --exit-code --refs origin "refs/heads/$branch"` 查同名分支。退出码 0 表示存在，2 表示无匹配，其余错误先排查，不能当作新分支。
- 已存在时用 `git fetch origin "refs/heads/$branch"` 和 `git log --left-right --oneline FETCH_HEAD...HEAD` 核对两侧历史。仅在 `git merge-base --is-ancestor FETCH_HEAD HEAD` 成功时普通推送。新分支检查从基点起的提交。
- 用户要求推送时使用 `git push -u origin "$branch"`。核对远程分支哈希与本地 HEAD，拒绝时复查原因并报告。

## 合并、历史和破坏性操作

准备合并时保存源分支名与哈希，用 `git log --oneline "$base..$branch"` 查 WIP、fixup 及混合提交。安全切回主分支并快进同步，复核历史。用 `git diff --stat "$base...$branch"` 和 `git diff --name-status "$base...$branch"` 汇总实验差异、参数、复现、验证与冲突风险。**报告后等待明确合并指令**。执行前复核双方哈希，不自动推送主分支或删除源分支。

硬重置（`reset --hard`）、清理（`clean -fd`）、删除本地或远程分支、强推、改写历史（含 amend、squash、rebase）等操作前，说明具体命令、目标、影响及恢复条件并先确认。清理先预览，删分支前检查未合并提交。主分支和共享分支永远禁止强推，包括 `--force-with-lease`。获准改写个人分支时限定目标引用和预期远端哈希，远端变化立即停止。

## 操作报告

每个请求的 Git 操作结束或受阻时核对当前分支、本次暂存和提交文件、仍在暂存区的文件、本次提交哈希与主题、未跟踪和未暂存文件及冲突。无变更写“无”，无法核实则注明。区分已有 HEAD 与新提交，按需补充测试、同步结果和阻塞原因。
