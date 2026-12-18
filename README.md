# 科研工作流技能集

两个可独立安装的 Codex 技能，分别用于检查科研代码仓库和整理机器学习实验结果。

| 技能 | 用途 | 随附工具 |
| --- | --- | --- |
| [research-repo-ops](skills/research-repo-ops/SKILL.md) | 查看 Git 状态，管理实验分支，分开提交代码和超参数，核对远程历史 | [本地仓库检查脚本](skills/research-repo-ops/scripts/inspect.sh) |
| [experiment-visualization](skills/experiment-visualization/SKILL.md) | 在离线 HTML 中逐帧对照真值、预测和残差，查看训练曲线及生效配置 | [ElasticLNO 适配说明](skills/experiment-visualization/references/lno.md)、[生成脚本](skills/experiment-visualization/scripts/lno_report.py) 和 [页面模板](skills/experiment-visualization/assets/report.html) |

## 安装

在有 Git 和 Bash 的环境中克隆仓库，按需运行一条或两条安装命令。

```bash
git clone https://github.com/LounceWinder/Skill_Compilation.git
cd Skill_Compilation
bash skills/install-research-repo-ops.sh
bash skills/install-experiment-visualization.sh
```

脚本将各技能复制到当前用户的 `~/.agents/skills/<技能名>/`。同名目标已存在时会停止，保留原文件。更新仓库后，已安装的副本不会自动更新。可以先用 `diff -ru` 对比两个目录，再决定如何保留本地修改。

## 在 Codex 中使用

安装后，在目标项目中开启新会话，输入相应提示。

### 检查科研仓库

> 用 $research-repo-ops 查看当前分支、已暂存和未暂存的改动，列出可能误提交的数据或权重。只检查本地状态。

也可以在 Git 工作树中单独运行检查脚本。它读取本地缓存的上游状态，没有联网刷新。

```bash
bash "$HOME/.agents/skills/research-repo-ops/scripts/inspect.sh"
```

### 整理实验结果

> 用 $experiment-visualization 为 outputs/run-01 生成离线中文报告。逐帧对照真值、预测和残差，标明未监督时刻。没有独立测试集时保留缺失说明。

将 `outputs/run-01` 换成实际运行目录。通用报告要求见技能说明，随附 Python 脚本依赖 ElasticLNO 仓库中的数据读取、模型和绘图模块。使用其他模型时需适配这些接口。

在可信的 ElasticLNO 项目根目录激活训练环境，确保可导入 PyTorch、NumPy、PyYAML、h5py、SciPy 和 Matplotlib。准备可信的 `last.pt`、检查点配置指向的数据集，以及可用的 `config.yaml` 和 `metrics.jsonl`，然后运行以下命令。

```bash
SKILL_DIR="$HOME/.agents/skills/experiment-visualization"
python "$SKILL_DIR/scripts/lno_report.py" outputs/run-01
```

默认输出为 `outputs/run-01/visualization/report.html`。文件已存在时用 `--output` 指定新路径。报告内嵌剖面数据和配置，分享前请检查数据权限、本机路径和敏感字段。仓库仅附带模板，不包含训练数据或权重。
