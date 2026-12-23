# 本地模型能力索引（按精确别名）

> 用途：为 Agent Orchestrator 的有界任务派工提供“来源可追溯”的模型画像。
> 范围：只覆盖本机已保存 catalog 中的精确 ID，不扩大执行池，不改变权限。
> 检索日期：2026-12-10。本文是研究参考，不是执行授权。

## 0. 先读：授权、优先级与解释边界

1. **WorkBuddy 默认授权仍只有 `deepseek-v4.1-flash`。** 其余 16 个 WorkBuddy ID 是 catalog 研究发现；本文不据此把它们加入执行池，也不新增“逐模型审批”流程。是否使用由用户明确选择或既有 `agents.json` / 计划执行池 / 既有工作流决定；当前研究不改动现有池。
2. **CLI 顺序仍是 WorkBuddy > Qoder > Antigravity > Codex**，只在具备任务所需接口且已在既有授权池内时适用。用户明确点名的 CLI/模型/effort 覆盖此顺序；本文不自动扩池、不改权限。
3. **既有 frontier 成本边界照旧。** `gpt-6.2-astra` / `gpt-6-astra` 仍只在既有 maximum-quality 或 expensive-executor 批准下执行；本文不构成该批准。除这一既有边界外，本文不为其他模型新增许可要求。
4. **任务匹配是建议，不是准入闸门。** 实际派工仍受 `agents.json`、计划执行池、成本规则和 Codex 审查约束。
5. **“CLI 列表里有” ≠ “账号有 entitlement” ≠ “本次可执行”。** 本地 catalog / `--help` / 模型列表只证明发现，不证明身份、模态暴露或执行授权。
6. **有效上下文 = min(厂商文档, 供应商/CLI 暴露, 本地实际生效配置)。** 不能从模型名推断上下文；API 模型卡的多模态能力也不等于 CLI 图像路径已测试。
7. **未知 ≠ 无能力。** 对无一手证据的别名，本文只写“信息不足”；不据此推断强弱，也不阻止用户在既有流程内明确选择。

## 1. 证据等级与映射置信度

| 级别 | 含义 | 用途 |
|---|---|---|
| **A** | 厂商官方模型卡/官方模型文档（一手） | 可支撑模型能力、模态、上下文、effort 的陈述 |
| **B** | 厂商官方产品/CLI 文档，但不是独立模型卡（如 Qoder tier 页、CodeBuddy models.json 文档、Codex CLI 文档） | 可支撑产品定位、tier 用法、CLI 行为；不能替代模型卡 |
| **C** | 本地可执行发现/冒烟（catalog、provider-reported probe、实际生效配置） | 只证明别名存在、某次调用成功或本地预算如何生效；不证明能力上限 |
| **D** | 发现性线索（第三方仓库、社区、聚合站） | 只用于定位官方 URL，不作为能力/排名证据 |

**映射置信度**：高 = 公开 ID/名称精确对应且有官方卡；中 = 同名公开产品，但 harness/checkpoint 未证明；低 = 名称暗示某家族但版本/checkpoint 未证实；未知 = 不透明别名，无一手证据。

**证据列读法**：全部 32 个本地 ID 的“存在”本身都是 C 级本地发现；表中“证据”列强调支撑能力结论的来源，除非没有其他来源，否则不重复单列 C。各行方括号 `[S#]` 指向第 8 节；URL 与检索/发布日期见该表。

本索引把**厂商官方声明**、**独立评测**、**本地可执行发现/冒烟**、**未验证推断**分开。本文没有采用独立第三方 benchmark 排序，也没有付费模型探针；能力结论只到“厂商怎么定位”或“本地看到了什么”。

## 2. 任务匹配（按 CLI 顺序阅读）

**读法：每一行从左到右就是派工顺序，不是能力排名。** 后面的 CLI 或模型即使看起来更强，也不会提前；只有前档不可用、执行失败，或运行前验证确证所需接口缺失（例如 CLI 不接受图像输入），才进入下一档。“benchmark 看起来更强”不是跳级理由。各档内部再按“适配注记”选择 model/effort。

| 任务类型 | 1 WorkBuddy（默认 `hy4flash`） | 2 Qoder | 3 Antigravity Hydrogen | 4 Codex（仅已批准池） | 适配注记 / 风险 |
|---|---|---|---|---|---|
| 探索、文档、总结 | `hy4flash` | `Efficient` | low / medium | `gpt-6-luna`（高吞吐）或 `gpt-6.1-terra`（写作） | 低风险也要抽查事实与链接；不要用模型自述替代仓库证据 |
| 测试编写、测试修复 | `hy4flash` | `Efficient`（官方覆盖单元测试） | medium | `gpt-6-luna` / `gpt-6.1-terra` | 测试必须由 Codex 独立复跑；模型“说通过”不算验收 |
| 有界修复（单模块/已知缺陷） | `hy4flash` | `Efficient`（小范围、模式清晰时） | medium / high | `gpt-6.2-sol`（若在已批准池）或 `gpt-6.1-terra` | 固定写入范围与最大改动文件数；Qoder 不因“看起来弱”被跳过；超出小任务定位或执行失败后再按顺序前进；必须看完整 diff |
| UI 视觉、截图/设计稿还原 | `hy4flash`（先验证 CLI 图像路径） | `Efficient`（视觉输入未验证，先小样；未知不等于不能） | medium / high（原生多模态） | `gpt-6.1-terra`（视觉推理/computer use）或 `gpt-6.2-sol` | 官方卡的多模态 ≠ 本机文件/MCP 图像路径已通；先小样验证，验证失败再前进 |
| 后端集成、跨模块契约 | `hy4flash` | `Efficient`（有界、契约清晰时） | medium / high | `gpt-6.2-sol`（若在已批准池） | 高风险：接口/并发/迁移需协调器保留判断；Hydrogen 在 Codex 之前，不得因主观强弱印象跳级 |
| 复杂推理、长程自主 | 协调器保留规划/验收；WorkBuddy 只用 `hy4flash` 做有界子任务 | `Efficient` 做明确子任务 | high / xhigh 做有界复杂推理 | `gpt-6.2-sol` / `gpt-6.1-terra`（池内）；Astra 仅既有 maximum-quality/expensive 批准 | 未做本地长程资格验证；不得把“公开分数高”当作“本机可长自主运行” |

**补充规则**：

- 同一档内部按任务选 effort：探索用低档，复杂调试/多文件修改用高档；不要为了“更强”跨 CLI 提前。
- 同一 CLI 档内若有多个已授权模型，按第 3–6 节的强项/限制选具体 model；例如用户明确授权 `glm-5.3` 时，复杂 coding 可在 WorkBuddy 档内用它，但不会因此改变 CLI 顺序或自动扩池。
- 用户明确点名 CLI、模型或 effort 时，覆盖本表；否则由既有路由在已授权池内自主选择，无需为本文列出的模型额外申请批准。
- 表中 GLM、Kimi、MiniMax 等其他 WorkBuddy 研究模型仍不属于默认池；是否进入某次派工，按既有池与用户选择处理，本文不新增审批步骤。
- 本机没有对这 32 个 ID 做统一 harness 的能力评测；上面是“来源支持的适配建议”，不是本地实测排名。对长自主运行，正确表述是“未在本机取得长程资格”，而不是承诺性能。

## 3. WorkBuddy 的 17 个精确 ID

授权状态：用户最新指定 `hy4flash` 为默认模型，使用 `--context-window max`、`--autocompact auto` 和既有 `max` 推理；其余 16 个保留为研究发现（research-only），本文不据此启用或扩池。WorkBuddy 的 `models.json` 文档只说明模型可配置字段（`maxInputTokens`、`supportsImages`、`supportsToolCall`、`reasoning` 等），并明确“其他厂商同名模型的能力（reasoning、temperature、images、context）不会自动继承”；它**没有给出下列内置 ID 的逐模型规格**，因此不能把配置示例当成能力卡 [S1]。文档示例使用的是 `deepseek-v4-pro` / `deepseek-v4-flash`，与本地精确别名 `deepseek-v4.1-flash` 不是同一个字符串，不能直接等同。

| 本地 ID | 公开映射（置信度） | 已文档化的强项 / 适合任务 | 限制、未知或信息不足 | 模态·上下文·effort（仅主源） | 证据 |
|---|---|---|---|---|---|
| `deepseek-v4.1-flash` | DeepSeek V4.1 Flash（高；本地 probe 返回同名 `MODEL_OK`） | 有界修复、后端集成、测试、代码库探索；官方卡以 agentic coding/工具使用评测为主，并强调长上下文成本效率 | 未在本机做长程自主验收；CLI 图像路径未测；仍需 Codex diff/测试复核 | 文+图→文；1M；连续 reasoning effort 1–100 | A+C [S2][S19] |
| `hy4flash` | 公开 Hy4 flash（中；名称一致，checkpoint 未证明） | 官方推荐：深度搜索、文档处理、幻灯片创建、简单前端 demo、computer use；日常生产力 | 官方明确“复杂长程软件工程建议 Hy4”，即 flash 不适合作为长程 SWE 主力 | 文+图→文；1M；reasoning_effort high（默认）/ no_think | A [S3] |
| `hy4flash-free` | 计费/目录别名；**未证明**等同公开 Hy4 flash（低） | 仅可参考 Hy4 flash 的日常任务画像 | 信息不足：不得继承 Hy4 flash 的能力结论，也不得视为同一 checkpoint | 未独立验证 | B/C [S1][S19] |
| `hy4std` | 名称暗示 Hy4 标准版（低；无官方 WorkBuddy 映射） | 家族旁证：Hy4 比 flash 更适合复杂长程 SWE（官方 flash 卡对比） | 信息不足：精确 checkpoint、上下文、模态、effort 均未知；“std”只是名称线索 | 家族旁证，未证实到 `hy4std` | A（仅家族）+D [S3] |
| `minimax-m4` | MiniMax-M4（高） | 复杂/长程 coding、agentic、原生多模态；官方称 2.74T 开放权重旗舰、1M 上下文 | 无本地验收；成本/延迟未测；CLI 图像路径未测 | 原生多模态（具体输入类型未在摘要展开）；1M | A [S5] |
| `minimax-m3.1-flash` | MiniMax-M3.1-Flash（高） | 编码/agent 等复杂工作流；官方称 frontier multimodal coding、1M、可调 thinking 深度 | 不要与 M4 混为同一能力档；本地未验收 | 原生多模态；1M；thinking depth 可调 | A [S5][S16] |
| `glm-5.3` | GLM-5.3（高） | 复杂 coding、长程任务、漏洞发现/利用链；官方称开放权重 coding SOTA、CyberGym 强 | 模型卡未声明图像输入（按文本任务规划）；1M 仅见于部分评测条件；本地未验收 | 文本（图像未声明）；部分评测最高 1M；effort low/high/max | A [S6] |
| `glm-5.3-flash` | GLM-5.3-Flash（高） | GLM-5 系列首个原生多模态；编码/agentic 表现强，320B 总参/18B 激活更省成本 | 官方定位为更省成本的 Flash 变体，复杂长程上限未独立验证；视频输入未在厂商卡中确认；本地未验收 | 原生多模态；评测 1M；effort low/high/max | A [S7] |
| `glm-5.2` | GLM-5.2（中；前代，无独立卡） | 一般 coding/agentic；可作为 GLM-5.3 的前代基线 | 信息不足：官方只称 5.3 与其同基座、主要靠后训练提升；不要期望 5.3 水平 | 未独立核验 | A（仅家族关系）[S6] |
| `glm-5.4` | 未知（无一手证据） | 无 | 信息不足：未找到官方卡或 WorkBuddy 映射；不能按名称推断为 5.3 的增强版 | 未知 | D（未找到） |
| `space-bunny` | 未知（不透明） | 无 | 信息不足：不透明别名；不猜底层厂商/模型 | 未知 | D（无结果） |
| `kimi-k3.1-pro` | Kimi K3.1 Pro（高） | 复杂 agentic coding、长上下文、金融研究/3D/多模态知识工作；官方称 1M、2.8T 总参/104B 激活 | 成本/延迟未测；CLI 图像路径未测；本地未验收 | 文+图→文；1M；effort low/high/max | A [S4][S16] |
| `kimi-k3-1` | 不明确（低）；**不得与 `kimi-k3.1-pro` 等同** | 无可靠独立结论 | 信息不足：可能是系列别名或非 Pro 版本；无官方映射；不要按名称继承 Pro 能力 | 未知 | D（仅名称） |
| `kimi-k2.8-preview` | Kimi K2.8 Preview（中；Qoder 产品页描述） | 长上下文 coding、精确指令跟随、长任务执行（Qoder 官方描述） | Moonshot 官方卡未提取；精确上下文/effort 未知；preview 稳定性未知 | 未独立核验 | B [S16] |
| `deepseek-v4-pro` | DeepSeek V4 Pro（中；公开名一致，无独立卡） | 复杂推理、代码生成、工程任务；家族卡列 1.6T 总参/49B 激活 | 同卡有与 V4.1 Flash 的并列评测，但 harness/版本不同，不作精确排序；本地未验收 | 文本（图像未声明）；上下文未按型号单列 | A（仅家族）+B [S2][S16] |
| `step-5` | 未知（低/无） | 无 | 信息不足：厂商、checkpoint、模态、上下文均未知 | 未知 | D（无结果） |
| `mimo-v2.6-pro` | 名称指向小米 MiMo V2.6 Pro（低；仅第三方元数据） | 无可靠结论 | 信息不足：第三方审计只证明目录元数据，不是能力证据；模态/上下文未知 | 未知 | D（仅元数据） |

## 4. Codex CLI 的 10 个配置 ID

Codex 的自动化池来自本地配置。**本地实际生效的预算取 catalog 的 `max_context_window`，不是较小的 nominal `context_window`。** 本地 `context_policy=codex_catalog_max`；catalog 中全部 10 个配置 ID 的 `max_context_window` 均为 872,000，`effective_context_window_percent=95`，因此自动压缩阈值为 828,400。协调器对 6.2 Sol/Astra、6.1 Terra、6 Luna 的安装版 `build_command` 做过独立检查（不发模型请求），每条命令均输出 `model_context_window=872000`、`model_auto_compact_token_limit=828400`。这是当前最大设置，**不要**按名义 `context_window` 去下调本地预算。

OpenAI API 卡另写 1.05M 上下文、922K 最大输入；那是 API 暴露，与本地 CLI 暴露是两层。规划时取较小值：本文的本地有效窗口为 **872K（自动压缩 828.4K）**。Codex CLI 本身还提供图像输入、MCP、resume、review 等能力（官方功能页 [S17]），但这些是 CLI 功能，不是逐模型能力，且本机未逐项验证。

| 本地 ID | 公开映射（置信度） | 已文档化的强项 / 适合任务 | 限制、未知或信息不足 | 模态·上下文·effort（主源） | 证据 |
|---|---|---|---|---|---|
| `gpt-6.2-sol` | GPT-6.2 Sol（高） | 日常 coding、agent 规模化；官方定位“everyday work, from coding to powering agents at scale” | 不能设 `none`；本地未做长程资格验证 | 文+图→文；API 1.05M（最大输入 922K）；本地生效 872K（压缩 828.4K）；effort low/medium/high/xhigh/max | A+C [S12][S19] |
| `gpt-6.2-astra` | GPT-6.2 Astra（高） | 最难项目、复杂推理、前沿软件构建；官方旗舰 | 执行沿用既有 Astra frontier 成本批准规则；本地未做长程资格验证 | 文+图→文；API 1.05M（最大输入 922K）；本地生效 872K（压缩 828.4K）；effort low/medium/high/xhigh/max（拒绝 `none`） | A+C [S13][S19] |
| `gpt-6.1-terra` | GPT-6.1 Terra（高） | 快速视觉推理、精确 computer use、清晰写作；适合 UI 视觉、文档、bounded fix | 官方定位为快速/高效档，不是旗舰档；本地未做长程资格验证 | 文+图→文；API 1.05M（最大输入 922K）；本地生效 872K（压缩 828.4K）；effort none/low/medium(默认)/high/xhigh/max | A+C [S14][S19] |
| `gpt-6-luna` | GPT-6 Luna（高） | 高吞吐、聚焦型任务；适合文档、测试、机械修复、批量小任务 | 官方定位为高效高吞吐，不按复杂推理旗舰使用；本地未做长程资格验证 | 文+图→文；API 1.05M（最大输入 922K）；本地生效 872K（压缩 828.4K）；effort none/low/medium(默认)/high/xhigh/max | A+C [S15][S19] |
| `gpt-6.1-sol` | GPT-6.1 Sol（中；家族名，精确点版本卡未提取） | 按 Sol 家族定位：平衡型日常 coding/agent | 信息不足：不能把 6.2 Sol 的卡外推到 6.1 点版本；精确能力/基准/effort 档位未知 | 本地生效 872K（压缩 828.4K）；effort 档位未在官方卡确认 | B+C [S11][S19] |
| `gpt-6-astra` | GPT-6 Astra（中；前代家族名） | 按 Astra 家族定位：旗舰、复杂项目 | 信息不足：不能等同 `gpt-6.2-astra`；精确卡未提取；执行仍沿用既有 Astra 批准规则 | 本地生效 872K（压缩 828.4K）；effort 档位未逐版确认 | B+C [S11][S19] |
| `gpt-6-sol` | GPT-6 Sol（中；前代家族名） | 按 Sol 家族定位：平衡型日常 coding/agent | 信息不足：不能等同 6.1/6.2 Sol；精确卡未提取 | 本地生效 872K（压缩 828.4K）；effort 档位未逐版确认 | B+C [S11][S19] |
| `gpt-5.6-sol` | GPT-5.6 Sol（中；旧版家族名） | 按 Sol 家族定位：平衡型 coding | 信息不足：旧版；精确能力/基准未知；不能外推当前 6.x | 本地生效 872K（压缩 828.4K）；effort 档位未逐版确认 | B+C [S11][S19] |
| `gpt-5.6-terra` | GPT-5.6 Terra（中；旧版家族名） | 按 Terra 家族定位：快速视觉/computer use/写作 | 信息不足：旧版；不能把 6.1 Terra 的卡外推到 5.6；精确能力未知 | 本地生效 872K（压缩 828.4K）；effort 档位未逐版确认 | B+C [S11][S19] |
| `gpt-5.6-luna` | GPT-5.6 Luna（中；旧版家族名） | 按 Luna 家族定位：高效高吞吐 | 信息不足：旧版；不能把 GPT-6 Luna 的卡外推到 5.6；精确能力未知 | 本地生效 872K（压缩 828.4K）；effort 档位未逐版确认 | B+C [S11][S19] |

**Codex 使用提醒**：当前官方卡只对 6.2 Sol/Astra、6.1 Terra、6 Luna 给出精确规格；`gpt-6.1-sol`、`gpt-6-astra`、`gpt-6-sol`、`gpt-5.6-*` 只按家族角色描述，**不是精确版本等价**。本地预算统一按 872K（压缩 828.4K）规划，保留当前最大设置；API 文档的 1.05M 是另一层暴露，不改变本地生效值。

## 5. Antigravity 的 4 个 Gemini 4 Hydrogen effort ID

`gemini-4-hydrogen-low`、`gemini-4-hydrogen-medium`、`gemini-4-hydrogen-high`、`gemini-4-hydrogen-xhigh` 是**同一个 Gemini 4 Hydrogen 基座**的四种思考档位（公开映射置信度高），不是四个独立 benchmark 过的模型。官方卡给出基座能力；Antigravity 博客明确四档为 low、medium（默认）、high、xhigh [S8][S9][S10]。

| 本地 ID | effort 语义 | 适合任务 | 限制 / 未知 |
|---|---|---|---|
| `gemini-4-hydrogen-low` | 最低思考档 | 探索、文档、简单测试、快速 UI 迭代 | 复杂推理留给更高档；仍是同一基座，不应期待“独立小模型”的成本 |
| `gemini-4-hydrogen-medium` | 默认档 | 日常 coding、bounded fix、后端集成草稿、普通视觉任务 | 复杂/高风险任务需升档并加复核 |
| `gemini-4-hydrogen-high` | 高思考档 | 复杂调试、多文件修改、需要规划的 agentic 任务 | 更高 token/延迟；未做本地长程资格验证 |
| `gemini-4-hydrogen-xhigh` | 最高思考档 | 最难的 bounded 推理、复杂视觉/代码问题 | 成本/延迟最高；仍不等于“可无人长自主运行” |

**基座规格（官方卡）**：输入文本、图像、音频、视频；输出文本；统一上下文最高 1M；默认同步输出 64K，后台长解码最高 1M；知识截止 2026-03。官方定位：快速、纪律化的日常 coding 与 agentic 执行、迭代式仓库修复/调试、多模态知识工作、Web 开发、原型迭代。已知限制：可能幻觉、偶发变慢/超时、较高思考档会用更多 token [S8][S9]。

## 6. Qoder 的 1 个 tier

| 本地 ID | 公开映射（置信度） | 已文档化的强项 / 适合任务 | 限制、不适合或未知 | 模态·上下文·effort | 证据 |
|---|---|---|---|---|---|
| `Efficient` | Qoder Efficient tier（高；但底层模型未知） | 官方定位：标准推理、高性价比；基础代码生成、单元测试、日常问答；适合低风险 tests/docs/简单改动（需复核） | **不透明 tier**，不能等同任何厂商基座模型；官方定位不覆盖复杂推理/长程任务；上下文、工具、底层路由未知 | 模态/上下文/effort 未在一手页确认 | B [S16] |

Qoder 还有 Auto / Ultimate / Fast / Efficient 等 tier 与具体模型，但本机 catalog 只配置了 `Efficient`；**不要**把 Qoder 文档里的其他模型当作本机已配置选项 [S16]。

## 7. 未知、低置信与“仅家族”清单

| 精确 ID | 状态 | 说明 |
|---|---|---|
| `glm-5.4` | 未知 | 信息不足：无官方卡、无 WorkBuddy 映射；不能按名称推断为 5.3 的增强版 |
| `space-bunny` | 未知（不透明） | 信息不足：不猜底层厂商/模型 |
| `step-5` | 未知 | 信息不足：厂商/checkpoint/模态均未知 |
| `mimo-v2.6-pro` | 低置信 | 仅有第三方目录元数据指向小米 MiMo V2.6 Pro；无能力卡 |
| `kimi-k3-1` | 低置信 | 与 `kimi-k3.1-pro` 的关系未证明；不要按名称继承 Pro 能力 |
| `hy4std` | 低置信 | 名称暗示 Hy4 标准版，但精确 checkpoint/规格未知；仅家族旁证 |
| `hy4flash-free` | 别名 | 计费/目录别名；未证明与 `hy4flash` 或公开 Hy4 flash 同一 checkpoint |
| `glm-5.2` | 仅家族 | 官方仅作为 GLM-5.3 的前代/同基座被提及；无独立卡 |
| `gpt-6.1-sol` | 仅家族 | 精确点版本卡未提取；不能外推 6.2 Sol |
| `gpt-6-astra` | 仅家族 | 前代 Astra；不能等同 6.2 Astra |
| `gpt-6-sol` | 仅家族 | 前代 Sol；不能等同 6.1/6.2 Sol |
| `gpt-5.6-sol` / `gpt-5.6-terra` / `gpt-5.6-luna` | 仅家族 | 旧版；只按家族角色参考，精确能力未知 |

**这些条目不改变当前执行池**；如用户在既有流程内明确选择，按既有权限与审查执行，本文不额外增加批准步骤。“信息不足”只表示无法给出能力结论，不表示不能运行。

**未采用为能力证据的来源**：Reddit、Medium、YouTube、聚合站、red-team/jailbreak 仓库等只用于发现官方 URL；没有用它们支撑强弱结论。`hy4std` 的官方 GitHub 仓库存在（发现线索 [S18]），但本次未提取全文，因此不作为精确能力证据。

## 8. 主来源

| 编号 | URL | 说明 / 日期 |
|---|---|---|
| S1 | https://www.codebuddy.ai/docs/cli/models | WorkBuddy `models.json` 配置文档；检索 2026-12-10。只说明配置字段，不是逐模型能力卡；明确同名模型能力不自动继承 |
| S2 | https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash | DeepSeek V4.1 Flash 官方模型卡；检索 2026-12-10 |
| S3 | https://huggingface.co/tencent/Hy4-flash | Hy4 flash 官方模型卡；检索 2026-12-10（搜索索引标注 2026-11-30） |
| S4 | https://huggingface.co/moonshotai/Kimi-K3.1-Pro | Kimi K3.1 Pro 官方模型卡；检索 2026-12-10（搜索索引标注 2026-11-06） |
| S5 | https://platform.minimax.io/docs/guides/models-intro | MiniMax 官方模型总览；检索 2026-12-10 |
| S6 | https://huggingface.co/zai-org/GLM-5.3 | GLM-5.3 官方模型卡；检索 2026-12-10 |
| S7 | https://huggingface.co/zai-org/GLM-5.3-Flash | GLM-5.3-Flash 官方模型卡；检索 2026-12-10 |
| S8 | https://deepmind.google/models/model-cards/gemini-4-hydrogen/ | Gemini 4 Hydrogen 官方模型卡；2026-11-12 发布 |
| S9 | https://antigravity.google/blog/gemini-4-hydrogen-in-google-antigravity/ | Antigravity 官方博客（四档 thinking levels、Orchestrator）；2026-11-12 |
| S10 | https://antigravity.google/docs/cli/headless/ | Antigravity CLI headless 文档；检索 2026-12-10 |
| S11 | https://developers.openai.com/api/docs/models | OpenAI 模型总览；检索 2026-12-10 |
| S12 | https://developers.openai.com/api/docs/models/gpt-6.2-sol | GPT-6.2 Sol 官方模型卡；检索 2026-12-10 |
| S13 | https://developers.openai.com/api/docs/models/gpt-6.2-astra | GPT-6.2 Astra 官方模型卡；检索 2026-12-10 |
| S14 | https://developers.openai.com/api/docs/models/gpt-6.1-terra | GPT-6.1 Terra 官方模型卡；检索 2026-12-10 |
| S15 | https://developers.openai.com/api/docs/models/gpt-6-luna | GPT-6 Luna 官方模型卡；检索 2026-12-10 |
| S16 | https://docs.qoder.com/qoder/model-selector | Qoder 模型/tier 官方文档；检索 2026-12-10 |
| S17 | https://developers.openai.com/codex/cli/features | Codex CLI 官方功能文档；检索 2026-12-10 |
| S18 | https://github.com/Tencent-Hunyuan/Hy4 | Hy4 官方仓库（发现线索，未用于精确能力结论）；检索 2026-12-10 |
| S19 | 本地 catalog 快照（协调器提供，2026-12-10；不随本文分发） | 本地 ID 清单、`context_policy=codex_catalog_max`、`max_context_window=872000`、`effective_context_window_percent=95`、`deepseek-v4.1-flash` 的 `MODEL_OK` probe，以及安装版 `build_command` 的 872000/828400 输出。只证明发现、一次调用或本地生效配置，不证明能力上限 |

## 9. 覆盖校验（发布前执行，不在文档复制清单）

全部 32 个精确 ID 已在第 2–7 节逐行或逐组列出，本文不重复整份 ID 清单。发布前用脚本从本地 catalog 提取并比对，作为验证步骤：

```python
import json, pathlib
# CATALOG / REFERENCE 由校验环境指向本地 catalog 快照与本文；不要把私有路径写进文档。
cat = json.loads(pathlib.Path(CATALOG).read_text(encoding="utf-8"))
ids = (
    set(cat["locally_discovered_workbuddy_models"])
    | set(cat["configured_agents"]["workbuddy"]["models"])
    | set(cat["configured_agents"]["codex-cli"]["models"])
    | set(cat["configured_agents"]["antigravity"]["models"])
    | set(cat["configured_agents"]["qoder"]["models"])
)
text = pathlib.Path(REFERENCE).read_text(encoding="utf-8")
missing = sorted(i for i in ids if i not in text)
assert not missing, missing
print(len(ids), "IDs covered")
```

## 10. 维护提示

- 新增/删除 catalog ID 时，先更新对应 harness 表，再跑第 9 节校验；不要用“同家族”自动补全新 ID。
- 只有拿到一手模型卡/官方 tier 页，才把“未知”改为“有据”；第三方聚合页不能升级证据级别。
- 任何执行授权变化以 `agents.json` 和用户明确指令为准，本文不自动跟随；本文也不新增审批流程。
- 模型卡会更新；引用具体数字时重新核对 URL 与日期，不要把本文当永久规格表。
