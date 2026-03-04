---
name: git-commit-workflow
description: Standardize Git commit message workflow for this repository. Use when creating or amending commits to follow AGENTS.md rules with prefix style like feat fix docs, detailed Chinese body describing context and implementation, and Codex co-author trailer handling when Codex participated.
---
# Git Commit Workflow

本技能仅保留一个跨平台 Python 入口，用于一次性完成校验、补 trailer、提交和乱码自愈。

## 推荐流程

1. 先准备提交信息文件（UTF-8，输入允许带 BOM）。
2. 运行 Python 命令完成提交或 amend。

```bash
python ~/.codex/skills/git-commit-workflow/scripts/commit_workflow.py \
  --message-file <message-file> \
  [--codex-participated yes|no] \
  [--amend]
```

## 参数说明

1. `--message-file`：提交信息文件路径（必填）。
2. `--codex-participated`：默认 `yes`；为 `no` 时不追加 Codex trailer。
3. `--amend`：使用 `git commit --amend -F <message-file>`。

## 自动规则

1. 校验 subject 前缀（`feat:` `fix:` `docs:` 等）。
2. 校验 body 非空且包含中文（遵循 `AGENTS.md`）。
3. 按需追加并去重 trailer：
`Co-authored-by: Codex <codex@users.noreply.github.com>`。
4. 提交前把消息文件统一重写为 UTF-8 无 BOM。
5. 提交后检查最新 commit message，如检测到 BOM 迹象则自动 amend 修复。

## 故障排查

1. `python command not found`：安装并配置 Python 到 PATH。
2. `Commit message file must be UTF-8 encoded`：将消息文件转为 UTF-8 后重试。
3. 提交失败但非校验错误：按终端输出检查 git 原始报错（例如无暂存内容）。
