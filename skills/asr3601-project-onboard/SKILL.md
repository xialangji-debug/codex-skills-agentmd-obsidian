---
name: asr3601-project-onboard
description: Initialize or refresh local project context and a canonical variant fingerprint for ASR3601/ASR3602/360x/Crane/LVGL firmware repositories. Use when the user asks 初始化当前 360x 项目上下文, 生成项目 AGENTS, 新项目接入 Codex, 当前工程怎么配置, 记录这个项目编译命令, 生成变体指纹, project onboarding, or when a new firmware checkout needs project-level AGENTS.md, .codex-project index/build/zentao/protocol/variant files, and local git exclude entries.
---

# ASR360x 工程上下文

用于首次接入、切换分支后恢复已登记配置，或明确要求刷新工程上下文。不为普通小修改重复初始化。

## 执行

- 维护目标按 `%USERPROFILE%\.codex\skills-index\firmware\index.md` 的维护线防错流程处理；切换前 resolve，确认单次非默认线时先 begin 并仅在本任务传票据。写入准备前内置核对，不据禅道或目录选分支。

```powershell
# 只读检查：默认不写；配置缺失/绑定不符时明确停止，不猜参数。
python -B -X utf8 "$env:USERPROFILE\.codex\skills\asr3601-project-onboard\scripts\project_onboard.py" --repo . --dry-run --json
# 已获授权的配置准备。
python -B -X utf8 "$env:USERPROFILE\.codex\skills\asr3601-project-onboard\scripts\project_onboard.py" --repo . --prepare --json
```

- 真实分支、源码身份及 `.codex-project/asr3602-build-profile.json` 的已登记配置是依据；目录中的 APP/XCX 不能覆盖它们。
- 配置来自 `.codex/scripts/asr360x_profile_store.py`；没有确认记录就报告缺项，不把推断写成“用户确认”。
- 已有 `AGENTS.md` 和项目自有文档不覆盖，`--force` 也不扩大权限。只维护生成的 variant 视图；不改分支、暂存区、源码或远端。
- 构建/发布控制器已经提供通过的配置回执时，使用 `--refresh-view --configuration-receipt <回执>`；不再跑一次完整准备。
- 生成视图不证明构建或设备通过；保留历史证据级别。只在用户明确要求时记录记忆。
