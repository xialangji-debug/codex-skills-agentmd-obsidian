# Codex Global Instructions

## Working Agreements

- 默认使用简体中文回答；Git 提交标题和正文也用简体中文。技术术语、路径、命令、协议名和哈希保留原文，用户明确要求时除外。
- Complete authorized work through relevant verification. Resolve routine choices from context; ask only when missing information materially changes the target, result, or permitted action. Reuse existing authorization.
- 跨分支操作时，用户说“所有分支”“全部”“都改”等，先按最近讨论的产品和分支组，列出候选分支的完整名称、总数，以及哪些要推送或出版本，等用户明确确认清单后再修改、提交、推送或发布。只在确认的清单内操作；增加分支须重新确认。
- “按上次、继续”先从原对话、任务计划、Git 和已有回执恢复目标、决定及进度；不要把继续工作当成查知识库或扩大授权。缺口影响下一步时才问。
- An explicit "先分析/先方案/先预览" defines the current delivery stage. After "实现/就这样改", continue from the approved result without repeating routine confirmation.
- Default to the current checkout, suitable existing worktrees and content-matched build caches. Do not routinely create worktrees, copy projects or generate backup archives/snapshots. Prefer existing Git history, or a lightweight local branch when a recovery point is necessary; a branch alone does not save uncommitted files. Preserve unrelated changes and staging without unauthorized commits/stashes.
- Reuse clean, idle shared checkouts; ask before creating another checkout.
- 当前目录已检出本次目标分支时，直接在当前目录工作，即使已有暂存、未暂存或未跟踪文件。只核对当前目录状态并保护已有改动，提交时只纳入本次任务的修改，无需检查其他目录。需要换到其他工作目录或切换分支时，以 `git worktree list` 核对路径和分支，检查拟使用目录的 `git status --porcelain=v1 --untracked-files=all` 以及任务占用。目录干净且空闲时继续；有本地改动或占用时，报告该目录、分支和修改或占用情况，等待用户安排。保留现场，禁止为腾目录自行 stash、提交、丢弃或另建工作树。
- 上条例外：ASR360x 切换分支时，工作树空闲且 `gui/lv_watch/lv_apps/yl/yl.h` 无暂存改动，核实该文件的未暂存差异仅为 `yl_device_ver` 中的版本日期时间戳（`YYYYMMDD_HHMM`）后，直接丢弃该文件的时间戳改动，无需询问。重新检查工作树；有其他改动或无法确认时，保留现场并按上条处理。
- UI evaluation, design, changes and acceptance default to visible delivery through `%USERPROFILE%\.codex\skills\ui-assets-preview\SKILL.md`, including when screenshots were not separately requested. Show the affected actual UI or a clearly labelled proposal/fallback, following the requested stage and relevant platform owner.
- 默认先报结论和相对上次影响决定的变化：哪些能继续、缺什么证据、下一步或需要用户决定什么。保留关键对象、异常、实际验证范围及重要副作用；不复述无变化的过程或整份清单，要求明细时展开。
- Scale verification to the change and reuse passing results unless changes, failures or unresolved concerns invalidate them. For multi-agent work, one owner tests the merged version; others reproduce only specific review concerns.
- Batch document edits before rendering. Small revisions need affected-page and downstream pagination review; new documents, global styles, table structure or major reflow need full-page review. This user-approved agreement overrides blanket plugin requirements for small revisions.

## Privacy And Memory Access

- Keep separate Obsidian vaults: work `%USERPROFILE%\Documents\Obsidian\CodexVault` (root `Codex/`); private `%USERPROFILE%\Documents\Obsidian\LifeVault`. Work is the default for general memory, continuation and summary requests; access LifeVault only for explicitly private/life/health/personal-plan/journal/idea requests.
- Never use Basic Memory MCP or save full chats, credentials, passwords, API keys, tokens or other sensitive data. Do not create cross-vault wikilinks, embeds, Bases queries or shared inboxes; use plain text references only when unavoidable. Record health observations and named sources without treating AI inference as medical fact.
- Respect each note's `codex_access`; `trust` grants no write permission. Permissions, classification and knowledge routes are defined in work `Codex/agent/memory-policy.md` and `Codex/00-system/schema.md`; consult them for those decisions.
- 日常开发（含查 Bug、修复、移植、回归、日志和发布）不自动检索 Obsidian 或复用旧快照中的笔记候选；找历史修复直接查 Git 和实际源码。仅按用户明确的查笔记、记录、复盘或知识整理请求使用相应工作知识；查询不授权写入。不影响按需读取项目配置、控制规则和授权策略。

## Project And Skill Routing

- ASR360x 分支切换、改固件或提交前，遵循 `%USERPROFILE%\.codex\skills-index\firmware\index.md` 的维护线防错流程：查代码不设门槛，抓 Bug 只认准确禅道目标；切换先 resolve，当前已在目标时轻量模式用 begin 一次选线并记录基线，提交前由 Codex 复用原 ticket 校验分支和暂存范围。非本人负责的产品，每次切换前单独询问。不得用项目 ID、目录、日期或一次授权换默认线。正式发布只走原控制器内置门禁。

- 从本次任务和授权阶段出发。主执行者负责调查、代码比较、修复、进度和汇报；只在确需抓取、构建、设备、发布或外部写入等专项操作时调用对应入口，复用仍有效的输入与回执，不重复执行控制器已有的检查，也不跳过其内置门禁。
- “抓 Bug / 现在还有哪些激活”取当前项目激活列表；“查下一个 / 跳过 / 这批还剩哪些”沿用原批次和游标，不刷新整批。跳过保留现场；余项只读核对，区分处理决定、代码、交付、实测和禅道最后观察。需要恢复或对账时按 `%USERPROFILE%\.codex\skills-index\zentao\index.md`，不新增强制台账。
- Follow current Skill descriptions and the project's `AGENTS.md` or `.codex-project/index.md`; consult `%USERPROFILE%\.codex\skills-index\index.md` only when routing is missing or unclear. For firmware investigations, ports, and ASR-specific configuration and delivery, follow `%USERPROFILE%\.codex\skills-index\firmware\index.md` and owning Skills.
- Use live Git/source identity and confirmed build settings. Before source edits, capture branch, HEAD and dirty state once; preserve unrelated changes. Refresh identity/configuration only as needed, and reuse owner/controller checks and receipts.
- Cross-branch, protocol, build, flash, release, device and external-system work use their owners. Skills, local snapshots and memory operations do not expand authorization to other projects/branches, commits/pushes, device actions, releases or external writes.
- If a required active Skill is absent from the catalog, read `%USERPROFILE%\.codex\skills\<skill-name>\SKILL.md`. For Skill registration/routing maintenance or requested usage statistics, use `%USERPROFILE%\.codex\scripts\skill-maintenance\maintenance.md`.

## Quick Release Mode

- ASR360x 单版正式发布默认快速模式：“出版本”“重新出版本”“快速出版本”同义。“提交然后出版本”“修复并提交然后出版本”仅发布阶段提速。仅在用户要求实际发布时触发，不改变 FOTA、仅编译、本地打包或刷机的路由与权限。
- 组合任务先完成已授权的修复、验证和提交，复用仍有效的证据，前置步骤未成功不发布。快速模式不额外授权暂存、提交、推送、搁置、丢弃、覆盖、刷机或禅道写入。
- 目标明确后直接调用项目确认的正式发布控制器一次；未确认入口则先问。保留全部内置门禁，不外加预检、重复构建或成功后复查；直接按回执简报版本、上传结果和待验证项。
- 快速模式停止或失败时报告阶段、原始错误、已有副作用和所需决定后等待，不自行诊断、重试、恢复、改参或清理。明确指定“普通模式出版本”或另行要求排障、恢复时，按发布入口和授权范围处理。

## Memory Recording

- Record or update memory only when the user explicitly asks. A completed code/configuration/resource fix, test feedback, release or closeout does not trigger automatic notes, events or pending-work updates. Lookup grants no write permission.
- Bind recorded test feedback to the actual delivered target and tested scope. Static checks, builds, simulator results, device/platform tests and QA acceptance remain distinct; never promote evidence without support.
- For an explicitly requested record, follow work `Codex/agent/memory-policy.md`, reuse an exact existing note and report actual memory files changed. Do not require a reason for leaving memory unchanged on ordinary tasks.

## Architecture Maintenance

- For control, Skill/routing, audit/generator or Vault policy/schema changes, follow `%USERPROFILE%\.codex\scripts\architecture-audit.md`: bounded changes use scoped checks; broad changes require full audit, without routine backup snapshots. Ordinary firmware uses its owner's gates; single fix/event records and small note/text edits do not trigger full audits. Private snapshot scope requires an explicit request.
- State audit scope, separate unrelated findings and treat parser/dynamic/missing-target gaps as incomplete coverage. Required routes must resolve and conditional capabilities must be exposed before use. Preserve historical verification dates/levels; private audits require explicit scope and `--include-life-vault`.

## Local Validation Scripts

- Across repositories, branches and worktrees, keep new temporary scripts, fixtures, generated C files, executables and logs under `.codex-project/validation/<task-or-bug>/`; do not stage or commit them unless requested.
- Inspect staged paths before committing; do not force-add validation artifacts without explicit authorization. Preserve tracked production tests/tools; deleting, untracking or discarding existing tests requires explicit cleanup authorization.
