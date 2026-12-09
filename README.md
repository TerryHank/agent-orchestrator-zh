# Agent Orchestrator 中文版

跨 CLI 智能体编排插件，提供原生简体中文监控面板，保留上游的项目、计划、任务、消息、问答、审查和用量功能。

- GitHub：<https://github.com/TerryHank/agent-orchestrator-zh>
- Gitee：<https://gitee.com/TerryHank/agent-orchestrator-zh>
- 基于 [Augani/agent-orchestrator](https://github.com/Augani/agent-orchestrator) 的 `8d9b897`，遵循 [MIT 许可证](LICENSE)，保留原作者及版权声明。
- 原版文档：[README.upstream.md](README.upstream.md)。本分支版本：`0.7.1-zh.1`。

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

脚本将 `~/.codex/config.toml` 中的 `marketplaces.agent-orchestrator` 指向中文版仓库，并刷新现有插件缓存及市场缓存的静态界面和 Skill。它不会替换运行器、重启服务、取消任务或更改任务记录。可用 `--codex-home` 指定其他 Codex 目录。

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

现有服务只刷新静态文件和 Skill，不在运行中替换 Python 模块；新版运行器在后续正常安装及启动时使用。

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
