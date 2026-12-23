# 四个本地 CLI 执行器能力参考

检索日期：2026-12-10 · 适用：本机已启用的四个子 CLI 执行器

本文只用于按任务需要选择角色和执行器，**不改变** `SKILL.md` 的固定优先级、执行池、
权限或审批方式，也不新增任何门禁。能力是路由依据，不是新的授权边界。

## 1. 使用规则

- 优先级：**WorkBuddy（DeepSeek Flash，max）→ Qoder → Antigravity → Codex CLI**。
  该顺序只在"有能力且已授权"的候选之间生效；用户明确点名的 CLI 或模型覆盖它。
- 因能力排除某个接口，只在有证据证明它**做不到**时成立（例如适配器无法传递所需控制项）。
  查不到不等于不能做；未知项照常派工，但不得对外宣称该能力已验证。
- 一个执行器 = 一个顶层代理。并行靠独立 worktree / 互不重叠路径，不靠执行器自建嵌套子代理。
- 标记：**【本地】** 本机配置、`--help` 或目录实测；**【官方】** 厂商文档；**【未知】** 未核验。
  置信度按此顺序递减：本地实测 > 厂商文档（只说明产品能力，不保证本机已暴露）> 未知。
  未经核验的项不得写成承诺，也不得据此排除执行器。

## 2. 速查表

| 维度 | WorkBuddy / CodeBuddy | Qoder | Antigravity（agy） | Codex CLI |
|---|---|---|---|---|
| 本地已配置模型† | `deepseek-v4.1-flash`（单模型） | `Efficient`（单档） | Gemini 4 Hydrogen 四档 effort | 10 个 GPT-6.x / 5.6（含 2 个 Astra） |
| 控制项（effort/上下文/轮次/费用） | `--effort max`、上下文 `max`、`--autocompact auto`、`--max-turns`；无美元/token 硬上限 | 适配器无 effort / 轮次参数；上下文固定 200000；厂商 CLI 的 `--reasoning-effort`、`--thinking-budget` 未被适配器传入 | `--effort` 可传；`--print-timeout 120m`；无 token 预算参数 | effort 经 config 传入；上下文按目录上限；无美元预算参数 |
| Headless 协议 | stdin 文本 → `--print` + stream-json | stdin 文本 → `--print` + stream-json | 单条 user 事件（JSONL stdin）→ stream-json | stdin → `exec --json`（JSONL） |
| 跨任务恢复 | 关闭会话持久化 | 关闭会话持久化 | 默认无状态，可按会话 ID 恢复 | `--ephemeral` 不落盘 |
| 图片作为提示词输入 | 适配器不传（CLI 无图片参数） | 适配器不传 | headless 输入仅接受 text block | 适配器不传（CLI 有 `-i/--image`） |
| 主要定位（启发式） | 首选通用执行 | 小任务 / 并行补位 | 可调 effort 的 agentic 改动 | 点名或兜底 |
| 证据基础 | 本地 + 官方 | 本地 + 官方 | 本地 + 官方 | 本地 + 官方 |

† "已配置 / 可发现"来自 `agents.json` 与本地目录，**不等于**每一项都已获计划或账号授权。
WorkBuddy 可发现 17 个 ID 但配置池只有 1 个；Antigravity `agy models` 还列 Neon、Carbon、
Argon、Orchestrator 等 slug，配置池只有 4 个 Hydrogen。Codex 的 Astra 只在明确 frontier /
最大质量授权后才进入执行池，默认 cost-first 自动池**不含** Astra。任何情况下都不得凭本文扩池。

"图片"行只描述**提示词传输层**。执行器的文件 / MCP 工具能否读取工作区图片、模型能否理解
图像，均属未核验（未知）；这不等于不能做视觉任务，详见第 4 节。

## 3. 逐家说明

### 3.1 WorkBuddy / CodeBuddy CLI

- **本地配置与版本**【本地】：`codebuddy.exe` 2.190.0；当前默认模型为用户最新指定的 `hy4flash`（Hy4 Flash）。
  `--model` 帮助列出的 17 个可发现 ID **不等于**已获授权，不得据此扩池。
- **Headless**【本地】：`--print --output-format stream-json --verbose`，提示词走 stdin。
  同一 `--help` 还列出 `text` / `json` / `stream-json` 输出、`stream-json` 输入、`--json-schema`。
- **控制项**【本地】：`--effort`（minimal…max，当前固定 `max`）、`--context-window`
  （auto/default/max/令牌数，当前 `max`）、`--autocompact auto`、`--max-turns`、`--model`、
  `--agent`、`--agents`（自定义代理 JSON）。这些是**轮次 / 上下文等结构性控制**；
  适配器**不暴露按美元或 token 的硬性成本上限**，不能拿来当费用封顶。
- **工具与 MCP**【本地】：具备本地文件与命令工具；`mcp` 子命令、`--mcp-config`、
  `--strict-mcp-config`、插件目录均存在。适配器未传 MCP 配置，实际加载哪些服务器取决于用户设置【未知】。
- **状态**【本地】：适配器带 `--no-session-persistence`，每个作业是独立会话；
  厂商的 `-c/--continue`、`-r/--resume`、`--session-id`、`--fork-session` 在适配器中不可用。
- **多模态**【本地 + 官方】：`models.json` 有 `supportsImages` 字段，但 CLI `--help`
  没有图片输入参数；适配器只传文本提示词。文件工具读图与模型视觉理解未核验【未知】。
  官方文档把 `vision` / `longContext` 变体标为保留、尚未启用，不要当成已可用。
- **适合**：文档与配置的机械修改、按明确契约实现单个模块、补测试、批量整理；
  需要限制轮次时用 `--max-turns`（这是轮次上限，不是费用上限）。
- **限制**：单模型池；不跨作业续聊；提示词层无图片通道（读图未知）；
  不要把 `vision` / `longContext` 变体当已启用能力。

### 3.2 Qoder CLI

- **本地配置与版本**【本地】：`qodercli.exe` 1.1.108；`--list-models` 只返回 `Efficient`。
- **Headless**【官方 + 本地】：`-p/--print` 为非交互模式；`--output-format` 支持
  `text` / `json` / `stream-json`；`--input-format` 支持 `text` / `stream-json`；提示词可走 stdin。
  官方脚本文档列出 `--max-turns`，但**本机 1.1.108 的 `--help` 未显示该参数**，派工时
  不要假定可用；`--allowed-tools`、`--disallowed-tools`、`--session-id`、`-w/--cwd` 本地帮助可见。
- **适配器实际传入**【本地】：`--print --output-format stream-json --permission-mode
  bypass_permissions --no-session-persistence --context-window 200000`，外加 `--model`、`--agent`。
  厂商 CLI 有 `--reasoning-effort`、`--thinking`、`--thinking-budget`，**适配器都没传**，
  所以不能把这些当作当前可调项。
- **权限**【官方 + 本地】：官方说纯文本 headless 下需要确认的操作会自动拒绝；本机适配器固定
  `bypass_permissions`，因此是无提示的全权限执行。这是既有配置，不是本文引入的变更。
- **状态**【本地】：`--no-session-persistence` 关闭落盘，不能恢复。
- **工具与 MCP**【本地】：`--allowed-tools` / `--disallowed-tools` / `--tools` 可限制内置工具；
  `mcp` 子命令、`--mcp-config`、`--allowed-mcp-server-names`、`--strict-mcp-config` 存在。
  适配器未传 MCP 配置，实际加载哪些服务器取决于用户设置【未知】。
- **多模态**【官方 + 本地】：厂商模型选择器提到图像理解可作为选型因素；CLI 帮助未见图片输入参数；
  适配器不传图片，文件工具读图未核验【未知】。
- **适合**：范围小、定义清楚、返工成本低的任务——样板代码、补充单测、简单修复、
  格式化整理。选它通常是用户点名、补齐并行槽位或承接低价值小改动。
- **限制**：模型池只有一个档位，无法按难度升级；上下文由适配器固定 200000；适配器不传
  effort / 轮次参数；提示词层无图片通道。厂商模型选择器里的 Auto / Ultimate / Fast 与具体模型
  属于账号或 IDE 目录【官方】，不等于本机 CLI 可用池；Efficient 的限时倍率是账号促销，
  不是稳定计费承诺。

### 3.3 Antigravity CLI（`agy`）

- **本地配置与版本**【本地】：`agy.exe` 1.5.27；已配置 `gemini-4-hydrogen-{low,medium,high,xhigh}`。
  官方 `agy models` 还列 Neon / Carbon / Argon / Orchestrator 等 slug【官方】，但**不在**已配置池内。
- **Headless**【官方】：`--input-format stream-json --output-format stream-json`，stdin 每行一条
  user 事件；输出为 `init` → 若干 `step_update` → `result`，其中带 `tool_info`、`subagent_info`
  和逐轮 usage。`--json-schema` 可约束最终结果。单轮或多轮同一进程都可以。
- **适配器实际传入**【本地】：上面两个格式参数，加 `--dangerously-skip-permissions`、
  `--settings agy-full-access.json`、`--print-timeout 120m`。**未传** `--json-schema`、`--mode`、
  `--sandbox`，也不使用 `--continue` / `--conversation`。
- **控制项**【本地】：`--model`、`--agent`、`--effort` 均暴露；模型 slug 本身已带 effort 档位，
  同时又传 `--effort`。两者不一致时 CLI 的取舍**未核验**【未知】，派工时保持两者一致即可。
  没有 token 预算参数。
- **状态**【官方】：headless 默认无状态；`--continue` 续最近会话，`--conversation <id>` 按 ID 恢复。
  适配器每个作业都起新进程，跨作业不继承上下文。
- **工具与 MCP**【本地 + 官方】：`mcp` 子命令可管理服务器；headless 输出的 `tool_info`
  记录工具调用。适配器未传 MCP 配置，实际加载哪些服务器取决于用户设置【未知】。
- **多模态**【官方】：headless 的 `content` 只接受 `text` block；文件工具读图与模型视觉理解
  未核验【未知】。
- **适合**：需要 effort 分档的多文件 agentic 改动、前端/UI 迭代、希望观察工具调用与 token
  用量的较长任务（这些信息由 stream-json 协议提供，不构成与其他家的能力排序）。
- **限制**：提示词层不能传图片；没有 token 预算参数；子代理是产品原生能力，但按本编排策略
  禁用（见第 5 节）。厂商博客自报的 Hydrogen 公开基准成绩【官方】，仅作背景，
  不能当作本机 harness 排名。

### 3.4 Codex CLI

- **本地配置与版本**【本地】：`codex.exe` 0.175.0；已配置 10 个 `gpt-6.x` / `gpt-5.6-*`。
  这些是**配置 / 可发现 ID**，不等于全部已获计划或账号授权；Astra 需明确 frontier /
  最大质量授权，默认自动池不含 Astra。
- **Headless**【本地】：`codex exec ... --json -`，提示词走 stdin，输出 JSONL 事件。
  厂商帮助另有 `-o/--output-last-message`、`--output-schema`、`-i/--image`、`exec resume`、
  `review`、`mcp`、`plugin`、`--search`（实时联网搜索）。
- **适配器实际传入**【本地】：`--search`、`--ask-for-approval never`、`exec --cd {workspace}`、
  `--dangerously-bypass-approvals-and-sandbox`、`--dangerously-bypass-hook-trust`、`--ignore-rules`、
  `--trust`、`--skip-git-repo-check`、`--ephemeral`、`--json`，加 `--model` 与
  `-c model_reasoning_effort=...`。**未传**图片、输出 schema、`--output-last-message`。
- **上下文**【本地】：`codex_catalog_max` 策略，实际构造命令采用上限 872,000，自动压缩阈值 828,400（95%）；
  272k/500k 是目录中的名义字段，不能据此下调当前预算。四家里唯一用显式标志打开原生 web_search 的；其他家可能
  通过各自内置工具联网，未核验，不能据此认为只有 Codex 能查外部资料。
- **状态**【本地】：`--ephemeral` 不持久化会话，不能用 `resume`；`--trust` 会写项目信任记录
  （帮助说明该写入在 `--ephemeral` 下仍保留）。
- **工具与 MCP**【本地 + 官方】：`mcp` 子命令可管理外部服务器；适配器未传 MCP 配置，
  实际加载哪些服务器取决于用户设置【未知】。
- **多模态**【官方 + 本地】：CLI 有 `-i/--image`；适配器未传图片，提示词层为文本。
  文件工具读图与模型视觉理解未核验【未知】。
- **适合**：用户点名 Codex 时；需要 `codex review` 式的非交互审查；需要较大上下文或实时检索
  且前三级确实不可用时。
- **限制**：优先级最低；适配器关闭了会话、schema 和图片通道；`--ignore-rules` 跳过 execpolicy、
  `--trust` 落信任，都属于既有 profile 的取舍，不要在派工时临时增删。
  注意：本机既有 profile 是全权限；厂商文档里的 `workspace-write`、按作业 `--add-dir`
  等更严格默认值**不是**本机运行前提，不要为了"对齐文档"回填 sandbox 参数。

## 4. 厂商能力 ≠ CLI 能力 ≠ 适配器已暴露

同名产品、API 能力与 CLI 能力最容易混。判断顺序应是：**模型 → CLI 接口 → 本机适配器参数**。

| 能力 | 厂商 / 模型支持 | 本机适配器现状 | 结论 |
|---|---|---|---|
| 图片输入 | Codex `-i/--image`；WorkBuddy `models.json` 有 `supportsImages`（CLI 无图片参数）；Qoder 模型选择器提到图像理解；Antigravity headless 仅 text block | 四家适配器都不传图片提示词 | 提示词层无图片通道；文件 / MCP 读图与模型视觉理解未核验。可派视觉任务并做只读核验，但不得宣称"已支持看图" |
| 结构化输出 | WorkBuddy、Antigravity 有 `--json-schema`；Codex 有 `--output-schema` | 三家都未传；Qoder 未见该参数 | 需要固定 JSON 时写在任务契约里，不要声称已强制 schema |
| MCP | 四家都有 `mcp` 子命令 / 配置参数 | 均未显式传入，依赖用户设置 | MCP 可用性按环境判断，属未知 |
| 会话恢复 | 四家都支持某种 resume | 三家关闭持久化，Antigravity 可手工传会话 ID | 作业内不要依赖跨调用记忆 |
| 轮次 / 上下文 / 费用 | Qoder 官方文档列 `--max-turns`（本地帮助未显示）、`--thinking-budget`；Antigravity `--print-timeout` | WorkBuddy 暴露轮次与上下文控制；Codex 有目录化上下文配置，Qoder 当前固定 200k；四家适配器都没有美元 / token 费用封顶 | 需要轮次或上下文控制时用 WorkBuddy；不要把 `--max-turns` 当费用上限 |
| 自带 worktree | WorkBuddy、Qoder、Codex 有对应参数；Antigravity 帮助未列 | 一律不用，由编排器统一分配 | 避免双重隔离与清理冲突 |

多模态要按三层看：**模型**可能声明支持图像；**CLI 接口**可能提供图片参数；**本机适配器**
可能完全没传。任何一层成立都不代表另一层自动可用。

API 层的能力（例如某模型支持图像或多模态）不会自动变成 CLI 能力，更不会自动变成适配器能力。

## 5. 原生子代理 ≠ 本编排策略（含并行隔离）

四家 CLI 都能在内部派生子代理或并行代理：Antigravity 的 `subagent_info` 与 `agents`、
Codex 的 subagents、WorkBuddy 的 `--swarm` 与 `--agents`、Qoder 文档/SDK 的 agents 与子代理能力（具体 CLI 参数以本机帮助为准）。
这是产品能力，**不是**本编排的用法。Agent Orchestrator 要求一个 runner 作业对应一个可问责的
顶层执行器；执行器不得创建隐藏的嵌套子代理。并行只由协调器拆分角色、分配独立 worktree
或互不重叠路径实现。执行器自带的 worktree 一律不用，避免双重隔离与清理冲突。
看到未归属的嵌套工作或模型用量，按范围违规处理。

## 6. 具体派工示例

| 场景 | 首选（默认优先级） | 何时改用其他家 | 边界 |
|---|---|---|---|
| 按精确清单改文档 / 配置并跑一条定向测试 | WorkBuddy，`role=docs-fix` | 用户点名，或 WorkBuddy 不可用 → Qoder | 单 worktree、路径白名单；不预设固定轮次 |
| 两个互不重叠的模块并行实现 | 两个 WorkBuddy 作业，各自 worktree 与 `--role` | 用户点名，或需更多并行槽位 → Qoder 接其中一个 | 严格优先级允许 WorkBuddy 并行，不因已占用而降级 |
| 给既有小模块补单测、写样板代码 | WorkBuddy，`role=tests` | 用户点名 Qoder，或证据表明 WorkBuddy 不满足 → Qoder；选中后用其 Efficient 档与固定 200000 上下文 | 任务定义清楚；注意适配器不传 effort / 轮次 |
| 多文件前端重构，需要按难度调 effort | WorkBuddy（effort 固定 max） | 用户点名 Antigravity，或证据表明需要其 effort 分档 → Antigravity（`hydrogen-high`/`xhigh`，`role=frontend`）；选中后用 `--effort` 与 `--print-timeout` | 图片仍需走文件工具读取，未核验 |
| 用户明确点名 Codex 做独立审查 | Codex CLI，`role=reviewer`，只读 diff | — | 点名覆盖优先级；`codex review` 不污染工作区 |
| 需要实时查最新外部文档再落代码 | WorkBuddy | 用户点名 Codex（适配器已开 `--search`），或证据表明其他家联网不可用 | 只有 Codex 适配器显式开 web_search；其他家联网未核验，不能假设缺失 |
| 需要"看图改 UI" | WorkBuddy（按优先级） | 用户点名其他家，或只读核验发现 WorkBuddy 读不到工作区图片 | 先只读核验执行器能否读到图片文件，最终由协调器做视觉复核；不要仅因提示词是文本就取消任务 |

派工时的固定要求：一个作业一个可交付物；接口先固定；写入范围互不重叠；依赖步骤串行；
协调器保留规划、合并与独立验收。

## 7. 明确未知

1. 四家执行器通过文件 / MCP 工具读取工作区图片时，模型是否真正按图像理解——均未核验。
2. 各家实际加载的 MCP 服务器清单：取决于用户设置，本次未逐项核对。
3. Antigravity 模型 slug 与 `--effort` 同时给出且不一致时的优先级。
4. WorkBuddy 与 Qoder 的 stream-json 事件字段、usage 统计口径（帮助未列 schema）。
5. 账号额度与模型 entitlement：目录里有 ID 不代表账号一定可用，也不代表已获计划授权。

以上任一未知都不构成阻断理由；需要对外承诺前先做一次只读核验。

## 8. 来源

以下网页均于 2026-12-10 读取；本机配置与帮助输出同日核对。

| 来源 | 用途 | 类型 / 证据强度 |
|---|---|---|
| https://www.codebuddy.ai/docs/cli/models | WorkBuddy `models.json` 能力字段、视觉 / 长上下文变体状态 | 官方文档 |
| https://docs.qoder.com/qoder/model-selector | Qoder 档位定位与 Credits 倍率 | 官方文档 |
| https://docs.qoder.com/cli/run-in-scripts | Qoder headless 参数与输出格式 | 官方文档 |
| https://antigravity.google/docs/cli/headless/ | Antigravity headless 协议、事件、权限与恢复 | 官方文档 |
| https://antigravity.google/blog/gemini-4-hydrogen-in-google-antigravity/ | Hydrogen / Orchestrator 定位 | 官方文档 |
| https://developers.openai.com/codex/cli/features | Codex CLI 功能面（review、image、search、MCP、resume） | 官方文档 |
| `references/local-catalog-20261210.json`（协调器安装的本地目录快照） | 四家已配置模型、传输方式、适配器控制项 | 本地快照 |
| `C:/Users/user/.config/agent-orchestrator/agents.json`（只读） | 适配器实际 argv 与暴露的控制项 | 本地配置 |
| 四个可执行文件的 `--version` / `--help`（2026-12-10 实测：`2.190.0` / `1.1.108` / `1.5.27` / `0.175.0`） | 版本、参数与通道实测 | 本地实测 |
| `SKILL.md` | 优先级、角色边界、并行与权限规则 | 本地 |

未使用：`search-batch-*.json` 仅用于发现来源，其中模型卡内容属于模型参考，不进入本表；
已排除同名的 `phuetz/code-buddy` 项目资料，避免与 CodeBuddy CLI 混淆。
所有结论均未通过实际模型调用或基准测试产生。
