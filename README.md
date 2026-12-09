# Agent Orchestrator 中文版

跨 CLI 智能体编排插件，提供原生简体中文监控面板，保留上游的项目、计划、任务、消息、问答、审查和用量功能。

- GitHub：<https://github.com/TerryHank/agent-orchestrator-zh>
- Gitee：<https://gitee.com/TerryHank/agent-orchestrator-zh>
- 基于 [Augani/agent-orchestrator](https://github.com/Augani/agent-orchestrator) 的 `8d9b897`，遵循 [MIT 许可证](LICENSE)，保留原作者及版权声明。
- 原版文档：[README.upstream.md](README.upstream.md)。本分支版本：`0.7.4-zh.1`。

## 执行细节由 Codex 处理，决策交给用户

默认 `question_owner=coordinator`：Codex 先查现有计划、决定、代码和配置，解答有依据且已获授权的执行细节；需要用户拍板的目标、范围、取舍及授权问题再带回聊天。项目决策反馈和明确标为用户负责的问题仍交给用户，已明确授权的动作不重复索要批准。不会按关键词自动批准操作。

```powershell
python plugins/agent-orchestrator/scripts/cli_agent_job.py preferences --question-owner coordinator --json
python plugins/agent-orchestrator/scripts/cli_agent_job.py inbox --plan-id <计划ID> --json
```

收件箱包含正文、来源、稳定的 `inbox_id` 及 `reply_route`。Codex 按上下文判断后处理或转问，再使用现有 `answer` / `answer-feedback` 命令回传。混合问题先查清执行部分，只将需要拍板的部分问用户，得到决定后回传完整答案。等待一个执行器的 `wait` 也会返回同计划其他执行器的问题和 `resolve_or_relay` 动作。收件箱本身只收集，不会生成猜测答案。需恢复全人工模式时可显式设置 `--question-owner user`。

```powershell
python plugins/agent-orchestrator/scripts/cli_agent_job.py inbox --wait-for-input --timeout-seconds 45 --json
```

回传依赖 Codex 正在监控/等待；当前不包含在 Codex 完全闲置时自动唤醒会话的后台服务。`--include-expired` 仅用于查看超时旧问题，`accepts_reply=false` 的问题不会被自动重开。10 项隔离测试覆盖执行问题分流、用户决策保留、原全人工模式、准确回传、跨执行器提醒、计划隔离和旧问题处理。

## 自动分工与方向纠偏

Codex 负责规划、拆分、最新决策、监控、纠偏和独立验收。编排器将有明确交付物的实现、调查、测试和文档任务交给已配置的其他 CLI；用户指定的 CLI、模型和推理参数优先。

`dispatch` 读取现有 `agents.json` 的 `automatic_routing`，结合任务类型、当前负载、任务偏好及已验收记录选择执行器。不会扩大计划已有的执行池。初始偏好为 Qoder 处理后端/修复/迁移，agy 处理前端/性能/安全，WorkBuddy 处理文档/测试；这些是可调整的启发式，**不是能力排名或实测基准**。负载和足够样本的审查结果可以改变选择，Codex CLI 保留为执行备选。

```powershell
python plugins/agent-orchestrator/scripts/cli_agent_job.py dispatch --plan-id <计划ID> --checklist-item <条目ID> --workspace <工作目录> --task-file <任务契约.md> --json
```

需要查看分配理由时加 `--dry-run`，不会创建任务。`--owner coordinator` 将规划和最终审查留给 Codex，`--owner executor` 明确交给执行器；也可在任务契约中加入 `# Execution owner`。没有计划的单项任务可使用配置中已有的自动执行池。已存在的执行返回监控/审查动作，已完成条目不会重复派发。

本机配置的 `automatic_routing` 采用以下结构；每个 CLI 的可执行程序和真实模型 ID 仍来自各自 profile：

```json
{"enabled": true, "clis": ["workbuddy", "qoder", "antigravity", "codex-cli"], "prefer_external": true, "fixed_effort": {"workbuddy": "max"}}
```

可用 `task_affinity` 覆盖初始任务偏好。agy 的模型 ID 如包含推理深度后缀，会随任务风险选择已有的 low/high/xhigh 条目；固定推理配置、显式选择、CLI 原参数、环境和上下文配置均予以保留。

执行过程中，Codex 可发送最新纠偏，而无需重启任务：

```powershell
python plugins/agent-orchestrator/scripts/cli_agent_job.py steer <任务ID> --file <最新方向.md>
```

指令先进入 `queued`，在执行器下一次进度回报工具结果中投递；新版本覆盖未读旧版本，全部发送和投递事件留在本地。`status --json` 可查看投递状态，`plan-checkpoint` 给出答疑、审查、修复和监控动作。投递不是已执行证明，Codex 仍须检查后续行为；运行中的长工具调用不会被抢占中断。

安装本版运行器供后续命令使用：

```powershell
python tools/install_zh.py --update-runtime
python tools/install_zh.py --update-runtime --check
```

该选项备份并更新运行器文件，不终止已加载的服务或任务。17 项自动分发/纠偏测试使用隔离的本地 Python 程序验证完整启动、环境保留、结果待审查、负载切换、用户点名优先、任务不重复和最新纠偏投递；不把测试程序冒称为真实 CLI 模型验收。路由只读取任务元数据和审查记录，避免为每个候选模型反复解析完整输出日志。

## 汉化范围

项目导航、智能体导航、任务表、阶段和状态、耗时、审核进度、消息、文件、测试、Token 用量、提问和回答、暂停刷新、连接提示及无障碍标签直接使用中文源码。日期和数字按 `zh-CN` 显示。

项目名、模型名、CLI 名、任务正文、文件路径和原始日志保留原文；未收录的服务端状态保留原值，便于排查。无需浏览器翻译，没有页面遮罩或 DOM 翻译补丁。

![中文界面演示（合成测试数据）](docs/dashboard-zh.png)

## 安装与固化

需要 Git、Python 3.11+ 和已安装 Agent Orchestrator 的 Codex。源码保留在插件缓存以外的稳定目录：

```powershell
git clone https://github.com/TerryHank/agent-orchestrator-zh.git D:\Workspace\agent-orchestrator-zh
cd D:\Workspace\agent-orchestrator-zh
python tools/install_zh.py
python tools/install_zh.py --check
```

无法连接 GitHub 时，从 Gitee 克隆，并选择 Gitee 作为后续安装来源：

```powershell
git clone https://gitee.com/TerryHank/agent-orchestrator-zh.git D:\Workspace\agent-orchestrator-zh
cd D:\Workspace\agent-orchestrator-zh
python tools/install_zh.py --source gitee
python tools/install_zh.py --source gitee --check
```

脚本将 `~/.codex/config.toml` 中的 `marketplaces.agent-orchestrator` 指向中文版仓库，默认只刷新静态界面和 Skill。指定 `--update-runtime` 才备份并更新运行器文件；两种模式都不会重启服务、取消任务或更改任务记录。保留内容相同的 Git CRLF/LF 文本，避免仅因换行格式让缓存仓库显示为已修改。可用 `--codex-home` 指定其他 Codex 目录。

旧文件备份至 `~/.codex/localization-backups/<时间>/`，不会写入源码仓库。页面刷新后即可看到中文。后续 Codex 刷新插件时从中文版来源取回代码及 Windows 兼容修复。首次安装仍需按 [上游文档](README.upstream.md) 在 Codex 中启用插件。

“固化”依靠受版本控制的中文源码、中文版安装来源和可重复执行的校验。单独写 Skill 或修改临时缓存不足以避免重装恢复英文；主动改回上游来源仍会恢复上游版本。

## 更新

```powershell
git pull --ff-only
python tools/install_zh.py
python tools/install_zh.py --check
```

维护者合并上游时保留中文 `web/`、Skill 的来源说明和 Windows 兼容改动，运行测试后再同步两个公开仓库。GitHub 与 Gitee 应指向同一提交。

## Windows 兼容

保留当前 Windows 安装已使用的修复：`msvcrt` 文件锁、Windows 进程存活查询、后台无窗口启动、取消时终止所属进程树，以及文件替换遇到短暂占用时重试。另修复锁竞争时先写锁定字节导致失败，以及无窗口问答子进程未显式传递标准流导致回答丢失。Linux/macOS 继续使用原有 POSIX 分支。

现有服务继续使用其已加载的 Python 模块。`--update-runtime` 更新磁盘上的运行器，供后续 CLI 命令使用，不强制重启已有进程。

## 验证

```powershell
node --check plugins/agent-orchestrator/web/app.js
python -m unittest discover -s plugins/agent-orchestrator/tests -p test_localization.py -v
python -m unittest discover -s plugins/agent-orchestrator/tests -p test_dashboard_server.py -v
python -m unittest discover -s plugins/agent-orchestrator/tests -p test_windows_runtime.py -v
```

本地化测试验证中文标签、动态状态、安装来源、其他配置字段保留、原件备份、重复执行无改动，以及运行器和任务文件未被改写。上游完整测试继续在 GitHub Actions 的 Linux 环境运行。

2026-12-09 Windows 本地验收：4 项本地化测试、3 项 Windows 运行兼容测试、14 项面板测试及 1 项 CLI 问答往返测试通过；1 项符号链接测试因当前会话无相应权限而跳过。真实 Chrome 的隔离测试页面另通过中文导航、用量、文件/测试页签、刷新保留回答草稿、提交回答、暂停/恢复和错误提示验收，无页面脚本错误。截图使用合成项目与任务数据。

仓库只包含源码和通用说明，不包含用户任务记录、Cookie、令牌、私有日志或模型资料。
